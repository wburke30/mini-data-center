def test_healthcheck(client) -> None:
    response = client.get("/api/v1/healthz")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["node_id"] == "node-test"
