def test_nodes_crud(client) -> None:
    create_resp = client.post(
        "/api/v1/nodes/",
        json={
            "name": "node-a",
            "hostname": "node-a.local",
            "ip_address": "10.0.0.1",
            "status": "online",
            "agent_base_url": "http://node-a:8100",
        },
    )
    assert create_resp.status_code == 201
    node_id = create_resp.json()["id"]

    list_resp = client.get("/api/v1/nodes/")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    update_resp = client.patch(f"/api/v1/nodes/{node_id}", json={"status": "maintenance"})
    assert update_resp.status_code == 200

    delete_resp = client.delete(f"/api/v1/nodes/{node_id}")
    assert delete_resp.status_code == 204


def test_accounts_alerts_incidents_crud(client) -> None:
    create_resp = client.post(
        "/api/v1/accounts/",
        json={"name": "acct-a", "contact_email": "ops@example.com", "status": "active"},
    )
    assert create_resp.status_code == 201

    alert_resp = client.post(
        "/api/v1/alerts/",
        json={
            "source": "monitoring",
            "alert_type": "high_cpu",
            "target_entity": "node",
            "target_entity_id": "1",
            "dedup_key": "high_cpu:node:1",
            "message": "Node high CPU",
            "severity": "critical",
            "status": "open",
        },
    )
    assert alert_resp.status_code == 201

    incident_resp = client.post(
        "/api/v1/incidents/",
        json={"title": "Node outage", "summary": "Node 3 became unreachable"},
    )
    assert incident_resp.status_code == 201
