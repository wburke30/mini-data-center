import ipaddress
import secrets
from collections.abc import Callable

from fastapi import Header, HTTPException, Request, status

from app.core.config import get_settings


def _token_matches(candidate: str | None, active: str, nxt: str | None) -> bool:
    if candidate is None:
        return False
    if secrets.compare_digest(candidate, active):
        return True
    return bool(nxt and secrets.compare_digest(candidate, nxt))


def _error(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "auth_failed", "message": detail})


def verify_monitoring_token(x_node_monitoring_token: str | None = Header(default=None)) -> None:
    s = get_settings()
    if not _token_matches(
        x_node_monitoring_token,
        s.effective_monitoring_token,
        s.node_to_supervisor_monitoring_next_token,
    ):
        raise _error("Invalid monitoring token")


def verify_internal_api_token(x_internal_api_token: str | None = Header(default=None)) -> None:
    s = get_settings()
    if not _token_matches(x_internal_api_token, s.internal_api_token, s.internal_api_next_token):
        raise _error("Invalid internal API token")


def ip_allowlist_guard(allowlist_csv: str | None) -> Callable[[Request], None]:
    networks = []
    if allowlist_csv:
        networks = [ipaddress.ip_network(v.strip()) for v in allowlist_csv.split(",") if v.strip()]

    def _guard(request: Request) -> None:
        if not networks:
            return
        client_ip = request.client.host if request.client else None
        if client_ip is None:
            raise HTTPException(status_code=403, detail={"error": "forbidden", "message": "Missing client IP"})
        ip = ipaddress.ip_address(client_ip)
        if not any(ip in net for net in networks):
            raise HTTPException(status_code=403, detail={"error": "forbidden", "message": "Client IP not allowed"})

    return _guard
