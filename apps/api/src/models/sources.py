"""sources table (ARCHITECTURE.md section 5.2 #6).

Every observations row must reference a sources row carrying a
``reliability`` score (ethical guardrail, ARCHITECTURE.md section 1).
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, Index, JSON, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from apps.api.src.db.base import Base


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = (
        CheckConstraint(
            "reliability IS NULL OR (reliability >= 0 AND reliability <= 100)",
            name="ck_sources_reliability",
        ),
        Index("idx_sources_kind", "kind"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str | None] = mapped_column(Text)
    kind: Mapped[str | None] = mapped_column(String(16))  # whois/dns/breach/social/cert/manual
    reliability: Mapped[int | None] = mapped_column(SmallInteger)
    last_checked_at: Mapped[datetime | None] = mapped_column()
    meta: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False
    )
