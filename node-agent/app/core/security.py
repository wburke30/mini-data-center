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


def verify_supervisor_token(x_supervisor_token: str | None = Header(default=None)) -> None:
    s = get_settings()
    if not _token_matches(x_supervisor_token, s.effective_supervisor_token, s.supervisor_to_node_next_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "auth_failed", "message": "Invalid supervisor token"})


def supervisor_ip_allowlist_guard() -> Callable[[Request], None]:
    s = get_settings()
    networks = [ipaddress.ip_network(v.strip()) for v in (s.trusted_supervisor_cidrs or "").split(",") if v.strip()]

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
