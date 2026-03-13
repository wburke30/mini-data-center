from app.services.backup_orchestrator import backup_orchestrator
from app.services.provisioning_orchestrator import provisioning_orchestrator


class ProvisioningSuccessClient:
    def prepare_filesystem(self, **kwargs):
        return {"success": True}

    def create_database(self, **kwargs):
        return {"success": True}

    def deploy_site(self, **kwargs):
        return {"success": True}


class BackupSuccessClient:
    def backup_site(self, **kwargs):
        return {
            "success": True,
            "backup_id": "node-backup-1",
            "checksum": "abc123",
            "storage_path": "nas://mini-dc-backups/site-1/node-backup-1.tar.zst",
            "size_bytes": 2048,
            "external_reference_id": "node-ref-1",
            "message": "ok",
        }


class BackupFailureClient:
    def backup_site(self, **kwargs):
        return {"success": False, "message": "backup failed"}


def _seed_site(client):
    node_resp = client.post(
        "/api/v1/nodes/",
        json={
            "name": "node-1",
            "hostname": "node-1.local",
            "ip_address": "10.0.0.10",
            "status": "online",
            "agent_base_url": "http://node-agent:8100",
        },
    )
    assert node_resp.status_code == 201

    provisioning_orchestrator.agent_client = ProvisioningSuccessClient()
    job_resp = client.post(
        "/api/v1/deployment-jobs/provision",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "account_name": "acct-backup",
            "contact_email": "backup@example.com",
            "domain": "backup.example.com",
            "requested_by": "test",
        },
    )
    assert job_resp.status_code == 201
    return job_resp.json()["site_id"]


def test_backup_happy_path_records_metadata(client):
    site_id = _seed_site(client)
    backup_orchestrator.client = BackupSuccessClient()

    resp = client.post(
        "/api/v1/backups/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"site_id": site_id, "backup_type": "full", "requested_by": "ops"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["creation_status"] == "completed"
    assert body["verification_status"] == "pending"
    assert body["checksum"] == "abc123"
    assert body["storage_path"].startswith("nas://")


def test_backup_failed_node_agent_handling(client):
    site_id = _seed_site(client)
    backup_orchestrator.client = BackupFailureClient()

    resp = client.post(
        "/api/v1/backups/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"site_id": site_id, "backup_type": "incremental", "requested_by": "ops"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["creation_status"] == "failed"
    assert body["verification_status"] == "failed"


def test_backup_verification_success_and_failure(client):
    site_id = _seed_site(client)
    backup_orchestrator.client = BackupSuccessClient()

    start = client.post(
        "/api/v1/backups/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"site_id": site_id, "backup_type": "full", "requested_by": "ops"},
    ).json()

    verify_ok = client.post(
        f"/api/v1/backups/{start['id']}/verify",
        json={"verification_message": "metadata complete"},
    )
    assert verify_ok.status_code == 200
    assert verify_ok.json()["verification_status"] == "verified"

    # force failure by blanking checksum then verifying again
    # use API patch not present; simulate by creating failed backup
    backup_orchestrator.client = BackupFailureClient()
    failed = client.post(
        "/api/v1/backups/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"site_id": site_id, "backup_type": "full", "requested_by": "ops"},
    ).json()
    verify_fail = client.post(
        f"/api/v1/backups/{failed['id']}/verify",
        json={"verification_message": "recheck"},
    )
    assert verify_fail.status_code == 200
    assert verify_fail.json()["verification_status"] == "failed"


def test_nas_targeted_path_contract(client):
    site_id = _seed_site(client)
    backup_orchestrator.client = BackupSuccessClient()

    started = client.post(
        "/api/v1/backups/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"site_id": site_id, "backup_type": "full", "requested_by": "ops"},
    )
    assert started.status_code == 201
    payload = started.json()
    assert payload["storage_path"].startswith("nas://")
