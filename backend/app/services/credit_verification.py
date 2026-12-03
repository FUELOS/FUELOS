"""
FuelOS — Veresiye yakıt alımı doğrulaması (Aşama 2).

Kurumsal: araç plakası tekil olarak çözülür, sürücünün kimliği sistemdeki kayıtla
eşleştirilir, şirketin yakıt alım yetkisi, vadesi geçmiş borç durumu ve kredi
limiti denetlenir.
Bireysel: müşterinin veresiye yetkisi, T.C. kimlik numarası eşleşmesi, vadesi
geçmiş borç durumu ve kredi limiti denetlenir.

Aynı kontroller hem `POST /api/veresiye/verify` ön sorgusunda hem de satış
kaydı oluşturulurken çalışır — arayüze güvenilmez.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import CreditAccountType
from app.models.credit import CreditCompany, CreditCustomer, CreditDriver, CreditVehicle
from app.services.credit_ledger import ZERO, account_balance, account_overdue_amount
from app.services.pii import tc_blind_index, tc_matches

# Neden kodu → kullanıcıya gösterilecek Türkçe açıklama.
REASON_MESSAGES: dict[str, str] = {
    "plate_not_registered": "Bu plaka istasyonda hiçbir anlaşmalı şirkete kayıtlı değil",
    "plate_ambiguous": "Bu plaka birden fazla kayıtla çakışıyor; lütfen şirketi ve aktif aracı netleştirin",
    "vehicle_inactive": "Bu araç pasife alınmış; veresiye yakıt alamaz",
    "company_not_authorized": "Şirketin veresiye yakıt alım yetkisi sonlandırılmış",
    "driver_required": "Yetkili sürücü seçilmeli ve T.C. kimlik numarası doğrulanmalıdır",
    "driver_not_found": "Sürücü bu şirketin yetkili sürücüleri arasında kayıtlı değil",
    "driver_inactive": "Bu sürücünün yetkisi kaldırılmış",
    "driver_tc_mismatch": "Girilen T.C. kimlik numarası kayıtlı sürücüyle eşleşmiyor",
    "credit_limit_exceeded": "Bu satış tanımlı kredi limitini aşıyor",
    "overdue_balance": "Hesabın vadesi geçmiş ödenmemiş borcu bulunduğu için yeni veresiye satış yapılamaz",
    "customer_inactive": "Müşterinin veresiye yetkisi kapatılmış",
    "customer_tc_required": "Müşterinin T.C. kimlik numarası doğrulanmalıdır",
    "customer_tc_mismatch": "Girilen T.C. kimlik numarası kayıtlı müşteriyle eşleşmiyor",
}


def reason_message(reasons: list[str]) -> str:
    """Neden kodlarını tek bir okunur hata mesajına çevirir."""
    return "; ".join(REASON_MESSAGES.get(code, code) for code in reasons)


@dataclass
class CorporateVerification:
    plate: str | None
    company: CreditCompany | None = None
    vehicle: CreditVehicle | None = None
    driver: CreditDriver | None = None
    identity_verified: bool = False
    reasons: list[str] = field(default_factory=list)

    @property
    def authorized(self) -> bool:
        """Tüm kontroller geçti ve sürücü kimliği doğrulandı — satış yapılabilir."""
        return not self.reasons and self.identity_verified


@dataclass
class IndividualVerification:
    customer: CreditCustomer
    identity_verified: bool = False
    reasons: list[str] = field(default_factory=list)

    @property
    def authorized(self) -> bool:
        """Tüm kontroller geçti ve müşteri kimliği doğrulandı — satış yapılabilir."""
        return not self.reasons and self.identity_verified


async def _limit_exceeded(
    db: AsyncSession,
    account_type: CreditAccountType,
    account_id: uuid.UUID,
    credit_limit: Decimal | None,
    amount: Decimal | None,
) -> bool:
    if credit_limit is None or amount is None:
        return False
    balance = await account_balance(db, account_type, account_id)
    return balance + Decimal(str(amount)) > Decimal(str(credit_limit))


async def _has_overdue_debt(
    db: AsyncSession,
    account_type: CreditAccountType,
    account_id: uuid.UUID,
    payment_term_days: int | None,
) -> bool:
    overdue = await account_overdue_amount(db, account_type, account_id, payment_term_days)
    return overdue is not None and overdue > ZERO


async def verify_corporate(
    db: AsyncSession,
    *,
    station_id: uuid.UUID,
    plate: str | None = None,
    vehicle_id: uuid.UUID | None = None,
    company_id: uuid.UUID | None = None,
    driver_id: uuid.UUID | None = None,
    driver_tc: str | None = None,
    amount: Decimal | None = None,
) -> CorporateVerification:
    """
    Kurumsal veresiye alımını doğrular.

    `plate` normalize edilmiş olmalıdır (schemas bunu yapar). Araç `vehicle_id`
    veya `plate` ile tekil olarak çözülür; belirsiz plaka varsa `plate_ambiguous`
    döner (sessizce son güncellenen kayıt seçilmez).
    """
    # ── 1. Araç (tekil çözüm) ──
    vehicle: CreditVehicle | None = None
    if vehicle_id is not None:
        vehicle_query = select(CreditVehicle).where(
            CreditVehicle.station_id == station_id,
            CreditVehicle.id == vehicle_id,
        )
        if company_id is not None:
            vehicle_query = vehicle_query.where(CreditVehicle.credit_company_id == company_id)
        vehicle = await db.scalar(vehicle_query)
        if vehicle is None:
            return CorporateVerification(plate=plate, reasons=["plate_not_registered"])
        if plate is not None and vehicle.plate != plate:
            return CorporateVerification(plate=plate, reasons=["plate_not_registered"])
    elif plate is not None:
        vehicle_query = select(CreditVehicle).where(
            CreditVehicle.station_id == station_id,
            CreditVehicle.plate == plate,
        )
        if company_id is not None:
            vehicle_query = vehicle_query.where(CreditVehicle.credit_company_id == company_id)
        matches = (await db.execute(vehicle_query)).scalars().all()
        if not matches:
            return CorporateVerification(plate=plate, reasons=["plate_not_registered"])

        active_matches = [v for v in matches if v.is_active]
        if len(active_matches) > 1:
            return CorporateVerification(plate=plate, reasons=["plate_ambiguous"])
        if len(active_matches) == 1:
            vehicle = active_matches[0]
        else:
            # Hiç aktif araç yok; birden fazla farklı şirkette pasif kayıt varsa belirsizdir.
            distinct_companies = {v.credit_company_id for v in matches}
            if len(distinct_companies) > 1:
                return CorporateVerification(plate=plate, reasons=["plate_ambiguous"])
            vehicle = matches[0]
    else:
        return CorporateVerification(plate=None, reasons=["plate_not_registered"])

    company = await db.scalar(select(CreditCompany).where(CreditCompany.id == vehicle.credit_company_id))
    result = CorporateVerification(plate=vehicle.plate, company=company, vehicle=vehicle)
    if company is None:
        result.reasons.append("plate_not_registered")
        return result

    if not vehicle.is_active:
        result.reasons.append("vehicle_inactive")
    if not company.is_authorized:
        result.reasons.append("company_not_authorized")

    # ── 2. Sürücü ──
    driver: CreditDriver | None = None
    if driver_id is not None:
        driver = next((d for d in company.drivers if d.id == driver_id), None)
        if driver is None:
            result.reasons.append("driver_not_found")
    elif driver_tc:
        index = tc_blind_index(driver_tc)
        driver = next((d for d in company.drivers if d.tc_hash == index), None)
        if driver is None:
            result.reasons.append("driver_not_found")
    else:
        result.reasons.append("driver_required")

    if driver is not None:
        result.driver = driver
        if not driver.is_active or driver.anonymized_at is not None:
            result.reasons.append("driver_inactive")
        if driver_tc:
            if tc_matches(driver_tc, driver.tc_hash):
                result.identity_verified = True
            else:
                result.reasons.append("driver_tc_mismatch")
        else:
            result.reasons.append("driver_required")

    # ── 3. Vadesi geçmiş borç kontrolü ──
    if await _has_overdue_debt(db, CreditAccountType.CORPORATE, company.id, company.payment_term_days):
        result.reasons.append("overdue_balance")

    # ── 4. Kredi limiti kontrolü ──
    if await _limit_exceeded(db, CreditAccountType.CORPORATE, company.id, company.credit_limit, amount):
        result.reasons.append("credit_limit_exceeded")

    return result


async def verify_individual(
    db: AsyncSession,
    *,
    customer: CreditCustomer,
    customer_tc: str | None = None,
    amount: Decimal | None = None,
) -> IndividualVerification:
    """Bireysel veresiye alımını doğrular. Müşteri T.C. kimlik doğrulaması zorunludur."""
    result = IndividualVerification(customer=customer)
    if not customer.is_active or customer.anonymized_at is not None:
        result.reasons.append("customer_inactive")
    if customer_tc:
        if tc_matches(customer_tc, customer.tc_hash):
            result.identity_verified = True
        else:
            result.reasons.append("customer_tc_mismatch")
    else:
        result.reasons.append("customer_tc_required")

    if await _has_overdue_debt(db, CreditAccountType.INDIVIDUAL, customer.id, customer.payment_term_days):
        result.reasons.append("overdue_balance")

    if await _limit_exceeded(db, CreditAccountType.INDIVIDUAL, customer.id, customer.credit_limit, amount):
        result.reasons.append("credit_limit_exceeded")
    return result
