from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.backup import (
    Backup,
    BackupCreationStatus,
    BackupType,
    BackupVerificationStatus,
    RestoreTestStatus,
)
from app.models.node import Node
from app.models.site import Site
from app.services.node_agent_client import NodeAgentClient, node_agent_client


class BackupOrchestrator:
    def __init__(self, client: NodeAgentClient = node_agent_client) -> None:
        self.client = client

    def start_backup(self, db: Session, *, site_id: int, backup_type: BackupType, requested_by: str) -> Backup:
        _ = requested_by
        site = db.get(Site, site_id)
        if site is None:
            raise ValueError("Site not found")

        node = db.get(Node, site.node_id)
        if node is None:
            raise ValueError("Source node not found")

        backup = Backup(
            account_id=site.account_id,
            site_id=site.id,
            source_node_id=node.id,
            backup_type=backup_type,
            creation_status=BackupCreationStatus.RUNNING,
            verification_status=BackupVerificationStatus.PENDING,
            restore_test_status=RestoreTestStatus.PENDING,
            initiated_at=datetime.now(timezone.utc),
            verification_message="Awaiting verification",
        )
        db.add(backup)
        db.commit()
        db.refresh(backup)

        settings = get_settings()
        result = self.client.backup_site(
            base_url=node.agent_base_url,
            token=settings.effective_supervisor_to_node_token,
            site_id=site.id,
            backup_type=backup_type.value,
            nas_path_hint=f"{settings.nas_path_prefix.rstrip('/')}/site-{site.id}",
        )

        if not result.get("success"):
            backup.creation_status = BackupCreationStatus.FAILED
            backup.completed_at = datetime.now(timezone.utc)
            backup.verification_status = BackupVerificationStatus.FAILED
            backup.verification_message = result.get("message", "Node agent backup failed")
            db.add(backup)
            db.commit()
            db.refresh(backup)
            return backup

        backup.creation_status = BackupCreationStatus.COMPLETED
        backup.checksum = result.get("checksum")
        backup.storage_path = result.get("storage_path")
        backup.size_bytes = result.get("size_bytes")
        backup.external_reference_id = result.get("external_reference_id") or result.get("backup_id")
        backup.completed_at = datetime.now(timezone.utc)
        backup.verification_status = BackupVerificationStatus.PENDING
        backup.verification_message = "Backup metadata captured; verification pending"
        db.add(backup)
        db.commit()
        db.refresh(backup)
        return backup

    def verify_backup_metadata(self, db: Session, backup_id: int, note: str | None = None) -> Backup:
        backup = db.get(Backup, backup_id)
        if backup is None:
            raise ValueError("Backup not found")

        missing_fields: list[str] = []
        if not backup.checksum:
            missing_fields.append("checksum")
        if not backup.storage_path:
            missing_fields.append("storage_path")
        if backup.size_bytes is None or backup.size_bytes <= 0:
            missing_fields.append("size_bytes")

        if backup.storage_path and not backup.storage_path.startswith("nas://"):
            missing_fields.append("nas_path_contract")

        if missing_fields:
            backup.verification_status = BackupVerificationStatus.FAILED
            reason = f"Metadata verification failed: missing/invalid {', '.join(missing_fields)}"
            backup.verification_message = f"{reason}. {note}" if note else reason
        else:
            backup.verification_status = BackupVerificationStatus.VERIFIED
            backup.verification_message = note or "Metadata verification succeeded"

        db.add(backup)
        db.commit()
        db.refresh(backup)
        return backup


backup_orchestrator = BackupOrchestrator()
