"""phase7_migration_system

Revision ID: 20261013_0005
Revises: 20261013_0004
Create Date: 2026-10-13 04:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261013_0005"
down_revision = "20261013_0004"
branch_labels = None
depends_on = None


migration_job_status = sa.Enum(
    "queued", "running", "retrying", "completed", "failed", "rolled_back", name="migration_job_status"
)
migration_rollback_status = sa.Enum(
    "not_required", "required", "completed", name="migration_rollback_status"
)
migration_step_status = sa.Enum("pending", "running", "succeeded", "failed", name="migration_step_status")


def upgrade() -> None:
    bind = op.get_bind()
    migration_job_status.create(bind, checkfirst=True)
    migration_rollback_status.create(bind, checkfirst=True)
    migration_step_status.create(bind, checkfirst=True)

    op.create_table(
        "migration_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_node_id", sa.Integer(), sa.ForeignKey("nodes.id"), nullable=False),
        sa.Column("target_node_id", sa.Integer(), sa.ForeignKey("nodes.id"), nullable=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("site_id", sa.Integer(), sa.ForeignKey("sites.id"), nullable=False),
        sa.Column("status", migration_job_status, nullable=False, server_default="queued"),
        sa.Column("current_step", sa.String(length=120), nullable=True),
        sa.Column("failure_details", sa.Text(), nullable=True),
        sa.Column("backup_id", sa.Integer(), sa.ForeignKey("backups.id"), nullable=True),
        sa.Column("backup_reference", sa.String(length=255), nullable=True),
        sa.Column("verification_message", sa.Text(), nullable=True),
        sa.Column("routing_switch_state", sa.String(length=64), nullable=False, server_default="not_pending"),
        sa.Column("rollback_status", migration_rollback_status, nullable=False, server_default="not_required"),
        sa.Column("rollback_notes", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "migration_job_steps",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("migration_job_id", sa.Integer(), sa.ForeignKey("migration_jobs.id"), nullable=False),
        sa.Column("step_name", sa.String(length=120), nullable=False),
        sa.Column("status", migration_step_status, nullable=False, server_default="pending"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("error_details", sa.Text(), nullable=True),
        sa.Column("verification_details", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("migration_job_steps")
    op.drop_table("migration_jobs")

    bind = op.get_bind()
    migration_step_status.drop(bind, checkfirst=True)
    migration_rollback_status.drop(bind, checkfirst=True)
    migration_job_status.drop(bind, checkfirst=True)
