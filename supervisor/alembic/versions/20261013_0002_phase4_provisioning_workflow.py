"""phase4_provisioning_workflow

Revision ID: 20261013_0002
Revises: 20261013_0001
Create Date: 2026-10-13 01:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261013_0002"
down_revision = "20261013_0001"
branch_labels = None
depends_on = None


site_meta_status = sa.Enum("pending", "ready", name="site_meta_status")
deployment_step_status = sa.Enum(
    "pending", "running", "succeeded", "failed", name="deployment_step_status"
)


def upgrade() -> None:
    op.execute("ALTER TYPE deployment_job_status ADD VALUE IF NOT EXISTS 'retrying'")

    bind = op.get_bind()
    site_meta_status.create(bind, checkfirst=True)
    deployment_step_status.create(bind, checkfirst=True)

    op.add_column(
        "nodes",
        sa.Column(
            "agent_base_url",
            sa.String(length=255),
            nullable=False,
            server_default="http://localhost:8100",
        ),
    )

    op.add_column(
        "sites",
        sa.Column("dns_status", site_meta_status, nullable=False, server_default="pending"),
    )
    op.add_column(
        "sites",
        sa.Column("ssl_status", site_meta_status, nullable=False, server_default="pending"),
    )
    op.add_column(
        "sites",
        sa.Column("monitoring_status", site_meta_status, nullable=False, server_default="pending"),
    )
    op.add_column(
        "sites",
        sa.Column("backups_status", site_meta_status, nullable=False, server_default="pending"),
    )

    op.alter_column("deployment_jobs", "account_id", existing_type=sa.Integer(), nullable=True)
    op.add_column("deployment_jobs", sa.Column("current_step", sa.String(length=120), nullable=True))
    op.add_column("deployment_jobs", sa.Column("last_error", sa.Text(), nullable=True))

    op.create_table(
        "deployment_job_steps",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("job_id", sa.Integer(), sa.ForeignKey("deployment_jobs.id"), nullable=False),
        sa.Column("step_name", sa.String(length=120), nullable=False),
        sa.Column("status", deployment_step_status, nullable=False, server_default="pending"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("error_details", sa.Text(), nullable=True),
        sa.Column("attempt", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("deployment_job_steps")

    op.drop_column("deployment_jobs", "last_error")
    op.drop_column("deployment_jobs", "current_step")
    op.alter_column("deployment_jobs", "account_id", existing_type=sa.Integer(), nullable=False)

    op.drop_column("sites", "backups_status")
    op.drop_column("sites", "monitoring_status")
    op.drop_column("sites", "ssl_status")
    op.drop_column("sites", "dns_status")
    op.drop_column("nodes", "agent_base_url")

    bind = op.get_bind()
    deployment_step_status.drop(bind, checkfirst=True)
    site_meta_status.drop(bind, checkfirst=True)
