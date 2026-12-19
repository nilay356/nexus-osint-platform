"""relationships table (ARCHITECTURE.md section 5.2 #7).

Directed edge between two entities. Self-loops are rejected by
``ck_relationships_no_self``; duplicate typed edges are rejected by the
UNIQUE(source_id, target_id, relation_type) constraint.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from apps.api.src.db.base import Base


class Relationship(Base):
    __tablename__ = "relationships"
    __table_args__ = (
        CheckConstraint("source_id != target_id", name="ck_relationships_no_self"),
        CheckConstraint(
            "strength IS NULL OR (strength >= 0 AND strength <= 100)",
            name="ck_relationships_strength",
        ),
        UniqueConstraint(
            "source_id", "target_id", "relation_type",
            name="uq_relationships_edge",
        ),
        Index("idx_relationships_source", "source_id"),
        Index("idx_relationships_target", "target_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"), nullable=False
    )
    target_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"), nullable=False
    )
    relation_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="related"
    )  # owns/uses/affiliated/related/points_to
    strength: Mapped[int | None] = mapped_column(SmallInteger)
    evidence: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False
    )
