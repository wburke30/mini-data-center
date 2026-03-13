from sqlalchemy.orm import Session

from app.models.backup import Backup


class BackupService:
    def get(self, db: Session, backup_id: int) -> Backup | None:
        return db.get(Backup, backup_id)

    def get_multi(self, db: Session, *, skip: int = 0, limit: int = 100) -> list[Backup]:
        return db.query(Backup).offset(skip).limit(limit).all()


backup_service = BackupService()
