"""watchlist_items table (ARCHITECTURE.md section 5.2 #12)."""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from apps.api.src.db.base import Base


class WatchlistItem(Base):
    __tablename__ = "watchlist_items"
    __table_args__ = (
        CheckConstraint(
            "threshold >= 0 AND threshold <= 100",
            name="ck_watchlist_items_threshold",
        ),
        UniqueConstraint(
            "watchlist_id",
            "entity_id",
            name="uq_watchlist_items",
        ),
        Index("idx_watchlist_items_watchlist", "watchlist_id"),
        Index("idx_watchlist_items_entity", "entity_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    watchlist_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("watchlists.id", ondelete="CASCADE"), nullable=False
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"), nullable=False
    )
    threshold: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    last_notified_at: Mapped[datetime | None] = mapped_column()
