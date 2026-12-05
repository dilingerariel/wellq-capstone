"""Fail-closed configuration; no usable identity/storage defaults."""
from typing import Literal, Optional
import os
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")
    APP_NAME: str = "WellQ Clinical Tests API"
    ENVIRONMENT: Literal["development", "test", "production"] = "development"
    DEBUG: bool = Field(False, validation_alias="WELLQ_DEBUG")
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "wellq_clinical"
    JWT_PUBLIC_KEY: Optional[str] = None
    JWT_JWKS_URL: Optional[str] = None
    JWT_ISSUER: Optional[str] = None
    JWT_AUDIENCE: Optional[str] = None
    JWT_ALGORITHM: Literal["RS256"] = "RS256"
    JWT_MAX_LIFETIME_SECONDS: int = Field(3600, ge=60, le=86400)
    CORS_ORIGINS: list[str] = []
    GCS_PROJECT_ID: Optional[str] = None
    GCS_BUCKET_NAME: Optional[str] = None
    GCS_CREDENTIALS_PATH: Optional[str] = None
    GCS_CREDENTIALS_JSON: Optional[str] = Field(None, validation_alias="WELLQ_GCS_CREDENTIALS_JSON")
    MAX_CLINICAL_FILE_BYTES: int = Field(20 * 1024 * 1024, gt=0)
    ALLOWED_MIME_TYPES: list[str] = ["application/pdf", "image/jpeg", "image/png", "image/heic"]
    SIGNED_URL_EXPIRATION_MINUTES: int = Field(15, ge=1, le=15)
    DOWNLOAD_URL_EXPIRATION_MINUTES: int = Field(5, ge=1, le=5)
    MAX_REQUESTS_PER_MINUTE: int = 120
    MAX_PENDING_UPLOADS: int = 10
    MAX_URL_REFRESHES_PER_UPLOAD: int = 10
    MAX_DOWNLOADS_PER_HOUR: int = 100
    CLAMAV_HOST: Optional[str] = None
    CLAMAV_PORT: int = 3310
    MALWARE_SCAN_TIMEOUT_SECONDS: int = 30
    MAX_DOCUMENT_PAGES: int = 30
    MAX_IMAGE_PIXELS: int = 40_000_000
    JOB_LEASE_SECONDS: int = 300
    JOB_MAX_ATTEMPTS: int = 5
    CATALOG_CLINICALLY_APPROVED: bool = False
    AI_PROVIDER_APPROVED: bool = False
    AI_PROVIDER: Literal["none", "gemini_api", "vertex_ai"] = "none"
    # Real clinical documents require a separate, explicit institutional approval.
    AI_CLINICAL_DATA_APPROVED: bool = False
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL_ID: str = "gemini-3.8-flash"
    GEMINI_TIMEOUT_SECONDS: int = Field(45, ge=5, le=120)
    VERTEX_AI_PROJECT_ID: Optional[str] = None
    VERTEX_AI_LOCATION: Optional[str] = None
    VERTEX_AI_MODEL_ID: str = "gemini-3.8-flash"
    DEMO_AUTH_ENABLED: bool = Field(False, validation_alias="WELLQ_DEMO_AUTH_ENABLED")
    DEMO_JWT_PRIVATE_KEY: Optional[str] = Field(None, validation_alias="WELLQ_DEMO_JWT_PRIVATE_KEY")
    DEMO_MONGO_STORAGE_ENABLED: bool = Field(False, validation_alias="WELLQ_DEMO_MONGO_STORAGE_ENABLED")
    ACCOUNT_AUTH_ENABLED: bool = Field(False, validation_alias="WELLQ_ACCOUNT_AUTH_ENABLED")
    ACCOUNT_JWT_SIGNING_PRIVATE_KEY: Optional[str] = Field(None, validation_alias="WELLQ_ACCOUNT_JWT_SIGNING_PRIVATE_KEY")
    DEMO_PUBLIC_API_BASE_URL: Optional[str] = Field(None, validation_alias="WELLQ_DEMO_PUBLIC_API_BASE_URL")
    LEGACY_DEMO_LOGIN_ENABLED: bool = Field(False, validation_alias="WELLQ_LEGACY_DEMO_LOGIN_ENABLED")
    PLATFORM_ADMIN_EMAIL: Optional[str] = Field(None, validation_alias="WELLQ_PLATFORM_ADMIN_EMAIL")
    PLATFORM_ADMIN_PASSWORD_HASH: Optional[str] = Field(None, validation_alias="WELLQ_PLATFORM_ADMIN_PASSWORD_HASH")

    @property
    def is_production(self) -> bool:
        """Honor the hosting platform's deployment environment when available."""
        deployment_environment = os.getenv("VERCEL_ENV")
        if deployment_environment in {"production", "preview", "development"}:
            return deployment_environment == "production"
        return self.ENVIRONMENT == "production"

    def validate_identity(self):
        if self.DEMO_MONGO_STORAGE_ENABLED and (not self.DEMO_AUTH_ENABLED or self.is_production):
            raise RuntimeError("Mongo document storage is restricted to the isolated synthetic demo")
        if self.is_production and self.ACCOUNT_AUTH_ENABLED:
            if self.DEMO_AUTH_ENABLED or self.DEMO_MONGO_STORAGE_ENABLED:
                raise RuntimeError("Demo identity/storage cannot be enabled with production account authentication")
            if not self.ACCOUNT_JWT_SIGNING_PRIVATE_KEY or not self.JWT_PUBLIC_KEY or self.JWT_JWKS_URL:
                raise RuntimeError("Production account authentication requires a matching RS256 key pair")
            if self.MONGODB_DB.strip() != "wellq_clinical_prod":
                raise RuntimeError("Production clinical accounts require the dedicated wellq_clinical_prod database")
            try:
                from cryptography.hazmat.primitives import serialization
                from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey
                private = serialization.load_pem_private_key(
                    self.ACCOUNT_JWT_SIGNING_PRIVATE_KEY.replace("\\n", "\n").encode(), password=None
                )
                public = serialization.load_pem_public_key(
                    self.JWT_PUBLIC_KEY.replace("\\n", "\n").encode()
                )
                if (not isinstance(private, RSAPrivateKey) or not isinstance(public, RSAPublicKey)
                        or private.key_size < 2048 or private.public_key().public_numbers() != public.public_numbers()):
                    raise ValueError()
            except Exception:
                raise RuntimeError("Production account signing key does not match the configured RSA public key") from None
        if not all((self.JWT_ISSUER, self.JWT_AUDIENCE)) or not (
            self.JWT_PUBLIC_KEY or self.JWT_JWKS_URL
        ):
            raise RuntimeError("Trusted identity authority is not configured")
        if self.is_production and (
            self.JWT_ISSUER.strip().rstrip("/").lower()
            in {"https://identity.wellq-integration.invalid", "https://identity.wellq-capstone-demo.invalid"}
            or self.JWT_AUDIENCE.strip() in {"wellq-integration-only", "wellq-capstone-demo-only"}
        ):
            raise RuntimeError("Synthetic integration identity is forbidden in production")
        if self.JWT_JWKS_URL:
            from urllib.parse import urlparse

            jwks = urlparse(self.JWT_JWKS_URL)
            local_http = (
                not self.is_production
                and jwks.hostname in {"localhost", "127.0.0.1", "::1"}
                and jwks.scheme == "http"
            )
            if (
                not jwks.hostname
                or (jwks.scheme != "https" and not local_http)
                or jwks.username
                or jwks.password
                or jwks.query
                or jwks.fragment
            ):
                raise RuntimeError("A trusted HTTPS JWKS URL is required")
        elif self.JWT_PUBLIC_KEY:
            if "BEGIN PUBLIC KEY" not in self.JWT_PUBLIC_KEY:
                raise RuntimeError("RSA public verification key required")
            from cryptography.hazmat.primitives.serialization import load_pem_public_key
            from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
            try:
                key = load_pem_public_key(self.JWT_PUBLIC_KEY.replace("\\n", "\n").encode())
                if not isinstance(key, RSAPublicKey) or key.key_size < 2048:
                    raise ValueError()
            except (ValueError, TypeError):
                raise RuntimeError("RSA verification key of at least 2048 bits required")
        if "*" in self.CORS_ORIGINS:
            raise RuntimeError("Wildcard CORS forbidden")

    def validate_clinical_services(self):
        """Validate dependencies required by production upload/extraction workers."""
        if not self.is_production:
            return
        if not self.CLAMAV_HOST:
            raise RuntimeError("ClamAV scanner is required in production")
        if not self.GCS_PROJECT_ID or not self.GCS_BUCKET_NAME:
            raise RuntimeError("Private GCS storage is required in production")
        if self.AI_PROVIDER == "vertex_ai":
            if not all((self.VERTEX_AI_PROJECT_ID, self.VERTEX_AI_LOCATION, self.VERTEX_AI_MODEL_ID)):
                raise RuntimeError("Vertex AI project, location, and model must be configured")
            if not self.AI_PROVIDER_APPROVED or not self.AI_CLINICAL_DATA_APPROVED:
                raise RuntimeError("Vertex AI clinical processing requires explicit approvals")

settings = Settings()
