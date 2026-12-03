"""DB'siz testler: veresiye KVKK şemaları, kimlik doğrulama ve PII yardımcıları."""

import asyncio
import uuid
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.models.base import CreditAccountType
from app.schemas.credit import CreditCustomerCreate, CreditSaleInput, DriverCreate
from app.services import credit_verification, pii


def test_customer_and_driver_creation_require_explicit_kvkk_consent():
    customer = {
        "full_name": "Test Müşteri",
        "tc_no": "10000000146",
        "phone": "05000000000",
    }
    driver = {"full_name": "Test Sürücü", "tc_no": "10000000146"}

    with pytest.raises(ValidationError):
        CreditCustomerCreate.model_validate(customer)
    with pytest.raises(ValidationError):
        CreditCustomerCreate.model_validate({**customer, "kvkk_consent": False})
    with pytest.raises(ValidationError):
        DriverCreate.model_validate(driver)
    with pytest.raises(ValidationError):
        DriverCreate.model_validate({**driver, "kvkk_consent": False})

    assert CreditCustomerCreate.model_validate(
        {**customer, "kvkk_consent": True}
    ).kvkk_consent is True
    assert DriverCreate.model_validate({**driver, "kvkk_consent": True}).kvkk_consent is True


def test_individual_credit_sale_requires_customer_tc():
    values = {
        "account_type": CreditAccountType.INDIVIDUAL,
        "credit_customer_id": uuid.uuid4(),
    }
    with pytest.raises(ValidationError):
        CreditSaleInput.model_validate(values)

    sale = CreditSaleInput.model_validate({**values, "customer_tc": "10000000146"})
    assert sale.customer_tc == "10000000146"


def test_individual_verification_requires_matching_tc(monkeypatch):
    async def no_overdue(*args, **kwargs):
        return False

    async def within_limit(*args, **kwargs):
        return False

    monkeypatch.setattr(credit_verification, "_has_overdue_debt", no_overdue)
    monkeypatch.setattr(credit_verification, "_limit_exceeded", within_limit)
    customer = SimpleNamespace(
        id=uuid.uuid4(),
        is_active=True,
        anonymized_at=None,
        tc_hash=pii.tc_blind_index("10000000146"),
        payment_term_days=30,
        credit_limit=5000,
    )

    missing = asyncio.run(
        credit_verification.verify_individual(None, customer=customer, customer_tc=None)
    )
    matched = asyncio.run(
        credit_verification.verify_individual(
            None, customer=customer, customer_tc="10000000146"
        )
    )
    mismatched = asyncio.run(
        credit_verification.verify_individual(
            None, customer=customer, customer_tc="11111111110"
        )
    )

    assert missing.authorized is False
    assert "customer_tc_required" in missing.reasons
    assert matched.authorized is True and matched.identity_verified is True
    assert mismatched.authorized is False
    assert "customer_tc_mismatch" in mismatched.reasons


def test_pii_helpers_for_masking_and_anonymization():
    assert pii.mask_phone("05321112233") == "053******33"
    assert pii.mask_phone("-") == "-"
    encrypted_tc, blind_index = pii.anonymized_tc_values("customer:test")
    assert encrypted_tc == "ANONIM"
    assert blind_index.startswith("anon:")
    assert pii.masked_tc_from_token(encrypted_tc) == "*" * 11
