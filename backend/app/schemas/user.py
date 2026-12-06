"""
FuelOS — User Pydantic şemaları.
User CRUD operasyonları için request/response modelleri.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.base import UserRole
from app.models.user import normalize_email


# ─── Response ───

class UserResponse(BaseModel):
    """Kullanıcı bilgisi yanıtı (şifre hariç)."""
    id: uuid.UUID
    company_id: uuid.UUID
    station_id: uuid.UUID | None = None
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Request ───

def validate_password_length(value: str) -> str:
    if len(value) < 8 or len(value.encode("utf-8")) > 72:
        raise ValueError("Şifre en az 8 karakter ve en fazla 72 UTF-8 bayt olmalıdır")
    return value


class UserCreate(BaseModel):
    """Yeni kullanıcı oluşturma isteği."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str
    role: UserRole
    station_id: uuid.UUID | None = None

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value):
        return normalize_email(value) if isinstance(value, str) else value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_length(value)


class UserUpdate(BaseModel):
    """Kullanıcı güncelleme isteği (tüm alanlar opsiyonel)."""
    email: EmailStr | None = None
    full_name: str | None = None
    role: UserRole | None = None
    station_id: uuid.UUID | None = None
    is_active: bool | None = None
    # Bos string mevcut sifreyi degistirmez (users.py); doluysa min 8 karakter.
    password: str | None = Field(default=None, max_length=72)

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value):
        if value is None:
            raise ValueError("E-posta boş olamaz")
        return normalize_email(value) if isinstance(value, str) else value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str | None) -> str | None:
        return validate_password_length(value) if value else value
