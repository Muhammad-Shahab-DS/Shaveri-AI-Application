from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # No platform-level AI keys — BYOK model, each tenant provides their own
    DEFAULT_AI_PROVIDER: str = "gemini"
    DEFAULT_GEMINI_MODEL: str = "gemini-2.0-flash"
    AI_SERVICE_SECRET: str = "internal_secret_key"

    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "shaveri_development"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
