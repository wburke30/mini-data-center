def test_internal_token_required_for_backup_start(client):
    resp = client.post(
        "/api/v1/backups/start",
        json={"site_id": 1, "backup_type": "full", "requested_by": "ops"},
    )
    assert resp.status_code == 401


def test_monitoring_scope_token_header_name(client):
    resp = client.post(
        "/api/v1/monitoring/ingest",
        headers={"X-Node-Monitoring-Token": "wrong"},
        json={
            "node_id": 1,
            "health_state": "online",
            "heartbeat_at": "2026-10-13T01:00:00Z",
            "metrics": {
                "cpu_usage": 10,
                "memory_usage": 10,
                "disk_usage": 10,
                "sampled_at": "2026-10-13T01:00:00Z",
            },
        },
    )
    assert resp.status_code == 401


def test_metrics_validation_bounds(client):
    resp = client.post(
        "/api/v1/monitoring/ingest",
        headers={"X-Node-Monitoring-Token": "monitoring-test-token"},
        json={
            "node_id": 1,
            "health_state": "online",
            "heartbeat_at": "2026-10-13T01:00:00Z",
            "metrics": {
                "cpu_usage": 101,
                "memory_usage": 10,
                "disk_usage": 10,
                "sampled_at": "2026-10-13T01:00:00Z",
            },
        },
    )
    assert resp.status_code in {400, 422}
