from functools import lru_cache
import ssl
from typing import List
from urllib.parse import urlparse, urlunparse

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.services.mtls import build_authority_ssl_context

DEV_FALLBACK_WITNESS_SECRET = "btl-dev-witness-shared-secret-change-in-prod"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    APP_NAME: str = "Bharat Trust Log API"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "sqlite:///./bharat_trust_log.db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://btl-web-cop4.onrender.com",
        "https://bharat-trust-log-eight.vercel.app",
    ]

    KEY_PROVIDER: str = "local_dev"
    ED25519_PRIVATE_KEY_HEX: str = ""
    ED25519_PUBLIC_KEY_HEX: str = ""
    PUBLIC_VERIFY_BASE_URL: str = "http://localhost:3000/verify"

    WITNESS_BASE_URL: str = "http://127.0.0.1:8001"
    WITNESS_URL: str = ""
    WITNESS_PUBLIC_KEY_HEX: str = ""
    WITNESS_SHARED_SECRET: str = ""
    WITNESS_TLS_CA_BUNDLE: str = ""
    WITNESS_MTLS_ENABLED: bool = False
    AUTHORITY_TLS_CERT_PATH: str = ""
    AUTHORITY_TLS_KEY_PATH: str = ""
    AUTHORITY_TLS_KEY_PASSWORD: str = ""
    WITNESS_TLS_EXPECTED_IDENTITY: str = ""
    ALLOW_INSECURE_HTTP_WITNESS: bool = False

    WITNESS_RETRY_BASE_SECONDS: float = 2.0
    WITNESS_RETRY_MAX_SECONDS: float = 60.0
    WITNESS_MAX_RETRIES: int = 8
    WITNESS_WORKER_POLL_SECONDS: float = 5.0
    MONITOR_INTERVAL_SECONDS: float = 60.0
    AUTH_SESSION_TTL_MINUTES: int = 30
    DEMO_USER_PASSWORD: str = ""
    BACKDATING_TIMEZONE: str = "Asia/Kolkata"
    BACKDATING_TOLERANCE_DAYS: int = 1
    # Standard 5-minute clock-skew allowance for signed checkpoint timestamps
    # to avoid false positives from minor NTP drift while rejecting far-future dates.
    CHECKPOINT_MAX_FUTURE_SKEW_SECONDS: int = 300
    AUTO_CHECKPOINT_ON_RECORD_ISSUE: bool = True

    @field_validator("CHECKPOINT_MAX_FUTURE_SKEW_SECONDS")
    @classmethod
    def _validate_non_negative_skew(cls, v: int) -> int:
        if v < 0:
            raise ValueError("CHECKPOINT_MAX_FUTURE_SKEW_SECONDS must be >= 0")
        return v

    def get_witness_base_url(self) -> str:
        """Return validated witness base URL, requiring HTTPS for production or non-local targets."""
        raw = (self.WITNESS_BASE_URL or self.WITNESS_URL or "").strip().rstrip("/")
        if not raw:
            if self.APP_ENV == "production":
                raise ValueError("WITNESS_BASE_URL must be explicitly configured in production.")
            raw = "http://127.0.0.1:8001"
        parsed = urlparse(raw)
        host = (parsed.hostname or "").lower()
        if self.APP_ENV == "production" and parsed.scheme != "https":
            raise ValueError(
                f"Production witness URL '{parsed.scheme}://{host}' must use HTTPS (no HTTP fallback)."
            )
        if host not in LOCAL_HOSTS and parsed.scheme != "https":
            if not self.ALLOW_INSECURE_HTTP_WITNESS:
                raise ValueError(
                    f"Non-local witness URL '{parsed.scheme}://{host}' must use HTTPS."
                )
        return raw

    def get_witness_ssl_context(self) -> ssl.SSLContext | bool:
        """
        Return SSLContext for Authority -> Witness HTTPS/mTLS requests.
        In production or when WITNESS_MTLS_ENABLED=true, requires CA bundle + client cert/key.
        Never returns False.
        """
        return build_authority_ssl_context(
            app_env=self.APP_ENV,
            mtls_enabled=self.WITNESS_MTLS_ENABLED,
            ca_bundle_path=self.WITNESS_TLS_CA_BUNDLE,
            client_cert_path=self.AUTHORITY_TLS_CERT_PATH,
            client_key_path=self.AUTHORITY_TLS_KEY_PATH,
            client_key_password=self.AUTHORITY_TLS_KEY_PASSWORD,
        )

    def get_httpx_verify(self) -> ssl.SSLContext | str | bool:
        """Return TLS/mTLS verification setting for httpx (SSLContext, CA path, or True; never False)."""
        if (
            self.APP_ENV == "production"
            or self.WITNESS_MTLS_ENABLED
            or self.AUTHORITY_TLS_CERT_PATH.strip()
            or self.AUTHORITY_TLS_KEY_PATH.strip()
        ):
            return self.get_witness_ssl_context()
        ca = self.WITNESS_TLS_CA_BUNDLE.strip()
        return ca if ca else True

    def get_sanitized_witness_url(self) -> str:
        """Return witness URL stripped of any embedded credentials for safe UI display."""
        raw = (self.WITNESS_BASE_URL or self.WITNESS_URL or "http://127.0.0.1:8001").strip().rstrip("/")
        parsed = urlparse(raw)
        netloc = parsed.hostname or ""
        if parsed.port:
            netloc = f"{netloc}:{parsed.port}"
        return urlunparse((parsed.scheme, netloc, parsed.path, "", "", ""))

    def get_witness_shared_secret(self) -> str:
        """Return HMAC shared secret for witness service authentication."""
        if self.WITNESS_SHARED_SECRET.strip():
            return self.WITNESS_SHARED_SECRET.strip()
        if self.APP_ENV.strip().lower() in {"development", "dev", "local", "test"}:
            return DEV_FALLBACK_WITNESS_SECRET
        raise ValueError(
            "WITNESS_SHARED_SECRET must be explicitly configured outside local/development environments."
        )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
