from typing import Protocol


class SslProvider(Protocol):
    """Interface for future SSL integrations."""

    def issue_certificate(self, common_name: str) -> None: ...
