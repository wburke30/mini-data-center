from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.incident import Incident, IncidentStatus


class AlertLifecycleService:
    def upsert_alert(
        self,
        db: Session,
        *,
        source: str,
        alert_type: str,
        target_entity: str,
        target_entity_id: str,
        severity: AlertSeverity,
        message: str,
    ) -> Alert:
        dedup_key = f"{alert_type}:{target_entity}:{target_entity_id}"
        now = datetime.now(timezone.utc)
        alert = db.query(Alert).filter(Alert.dedup_key == dedup_key).first()

        if alert is None:
            incident = Incident(
                title=f"{alert_type} on {target_entity} {target_entity_id}",
                summary=message,
                status=IncidentStatus.OPEN,
                opened_at=now,
            )
            db.add(incident)
            db.commit()
            db.refresh(incident)

            alert = Alert(
                source=source,
                alert_type=alert_type,
                target_entity=target_entity,
                target_entity_id=target_entity_id,
                dedup_key=dedup_key,
                incident_id=incident.id,
                message=message,
                severity=severity,
                status=AlertStatus.OPEN,
                first_triggered_at=now,
                last_triggered_at=now,
            )
            db.add(alert)
            db.commit()
            db.refresh(alert)
            return alert

        alert.message = message
        alert.severity = severity
        alert.last_triggered_at = now
        if alert.status == AlertStatus.RESOLVED:
            alert.status = AlertStatus.OPEN
            alert.resolved_at = None
        db.add(alert)

        if alert.incident_id:
            incident = db.get(Incident, alert.incident_id)
            if incident and incident.status == IncidentStatus.RESOLVED:
                incident.status = IncidentStatus.OPEN
                incident.resolved_at = None
                db.add(incident)

        db.commit()
        db.refresh(alert)
        return alert

    def acknowledge_alert(self, db: Session, alert: Alert) -> Alert:
        alert.status = AlertStatus.ACKNOWLEDGED
        alert.acknowledged_at = datetime.now(timezone.utc)
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return alert

    def resolve_alert(self, db: Session, alert: Alert) -> Alert:
        now = datetime.now(timezone.utc)
        alert.status = AlertStatus.RESOLVED
        alert.resolved_at = now
        db.add(alert)

        if alert.incident_id:
            incident = db.get(Incident, alert.incident_id)
            if incident:
                incident.status = IncidentStatus.RESOLVED
                incident.resolved_at = now
                db.add(incident)

        db.commit()
        db.refresh(alert)
        return alert


alert_lifecycle_service = AlertLifecycleService()
