"""
FuelOS — User (Kullanıcı) modeli.
Sisteme giriş yapabilen kişiler: SuperAdmin, StationManager, Cashier.
"""

import uuid
from typing import TYPE_CHECKING, List

from sqlalchemy import Boolean, Enum as SAEnum, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin, UserRole, generate_uuid

if TYPE_CHECKING:
    from app.models.company import Company
    from app.models.shift import Shift
    from app.models.station import Station


NORMALIZED_EMAIL_INDEX = "uq_users_normalized_email"
EMAIL_TRIM_CHARACTERS = " \t\n\r\f\v"
_EMAIL_TRIM_SQL = text(r"E' \t\n\r\f\013'")


def normalize_email(value: str) -> str:
    return value.strip(EMAIL_TRIM_CHARACTERS).lower()


def normalized_email_expression(column):
    return func.lower(func.btrim(column, _EMAIL_TRIM_SQL).collate("und-x-icu"))


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (Index(NORMALIZED_EMAIL_INDEX, normalized_email_expression(text("email")), unique=True),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=generate_uuid,
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="RESTRICT"),
        nullable=False,
        comment="Bağlı olduğu şirket",
    )
    station_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stations.id", ondelete="RESTRICT"),
        nullable=True,
        comment="Bağlı olduğu istasyon (SuperAdmin için NULL)",
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="E-posta (giriş için kullanılır)",
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="bcrypt ile hashlenmiş şifre",
    )
    full_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Ad Soyad",
    )
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, name="user_role", values_callable=lambda x: [e.value for e in x], create_constraint=True),
        nullable=False,
        comment="Kullanıcı rolü (RBAC)",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Hesap aktif/pasif durumu",
    )

    # ── İlişkiler ──
    company: Mapped["Company"] = relationship(
        "Company",
        back_populates="users",
    )
    station: Mapped["Station | None"] = relationship(
        "Station",
        back_populates="users",
    )
    shifts: Mapped[List["Shift"]] = relationship(
        "Shift",
        back_populates="user",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', role={self.role.value})>"
