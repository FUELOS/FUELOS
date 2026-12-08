"""Bound failed and in-flight login attempts using a sliding PostgreSQL window."""

import hmac
import math
import uuid
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.login_attempt import LoginAttempt

WINDOW = timedelta(minutes=15)
PAIR_LIMIT = 5
IP_LIMIT = 30


def _bucket(kind: str, value: str) -> str:
    secret = get_settings().SECRET_KEY.encode("utf-8")
    digest = hmac.digest(secret, f"login:{kind}:{value}".encode("utf-8"), "sha256")
    return f"{kind}:{digest.hex()}"


async def reserve_attempt(db: AsyncSession, email: str, client_ip: str) -> tuple[uuid.UUID, tuple[str, str]]:
    limits = {_bucket("i", client_ip): IP_LIMIT, _bucket("p", f"{client_ip}\x00{email}"): PAIR_LIMIT}
    buckets = tuple(sorted(limits))

    # Lock both buckets before counting so concurrent workers share the same budget.
    for bucket in buckets:
        await db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(bucket, 0))))

    now = await db.scalar(select(func.clock_timestamp()))
    cutoff = now - WINDOW
    usage = await db.execute(
        select(LoginAttempt.bucket, func.count(), func.min(LoginAttempt.created_at))
        .where(LoginAttempt.bucket.in_(buckets), LoginAttempt.created_at > cutoff)
        .group_by(LoginAttempt.bucket)
    )
    retries = [
        math.ceil((oldest + WINDOW - now).total_seconds())
        for bucket, count, oldest in usage
        if count >= limits[bucket]
    ]
    if retries:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Çok fazla giriş denemesi. Lütfen bir süre sonra tekrar deneyin.",
            headers={"Retry-After": str(max(1, *retries))},
        )

    expired = (
        select(LoginAttempt.bucket, LoginAttempt.attempt_id)
        .where(LoginAttempt.created_at <= cutoff)
        .order_by(LoginAttempt.created_at)
        .limit(32)
        .with_for_update(skip_locked=True)
    )
    await db.execute(delete(LoginAttempt).where(tuple_(LoginAttempt.bucket, LoginAttempt.attempt_id).in_(expired)))
    attempt_id = uuid.uuid4()
    db.add_all(LoginAttempt(bucket=bucket, attempt_id=attempt_id, created_at=now) for bucket in buckets)
    # The failed-login response rolls back its request transaction.
    await db.commit()
    return attempt_id, buckets


async def release_attempt(db: AsyncSession, attempt_id: uuid.UUID, buckets: tuple[str, str]) -> None:
    await db.execute(delete(LoginAttempt).where(
        LoginAttempt.bucket.in_(buckets), LoginAttempt.attempt_id == attempt_id,
    ))
