"""phase6_monitoring_alerts

Revision ID: 20261013_0004
Revises: 20261013_0003
Create Date: 2026-10-13 03:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261013_0004"
down_revision = "20261013_0003"
branch_labels = None
depends_on = None


node_health_state = sa.Enum("online", "degraded", "offline", "unknown", name="node_health_state")


def upgrade() -> None:
    bind = op.get_bind()
    node_health_state.create(bind, checkfirst=True)

    op.add_column(
        "nodes",
        sa.Column("health_state", node_health_state, nullable=False, server_default="unknown"),
    )
    op.add_column("nodes", sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("nodes", sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True))

    op.add_column("node_metrics", sa.Column("metric_timestamp", sa.DateTime(timezone=True), nullable=True))
    op.add_column("node_metrics", sa.Column("service_summary", sa.Text(), nullable=True))
    op.execute("UPDATE node_metrics SET metric_timestamp = created_at")
    op.alter_column("node_metrics", "metric_timestamp", nullable=False)

    op.add_column("incidents", sa.Column("root_cause", sa.Text(), nullable=True))
    op.add_column("incidents", sa.Column("opened_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("incidents", sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True))

    op.add_column("alerts", sa.Column("alert_type", sa.String(length=120), nullable=True))
    op.add_column("alerts", sa.Column("target_entity", sa.String(length=120), nullable=True))
    op.add_column("alerts", sa.Column("target_entity_id", sa.String(length=120), nullable=True))
    op.add_column("alerts", sa.Column("dedup_key", sa.String(length=255), nullable=True))
    op.add_column("alerts", sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.id"), nullable=True))
    op.add_column("alerts", sa.Column("first_triggered_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("alerts", sa.Column("last_triggered_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("alerts", sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("alerts", sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True))

    op.execute("UPDATE alerts SET alert_type = 'legacy', target_entity='legacy', target_entity_id=CAST(id AS VARCHAR), dedup_key='legacy-' || CAST(id AS VARCHAR)")
    op.alter_column("alerts", "alert_type", nullable=False)
    op.alter_column("alerts", "target_entity", nullable=False)
    op.alter_column("alerts", "target_entity_id", nullable=False)
    op.alter_column("alerts", "dedup_key", nullable=False)
    op.create_unique_constraint("uq_alerts_dedup_key", "alerts", ["dedup_key"])


def downgrade() -> None:
    op.drop_constraint("uq_alerts_dedup_key", "alerts", type_="unique")
    op.drop_column("alerts", "resolved_at")
    op.drop_column("alerts", "acknowledged_at")
    op.drop_column("alerts", "last_triggered_at")
    op.drop_column("alerts", "first_triggered_at")
    op.drop_column("alerts", "incident_id")
    op.drop_column("alerts", "dedup_key")
    op.drop_column("alerts", "target_entity_id")
    op.drop_column("alerts", "target_entity")
    op.drop_column("alerts", "alert_type")

    op.drop_column("incidents", "resolved_at")
    op.drop_column("incidents", "opened_at")
    op.drop_column("incidents", "root_cause")

    op.drop_column("node_metrics", "service_summary")
    op.drop_column("node_metrics", "metric_timestamp")

    op.drop_column("nodes", "last_heartbeat_at")
    op.drop_column("nodes", "last_seen_at")
    op.drop_column("nodes", "health_state")

    bind = op.get_bind()
    node_health_state.drop(bind, checkfirst=True)
