from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


class AuditService:
    def record(self, db: Session, *, actor: str, action: str, target: str | None = None, details: dict | None = None) -> None:
        db.add(AuditLog(actor=actor, action=action, target=target, details=details))
        db.commit()


audit_service = AuditService()
