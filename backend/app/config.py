from decimal import Decimal
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit
import warnings

from pydantic_settings import BaseSettings


_DEFAULT_SECRET = "CHANGE_ME_TO_A_RANDOM_SECRET_KEY_IN_PRODUCTION"
_DEVELOPMENT_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5188",
    "http://127.0.0.1:5188",
)


class Settings(BaseSettings):
    """FuelOS uygulama ayarları. Değerler .env dosyasından okunur."""

    # PostgreSQL
    DATABASE_URL: str = "postgresql+asyncpg://fuelos_user:fuelos_pass@localhost:5432/fuelos_db"

    # JWT
    SECRET_KEY: str = _DEFAULT_SECRET
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # 8 saat (bir vardiya süresi)

    # JSON object: station UUID -> base64-encoded public Ed25519 PEM.
    # Private signer keys stay outside FuelOS. No global cross-station trust.
    ZK_SOURCE_PUBLIC_KEYS_JSON: str = "{}"
    ZK_MANAGER_PUBLIC_KEYS_JSON: str = "{}"

    # App
    APP_NAME: str = "FuelOS"
    APP_ENV: Literal["development", "production"] = "development"
    DEBUG: bool = False
    FRONTEND_URL: str = "http://localhost:5173"
    SEED_DEMO_DATA: bool | None = None

    # Password recovery email (configure through the backend environment)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False

    # ── Veresiye / kişisel veri koruması ──
    # T.C. kimlik no ve yüklenen belgeleri (imzalı fiş, kimlik fotoğrafı) şifreleyen
    # ana anahtar. Boş bırakılırsa SECRET_KEY'den türetilir; production'da ayrı ve
    # kalıcı bir değer tanımlayın — bu anahtar değişirse mevcut şifreli veriler
    # okunamaz ve T.C. eşleştirmeleri bozulur.
    PII_ENCRYPTION_KEY: str = ""
    INDIVIDUAL_CREDIT_ENABLED: bool = True
    # Varsayılan kredi limitleri ve vade süreleri (limitsiz/vadesiz açık hesap kalmasın)
    DEFAULT_CORPORATE_CREDIT_LIMIT: Decimal = Decimal("50000.00")
    DEFAULT_INDIVIDUAL_CREDIT_LIMIT: Decimal = Decimal("5000.00")
    DEFAULT_CORPORATE_PAYMENT_TERM_DAYS: int = 30
    DEFAULT_INDIVIDUAL_PAYMENT_TERM_DAYS: int = 30
    # Müdürün tek başına (ikinci yönetici / SuperAdmin onayı olmadan) yapabileceği
    # azami tekil ve 24 saatlik toplam düzeltme tutarı (TL).
    ADJUSTMENT_APPROVAL_THRESHOLD: Decimal = Decimal("500.00")
    KVKK_CONSENT_VERSION: str = "2026.1"
    # Yüklenen belgelerin saklandığı dizin (göreli ise backend köküne göre).
    UPLOAD_DIR: str = "uploads"
    # Tek belge için azami boyut (bayt) — varsayılan 8 MB.
    MAX_UPLOAD_BYTES: int = 8 * 1024 * 1024

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }

    @property
    def simulator_enabled(self) -> bool:
        return self.APP_ENV == "development" and self.DEBUG

    @property
    def demo_seed_enabled(self) -> bool:
        if self.APP_ENV == "production":
            return False
        return self.DEBUG if self.SEED_DEMO_DATA is None else self.SEED_DEMO_DATA

    @property
    def frontend_origin(self) -> str:
        try:
            url = urlsplit(self.FRONTEND_URL)
            if (
                url.scheme not in ("http", "https") or not url.hostname
                or any(char.isspace() for char in self.FRONTEND_URL)
                or "\\" in self.FRONTEND_URL or "*" in url.hostname
                or url.username is not None or url.path not in ("", "/")
                or "?" in self.FRONTEND_URL or "#" in self.FRONTEND_URL
            ):
                raise ValueError
            port = url.port
        except ValueError:
            raise RuntimeError("FRONTEND_URL bir HTTP(S) origin olmalıdır.") from None

        hostname = f"[{url.hostname}]" if ":" in url.hostname else url.hostname
        default_port = 443 if url.scheme == "https" else 80
        authority = f"{hostname}:{port}" if port is not None and port != default_port else hostname
        return f"{url.scheme}://{authority}"

    @property
    def cors_origins(self) -> list[str]:
        origins = [self.frontend_origin]
        if self.APP_ENV == "development":
            origins.extend(origin for origin in _DEVELOPMENT_ORIGINS if origin not in origins)
        return origins

    def validate_security(self) -> None:
        """Validate configuration before creating the application or DB engine."""
        origin = self.frontend_origin
        secret = self.SECRET_KEY.strip()
        if not secret:
            raise RuntimeError("SECRET_KEY boş olamaz.")
        if self.APP_ENV == "production":
            if self.DEBUG:
                raise RuntimeError("Production ortamında DEBUG=false olmalıdır.")
            if self.SEED_DEMO_DATA:
                raise RuntimeError("Production ortamında SEED_DEMO_DATA=false olmalıdır.")
            if not origin.startswith("https://"):
                raise RuntimeError("Production ortamında FRONTEND_URL HTTPS olmalıdır.")
            if secret == _DEFAULT_SECRET or len(secret) < 32:
                raise RuntimeError("Production ortamında güçlü bir SECRET_KEY tanımlayın.")
            pii_key = self.PII_ENCRYPTION_KEY.strip()
            if pii_key in (_DEFAULT_SECRET, secret) or len(pii_key) < 32:
                raise RuntimeError("Production ortamında ayrı ve kalıcı bir PII_ENCRYPTION_KEY tanımlayın.")
        elif not self.DEBUG and secret == _DEFAULT_SECRET:
            raise RuntimeError("DEBUG=false iken güçlü bir SECRET_KEY tanımlayın.")
        elif not self.DEBUG and len(secret) < 32:
            warnings.warn(
                "[FuelOS] UYARI: SECRET_KEY çok kısa (< 32 karakter). "
                "Güvenlik için en az 64 karakter kullanın.",
                stacklevel=2,
            )


@lru_cache()
def get_settings() -> Settings:
    """Singleton Settings nesnesi döndürür (her çağrıda yeniden parse etmez)."""
    settings = Settings()
    settings.validate_security()
    return settings
