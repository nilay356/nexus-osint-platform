"""entities table (ARCHITECTURE.md section 5.2 #4).

Soft-delete via ``deleted_at`` (NULL = live). Hard delete is admin-only
and enforced at the service layer, never by the ORM default.
``tags`` is JSON here, TEXT[] + GIN in production DDL; ``meta`` is JSON
(JSONB + GIN in DDL); trigram index on normalized_name in DDL.
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, JSON, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from apps.api.src.db.base import Base

ENTITY_TYPES = (
    "person",
    "domain",
    "ip",
    "organization",
    "social",
    "breach",
    "certificate",
    "other",
)


class Entity(Base):
    __tablename__ = "entities"
    __table_args__ = (
        CheckConstraint(
            "type IN ('person', 'domain', 'ip', 'organization', 'social', "
            "'breach', 'certificate', 'other')",
            name="ck_entities_type",
        ),
        CheckConstraint(
            "risk_score IS NULL OR (risk_score >= 0 AND risk_score <= 100)",
            name="ck_entities_risk_score",
        ),
        Index("idx_entities_type", "type"),
        Index("idx_entities_normalized_name", "normalized_name"),
        Index("idx_entities_deleted_at", "deleted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    risk_score: Mapped[int | None] = mapped_column(SmallInteger)
    tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    meta: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column()
