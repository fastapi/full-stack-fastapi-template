import warnings
from typing import Literal, Self

from pydantic import (
    EmailStr,
    HttpUrl,
    PostgresDsn,
    computed_field,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Use top level .env file (one level above ./backend/)
        env_file="../.env",
        env_ignore_empty=True,
        extra="ignore",
    )
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str
    # 60 minutes * 24 hours * 8 days = 8 days
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8
    FRONTEND_HOST: str = "http://localhost:5173"
    FASTAPI_ENV: Literal["development"] | None = None

    PROJECT_NAME: str
    SENTRY_DSN: HttpUrl | None = None
    DATABASE_URL: PostgresDsn

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _use_psycopg_driver(cls, value: str | PostgresDsn) -> str:
        database_url = str(value)
        for scheme in ("postgres://", "postgresql://"):
            if database_url.startswith(scheme):
                return database_url.replace(scheme, "postgresql+psycopg://", 1)
        return database_url

    SMTP_TLS: bool = True
    SMTP_SSL: bool = False
    SMTP_PORT: int = 587
    SMTP_HOST: str | None = None
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    EMAILS_FROM_EMAIL: EmailStr | None = None
    EMAILS_FROM_NAME: str | None = None

    @model_validator(mode="after")
    def _set_default_emails_from(self) -> Self:
        if not self.EMAILS_FROM_NAME:
            self.EMAILS_FROM_NAME = self.PROJECT_NAME
        return self

    EMAIL_RESET_TOKEN_EXPIRE_HOURS: int = 48

    @computed_field  # type: ignore[prop-decorator]
    @property
    def emails_enabled(self) -> bool:
        return bool(self.SMTP_HOST and self.EMAILS_FROM_EMAIL)

    EMAIL_TEST_USER: EmailStr = "test@example.com"
    FIRST_SUPERUSER: EmailStr
    FIRST_SUPERUSER_PASSWORD: str

    MOCK_MODE: bool = False
    REDIS_URL: str = "redis://localhost:6379/0"

    NUNA_ISSUER: str = "treex.com.mx"
    NUNA_TOKEN_URL: str = "https://api.treex.com.mx/oauth/token"
    NUNA_JWKS_URL: str = "https://api.treex.com.mx/.well-known/jwks.json"
    NUNA_LOGIN_URL: str = "https://treex.com.mx/login"
    NUNA_LOGOUT_URL: str = "https://treex.com.mx/oauth/logout"
    NUNA_BILLING_URL: str = "https://treex.com.mx/billing"
    NUNA_CLIENT_ID: str = "ibistro"
    NUNA_CLIENT_SECRET: str = ""
    NUNA_API_URL: str = ""
    NUNA_INTERNAL_API_KEY: str = ""
    NUNA_REDIRECT_URI: str = "https://dashboard.ibistro.treex.com.mx/api/auth/callback"
    NUNA_POST_LOGOUT_REDIRECT_URI: str = "https://ibistro.treex.com.mx"
    NUNA_WEBHOOK_SECRET: str = ""
    NUNA_AUDIENCE: str = "ibistro"
    SESSION_COOKIE_NAME: str = "ibistro_session"
    SESSION_SECRET: str = ""
    IBISTRO_CONCIERGE_PHONE: str = ""
    IBISTRO_PUBLIC_BASE_URL: str = "https://ibistro.treex.com.mx"
    UPLOADS_DIR: str = "/app/uploads"
    VITE_DEV_SERVER: str = ""
    ORION_SERVICE_TOKEN: str = ""
    IMPERSONATION_COOKIE_NAME: str = "ibistro_impersonation"

    def _check_default_secret(self, var_name: str, value: str | None) -> None:
        if value == "changethis":
            message = (
                f'The value of {var_name} is "changethis", '
                "for security, please change it, at least for deployments."
            )
            if self.FASTAPI_ENV == "development":
                warnings.warn(message, stacklevel=1)
            else:
                raise ValueError(message)

    @model_validator(mode="after")
    def _enforce_non_default_secrets(self) -> Self:
        self._check_default_secret("SECRET_KEY", self.SECRET_KEY)
        for host in self.DATABASE_URL.hosts():
            self._check_default_secret("DATABASE_URL password", host["password"])
        self._check_default_secret(
            "FIRST_SUPERUSER_PASSWORD", self.FIRST_SUPERUSER_PASSWORD
        )
        if not self.SESSION_SECRET:
            self.SESSION_SECRET = self.SECRET_KEY

        return self


settings = Settings()  # type: ignore # ty: ignore[unused-ignore-comment]
