import secrets
from functools import cached_property
from typing import List, Literal, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Jeetu Drafting Studio — Engineering Drawing & 3D CAD API"
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False
    DATABASE_URL: str = "sqlite:///./ed3dlab.db"
    DB_SSL_MODE: Optional[str] = None

    # Authentication / Session / Admin Secrets (Keep strictly in backend/.env)
    APP_SECRET_KEY: Optional[str] = None
    ADMIN_API_KEY: Optional[str] = None

    # NVIDIA NIM Configuration (Backend Only - Never expose to frontend)
    NVIDIA_API_KEY: Optional[str] = None
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    NVIDIA_MODEL: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"
    NVIDIA_VISION_MODEL: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"
    NVIDIA_REASONING_MODEL: str = "nvidia/nemotron-3.5-super-vl-120b-a12b"
    NVIDIA_TIMEOUT_SEC: float = 25.0
    NVIDIA_MAX_RETRIES: int = 1

    # Optional Fallback Providers
    GEMINI_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None

    # Network, CORS, Rate Limiting & Resource Guardrails
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    TRUSTED_HOSTS: str = "localhost,127.0.0.1,testserver"
    TRUST_PROXY_HEADERS: bool = False
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MIN: int = 240
    AI_RATE_LIMIT_PER_MIN: int = 60
    MAX_REQUEST_BODY_BYTES: int = 6_000_000
    MAX_UPLOAD_BYTES: int = 5_000_000
    MAX_UPLOAD_IMAGE_PIXELS: int = 20_000_000
    MAX_PDF_PAGES: int = 25

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [
            o.strip().rstrip("/")
            for o in self.CORS_ORIGINS.split(",")
            if o.strip() and o.strip() != "*"
        ]
        return origins or ["http://localhost:3000"]

    @property
    def trusted_hosts_list(self) -> List[str]:
        hosts = [h.strip() for h in self.TRUSTED_HOSTS.split(",") if h.strip()]
        return hosts or ["localhost", "127.0.0.1", "testserver"]

    @cached_property
    def signing_secret(self) -> str:
        if self.APP_SECRET_KEY and len(self.APP_SECRET_KEY.strip()) >= 16:
            return self.APP_SECRET_KEY.strip()
        return secrets.token_urlsafe(48)

    def validate_security_config(self) -> List[str]:
        warnings: List[str] = []
        if "*" in [o.strip() for o in self.CORS_ORIGINS.split(",")]:
            warnings.append("Wildcard '*' in CORS_ORIGINS was stripped because credentials are enabled.")
        if self.is_production and self.DEBUG:
            warnings.append("DEBUG must remain False in production environments.")
        if self.is_production and (not self.APP_SECRET_KEY or len(self.APP_SECRET_KEY.strip()) < 32):
            warnings.append("APP_SECRET_KEY should be >= 32 random characters in production; using ephemeral runtime key.")
        if self.is_production and not self.ADMIN_API_KEY:
            warnings.append("ADMIN_API_KEY is unset; administrative status/audit endpoints remain locked.")
        return warnings


settings = Settings()
