"""Güvenlik incelemesi düzeltmeleri: T.C. tahmin sınırlayıcı ve 422 yanıtında girdi yansıtılmaması."""

import asyncio
import json
import uuid

import pytest
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy import delete, text

from app.database import async_session_factory, engine
from app.main import validation_error_handler
from app.models.base import UserRole
from app.models.company import Company
from app.models.user import User
from app.schemas.credit import CreditSaleInput
from app.services import rate_limit


@pytest.mark.skipif(
    engine.url.host not in ("127.0.0.1", "localhost") or "audit" not in (engine.url.database or ""),
    reason="Requires a migrated disposable PostgreSQL audit database",
)
def test_rate_limit_blocks_after_max_failures_per_user():
    asyncio.run(_check_shared_rate_limit())


async def _check_shared_rate_limit():
    user, other, company_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    async with async_session_factory.begin() as db:
        db.add(Company(id=company_id, name="Rate limit test", tax_number=str(user.int)[-19:]))
        await db.flush()
        db.add(User(id=user, company_id=company_id, email=f"{user}@example.com",
                    hashed_password="unused", full_name="Rate limit test", role=UserRole.SUPER_ADMIN))
    try:
        await rate_limit.ensure_allowed(user)
        attempts = await asyncio.gather(
            *(rate_limit.record_failure(user) for _ in range(rate_limit.MAX_FAILURES + 1)),
            return_exceptions=True,
        )
        rejected = [attempt for attempt in attempts if isinstance(attempt, BaseException)]
        assert len(rejected) == 1
        assert isinstance(rejected[0], HTTPException) and rejected[0].status_code == 429

        await rate_limit.engine.dispose()
        with pytest.raises(HTTPException) as exc:
            await rate_limit.ensure_allowed(user)
        assert exc.value.status_code == 429
        await rate_limit.ensure_allowed(other)

        async with rate_limit.engine.begin() as connection:
            await connection.execute(text("""
                UPDATE tc_verification_failures
                SET timestamps = ARRAY[statement_timestamp() - interval '16 minutes']
                WHERE user_id = :user_id
            """), {"user_id": user})
        await rate_limit.ensure_allowed(user)
        await rate_limit.record_failure(user)
        async with rate_limit.engine.connect() as connection:
            count = await connection.scalar(text("""
                SELECT cardinality(timestamps) FROM tc_verification_failures WHERE user_id = :user_id
            """), {"user_id": user})
        assert count == 1
    finally:
        await rate_limit.engine.dispose()
        async with async_session_factory.begin() as db:
            await db.execute(delete(User).where(User.id == user))
            await db.execute(delete(Company).where(Company.id == company_id))
        await engine.dispose()


def test_validation_error_does_not_echo_tc_number():
    tc = "10000000146"
    # Geçerli T.C. + eksik şirket → model doğrulaması başarısız; varsayılan FastAPI
    # yanıtı tüm gövdeyi (T.C. dahil) `input` alanında geri yansıtırdı.
    try:
        CreditSaleInput.model_validate({"account_type": "corporate", "driver_tc": tc})
    except ValidationError as exc:
        errors = exc.errors()
    assert tc in str(errors)  # ham hata gerçekten T.C. içeriyor

    res = asyncio.run(validation_error_handler(None, RequestValidationError(errors)))
    body = res.body.decode()
    assert res.status_code == 422
    assert tc not in body
    assert all(set(err) == {"type", "loc", "msg"} for err in json.loads(body)["detail"])
