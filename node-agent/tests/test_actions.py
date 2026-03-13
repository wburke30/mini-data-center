def test_deploy_site_action(client) -> None:
    response = client.post(
        "/api/v1/actions/deploy-site",
        headers={"X-Supervisor-Token": "test-token"},
        json={"account_id": "acct-1", "site_id": "site-1", "domain": "example.com"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["action"] == "deploy_site"
    assert body["node_id"] == "node-test"
    assert body["deployment_id"] == "dep-site-1"


def test_backup_contract_contains_metadata(client) -> None:
    response = client.post(
        "/api/v1/actions/backup-site",
        headers={"X-Supervisor-Token": "test-token"},
        json={"site_id": "site-1", "backup_type": "full", "nas_path_hint": "nas://backup-nas"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["action"] == "backup_site"
    assert body["backup_id"]
    assert body["checksum"]
    assert body["storage_path"].startswith("nas://backup-nas/")
    assert body["size_bytes"] > 0


def test_all_required_actions_available(client) -> None:
    headers = {"X-Supervisor-Token": "test-token"}

    cases = [
        ("/api/v1/actions/remove-site", {"site_id": "site-1", "remove_data": False}, "remove_site"),
        (
            "/api/v1/actions/create-database",
            {"site_id": "site-1", "database_name": "appdb", "database_user": "appuser"},
            "create_database",
        ),
        (
            "/api/v1/actions/restore-site",
            {"site_id": "site-1", "backup_reference": "bkp-1"},
            "restore_site",
        ),
        ("/api/v1/actions/issue-ssl", {"site_id": "site-1", "domain": "example.com"}, "issue_ssl"),
        (
            "/api/v1/actions/renew-ssl",
            {"site_id": "site-1", "certificate_reference": "cert-1"},
            "renew_ssl",
        ),
        ("/api/v1/actions/report-health", {"include_services": True}, "report_health"),
        ("/api/v1/actions/report-metrics", {"include_system_metrics": True}, "report_metrics"),
    ]

    for path, payload, action_name in cases:
        response = client.post(path, headers=headers, json=payload)
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert body["action"] == action_name
        assert body["node_id"] == "node-test"


def test_report_contract_includes_data_payload(client) -> None:
    headers = {"X-Supervisor-Token": "test-token"}
    hr = client.post("/api/v1/actions/report-health", headers=headers, json={"include_services": True})
    assert hr.status_code == 200
    assert hr.json()["data"]["health_state"] == "online"

    mr = client.post("/api/v1/actions/report-metrics", headers=headers, json={"include_system_metrics": True})
    assert mr.status_code == 200
    assert "cpu_usage" in mr.json()["data"]
