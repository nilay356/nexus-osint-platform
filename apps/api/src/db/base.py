"""Shared declarative base for all NEXUS SQLAlchemy models.

Portability note: model column types use generic SQLAlchemy types
(String / Text / JSON) so metadata is importable and creatable on both
PostgreSQL 16 (prod) and SQLite (tests). The Alembic migration renders
the production DDL with native PG types: CITEXT, INET, TEXT[], UUID[],
JSONB, pg_trgm / GIN indexes. See docs/DB.md section 7 for the mapping.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
