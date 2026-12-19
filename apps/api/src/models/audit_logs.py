"""audit_logs table (ARCHITECTURE.md section 5.2 #14).

APPEND-ONLY: the application role ``nexus_app`` must never hold
UPDATE or DELETE privileges on this table. The Alembic migration issues
``REVOKE UPDATE, DELETE ON audit_logs FROM nexus_app`` (and installs a
defensive trigger that raises on UPDATE/DELETE) so immutability holds
even if grants are misconfigured. ``actor_id`` is NULL for system actions.
``resource_id`` is TEXT (not UUID) so non-UUID resources can be logged.
"""

from datetime import datetime
import uuid

from sqlalchemy import JSON, BigInteger, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from apps.api.src.db.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("idx_audit_resource", "resource_type", "resource_id"),
        Index("idx_audit_actor", "actor_id"),
    )

    # BIGSERIAL equivalent: autoincrementing 64-bit PK.
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(64))
    resource_id: Mapped[str | None] = mapped_column(Text)
    ip: Mapped[str | None] = mapped_column(String(45))  # INET in DDL
    user_agent: Mapped[str | None] = mapped_column(Text)
    diff: Mapped[dict | None] = mapped_column(JSON)  # JSONB in DDL
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), nullable=False
    )
