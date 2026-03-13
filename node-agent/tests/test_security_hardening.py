def test_supervisor_token_scope_enforced(client):
    resp = client.post(
        "/api/v1/actions/deploy-site",
        headers={"X-Supervisor-Token": "wrong"},
        json={"account_id": "a", "site_id": "s", "domain": "example.com"},
    )
    assert resp.status_code == 401


def test_action_validation_constraints(client):
    resp = client.post(
        "/api/v1/actions/deploy-site",
        headers={"X-Supervisor-Token": "test-token"},
        json={"account_id": "", "site_id": "s", "domain": "x"},
    )
    assert resp.status_code == 422
