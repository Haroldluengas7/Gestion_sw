from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):

    # ── Base de datos ─────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://admin:password@localhost:5432/gestion_sw"

    # ── JWT ───────────────────────────────────────────────────────────────────
    SECRET_KEY: str = "cambia-esta-clave-en-produccion-min-32-chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── Seguridad ISO 27001 ───────────────────────────────────────────────────
    MAX_LOGIN_ATTEMPTS: int = 5        # RNF-S07 intentos antes de bloqueo
    LOCKOUT_MINUTES: int = 30          # RNF-S07 duración del bloqueo
    SESSION_TIMEOUT_MINUTES: int = 15  # RNF-S05 inactividad de sesión

    # ── Entorno ───────────────────────────────────────────────────────────────
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()