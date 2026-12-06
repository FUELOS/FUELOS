"""
FuelOS — Model registry.
Tüm modelleri tek noktadan dışa aktarır.
Alembic ve diğer modüller bu dosyayı import ederek tüm tablolara erişir.
"""

from app.models.base import (
    CollectionMethod,
    CreditAccountType,
    CreditApprovalStatus,
    CreditDocumentKind,
    CreditEntryKind,
    PaymentMethod,
    ShiftStatus,
    TransactionType,
    UserRole,
)
from app.models.company import Company
from app.models.station import Station
from app.models.user import User
from app.models.shift import Shift
from app.models.transaction import Transaction
from app.models.pump import Pump
from app.models.financial_request import FinancialRequest
from app.models.login_attempt import LoginAttempt
from app.models.tc_verification_failures import TcVerificationFailures
from app.models.zk_preview_handoff import ZKPreviewHandoff
from app.models.credit import (
    CreditAccessLog,
    CreditCompany,
    CreditCustomer,
    CreditDocument,
    CreditDriver,
    CreditPayment,
    CreditSale,
    CreditVehicle,
)

__all__ = [
    # Modeller
    "Company",
    "Station",
    "User",
    "Shift",
    "Transaction",
    "Pump",
    "ZKPreviewHandoff",
    # Veresiye (cari) modelleri
    "CreditCompany",
    "CreditVehicle",
    "CreditDriver",
    "CreditCustomer",
    "CreditDocument",
    "CreditSale",
    "CreditPayment",
    "CreditAccessLog",
    # Enum'lar
    "UserRole",
    "ShiftStatus",
    "TransactionType",
    "PaymentMethod",
    "CreditAccountType",
    "CreditApprovalStatus",
    "CollectionMethod",
    "CreditEntryKind",
    "CreditDocumentKind",
]
