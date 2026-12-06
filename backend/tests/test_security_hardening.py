"""Guvenlik sertlestirme testleri (veritabani gerektirmez)."""
import asyncio
import uuid
from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import delete, func, select

from app.api import auth, simulate
from app.auth import dependencies
from app.auth.security import create_access_token, create_password_reset_token
from app.config import get_settings
from app.database import async_session_factory, engine
from app.models.login_attempt import LoginAttempt
from app.schemas.auth import LoginRequest, PasswordResetRequest
from app.schemas.user import UserCreate, UserUpdate
from app.services import login_rate_limit


class _NoDb:
    async def execute(self, *_a, **_k):  # pragma: no cover - token reddedilmeli
        raise AssertionError("token reddedilmeden DB'ye gidildi")


def _get_user(token):
    return asyncio.run(dependencies.get_current_user(token=token, db=_NoDb()))


def test_password_reset_token_is_not_an_access_token():
    token = create_password_reset_token(str(uuid.uuid4()), "hash")
    with pytest.raises(HTTPException) as exc:
        _get_user(token)
    assert exc.value.status_code == 401


def test_scopeless_and_foreign_scope_tokens_rejected():
    for data in ({"sub": str(uuid.uuid4())}, {"sub": str(uuid.uuid4()), "scope": "zk-preview"}):
        with pytest.raises(HTTPException) as exc:
            _get_user(create_access_token(data))
        assert exc.value.status_code == 401


def test_user_create_enforces_password_and_email():
    base = dict(full_name="A", role="cashier")
    with pytest.raises(ValidationError):
        UserCreate(email="a@x.com", password="1", **base)
    with pytest.raises(ValidationError):
        UserCreate(email="not-an-email", password="longenough1", **base)
    assert UserCreate(email="a@x.com", password="longenough1", **base).password == "longenough1"


def test_user_update_password_rules():
    assert UserUpdate(password=None).password is None
    assert UserUpdate(password="").password == ""  # bos = degistirme
    with pytest.raises(ValidationError):
        UserUpdate(password="short")


def test_login_request_normalizes_email():
    assert LoginRequest(email="  ADMIN@fuelos.com ", password="example").email == "admin@fuelos.com"


def test_simulator_disabled_outside_debug(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "APP_ENV", "development")
    monkeypatch.setattr(settings, "DEBUG", False)
    with pytest.raises(HTTPException) as exc:
        simulate._require_simulator_enabled()
    assert exc.value.status_code == 404
    monkeypatch.setattr(settings, "DEBUG", True)
    simulate._require_simulator_enabled()


@pytest.mark.skipif(
    engine.url.host not in ("127.0.0.1", "localhost") or "audit" not in (engine.url.database or ""),
    reason="Requires a migrated disposable PostgreSQL audit database",
)
def test_concurrent_login_reservations_share_one_limit():
    async def reserve(address):
        async with async_session_factory() as db:
            return await login_rate_limit.reserve_attempt(db, "manager@fuelos.com", address)

    async def run():
        address = str(uuid.uuid4())
        ip_bucket = login_rate_limit._bucket("i", address)
        pair_bucket = login_rate_limit._bucket("p", f"{address}\x00manager@fuelos.com")
        try:
            results = await asyncio.gather(
                *(reserve(address) for _ in range(login_rate_limit.PAIR_LIMIT + 1)),
                return_exceptions=True,
            )
            accepted = [result for result in results if isinstance(result, tuple)]
            assert len(accepted) == login_rate_limit.PAIR_LIMIT, results
            rejected, = (result for result in results if not isinstance(result, tuple))
            assert isinstance(rejected, HTTPException) and rejected.status_code == 429
            assert int(rejected.headers["Retry-After"]) > 0
            async with async_session_factory.begin() as db:
                await login_rate_limit.release_attempt(db, *accepted[0])
            await reserve(address)
            async with async_session_factory() as db:
                assert await db.scalar(select(func.count()).select_from(LoginAttempt).where(
                    LoginAttempt.bucket == ip_bucket,
                )) == login_rate_limit.PAIR_LIMIT
        finally:
            async with async_session_factory.begin() as db:
                await db.execute(delete(LoginAttempt).where(LoginAttempt.bucket.in_((ip_bucket, pair_bucket))))
            await engine.dispose()

    asyncio.run(run())


def test_reset_email_uses_url_fragment(monkeypatch):
    user = SimpleNamespace(id=uuid.uuid4(), is_active=True, email="manager@fuelos.com", hashed_password="unused")

    class Db:
        async def execute(self, _statement):
            return SimpleNamespace(scalar_one_or_none=lambda: user)

    settings = get_settings()
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.fuelos.com")
    monkeypatch.setattr(settings, "SMTP_FROM_EMAIL", "support@fuelos.com")
    monkeypatch.setattr(settings, "SMTP_USERNAME", "")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "")
    monkeypatch.setattr(settings, "SMTP_USE_SSL", False)
    monkeypatch.setattr(settings, "FRONTEND_URL", "https://portal.fuelos.com/")
    sent = []
    monkeypatch.setattr(auth, "send_password_reset_email", lambda email, url: sent.append((email, url)))

    request = PasswordResetRequest(email=" Manager@FUELOS.COM ")
    assert request.email == user.email
    asyncio.run(auth.forgot_password(request, db=Db()))

    recipient, url = sent[0]
    parts = urlsplit(url)
    assert recipient == user.email
    assert (parts.scheme, parts.netloc, parts.path, parts.query) == ("https", "portal.fuelos.com", "/login", "")
    assert parts.fragment.startswith("reset_token=")

    def unavailable(*_args):
        raise OSError("SMTP unavailable")

    success_response = asyncio.run(auth.forgot_password(request, db=Db()))
    monkeypatch.setattr(auth, "send_password_reset_email", unavailable)
    assert asyncio.run(auth.forgot_password(request, db=Db())) == success_response

    user.is_active = False
    assert asyncio.run(auth.forgot_password(request, db=Db())) == success_response
