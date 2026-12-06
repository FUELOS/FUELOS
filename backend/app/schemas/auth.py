"""
FuelOS — Auth Pydantic şemaları.
Login request/response ve token modelleri.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import normalize_email


class LoginRequest(BaseModel):
    """Kullanıcı giriş isteği."""
    email: str = Field(max_length=255)
    password: str = Field(max_length=72)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_login_email(cls, value):
        if not isinstance(value, str):
            return value
        if "\x00" in value:
            raise ValueError("Geçersiz e-posta adresi")
        return normalize_email(value)


class PasswordResetRequest(BaseModel):
    """Request an email with a one-time password reset link."""
    email: EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def normalize_reset_email(cls, value):
        return normalize_email(value) if isinstance(value, str) else value


class PasswordResetCompleteRequest(BaseModel):
    """Set a new password using a password reset token."""
    token: str
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def validate_bcrypt_password_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Şifre en fazla 72 UTF-8 bayt olabilir")
        return value


class TokenResponse(BaseModel):
    """JWT token yanıtı."""
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    full_name: str
    role: str
    company_id: str
    station_id: str | None = None
    individual_credit_enabled: bool = True
    simulator_enabled: bool = False
