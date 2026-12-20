from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, SecretStr

class Settings(BaseSettings):
    SECRET_KEY: str = "dev-only-secret-change-me-in-production-0123456789"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    MAX_FAILED_LOGINS: int = 5
    LOCKOUT_MINUTES: int = 15
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]
    MEDIA_ROOT: str = "media"
    MAX_WORKSHOP_IMAGES: int = 10
    ADMIN_PHONE: str | None = None
    ADMIN_PASSWORD: str | None = None
    ADMIN_FIRST_NAME: str = "مدیر"
    ADMIN_LAST_NAME: str = "سامانه"
    SMS_ENABLED: bool = False
    SMSIR_API_KEY: SecretStr = SecretStr("")
    SMSIR_LINE_NUMBER: str = ""

    SMS_MAX_ATTEMPTS: int = Field(default=3, ge=1, le=10)
    SMS_RETRY_DELAY_SECONDS: int = Field(default=60, ge=1)
    SMS_POLL_SECONDS: int = Field(default=30, ge=1)
    REMINDER_POLL_SECONDS: int = Field(default=60, ge=1)

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()