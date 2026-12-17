"""Email registration/login API integration tests using real PostgreSQL."""

from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth import get_db, verify_password
from app.models import User
from main import app


pytestmark = pytest.mark.postgres


@pytest.fixture
def web_postgres_client(postgres_session, jwt_settings):
    app.dependency_overrides[get_db] = lambda: postgres_session

    try:
        with patch("main.initialize_database"), patch("main.get_engine"):
            with TestClient(app) as client:
                yield client

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_web_register_and_login(
    web_postgres_client, postgres_user_data, postgres_session
):
    registration = {
        "username": postgres_user_data.username,
        "email": str(postgres_user_data.email),
        "password": postgres_user_data.password.get_secret_value(),
    }
    response = web_postgres_client.post("/register", json=registration)

    assert response.status_code == 201
    profile = response.json()
    assert set(profile) == {"id", "username", "email", "created_at"}

    postgres_session.expunge_all()
    stored = postgres_session.get(User, profile["id"])

    assert stored is not None
    assert stored.password_hash != registration["password"]
    assert verify_password(registration["password"], stored.password_hash)

    login = web_postgres_client.post(
        "/login",
        json={"email": registration["email"], "password": registration["password"]},
    )

    assert login.status_code == 200
    assert login.headers["cache-control"] == "no-store"
    assert login.json()["token_type"] == "bearer"
    assert login.json()["user"] == profile
    assert stored.password_hash not in login.text

    access = web_postgres_client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )

    assert access.status_code == 200
    assert access.json() == profile

    # Original username-based login must continue to work.
    legacy = web_postgres_client.post(
        "/users/login",
        json={"username": registration["username"], "password": registration["password"]},
    )
    assert legacy.status_code == 200
    assert legacy.json()["user"] == profile


@pytest.mark.parametrize("unknown_email", [False, True])
def test_web_invalid_credentials(web_postgres_client, postgres_user, unknown_email):
    email = (
        f"unknown_{uuid4().hex}@example.com"
        if unknown_email else postgres_user.email
    )

    response = web_postgres_client.post(
        "/login", json={"email": email, "password": "WrongPassword123!"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password"}


@pytest.mark.parametrize("duplicate_field", ["username", "email"])
def test_web_duplicate_registration(
    web_postgres_client, postgres_user, postgres_user_data, duplicate_field
):
    unique = uuid4().hex
    registration = {
        "username": f"test_{unique}",
        "email": f"test_{unique}@example.com",
        "password": postgres_user_data.password.get_secret_value(),
    }
    registration[duplicate_field] = getattr(postgres_user, duplicate_field)

    response = web_postgres_client.post("/register", json=registration)

    assert response.status_code == 409
