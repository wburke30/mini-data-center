def test_actions_require_auth_header(client) -> None:
    response = client.post(
        "/api/v1/actions/deploy-site",
        json={"account_id": "a1", "site_id": "s1", "domain": "example.com"},
    )

    assert response.status_code == 401


def test_actions_reject_invalid_auth_token(client) -> None:
    response = client.post(
        "/api/v1/actions/deploy-site",
        headers={"X-Supervisor-Token": "wrong-token"},
        json={"account_id": "a1", "site_id": "s1", "domain": "example.com"},
    )

    assert response.status_code == 401
