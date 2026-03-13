def seed_node(client):
    resp = client.post(
        "/api/v1/nodes/",
        json={
            "name": "node-m1",
            "hostname": "node-m1.local",
            "ip_address": "10.0.1.1",
            "status": "online",
            "agent_base_url": "http://node-m1:8100",
        },
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def ingest(client, node_id, cpu=20, memory=30, disk=40, state="online"):
    return client.post(
        "/api/v1/monitoring/ingest",
        headers={"X-Node-Monitoring-Token": "monitoring-test-token"},
        json={
            "node_id": node_id,
            "health_state": state,
            "heartbeat_at": "2026-10-13T01:00:00Z",
            "metrics": {
                "cpu_usage": cpu,
                "memory_usage": memory,
                "disk_usage": disk,
                "temperature": 45.0,
                "service_health_summary": "ok",
                "sampled_at": "2026-10-13T01:00:00Z",
            },
        },
    )


def test_metric_ingestion_and_heartbeat_update(client):
    node_id = seed_node(client)
    resp = ingest(client, node_id)
    assert resp.status_code == 200
    body = resp.json()
    assert body["health_state"] == "online"
    assert body["last_heartbeat_at"] is not None

    mresp = client.get(f"/api/v1/node-metrics/nodes/{node_id}")
    assert mresp.status_code == 200
    assert len(mresp.json()) >= 3


def test_high_cpu_alert_and_dedupe(client):
    node_id = seed_node(client)
    assert ingest(client, node_id, cpu=95).status_code == 200
    assert ingest(client, node_id, cpu=96).status_code == 200

    alerts = client.get("/api/v1/alerts/").json()
    cpu_alerts = [a for a in alerts if a["alert_type"] == "high_cpu"]
    assert len(cpu_alerts) == 1


def test_alert_ack_resolve_reopen(client):
    node_id = seed_node(client)
    ingest(client, node_id, cpu=95)
    alert = [a for a in client.get("/api/v1/alerts/").json() if a["alert_type"] == "high_cpu"][0]

    ack = client.post(f"/api/v1/alerts/{alert['id']}/acknowledge")
    assert ack.status_code == 200
    assert ack.json()["status"] == "acknowledged"

    res = client.post(f"/api/v1/alerts/{alert['id']}/resolve")
    assert res.status_code == 200
    assert res.json()["status"] == "resolved"

    ingest(client, node_id, cpu=97)
    reopened = client.get(f"/api/v1/alerts/{alert['id']}")
    assert reopened.status_code == 200
    assert reopened.json()["status"] == "open"


def test_backup_failure_alert_generation(client):
    from app.services.backup_orchestrator import backup_orchestrator
    from app.services.provisioning_orchestrator import provisioning_orchestrator

    class ProvClient:
        def prepare_filesystem(self, **kwargs): return {"success": True}
        def create_database(self, **kwargs): return {"success": True}
        def deploy_site(self, **kwargs): return {"success": True}

    class BackupFail:
        def backup_site(self, **kwargs): return {"success": False, "message": "failed"}

    node_id = seed_node(client)
    provisioning_orchestrator.agent_client = ProvClient()
    job = client.post(
        "/api/v1/deployment-jobs/provision",
        headers={"X-Internal-Api-Token": "internal-test-token"},
        json={"account_name": "acct-m", "contact_email": "m@example.com", "domain": "m.example.com", "requested_by": "t"},
    ).json()

    backup_orchestrator.client = BackupFail()
    b = client.post("/api/v1/backups/start", json={"site_id": job["site_id"], "backup_type": "full", "requested_by": "t"})
    assert b.status_code == 201

    ingest(client, node_id, cpu=10)
    alerts = client.get("/api/v1/alerts/").json()
    assert any(a["alert_type"] == "backup_failure" for a in alerts)
