"""HTML page, static asset and browser-authentication API tests."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import get_db
from app.models import User
from main import app


@pytest.fixture
def web_client(jwt_settings):
    """Use real FastAPI routes with an isolated mock DB session."""

    db = MagicMock(spec=Session)
    app.dependency_overrides[get_db] = lambda: db

    try:
        with (
            patch("main.initialize_database"),
            patch("main.get_engine"),
            patch("main.get_settings") as settings,
        ):
            settings.return_value.log_level = "INFO"

            with TestClient(app) as client:
                yield client

    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.mark.parametrize(
    "path,heading,form_id,script",
    [
        ("/register", "Create your account", "register-form", "register.js"),
        ("/login", "Sign in", "login-form", "login.js"),
    ],
)
def test_html_authentication_pages(web_client, path, heading, form_id, script):
    response = web_client.get(path)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert heading in response.text
    assert f'id="{form_id}"' in response.text
    assert 'type="email"' in response.text
    assert 'type="password"' in response.text
    assert "/static/css/styles.css" in response.text
    assert f"/static/js/{script}" in response.text


@pytest.mark.parametrize(
    "path,expected",
    [
        ("/static/css/styles.css", ".auth-card"),
        ("/static/js/auth.js", "CalculatorAuth"),
        ("/static/js/register.js", "Registration successful"),
        ("/static/js/login.js", "sessionStorage"),
    ],
)
def test_authentication_static_assets(web_client, path, expected):
    response = web_client.get(path)
    assert response.status_code == 200
    assert expected in response.text


def test_authentication_openapi(web_client):
    paths = web_client.get("/openapi.json").json()["paths"]

    # GET is an HTML page, while POST is an API operation.
    assert set(paths["/register"]) == {"post"}
    assert set(paths["/login"]) == {"post"}
    assert "201" in paths["/register"]["post"]["responses"]
    assert "200" in paths["/login"]["post"]["responses"]
    assert "/users/register" in paths
    assert "/users/login" in paths


def test_email_login_database_error(web_client):
    with patch(
        "app.routes.users.authenticate_user_by_email",
        side_effect=SQLAlchemyError("private database error"),
    ):
        response = web_client.post(
            "/login",
            json={"email": "user@example.com", "password": "Password123!"},
        )

    assert response.status_code == 500
    assert response.json() == {"detail": "Unable to verify credentials"}
    assert "private database error" not in response.text


def test_email_login_missing_signing_key(web_client, jwt_settings):
    jwt_settings.jwt_secret_key = None
    user = User(
        id=42,
        username="web_user",
        email="user@example.com",
        password_hash="never-return-this",
        created_at=datetime.now(timezone.utc),
    )

    with patch("app.routes.users.authenticate_user_by_email", return_value=user):
        response = web_client.post(
            "/login",
            json={"email": "user@example.com", "password": "Password123!"},
        )

    assert response.status_code == 503
    assert response.json() == {"detail": "Authentication unavailable"}


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "password": "Password123!"},
        {"password": "Password123!"},
        {"email": "user@example.com"},
        {"email": "user@example.com", "password": ""},
        {"email": "user@example.com", "password": "x" * 73},
        {"email": "user@example.com", "password": "é" * 37},
        {"email": "user@example.com", "password": "Password123!", "id": 42},
    ],
)
def test_email_login_validation(web_client, payload):
    with patch("app.routes.users.authenticate_user_by_email") as authenticate:
        response = web_client.post("/login", json=payload)

    assert response.status_code == 422
    authenticate.assert_not_called()

    for error in response.json()["detail"]:
        assert set(error) == {"loc", "msg", "type"}


@pytest.mark.parametrize(
    "payload",
    [
        {"username": "web_user", "email": "bad-email", "password": "Password123!"},
        {"username": "web_user", "email": "user@example.com", "password": "short"},
        {"username": "web_user", "email": "user@example.com", "password": "Password123!", "confirm_password": "Password123!"},
    ],
)
def test_registration_alias_validation(web_client, payload):
    with patch("app.routes.users.create_user") as create:
        response = web_client.post("/register", json=payload)

    assert response.status_code == 422
    create.assert_not_called()
