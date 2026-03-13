from typing import Protocol


class DnsProvider(Protocol):
    """Interface for future DNS provider integrations."""

    def create_record(self, zone: str, name: str, value: str) -> None: ...
