"""Verify the dashboard page, navigation, static assets and API separation."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture
def dashboard_client():
    """Render actual HTML without starting a PostgreSQL connection."""

    with (
        patch("main.initialize_database"),
        patch("main.get_engine"),
        patch("main.get_settings") as settings,
    ):
        settings.return_value.log_level = "INFO"

        with TestClient(app) as client:
            yield client


def test_dashboard_html(dashboard_client):
    """The public HTML shell never contains a user's calculation data."""

    response = dashboard_client.get("/dashboard")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"

    for marker in [
        "My calculations",
        'id="calculation-form"',
        'id="operand-a"',
        'id="operand-b"',
        'id="operation"',
        'id="calculation-table"',
        'id="calculation-details"',
        'id="delete-confirmation"',
        'id="dashboard-content" hidden',
        "/static/js/dashboard.js",
        "/static/css/dashboard.css",
    ]:
        assert marker in response.text


def test_dashboard_login_navigation(dashboard_client):
    """The existing login profile links directly to calculation management."""

    response = dashboard_client.get("/login")

    assert response.status_code == 200
    assert 'href="/dashboard"' in response.text
    assert "Manage calculations" in response.text


@pytest.mark.parametrize(
    "path, expected",
    [
        ("/static/js/dashboard.js", "initializeDashboard"),
        ("/static/css/dashboard.css", ".dashboard-grid"),
    ],
)
def test_dashboard_static_assets(dashboard_client, path, expected):
    response = dashboard_client.get(path)

    assert response.status_code == 200
    assert expected in response.text


def test_dashboard_does_not_change_calculation_api(dashboard_client):
    """The HTML shell and REST API remain separate."""

    paths = dashboard_client.get("/openapi.json").json()["paths"]

    assert "/dashboard" not in paths
    assert {"get", "post"} <= set(paths["/calculations"])
    assert {"get", "put", "delete"} <= set(
        paths["/calculations/{calculation_id}"]
    )
