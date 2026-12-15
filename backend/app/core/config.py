"""Konfigurasi aplikasi, seluruhnya dari environment variable."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    # .env hanya untuk pengembangan lokal; di Docker nilai datang dari environment.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    app_env: Literal["development", "production", "test"] = "production"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Daftar origin dipisah koma. Kosong = tidak ada akses lintas origin.
    cors_origins: str = ""

    # Cookie sesi. Secure wajib di production; browser modern tetap mengirimnya di http://localhost.
    session_cookie_secure: bool = True
    session_idle_minutes: int = Field(60, ge=1)
    session_absolute_hours: int = Field(12, ge=1)

    # Lokasi folder model/ dan Data/ asli, serta artefak hasil training. Kosong = otomatis.
    ml_root: str = ""
    artifacts_dir: str = ""

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr

    @field_validator("cors_origins")
    @classmethod
    def reject_wildcard(cls, value: str) -> str:
        if "*" in value:
            raise ValueError("CORS_ORIGINS tidak boleh memakai wildcard")
        return value

    @field_validator("postgres_password")
    @classmethod
    def require_password(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value():
            raise ValueError("POSTGRES_PASSWORD wajib diisi")
        return value

    @model_validator(mode="after")
    def require_secure_cookie_in_production(self) -> "Settings":
        if self.app_env == "production" and not self.session_cookie_secure:
            raise ValueError("SESSION_COOKIE_SECURE tidak boleh false bila APP_ENV=production")
        return self

    @property
    def session_cookie_name(self) -> str:
        # Prefix __Host- membuat browser menolak cookie tanpa Secure atau dengan Domain.
        prefix = "__Host-" if self.session_cookie_secure else ""
        return f"{prefix}phaseguard_session"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @property
    def database_url(self) -> URL:
        # URL.create menangani karakter khusus pada password.
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
