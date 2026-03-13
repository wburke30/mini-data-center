from app.services.provisioning_orchestrator import provisioning_orchestrator


class SuccessfulAgentClient:
    def prepare_filesystem(self, **kwargs):  # noqa: ANN003
        return {"success": True, "action": "deploy_site"}

    def create_database(self, **kwargs):  # noqa: ANN003
        return {"success": True, "action": "create_database"}

    def deploy_site(self, **kwargs):  # noqa: ANN003
        return {"success": True, "action": "deploy_site"}


class FailingAgentClient(SuccessfulAgentClient):
    def create_database(self, **kwargs):  # noqa: ANN003
        return {"success": False, "action": "create_database", "message": "db error"}


def seed_node(client) -> None:
    resp = client.post(
        "/api/v1/nodes/",
        json={
            "name": "node-1",
            "hostname": "node-1.local",
            "ip_address": "10.0.0.11",
            "status": "online",
            "agent_base_url": "http://node-agent:8100",
        },
    )
    assert resp.status_code == 201


def test_happy_path_provisioning(client) -> None:
    seed_node(client)
    provisioning_orchestrator.agent_client = SuccessfulAgentClient()

    resp = client.post(
        "/api/v1/deployment-jobs/provision",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "account_name": "acct-1",
            "contact_email": "ops@example.com",
            "domain": "example.com",
            "requested_by": "tester",
        },
    )
    assert resp.status_code == 201
    job = resp.json()
    assert job["status"] == "completed"

    detail = client.get(f"/api/v1/deployment-jobs/{job['id']}").json()
    assert len(detail["steps"]) == 11
    assert all(step["status"] == "succeeded" for step in detail["steps"])


def test_failed_step_and_retry(client) -> None:
    seed_node(client)
    provisioning_orchestrator.agent_client = FailingAgentClient()

    resp = client.post(
        "/api/v1/deployment-jobs/provision",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "account_name": "acct-2",
            "contact_email": "ops2@example.com",
            "domain": "example2.com",
            "requested_by": "tester",
        },
    )
    assert resp.status_code == 201
    job = resp.json()
    assert job["status"] == "failed"
    assert job["current_step"] == "create_database"

    detail = client.get(f"/api/v1/deployment-jobs/{job['id']}").json()
    failed = [s for s in detail["steps"] if s["status"] == "failed"]
    assert len(failed) == 1
    assert failed[0]["step_name"] == "create_database"

    provisioning_orchestrator.agent_client = SuccessfulAgentClient()
    retry = client.post(
        f"/api/v1/deployment-jobs/{job['id']}/retry",
        json={"requested_by": "tester-retry"},
    )
    assert retry.status_code == 200
    assert retry.json()["status"] == "completed"


def test_node_assignment_deterministic(client) -> None:
    first = client.post(
        "/api/v1/nodes/",
        json={
            "name": "node-a",
            "hostname": "node-a.local",
            "ip_address": "10.0.0.21",
            "status": "online",
            "agent_base_url": "http://node-a:8100",
        },
    )
    second = client.post(
        "/api/v1/nodes/",
        json={
            "name": "node-b",
            "hostname": "node-b.local",
            "ip_address": "10.0.0.22",
            "status": "online",
            "agent_base_url": "http://node-b:8100",
        },
    )
    assert first.status_code == 201
    assert second.status_code == 201

    provisioning_orchestrator.agent_client = SuccessfulAgentClient()
    resp = client.post(
        "/api/v1/deployment-jobs/provision",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={
            "account_name": "acct-3",
            "contact_email": "ops3@example.com",
            "domain": "example3.com",
            "requested_by": "tester",
        },
    )
    assert resp.status_code == 201
    detail = client.get(f"/api/v1/deployment-jobs/{resp.json()['id']}").json()

    site_id = detail["site_id"]
    sites = client.get("/api/v1/sites/").json()
    site = [s for s in sites if s["id"] == site_id][0]
    assert site["node_id"] == 1
