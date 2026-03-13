"""phase2_metadata_schema

Revision ID: 20261013_0001
Revises: 
Create Date: 2026-10-13 00:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261013_0001"
down_revision = None
branch_labels = None
depends_on = None


node_status = sa.Enum("online", "offline", "maintenance", name="node_status")
account_status = sa.Enum("active", "suspended", "pending", name="account_status")
site_status = sa.Enum("provisioning", "active", "failed", name="site_status")
ssl_certificate_status = sa.Enum("pending", "issued", "expired", name="ssl_certificate_status")
backup_status = sa.Enum("pending", "verified", "failed", name="backup_status")
alert_severity = sa.Enum("info", "warning", "critical", name="alert_severity")
alert_status = sa.Enum("open", "acknowledged", "resolved", name="alert_status")
incident_status = sa.Enum("open", "investigating", "resolved", name="incident_status")
deployment_job_status = sa.Enum("queued", "running", "completed", "failed", name="deployment_job_status")


def upgrade() -> None:
    bind = op.get_bind()
    node_status.create(bind, checkfirst=True)
    account_status.create(bind, checkfirst=True)
    site_status.create(bind, checkfirst=True)
    ssl_certificate_status.create(bind, checkfirst=True)
    backup_status.create(bind, checkfirst=True)
    alert_severity.create(bind, checkfirst=True)
    alert_status.create(bind, checkfirst=True)
    incident_status.create(bind, checkfirst=True)
    deployment_job_status.create(bind, checkfirst=True)

    op.create_table(
        "nodes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False, unique=True),
        sa.Column("hostname", sa.String(length=255), nullable=False, unique=True),
        sa.Column("ip_address", sa.String(length=64), nullable=False, unique=True),
        sa.Column("status", node_status, nullable=False, server_default="offline"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False, unique=True),
        sa.Column("contact_email", sa.String(length=255), nullable=False, unique=True),
        sa.Column("status", account_status, nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "sites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("node_id", sa.Integer(), sa.ForeignKey("nodes.id"), nullable=False),
        sa.Column("domain", sa.String(length=255), nullable=False, unique=True),
        sa.Column("status", site_status, nullable=False, server_default="provisioning"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "ssl_certificates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("site_id", sa.Integer(), sa.ForeignKey("sites.id"), nullable=False),
        sa.Column("provider", sa.String(length=100), nullable=False),
        sa.Column("status", ssl_certificate_status, nullable=False, server_default="pending"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "backups",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("site_id", sa.Integer(), sa.ForeignKey("sites.id"), nullable=True),
        sa.Column("node_id", sa.Integer(), sa.ForeignKey("nodes.id"), nullable=True),
        sa.Column("checksum", sa.String(length=128), nullable=True),
        sa.Column("storage_path", sa.String(length=255), nullable=True),
        sa.Column("status", backup_status, nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(length=120), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("severity", alert_severity, nullable=False, server_default="warning"),
        sa.Column("status", alert_status, nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "incidents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("status", incident_status, nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("actor", sa.String(length=120), nullable=False),
        sa.Column("action", sa.String(length=200), nullable=False),
        sa.Column("target", sa.String(length=200), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "node_metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("node_id", sa.Integer(), sa.ForeignKey("nodes.id"), nullable=False),
        sa.Column("metric_name", sa.String(length=100), nullable=False),
        sa.Column("metric_value", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "deployment_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("site_id", sa.Integer(), sa.ForeignKey("sites.id"), nullable=True),
        sa.Column("status", deployment_job_status, nullable=False, server_default="queued"),
        sa.Column("requested_by", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("deployment_jobs")
    op.drop_table("node_metrics")
    op.drop_table("audit_logs")
    op.drop_table("incidents")
    op.drop_table("alerts")
    op.drop_table("backups")
    op.drop_table("ssl_certificates")
    op.drop_table("sites")
    op.drop_table("accounts")
    op.drop_table("nodes")

    bind = op.get_bind()
    deployment_job_status.drop(bind, checkfirst=True)
    incident_status.drop(bind, checkfirst=True)
    alert_status.drop(bind, checkfirst=True)
    alert_severity.drop(bind, checkfirst=True)
    backup_status.drop(bind, checkfirst=True)
    ssl_certificate_status.drop(bind, checkfirst=True)
    site_status.drop(bind, checkfirst=True)
    account_status.drop(bind, checkfirst=True)
    node_status.drop(bind, checkfirst=True)
