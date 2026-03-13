from typing import Protocol

import httpx


class NodeAgentClient(Protocol):
    def prepare_filesystem(self, *, base_url: str, token: str, site_id: int, domain: str) -> dict: ...

    def create_database(self, *, base_url: str, token: str, site_id: int, db_name: str) -> dict: ...

    def deploy_site(self, *, base_url: str, token: str, account_id: int, site_id: int, domain: str) -> dict: ...

    def restore_site(self, *, base_url: str, token: str, site_id: int, backup_reference: str) -> dict: ...

    def backup_site(
        self,
        *,
        base_url: str,
        token: str,
        site_id: int,
        backup_type: str,
        nas_path_hint: str,
    ) -> dict: ...


class HttpNodeAgentClient:
    timeout_s = 10.0

    def _post(self, base_url: str, token: str, path: str, payload: dict) -> dict:
        url = f"{base_url.rstrip('/')}/api/v1/actions/{path}"
        with httpx.Client(timeout=self.timeout_s) as client:
            response = client.post(url, headers={"X-Supervisor-Token": token}, json=payload)
            response.raise_for_status()
            return response.json()

    def prepare_filesystem(self, *, base_url: str, token: str, site_id: int, domain: str) -> dict:
        return self._post(
            base_url,
            token,
            "deploy-site",
            {
                "account_id": f"meta-{site_id}",
                "site_id": str(site_id),
                "domain": domain,
                "runtime_profile": "filesystem-prep",
            },
        )

    def create_database(self, *, base_url: str, token: str, site_id: int, db_name: str) -> dict:
        return self._post(
            base_url,
            token,
            "create-database",
            {
                "site_id": str(site_id),
                "database_name": db_name,
                "database_user": f"site_{site_id}",
            },
        )

    def deploy_site(self, *, base_url: str, token: str, account_id: int, site_id: int, domain: str) -> dict:
        return self._post(
            base_url,
            token,
            "deploy-site",
            {
                "account_id": str(account_id),
                "site_id": str(site_id),
                "domain": domain,
                "runtime_profile": "runtime-placeholder",
            },
        )

    def restore_site(self, *, base_url: str, token: str, site_id: int, backup_reference: str) -> dict:
        return self._post(
            base_url,
            token,
            "restore-site",
            {
                "site_id": str(site_id),
                "backup_reference": backup_reference,
            },
        )

    def backup_site(
        self,
        *,
        base_url: str,
        token: str,
        site_id: int,
        backup_type: str,
        nas_path_hint: str,
    ) -> dict:
        return self._post(
            base_url,
            token,
            "backup-site",
            {
                "site_id": str(site_id),
                "backup_type": backup_type,
                "nas_path_hint": nas_path_hint,
            },
        )


node_agent_client = HttpNodeAgentClient()
