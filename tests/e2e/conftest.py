"""Start a real FastAPI server and isolated Playwright browser sessions."""

import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener
from uuid import uuid4

import pytest
from playwright.sync_api import sync_playwright


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = PROJECT_ROOT / "test-results" / "e2e"


@pytest.fixture(scope="session")
def live_server():
    """Run Uvicorn against a disposable local or GitHub Actions database."""

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = RESULTS_DIR / "server.log"

    # Never use the application's development or production .env database.
    # GitHub Actions overrides these settings for its disposable service.
    env = {
        **os.environ,
        "APP_NAME": "FastAPI Calculator E2E Tests",
        "APP_ENV": "testing",
        "DEBUG": "false",
        "LOG_LEVEL": "INFO",
        "DB_HOST": "127.0.0.1",
        "DB_PORT": os.environ.get("E2E_DB_PORT", "5434"),
        "DB_NAME": os.environ.get("E2E_DB_NAME", "FastAPI_e2e"),
        "DB_USER": "postgres",
        "DB_PASSWORD": os.environ.get("E2E_DB_PASSWORD", "e2e_test_password"),
        "JWT_SECRET_KEY": secrets.token_hex(32),
        "JWT_EXPIRATION_MINUTES": "30",
    }

    # Pick an available loopback port instead of using the development server.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]

    base_url = f"http://127.0.0.1:{port}"
    opener = build_opener(ProxyHandler({}))

    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [
                sys.executable, "-m", "uvicorn", "main:app",
                "--host", "127.0.0.1", "--port", str(port),
            ],
            cwd=PROJECT_ROOT,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )

        try:
            deadline = time.monotonic() + 30
            ready = False

            while time.monotonic() < deadline:
                if process.poll() is not None:
                    break

                try:
                    with opener.open(
                        f"{base_url}/ready", timeout=2
                    ) as response:
                        ready = response.status == 200
                except (URLError, TimeoutError, OSError):
                    pass

                if ready and process.poll() is None:
                    break
                time.sleep(0.25)

            if not ready or process.poll() is not None:
                pytest.fail(f"FastAPI server did not become ready. See {log_path}")

            yield base_url

        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


@pytest.fixture(scope="session")
def browser():
    """Launch Chromium once and close it after the entire test session."""

    with sync_playwright() as playwright:
        browser_instance = playwright.chromium.launch(headless=True)
        try:
            yield browser_instance
        finally:
            browser_instance.close()


@pytest.fixture
def page(browser, live_server):
    """Give each test a fresh context and browser storage."""

    context = browser.new_context(
        base_url=live_server,
        viewport={"width": 1280, "height": 900},
    )

    try:
        yield context.new_page()
    finally:
        context.close()


@pytest.fixture
def account():
    """Generate new test credentials, avoiding database conflicts."""

    unique_id = uuid4().hex
    return {
        "username": f"e2e_{unique_id}",
        "email": f"e2e_{unique_id}@example.com",
        "password": "E2eTestPassword!123",
    }


@pytest.fixture(scope="session")
def screenshot_dir():
    """Store screenshots alongside the CI test artifacts."""

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    return RESULTS_DIR
