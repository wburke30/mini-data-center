"""phase5_backup_workflow

Revision ID: 20261013_0003
Revises: 20261013_0002
Create Date: 2026-10-13 02:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261013_0003"
down_revision = "20261013_0002"
branch_labels = None
depends_on = None


backup_type = sa.Enum("full", "incremental", name="backup_type")
backup_creation_status = sa.Enum(
    "requested", "running", "completed", "failed", name="backup_creation_status"
)
backup_verification_status = sa.Enum(
    "pending", "verified", "failed", name="backup_verification_status"
)
restore_test_status = sa.Enum(
    "pending", "not_scheduled", "passed", "failed", name="restore_test_status"
)


def upgrade() -> None:
    bind = op.get_bind()
    backup_type.create(bind, checkfirst=True)
    backup_creation_status.create(bind, checkfirst=True)
    backup_verification_status.create(bind, checkfirst=True)
    restore_test_status.create(bind, checkfirst=True)

    op.add_column("backups", sa.Column("account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=True))
    op.add_column(
        "backups", sa.Column("source_node_id", sa.Integer(), sa.ForeignKey("nodes.id"), nullable=True)
    )
    op.add_column("backups", sa.Column("backup_type", backup_type, nullable=False, server_default="full"))
    op.add_column(
        "backups",
        sa.Column("creation_status", backup_creation_status, nullable=False, server_default="requested"),
    )
    op.add_column(
        "backups",
        sa.Column(
            "verification_status", backup_verification_status, nullable=False, server_default="pending"
        ),
    )
    op.add_column(
        "backups", sa.Column("restore_test_status", restore_test_status, nullable=False, server_default="pending")
    )
    op.add_column("backups", sa.Column("verification_message", sa.String(length=512), nullable=True))
    op.add_column("backups", sa.Column("external_reference_id", sa.String(length=255), nullable=True))
    op.add_column("backups", sa.Column("size_bytes", sa.Integer(), nullable=True))
    op.add_column("backups", sa.Column("initiated_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("backups", sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True))

    op.alter_column("backups", "storage_path", existing_type=sa.String(length=255), type_=sa.String(length=512))


def downgrade() -> None:
    op.alter_column("backups", "storage_path", existing_type=sa.String(length=512), type_=sa.String(length=255))

    op.drop_column("backups", "completed_at")
    op.drop_column("backups", "initiated_at")
    op.drop_column("backups", "size_bytes")
    op.drop_column("backups", "external_reference_id")
    op.drop_column("backups", "verification_message")
    op.drop_column("backups", "restore_test_status")
    op.drop_column("backups", "verification_status")
    op.drop_column("backups", "creation_status")
    op.drop_column("backups", "backup_type")
    op.drop_column("backups", "source_node_id")
    op.drop_column("backups", "account_id")

    bind = op.get_bind()
    restore_test_status.drop(bind, checkfirst=True)
    backup_verification_status.drop(bind, checkfirst=True)
    backup_creation_status.drop(bind, checkfirst=True)
    backup_type.drop(bind, checkfirst=True)
