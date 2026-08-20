"""
Application configuration, loaded from environment variables (.env).
Never hardcode secrets here -- everything comes from the environment.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    PROJECT_NAME: str = "Student Portal Auth Service"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"

    # Database
    DATABASE_URL: str

    # JWT
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    RESET_TOKEN_EXPIRE_MINUTES: int = 15

    # Google OAuth (Sign in with Google)
    # Create OAuth 2.0 Client IDs in Google Cloud Console -> APIs & Services ->
    # Credentials. You typically need a separate client ID per platform; any
    # of these may be left blank if you don't support that platform.
    GOOGLE_CLIENT_ID_WEB: str = ""
    GOOGLE_CLIENT_ID_IOS: str = ""
    GOOGLE_CLIENT_ID_ANDROID: str = ""

    @property
    def google_client_ids(self) -> List[str]:
        """All configured Google client IDs -- the token's `aud` claim must
        match one of these (Google issues a different `aud` per platform)."""
        return [
            cid
            for cid in (self.GOOGLE_CLIENT_ID_WEB, self.GOOGLE_CLIENT_ID_IOS, self.GOOGLE_CLIENT_ID_ANDROID)
            if cid
        ]

    # OTP
    OTP_EXPIRE_MINUTES: int = 10
    OTP_MAX_ATTEMPTS: int = 5
    OTP_RESEND_COOLDOWN_SECONDS: int = 60
    ENABLE_LOGIN_2FA: bool = False

    # TOTP (authenticator-app) 2FA -- per-user opt-in, independent of the
    # blanket email-OTP ENABLE_LOGIN_2FA flag above. TOTP_ENCRYPTION_KEY
    # must be a Fernet key (generate with:
    # python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
    # Never reuse JWT_SECRET_KEY for this -- keep the two secrets independent.
    TOTP_ENCRYPTION_KEY: str
    TOTP_ISSUER: str = "Student Portal"

    # SMTP
    SMTP_HOST: str
    SMTP_PORT: int = 587
    SMTP_USERNAME: str
    SMTP_PASSWORD: str
    SMTP_TLS: bool = True
    EMAIL_FROM: str
    EMAIL_FROM_NAME: str = "Student Portal"

    # CORS
    CORS_ORIGINS: str = "http://localhost:19006,http://localhost:8081"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
