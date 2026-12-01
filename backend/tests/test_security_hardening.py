"""Guvenlik sertlestirme testleri (veritabani gerektirmez)."""
import asyncio
import uuid

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api import simulate
from app.auth import dependencies
from app.auth.security import create_access_token, create_password_reset_token
from app.config import get_settings
from app.schemas.user import UserCreate, UserUpdate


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


def test_simulator_disabled_outside_debug(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "DEBUG", False)
    with pytest.raises(HTTPException) as exc:
        simulate._require_simulator_enabled()
    assert exc.value.status_code == 404
    monkeypatch.setattr(settings, "DEBUG", True)
    simulate._require_simulator_enabled()
