from app.services.backup_orchestrator import backup_orchestrator
from app.services.migration_orchestrator import migration_orchestrator
from app.services.provisioning_orchestrator import provisioning_orchestrator


class ProvisioningClient:
    def prepare_filesystem(self, **kwargs):
        return {"success": True}

    def create_database(self, **kwargs):
        return {"success": True}

    def deploy_site(self, **kwargs):
        return {"success": True}


class BackupClientOK:
    def backup_site(self, **kwargs):
        return {
            "success": True,
            "backup_id": "bkp-1",
            "checksum": "abc123",
            "storage_path": "nas://mini-dc-backups/site-1/bkp-1.tar.zst",
            "size_bytes": 1024,
            "external_reference_id": "ext-bkp-1",
        }


class BackupClientFail:
    def backup_site(self, **kwargs):
        return {"success": False, "message": "backup failure"}


class RestoreClientOK:
    def restore_site(self, **kwargs):
        return {"success": True}


class RestoreClientFail:
    def restore_site(self, **kwargs):
        return {"success": False, "message": "restore failure"}


def _seed_site(client):
    client.post(
        "/api/v1/nodes/",
        json={
            "name": "source",
            "hostname": "source.local",
            "ip_address": "10.1.0.1",
            "status": "online",
            "agent_base_url": "http://source:8100",
        },
    )
    client.post(
        "/api/v1/nodes/",
        json={
            "name": "target",
            "hostname": "target.local",
            "ip_address": "10.1.0.2",
            "status": "online",
            "agent_base_url": "http://target:8100",
        },
    )

    provisioning_orchestrator.agent_client = ProvisioningClient()
    job = client.post(
        "/api/v1/deployment-jobs/provision",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "account_name": "acct-mig",
            "contact_email": "mig@example.com",
            "domain": "mig.example.com",
            "requested_by": "test",
        },
    ).json()
    return job["site_id"]


def test_happy_path_migration(client):
    site_id = _seed_site(client)
    backup_orchestrator.client = BackupClientOK()
    migration_orchestrator.node_client = RestoreClientOK()

    resp = client.post("/api/v1/migration-jobs/start", headers={"X-Internal-Api-Token": "internal-test-token"}, json={"site_id": site_id, "requested_by": "ops"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "completed"
    assert body["routing_switch_state"] == "pending"

    detail = client.get(f"/api/v1/migration-jobs/{body['id']}").json()
    assert len(detail["steps"]) == 11
    assert all(s["status"] == "succeeded" for s in detail["steps"])


def test_target_selection_excludes_source(client):
    site_id = _seed_site(client)
    backup_orchestrator.client = BackupClientOK()
    migration_orchestrator.node_client = RestoreClientOK()

    job = client.post("/api/v1/migration-jobs/start", headers={"X-Internal-Api-Token": "internal-test-token"}, json={"site_id": site_id, "requested_by": "ops"}).json()
    assert job["source_node_id"] != job["target_node_id"]


def test_failed_backup_blocks_migration(client):
    site_id = _seed_site(client)
    backup_orchestrator.client = BackupClientFail()
    migration_orchestrator.node_client = RestoreClientOK()

    job = client.post("/api/v1/migration-jobs/start", headers={"X-Internal-Api-Token": "internal-test-token"}, json={"site_id": site_id, "requested_by": "ops"}).json()
    assert job["status"] == "failed"
    assert job["current_step"] in {"trigger_source_backup", "verify_backup_preconditions"}


def test_failed_restore_and_retry(client):
    site_id = _seed_site(client)
    backup_orchestrator.client = BackupClientOK()
    migration_orchestrator.node_client = RestoreClientFail()

    failed = client.post("/api/v1/migration-jobs/start", headers={"X-Internal-Api-Token": "internal-test-token"}, json={"site_id": site_id, "requested_by": "ops"}).json()
    assert failed["status"] == "failed"
    assert failed["current_step"] == "trigger_target_restore_placeholder"

    migration_orchestrator.node_client = RestoreClientOK()
    retry = client.post(
        f"/api/v1/migration-jobs/{failed['id']}/retry",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"requested_by": "ops2"},
    )
    assert retry.status_code == 200
    assert retry.json()["status"] == "completed"


def test_metadata_consistency_after_failure(client):
    site_id = _seed_site(client)
    backup_orchestrator.client = BackupClientOK()
    migration_orchestrator.node_client = RestoreClientFail()

    job = client.post("/api/v1/migration-jobs/start", headers={"X-Internal-Api-Token": "internal-test-token"}, json={"site_id": site_id, "requested_by": "ops"}).json()
    site = [s for s in client.get("/api/v1/sites/").json() if s["id"] == site_id][0]
    assert site["node_id"] == job["source_node_id"]

    rb = client.post(f"/api/v1/migration-jobs/{job['id']}/rollback", headers={"X-Internal-Api-Token": "internal-test-token"}, json={"notes": "manual rollback"})
    assert rb.status_code == 200
    assert rb.json()["status"] == "rolled_back"
