from typing import Protocol


class BackupStore(Protocol):
    """Interface for future NAS backup storage integrations."""

    def verify_backup(self, backup_id: str) -> bool: ...
