from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Shaveri AI"
    APP_ENV: str = "development"
    BASE_URL: str = "http://localhost:8000"
    SECRET_KEY: str = "change_this_to_a_secure_secret_key_min_32_chars"
    DEBUG: bool = True

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "shaveri_development"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # AI (no platform-level keys — BYOK model, each tenant provides their own)
    DEFAULT_AI_PROVIDER: str = "gemini"
    DEFAULT_GEMINI_MODEL: str = "gemini-2.0-flash"
    AI_SERVICE_URL: str = "http://localhost:8001"
    AI_SERVICE_SECRET: str = "internal_secret_key"

    # Meta (WhatsApp + Instagram)
    META_APP_ID: str = ""
    META_APP_SECRET: str = ""
    META_API_VERSION: str = "v18.0"

    # Payments
    JAZZCASH_MERCHANT_ID: str = ""
    JAZZCASH_PASSWORD: str = ""
    JAZZCASH_INTEGRITY_SALT: str = ""
    EASYPAISA_STORE_ID: str = ""
    EASYPAISA_HASH_KEY: str = ""

    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    FROM_EMAIL: str = "no-reply@shaveri.ai"
    FROM_NAME: str = "Shaveri AI"

    # File Storage
    UPLOAD_DIR: str = "/var/shaveri/uploads"
    MAX_FILE_SIZE_MB: int = 10

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    WIDGET_RATE_LIMIT_PER_HOUR: int = 20

    # Encryption
    ENCRYPTION_KEY: str = ""

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
