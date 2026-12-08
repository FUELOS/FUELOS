import pytest
from pydantic import ValidationError

from app.schemas.user import UserCreate, UserUpdate


def test_user_create_and_update_normalize_email():
    candidate = "\t ŞİRKET.Manager@FuelOS.com \r\n"
    created = UserCreate(email=candidate, password="Password1!", full_name="Manager", role="station_manager")

    assert created.email == "şi\u0307rket.manager@fuelos.com"
    assert UserUpdate(email=candidate).email == created.email
    assert "email" not in UserUpdate().model_dump(exclude_unset=True)
    with pytest.raises(ValidationError):
        UserUpdate(email=None)


@pytest.mark.parametrize("password", ["ş" * 37, "ş" * 35 + "aaa"])
def test_user_create_enforces_bcrypt_byte_length(password):
    with pytest.raises(ValidationError, match="72 UTF-8"):
        UserCreate(email="manager@fuelos.com", password=password, full_name="Manager", role="station_manager")


def test_user_create_accepts_exact_bcrypt_byte_limit():
    password = "ş" * 36

    assert UserCreate(email="manager@fuelos.com", password=password, full_name="Manager", role="station_manager").password == password
