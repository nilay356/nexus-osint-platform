"""Async database session management (SQLAlchemy 2.0 async).

Reads DATABASE_URL from the environment so this module never depends on
lane files owned by other agents (e.g. core/config.py). The api-agent may
later re-export settings from here.

Usage:
    from src.db.session import engine, AsyncSessionLocal, get_db
"""

import os
from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://nexus_app:nexus_app@localhost:5432/nexus",
)


def _engine_kwargs(url: str) -> dict:
    if url.startswith("sqlite"):
        return {"future": True}
    return {
        "pool_pre_ping": True,
        "pool_size": 10,
        "max_overflow": 20,
        "future": True,
    }


engine = create_async_engine(DATABASE_URL, **_engine_kwargs(DATABASE_URL))

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, Any]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
