"""Exercise registration and login through a real Chromium browser."""

import pytest
from playwright.sync_api import expect


pytestmark = pytest.mark.e2e
TOKEN_KEY = "calculator_access_token"


def fill_registration(page, account, *, confirmation=None):
    """Fill the registration form as a user would."""

    page.goto("/register")
    expect(page.get_by_role("heading", name="Create your account")).to_be_visible()
    page.get_by_label("Username", exact=True).fill(account["username"])
    page.get_by_label("Email address", exact=True).fill(account["email"])
    page.get_by_label("Password", exact=True).fill(account["password"])
    page.get_by_label("Confirm password", exact=True).fill(
        account["password"] if confirmation is None else confirmation
    )


def submit_registration(page, account):
    """Register a real test account through the browser."""

    fill_registration(page, account)
    with page.expect_response(
        lambda response: response.url.endswith("/register")
        and response.request.method == "POST"
    ) as response:
        page.get_by_role("button", name="Create account", exact=True).click()

    assert response.value.status == 201
    expect(page.get_by_role("status")).to_have_text(
        "Registration successful. You can now sign in."
    )


def fill_login(page, account, *, password=None):
    """Enter login credentials through the browser."""

    page.goto("/login")
    expect(page.get_by_role("heading", name="Sign in", exact=True)).to_be_visible()
    page.get_by_label("Email address", exact=True).fill(account["email"])
    page.get_by_label("Password", exact=True).fill(
        account["password"] if password is None else password
    )


def token_present(page):
    """Check browser storage without logging the JWT itself."""

    return page.evaluate(
        "(key) => Boolean(sessionStorage.getItem(key))", TOKEN_KEY
    )


def test_register_valid_account(page, account, screenshot_dir):
    """Valid registration returns 201 and displays success."""

    submit_registration(page, account)
    page.screenshot(path=screenshot_dir / "registration-success.png")


@pytest.mark.parametrize(
    "field, value, confirmation, message",
    [
        ("password", "short", "short", "Password must be at least 8 characters."),
        ("email", "invalid-email", None, "Enter a valid email address."),
        ("password", "E2eTestPassword!123", "different-password", "Passwords do not match."),
    ],
    ids=["short-password", "invalid-email", "password-mismatch"],
)
def test_register_client_validation(
    page, account, field, value, confirmation, message
):
    """Invalid data produces a browser error before any API submission."""

    account[field] = value
    fill_registration(page, account, confirmation=confirmation)
    registration_posts = []
    page.on(
        "request",
        lambda request: registration_posts.append(request)
        if request.method == "POST" and request.url.endswith("/register")
        else None,
    )

    page.get_by_role("button", name="Create account", exact=True).click()

    expect(page.get_by_role("alert")).to_have_text(message)
    expect(page.locator("#form-success")).to_be_hidden()
    assert not registration_posts


def test_register_duplicate_account(page, account):
    """A duplicate is rejected by PostgreSQL-backed registration."""

    submit_registration(page, account)
    fill_registration(page, account)

    with page.expect_response(
        lambda response: response.url.endswith("/register")
        and response.request.method == "POST"
    ) as response:
        page.get_by_role("button", name="Create account", exact=True).click()

    assert response.value.status == 409
    expect(page.get_by_role("alert")).to_have_text(
        "Username or email already exists."
    )


def test_login_valid_account_and_session(page, account, screenshot_dir):
    """Login obtains a JWT, loads the protected profile and supports sign-out."""

    submit_registration(page, account)
    fill_login(page, account)

    with page.expect_response(
        lambda response: response.url.endswith("/users/me")
        and response.request.method == "GET"
    ) as profile_response, page.expect_response(
        lambda response: response.url.endswith("/login")
        and response.request.method == "POST"
    ) as login_response:
        page.get_by_role("button", name="Sign in", exact=True).click()

    assert login_response.value.status == 200
    assert profile_response.value.status == 200

    expect(page.get_by_role("status")).to_have_text("Login successful.")
    expect(page.locator("#profile-username")).to_have_text(account["username"])
    expect(page.locator("#profile-email")).to_have_text(account["email"])
    expect(page.locator("#login-form")).to_be_hidden()
    assert token_present(page)

    page.screenshot(path=screenshot_dir / "login-success.png")

    # Reload verifies that the stored token restores the authenticated profile.
    with page.expect_response(
        lambda response: response.url.endswith("/users/me")
        and response.request.method == "GET"
    ) as restored_profile:
        page.reload()

    assert restored_profile.value.status == 200
    expect(page.get_by_role("status")).to_have_text("Login successful.")
    assert token_present(page)

    page.get_by_role("button", name="Sign out", exact=True).click()
    expect(page.locator("#login-form")).to_be_visible()
    expect(page.locator("#account-profile")).to_be_hidden()
    assert not token_present(page)


def test_login_wrong_password(page, account, screenshot_dir):
    """Incorrect credentials return 401 and display an error, not a token."""

    submit_registration(page, account)
    fill_login(page, account, password="incorrect-password")

    with page.expect_response(
        lambda response: response.url.endswith("/login")
        and response.request.method == "POST"
    ) as response:
        page.get_by_role("button", name="Sign in", exact=True).click()

    assert response.value.status == 401
    expect(page.get_by_role("alert")).to_have_text("Invalid email or password.")
    expect(page.locator("#account-profile")).to_be_hidden()
    assert not token_present(page)
    page.screenshot(path=screenshot_dir / "login-invalid-credentials.png")


def test_login_empty_password(page, account):
    """An empty password is rejected by client-side validation."""

    fill_login(page, account, password="")
    login_posts = []
    page.on(
        "request",
        lambda request: login_posts.append(request)
        if request.method == "POST" and request.url.endswith("/login")
        else None,
    )

    page.get_by_role("button", name="Sign in", exact=True).click()

    expect(page.get_by_role("alert")).to_have_text("Enter your password.")
    assert not login_posts
    assert not token_present(page)
