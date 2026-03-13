from app.services.backup_orchestrator import backup_orchestrator
from app.services.disaster_recovery_orchestrator import disaster_recovery_orchestrator
from app.services.provisioning_orchestrator import provisioning_orchestrator


class ProvisioningClient:
    def prepare_filesystem(self, **kwargs):
        return {"success": True}

    def create_database(self, **kwargs):
        return {"success": True}

    def deploy_site(self, **kwargs):
        return {"success": True}


class BackupClientVerified:
    def backup_site(self, **kwargs):
        return {
            "success": True,
            "backup_id": "verified-1",
            "checksum": "abc123",
            "storage_path": "nas://mini-dc-backups/site-1/verified-1.tar.zst",
            "size_bytes": 500,
            "external_reference_id": "ext-verified-1",
        }


class RestoreClientOK:
    def restore_site(self, **kwargs):
        return {"success": True}


class RestoreClientFail:
    def restore_site(self, **kwargs):
        return {"success": False, "message": "restore failed"}


def _seed_site_with_verified_backup(client):
    client.post(
        "/api/v1/nodes/",
        json={
            "name": "node-source",
            "hostname": "source.local",
            "ip_address": "10.2.0.1",
            "status": "online",
            "agent_base_url": "http://source:8100",
        },
    )
    client.post(
        "/api/v1/nodes/",
        json={
            "name": "node-target",
            "hostname": "target.local",
            "ip_address": "10.2.0.2",
            "status": "online",
            "agent_base_url": "http://target:8100",
        },
    )

    provisioning_orchestrator.agent_client = ProvisioningClient()
    provision = client.post(
        "/api/v1/deployment-jobs/provision",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "account_name": "acct-dr",
            "contact_email": "dr@example.com",
            "domain": "dr.example.com",
            "requested_by": "ops",
        },
    ).json()

    backup_orchestrator.client = BackupClientVerified()
    backup = client.post(
        "/api/v1/backups/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"site_id": provision["site_id"], "backup_type": "full", "requested_by": "ops"},
    ).json()
    verify = client.post(
        f"/api/v1/backups/{backup['id']}/verify",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"verification_message": "ok"},
    ).json()
    return provision["site_id"], verify["id"]


def test_happy_path_same_node_restore(client):
    site_id, backup_id = _seed_site_with_verified_backup(client)
    disaster_recovery_orchestrator.node_client = RestoreClientOK()

    resp = client.post(
        "/api/v1/disaster-recovery-jobs/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "scenario": "site_restore",
            "site_id": site_id,
            "backup_id": backup_id,
            "requested_by": "ops",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "completed"
    assert body["routing_switch_state"] == "pending"


def test_alternate_node_when_source_unavailable(client):
    site_id, backup_id = _seed_site_with_verified_backup(client)
    nodes = client.get("/api/v1/nodes/").json()
    source_id = min(n["id"] for n in nodes)
    client.patch(f"/api/v1/nodes/{source_id}", json={"status": "offline"})
    disaster_recovery_orchestrator.node_client = RestoreClientOK()

    resp = client.post(
        "/api/v1/disaster-recovery-jobs/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "scenario": "site_restore",
            "site_id": site_id,
            "backup_id": backup_id,
            "requested_by": "ops",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["source_node_id"] != body["target_node_id"]


def test_verified_backup_precondition_enforced(client):
    site_id, backup_id = _seed_site_with_verified_backup(client)
    disaster_recovery_orchestrator.node_client = RestoreClientOK()

    client.post(
        f"/api/v1/backups/{backup_id}/verify",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"verification_message": ""},
    )

    # create unverified backup
    backup_orchestrator.client = type("B", (), {"backup_site": lambda self, **kwargs: {"success": False, "message": "nope"}})()
    bad = client.post(
        "/api/v1/backups/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"site_id": site_id, "backup_type": "full", "requested_by": "ops"},
    ).json()

    resp = client.post(
        "/api/v1/disaster-recovery-jobs/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "scenario": "site_restore",
            "site_id": site_id,
            "backup_id": bad["id"],
            "requested_by": "ops",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "failed"


def test_failed_restore_and_retry_resume(client):
    site_id, backup_id = _seed_site_with_verified_backup(client)
    disaster_recovery_orchestrator.node_client = RestoreClientFail()

    failed = client.post(
        "/api/v1/disaster-recovery-jobs/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "scenario": "site_restore_alternate_node",
            "site_id": site_id,
            "backup_id": backup_id,
            "requested_by": "ops",
        },
    ).json()
    assert failed["status"] == "failed"

    disaster_recovery_orchestrator.node_client = RestoreClientOK()
    retried = client.post(
        f"/api/v1/disaster-recovery-jobs/{failed['id']}/retry",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"requested_by": "ops2"},
    )
    assert retried.status_code == 200
    assert retried.json()["status"] == "completed"


def test_metadata_consistency_after_partial_failure(client):
    site_id, backup_id = _seed_site_with_verified_backup(client)
    disaster_recovery_orchestrator.node_client = RestoreClientFail()

    failed = client.post(
        "/api/v1/disaster-recovery-jobs/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "scenario": "node_failure_recovery",
            "site_id": site_id,
            "backup_id": backup_id,
            "requested_by": "ops",
        },
    ).json()
    site = [s for s in client.get("/api/v1/sites/").json() if s["id"] == site_id][0]
    assert site["node_id"] == failed["source_node_id"]


def test_runbook_only_scenario_representation(client):
    scenarios = client.get("/api/v1/disaster-recovery-jobs/scenarios").json()
    assert any(s["scenario"] == "supervisor_failure_runbook" for s in scenarios)
    assert any(s["scenario"] == "nas_failure_runbook" for s in scenarios)

    started = client.post(
        "/api/v1/disaster-recovery-jobs/start",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"scenario": "nas_failure_runbook", "requested_by": "ops", "operator_notes": "NAS degraded"},
    )
    assert started.status_code == 201
    body = started.json()
    assert body["status"] == "completed"
    assert body["routing_switch_state"] == "not_applicable"
