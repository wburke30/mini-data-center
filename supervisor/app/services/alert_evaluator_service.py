from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.alert import AlertSeverity
from app.models.backup import Backup, BackupCreationStatus, BackupVerificationStatus, RestoreTestStatus
from app.models.node import Node, NodeHealthState
from app.models.ssl_certificate import SSLCertificate
from app.services.alert_lifecycle_service import alert_lifecycle_service


class AlertEvaluatorService:
    def evaluate_node_metrics(
        self,
        db: Session,
        *,
        node: Node,
        cpu_usage: float,
        memory_usage: float,
        disk_usage: float,
    ) -> None:
        settings = get_settings()

        if node.health_state == NodeHealthState.OFFLINE:
            alert_lifecycle_service.upsert_alert(
                db,
                source="monitoring",
                alert_type="node_offline",
                target_entity="node",
                target_entity_id=str(node.id),
                severity=AlertSeverity.CRITICAL,
                message=f"Node {node.id} is offline",
            )

        if cpu_usage >= settings.cpu_critical_threshold:
            sev = AlertSeverity.CRITICAL
        elif cpu_usage >= settings.cpu_warning_threshold:
            sev = AlertSeverity.WARNING
        else:
            sev = None
        if sev:
            alert_lifecycle_service.upsert_alert(
                db,
                source="monitoring",
                alert_type="high_cpu",
                target_entity="node",
                target_entity_id=str(node.id),
                severity=sev,
                message=f"High CPU usage: {cpu_usage}",
            )

        if memory_usage >= settings.memory_critical_threshold:
            sev = AlertSeverity.CRITICAL
        elif memory_usage >= settings.memory_warning_threshold:
            sev = AlertSeverity.WARNING
        else:
            sev = None
        if sev:
            alert_lifecycle_service.upsert_alert(
                db,
                source="monitoring",
                alert_type="high_memory",
                target_entity="node",
                target_entity_id=str(node.id),
                severity=sev,
                message=f"High memory usage: {memory_usage}",
            )

        if disk_usage >= settings.disk_critical_threshold:
            sev = AlertSeverity.CRITICAL
        elif disk_usage >= settings.disk_warning_threshold:
            sev = AlertSeverity.WARNING
        else:
            sev = None
        if sev:
            alert_lifecycle_service.upsert_alert(
                db,
                source="monitoring",
                alert_type="high_disk",
                target_entity="node",
                target_entity_id=str(node.id),
                severity=sev,
                message=f"High disk usage: {disk_usage}",
            )

    def evaluate_backup_conditions(self, db: Session) -> None:
        failed_backups = db.query(Backup).filter(Backup.creation_status == BackupCreationStatus.FAILED).all()
        for b in failed_backups:
            alert_lifecycle_service.upsert_alert(
                db,
                source="backup",
                alert_type="backup_failure",
                target_entity="backup",
                target_entity_id=str(b.id),
                severity=AlertSeverity.CRITICAL,
                message=f"Backup {b.id} failed",
            )

        failed_verifications = (
            db.query(Backup).filter(Backup.verification_status == BackupVerificationStatus.FAILED).all()
        )
        for b in failed_verifications:
            alert_lifecycle_service.upsert_alert(
                db,
                source="backup",
                alert_type="backup_verification_failure",
                target_entity="backup",
                target_entity_id=str(b.id),
                severity=AlertSeverity.WARNING,
                message=f"Backup {b.id} verification failed",
            )

        restore_failures = db.query(Backup).filter(Backup.restore_test_status == RestoreTestStatus.FAILED).all()
        for b in restore_failures:
            alert_lifecycle_service.upsert_alert(
                db,
                source="backup",
                alert_type="restore_placeholder_failure",
                target_entity="backup",
                target_entity_id=str(b.id),
                severity=AlertSeverity.WARNING,
                message=f"Restore placeholder failed for backup {b.id}",
            )

    def evaluate_ssl_placeholder(self, db: Session) -> None:
        settings = get_settings()
        threshold = datetime.now(timezone.utc) + timedelta(days=settings.ssl_expiry_warning_days)
        expiring = (
            db.query(SSLCertificate)
            .filter(SSLCertificate.expires_at.is_not(None))
            .filter(SSLCertificate.expires_at <= threshold)
            .all()
        )
        for cert in expiring:
            alert_lifecycle_service.upsert_alert(
                db,
                source="ssl",
                alert_type="ssl_expiry_warning",
                target_entity="site",
                target_entity_id=str(cert.site_id),
                severity=AlertSeverity.WARNING,
                message=f"SSL certificate for site {cert.site_id} expires soon",
            )


alert_evaluator_service = AlertEvaluatorService()
