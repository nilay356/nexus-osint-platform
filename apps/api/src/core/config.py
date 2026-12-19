"""NEXUS API settings. DEMO_MODE=true runs fully in-memory (no external DB)."""
from __future__ import annotations

import os


def _get_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


class Settings:
    DEMO_MODE: bool = _get_bool("DEMO_MODE", True)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    REDIS_URL: str = os.getenv("REDIS_URL", "")
    OPENSEARCH_URL: str = os.getenv("OPENSEARCH_URL", "")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "demo-secret-change-me-32bytes-min!!")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    API_KEY_SALT: str = os.getenv("API_KEY_SALT", "demo-salt")
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "info")
    MAX_BODY_BYTES: int = int(os.getenv("MAX_BODY_BYTES", str(1024 * 1024)))

    @property
    def use_demo_store(self) -> bool:
        # In-memory/demo fallback when DEMO_MODE or no DATABASE_URL configured.
        return self.DEMO_MODE or not self.DATABASE_URL


settings = Settings()
