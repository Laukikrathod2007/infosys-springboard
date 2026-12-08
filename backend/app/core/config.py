"""
Core Application Configuration
Defines environment variables, security credentials, database URLs, and file storage paths.
"""

import secrets
from pathlib import Path
from typing import List, Optional

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
DEV_ENVIRONMENTS = {"development", "dev", "test", "testing"}


class Settings(BaseSettings):
    PROJECT_NAME: str = "Artery Segmentation & Stenosis Decision Support Platform"
    API_V1_STR: str = "/api/v1"
    VERSION: str = "1.1.0"
    ENVIRONMENT: str = "development"

    # Security & JWT
    # A random key is generated for development. Production must inject a stable secret.
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 8
    LOGIN_MAX_FAILURES: int = 5
    LOGIN_LOCKOUT_SECONDS: int = 300

    # First administrator for non-development environments (no demo accounts are seeded there).
    BOOTSTRAP_ADMIN_EMAIL: Optional[str] = None
    BOOTSTRAP_ADMIN_PASSWORD: Optional[str] = None

    # Defaults to enabled in development/test and disabled elsewhere.
    ALLOW_PUBLIC_REGISTRATION: Optional[bool] = None
    ENABLE_API_DOCS: Optional[bool] = None

    # Observability. /metrics is open in development; elsewhere it needs this bearer token (404 if unset).
    METRICS_TOKEN: Optional[str] = None
    LOG_FORMAT: str = "text"  # "text" or "json"

    # Databases: separate stores for credentials and clinical data.
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'artery_platform.db'}"
    AUTH_DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'auth_users.db'}"

    # Storage Paths
    UPLOAD_DIR: Path = BASE_DIR / "data" / "uploads"
    REPORTS_DIR: Path = BASE_DIR / "data" / "reports"
    OVERLAY_DIR: Path = BASE_DIR / "data" / "overlays"
    MODEL_WEIGHTS_DIR: Path = BASE_DIR / "ai_engine" / "weights"
    MODEL_WEIGHTS_PATH: Optional[Path] = None
    EVALUATION_REPORT_PATH: Path = BASE_DIR / "ai_engine" / "weights" / "evaluation_report.json"
    MAX_UPLOAD_SIZE_BYTES: int = 100 * 1024 * 1024

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ]

    model_config = SettingsConfigDict(
        case_sensitive=True,
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT.lower() in DEV_ENVIRONMENTS

    @property
    def public_registration_enabled(self) -> bool:
        if self.ALLOW_PUBLIC_REGISTRATION is not None:
            return self.ALLOW_PUBLIC_REGISTRATION
        return self.is_development

    @property
    def api_docs_enabled(self) -> bool:
        if self.ENABLE_API_DOCS is not None:
            return self.ENABLE_API_DOCS
        return self.is_development

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if not self.is_development:
            if "SECRET_KEY" not in self.model_fields_set or len(self.SECRET_KEY) < 32:
                raise ValueError("SECRET_KEY must be set explicitly to at least 32 characters outside development.")
            if not self.MODEL_WEIGHTS_PATH or not self.MODEL_WEIGHTS_PATH.is_file():
                raise ValueError("MODEL_WEIGHTS_PATH must point to a trained model checkpoint outside development.")
            if self.BOOTSTRAP_ADMIN_PASSWORD is not None and len(self.BOOTSTRAP_ADMIN_PASSWORD) < 12:
                raise ValueError("BOOTSTRAP_ADMIN_PASSWORD must be at least 12 characters.")
        if self.MAX_UPLOAD_SIZE_BYTES < 1:
            raise ValueError("MAX_UPLOAD_SIZE_BYTES must be positive.")
        return self


settings = Settings()

# Ensure required runtime directories exist
for _directory in (settings.UPLOAD_DIR, settings.REPORTS_DIR, settings.OVERLAY_DIR, settings.MODEL_WEIGHTS_DIR):
    _directory.mkdir(parents=True, exist_ok=True)
