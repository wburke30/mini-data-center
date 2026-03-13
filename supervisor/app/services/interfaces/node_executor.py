from typing import Protocol


class NodeExecutor(Protocol):
    """Interface for future node-agent command execution."""

    def schedule_action(self, node_id: str, action: str) -> None: ...
