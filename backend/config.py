from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    APP_NAME: str = "MediPredict AI - Predictive Healthcare System"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    JWT_SECRET_KEY: str = "dev-secret-key-change-in-production-min-32-chars-982341"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # OTP Verification & Email Delivery
    OTP_EXPIRE_MINUTES: int = 10
    OTP_MAX_ATTEMPTS: int = 5
    OTP_RESEND_COOLDOWN_SECONDS: int = 15
    OTP_DEV_EXPOSE_IN_RESPONSE: bool = True

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@medipredict.ai"
    SMTP_USE_TLS: bool = True

    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'predictive_healthcare.db'}"
    CORS_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5174,http://127.0.0.1:5174,"
        "http://localhost:3000"
    )

    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""

    ML_DIR: Path = BASE_DIR / "ml"
    DATA_DIR: Path = BASE_DIR / "ml" / "data"
    SAVED_MODELS_DIR: Path = BASE_DIR / "ml" / "saved_models"
    EDA_PLOTS_DIR: Path = BASE_DIR / "ml" / "eda_plots"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
