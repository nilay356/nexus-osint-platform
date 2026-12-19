"""Initial schema: 14 tables in FK-DAG order (ARCHITECTURE.md section 5.2).

Revision ID: 0001_initial
Revises: None

Covers: users -> sessions / api_keys -> sources -> entities
-> observations / relationships -> investigations
-> investigation_entities -> saved_searches / watchlists
-> watchlist_items -> notifications -> audit_logs (append-only).
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute('CREATE EXTENSION IF NOT EXISTS citext')

    # 1. users
    op.create_table(
        "users",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("email", postgresql.CITEXT(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("full_name", sa.Text()),
        sa.Column("role", sa.String(16), nullable=False,
                  server_default="analyst"),
        sa.Column("is_active", sa.Boolean(), nullable=False,
                  server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint(
            "role IN ('admin', 'analyst', 'viewer')", name="ck_users_role"),
    )
    op.create_index("idx_users_role", "users", ["role"])

    # 2. sessions
    op.create_table(
        "sessions",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("refresh_token_hash", sa.Text(), nullable=False),
        sa.Column("user_agent", sa.Text()),
        sa.Column("ip", postgresql.INET()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False,
                  server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("idx_sessions_user", "sessions", ["user_id"])

    # 3. api_keys
    op.create_table(
        "api_keys",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.Text()),
        sa.Column("key_hash", sa.Text(), nullable=False, unique=True),
        sa.Column("prefix", sa.String(8)),
        sa.Column("scopes", postgresql.ARRAY(sa.Text()), nullable=False,
                  server_default="{read}"),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("last_used_at", sa.DateTime(timezone=True)),
        sa.Column("revoked", sa.Boolean(), nullable=False,
                  server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("idx_api_keys_user", "api_keys", ["user_id"])

    # 4. sources
    op.create_table(
        "sources",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("url", sa.Text()),
        sa.Column("kind", sa.String(16)),
        sa.Column("reliability", sa.SmallInteger()),
        sa.Column("last_checked_at", sa.DateTime(timezone=True)),
        sa.Column("meta", postgresql.JSONB(), nullable=False,
                  server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint(
            "reliability IS NULL OR (reliability >= 0 AND reliability <= 100)",
            name="ck_sources_reliability"),
    )
    op.create_index("idx_sources_kind", "sources", ["kind"])

    # 5. entities (soft-delete via deleted_at)
    op.create_table(
        "entities",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("normalized_name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("risk_score", sa.SmallInteger()),
        sa.Column("tags", postgresql.ARRAY(sa.Text()), nullable=False,
                  server_default="{}"),
        sa.Column("meta", postgresql.JSONB(), nullable=False,
                  server_default="{}"),
        sa.Column("created_by", UUID, sa.ForeignKey("users.id",
                  ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "type IN ('person', 'domain', 'ip', 'organization', 'social', "
            "'breach', 'certificate', 'other')",
            name="ck_entities_type"),
        sa.CheckConstraint(
            "risk_score IS NULL OR (risk_score >= 0 AND risk_score <= 100)",
            name="ck_entities_risk_score"),
    )
    op.create_index("idx_entities_type", "entities", ["type"])
    op.create_index("idx_entities_deleted_at", "entities", ["deleted_at"])
    op.create_index(
        "idx_entities_normalized_name_trgm", "entities", ["normalized_name"],
        postgresql_using="gin",
        postgresql_ops={"normalized_name": "gin_trgm_ops"},
    )
    op.create_index("idx_entities_tags_gin", "entities", ["tags"],
                    postgresql_using="gin")
    op.create_index("idx_entities_meta_gin", "entities", ["meta"],
                    postgresql_using="gin")

    # 6. observations (source_id NOT NULL per ethical guardrail)
    op.create_table(
        "observations",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("entity_id", UUID, sa.ForeignKey("entities.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("source_id", UUID, sa.ForeignKey("sources.id",
                  ondelete="RESTRICT"), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True)),
        sa.Column("confidence", sa.SmallInteger()),
        sa.Column("meta", postgresql.JSONB(), nullable=False,
                  server_default="{}"),
        sa.Column("created_by", UUID, sa.ForeignKey("users.id",
                  ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 100)",
            name="ck_observations_confidence"),
    )
    op.create_index("idx_obs_entity_time", "observations",
                    ["entity_id", sa.text("observed_at DESC")])

    # 7. relationships
    op.create_table(
        "relationships",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("source_id", UUID, sa.ForeignKey("entities.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("target_id", UUID, sa.ForeignKey("entities.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("relation_type", sa.String(32), nullable=False,
                  server_default="related"),
        sa.Column("strength", sa.SmallInteger()),
        sa.Column("evidence", sa.Text()),
        sa.Column("created_by", UUID, sa.ForeignKey("users.id",
                  ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint("source_id != target_id",
                           name="ck_relationships_no_self"),
        sa.CheckConstraint(
            "strength IS NULL OR (strength >= 0 AND strength <= 100)",
            name="ck_relationships_strength"),
        sa.UniqueConstraint("source_id", "target_id", "relation_type",
                            name="uq_relationships_edge"),
    )
    op.create_index("idx_relationships_source", "relationships", ["source_id"])
    op.create_index("idx_relationships_target", "relationships", ["target_id"])

    # 8. investigations
    op.create_table(
        "investigations",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("status", sa.String(16), nullable=False,
                  server_default="open"),
        sa.Column("owner_id", UUID, sa.ForeignKey("users.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("collaborators", postgresql.ARRAY(UUID), nullable=False,
                  server_default="{}"),
        sa.Column("is_shared", sa.Boolean(), nullable=False,
                  server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('open', 'closed', 'archived')",
            name="ck_investigations_status"),
    )
    op.create_index("idx_inv_owner", "investigations", ["owner_id"])

    # 9. investigation_entities
    op.create_table(
        "investigation_entities",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("investigation_id", UUID,
                  sa.ForeignKey("investigations.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("entity_id", UUID, sa.ForeignKey("entities.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("added_by", UUID, sa.ForeignKey("users.id",
                  ondelete="SET NULL")),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.UniqueConstraint("investigation_id", "entity_id",
                            name="uq_investigation_entities"),
    )

    # 10. saved_searches
    op.create_table(
        "saved_searches",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column("filters", postgresql.JSONB(), nullable=False,
                  server_default="{}"),
        sa.Column("notify", sa.Boolean(), nullable=False,
                  server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("idx_saved_user", "saved_searches", ["user_id"])

    # 11. watchlists
    op.create_table(
        "watchlists",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("cadence", sa.String(16), nullable=False,
                  server_default="daily"),
        sa.Column("enabled", sa.Boolean(), nullable=False,
                  server_default=sa.true()),
        sa.Column("webhook_url", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint(
            "cadence IN ('hourly', 'daily', 'weekly')",
            name="ck_watchlists_cadence"),
    )
    op.create_index("idx_watchlists_user", "watchlists", ["user_id"])

    # 12. watchlist_items
    op.create_table(
        "watchlist_items",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("watchlist_id", UUID, sa.ForeignKey("watchlists.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("entity_id", UUID, sa.ForeignKey("entities.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("threshold", sa.SmallInteger(), nullable=False,
                  server_default="0"),
        sa.Column("last_notified_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "threshold >= 0 AND threshold <= 100",
            name="ck_watchlist_items_threshold"),
        sa.UniqueConstraint("watchlist_id", "entity_id",
                            name="uq_watchlist_items"),
    )
    op.create_index("idx_watchlist_items_watchlist", "watchlist_items",
                    ["watchlist_id"])
    op.create_index("idx_watchlist_items_entity", "watchlist_items",
                    ["entity_id"])

    # 13. notifications
    op.create_table(
        "notifications",
        sa.Column("id", UUID, primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", UUID, sa.ForeignKey("users.id",
                  ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False,
                  server_default="system"),
        sa.Column("title", sa.Text()),
        sa.Column("body", sa.Text()),
        sa.Column("ref_type", sa.String(32)),
        sa.Column("ref_id", UUID),
        sa.Column("is_read", sa.Boolean(), nullable=False,
                  server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("idx_notif_user_read", "notifications",
                    ["user_id", "is_read", sa.text("created_at DESC")])

    # 14. audit_logs (APPEND-ONLY)
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("actor_id", UUID, sa.ForeignKey("users.id",
                  ondelete="SET NULL")),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("resource_type", sa.String(64)),
        sa.Column("resource_id", sa.Text()),
        sa.Column("ip", postgresql.INET()),
        sa.Column("user_agent", sa.Text()),
        sa.Column("diff", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("idx_audit_resource", "audit_logs",
                    ["resource_type", "resource_id"])
    op.create_index("idx_audit_actor", "audit_logs", ["actor_id"])
    op.execute(
        "CREATE INDEX idx_audit_created_brin ON audit_logs "
        "USING brin (created_at)"
    )

    # Append-only enforcement: revoke + defensive trigger.
    op.execute("REVOKE UPDATE, DELETE ON audit_logs FROM nexus_app")
    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_audit_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'audit_logs is append-only';
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_audit_no_update_delete
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_mutation();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_audit_no_update_delete ON audit_logs")
    op.execute("DROP FUNCTION IF EXISTS prevent_audit_mutation()")
    op.execute("GRANT UPDATE, DELETE ON audit_logs TO nexus_app")
    op.execute("DROP INDEX IF EXISTS idx_audit_created_brin")
    op.drop_index("idx_audit_actor", table_name="audit_logs")
    op.drop_index("idx_audit_resource", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("idx_notif_user_read", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("idx_watchlist_items_entity", table_name="watchlist_items")
    op.drop_index("idx_watchlist_items_watchlist", table_name="watchlist_items")
    op.drop_table("watchlist_items")
    op.drop_index("idx_watchlists_user", table_name="watchlists")
    op.drop_table("watchlists")
    op.drop_index("idx_saved_user", table_name="saved_searches")
    op.drop_table("saved_searches")
    op.drop_table("investigation_entities")
    op.drop_index("idx_inv_owner", table_name="investigations")
    op.drop_table("investigations")
    op.drop_index("idx_relationships_target", table_name="relationships")
    op.drop_index("idx_relationships_source", table_name="relationships")
    op.drop_table("relationships")
    op.drop_index("idx_obs_entity_time", table_name="observations")
    op.drop_table("observations")
    op.drop_index("idx_entities_meta_gin", table_name="entities")
    op.drop_index("idx_entities_tags_gin", table_name="entities")
    op.drop_index("idx_entities_normalized_name_trgm", table_name="entities")
    op.drop_index("idx_entities_deleted_at", table_name="entities")
    op.drop_index("idx_entities_type", table_name="entities")
    op.drop_table("entities")
    op.drop_index("idx_sources_kind", table_name="sources")
    op.drop_table("sources")
    op.drop_index("idx_api_keys_user", table_name="api_keys")
    op.drop_table("api_keys")
    op.drop_index("idx_sessions_user", table_name="sessions")
    op.drop_table("sessions")
    op.drop_index("idx_users_role", table_name="users")
    op.drop_table("users")
