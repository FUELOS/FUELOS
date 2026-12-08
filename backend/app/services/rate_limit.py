"""Shared limit for failed T.C. identity checks."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings


MAX_FAILURES = 20
WINDOW_SECONDS = 15 * 60

# Verification runs while the business request may already hold a DB connection.
engine = create_async_engine(
    get_settings().DATABASE_URL,
    pool_size=2,
    max_overflow=0,
    pool_timeout=5,
    pool_pre_ping=True,
    connect_args={"server_settings": {"statement_timeout": "5000"}},
)

_ACTIVE_FAILURES = """
    ARRAY(
        SELECT attempted_at
        FROM unnest(tc_verification_failures.timestamps) AS failure(attempted_at)
        WHERE attempted_at > statement_timestamp() - make_interval(secs => :window_seconds)
    )
"""

_COUNT_FAILURES = text(f"""
    SELECT cardinality({_ACTIVE_FAILURES})
    FROM tc_verification_failures
    WHERE user_id = :user_id
""")

_RECORD_FAILURE = text(f"""
    INSERT INTO tc_verification_failures (user_id, timestamps)
    VALUES (:user_id, ARRAY[statement_timestamp()])
    ON CONFLICT (user_id) DO UPDATE
    SET timestamps = array_append({_ACTIVE_FAILURES}, statement_timestamp())
    WHERE cardinality({_ACTIVE_FAILURES}) < :max_failures
    RETURNING user_id
""")


def _too_many_failures() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Çok fazla başarısız T.C. kimlik denemesi. Lütfen bir süre sonra tekrar deneyin.",
    )


async def ensure_allowed(user_id: uuid.UUID) -> None:
    async with engine.connect() as connection:
        failure_count = await connection.scalar(
            _COUNT_FAILURES, {"user_id": user_id, "window_seconds": WINDOW_SECONDS}
        )
    if failure_count is not None and failure_count >= MAX_FAILURES:
        raise _too_many_failures()


async def record_failure(user_id: uuid.UUID) -> None:
    # Commit independently of the business transaction, which may roll back.
    async with engine.begin() as connection:
        recorded = await connection.scalar(_RECORD_FAILURE, {
            "user_id": user_id, "window_seconds": WINDOW_SECONDS, "max_failures": MAX_FAILURES,
        })
    if recorded is None:
        raise _too_many_failures()
