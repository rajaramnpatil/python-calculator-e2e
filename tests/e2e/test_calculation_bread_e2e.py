"""Exercise authenticated calculation BREAD through Chromium and real PostgreSQL."""

import re
from uuid import uuid4

import pytest
from playwright.sync_api import expect

from .test_authentication_e2e import fill_login, submit_registration, token_present


pytestmark = pytest.mark.e2e


def matches_response(response, method, path):
    """Match the exact endpoint and HTTP method, not unrelated assets."""
    return response.request.method == method and response.url.endswith(path)


def view_row(page, calculation_id):
    """Find a calculation by its stable database ID."""
    return page.locator(f'#calculation-rows tr[data-calculation-id="{calculation_id}"]')


def sign_in_dashboard(page, account, *, register=True):
    """Use the same browser registration and login flow as Module 13."""
    if register:
        submit_registration(page, account)

    fill_login(page, account)
    with page.expect_response(
        lambda r: matches_response(r, "POST", "/login")
    ) as login:
        page.get_by_role("button", name="Sign in", exact=True).click()

    assert login.value.status == 200
    expect(page.locator("#account-profile")).to_be_visible()
    assert token_present(page)

    page.get_by_role("link", name="Manage calculations", exact=True).click()
    expect(page).to_have_url(re.compile(r"/dashboard$"))
    expect(page.locator("#dashboard-content")).to_be_visible()
    expect(page.locator("#dashboard-username")).to_have_text(account["username"])
    # The button is enabled only after the initial browse request finishes.
    expect(page.locator("#refresh-calculations")).to_be_enabled()


@pytest.fixture
def dashboard(page, account):
    """A freshly registered account has no calculation history."""
    sign_in_dashboard(page, account)
    expect(page.locator("#empty-history")).to_be_visible()
    expect(page.locator("#history-count")).to_have_text("0 calculations")
    return page


def fill_calculation(page, a, b, operation):
    page.get_by_label("First operand", exact=True).fill(str(a))
    page.get_by_label("Second operand", exact=True).fill(str(b))
    page.get_by_label("Operation", exact=True).select_option(operation)


def add_calculation(page, a, b, operation):
    """Create through the actual form and wait for the persisted row."""
    fill_calculation(page, a, b, operation)
    with page.expect_response(
        lambda r: matches_response(r, "POST", "/calculations")
    ) as created:
        page.get_by_role("button", name="Add calculation", exact=True).click()

    assert created.value.status == 201
    record = created.value.json()
    expect(page.locator("#action-message")).to_have_text("Calculation added.")
    expect(view_row(page, record["id"])).to_be_visible()
    expect(page.locator("#refresh-calculations")).to_be_enabled()
    return record


def assert_row(page, record, expression, result):
    row = view_row(page, record["id"])
    expect(row).to_be_visible()
    expect(row.get_by_role("cell").nth(0)).to_have_text(str(record["id"]))
    expect(row.get_by_role("cell").nth(1)).to_have_text(expression)
    expect(row.get_by_role("cell").nth(2)).to_have_text(str(result))


def open_details(page, calculation_id):
    with page.expect_response(
        lambda r: matches_response(r, "GET", f"/calculations/{calculation_id}")
    ) as response:
        page.get_by_role(
            "button", name=f"View calculation {calculation_id}", exact=True
        ).click()

    assert response.value.status == 200
    expect(page.locator("#calculation-details")).to_be_visible()
    expect(page.locator("#detail-id")).to_have_text(str(calculation_id))
    return response.value.json()


def open_edit(page, calculation_id):
    with page.expect_response(
        lambda r: matches_response(r, "GET", f"/calculations/{calculation_id}")
    ) as response:
        page.get_by_role(
            "button", name=f"Edit calculation {calculation_id}", exact=True
        ).click()

    assert response.value.status == 200
    expect(page.locator("#form-title")).to_have_text(f"Edit calculation #{calculation_id}")
    expect(page.get_by_role("button", name="Save changes", exact=True)).to_be_enabled()


def browser_api(page, method, path, payload=None):
    """Call the real API from the browser without printing or extracting JWTs.

    This is used only for authorization and persistence checks, never to
    replace the UI actions that are under test.
    """
    return page.evaluate(
        """async ({method, path, payload}) => {
            const token = sessionStorage.getItem('calculator_access_token');
            const headers = {'Accept': 'application/json'};
            if (token) headers.Authorization = 'Bearer ' + token;
            const options = {method, headers, cache: 'no-store'};
            if (payload !== null) {
                headers['Content-Type'] = 'application/json';
                options.body = JSON.stringify(payload);
            }
            const response = await fetch(path, options);
            return {
                status: response.status,
                data: response.status === 204 ? null : await response.json()
            };
        }""",
        {"method": method, "path": path, "payload": payload},
    )


def test_calculation_full_bread_lifecycle(dashboard, screenshot_dir):
    """Add, browse, read, edit, reload, cancel and delete through the UI."""
    page = dashboard
    record = add_calculation(page, 20, 5, "multiply")
    calculation_id = record["id"]
    assert record["result"] == 100
    retained = add_calculation(page, 7, 3, "add")
    assert retained["id"] != calculation_id

    expect(page.locator("#history-count")).to_have_text("2 calculations")
    assert_row(page, record, "20 × 5", 100)
    assert_row(page, retained, "7 + 3", 10)
    page.screenshot(path=screenshot_dir / "calculations-add-browse.png")

    fetched = open_details(page, calculation_id)
    assert fetched == record
    expect(page.locator("#detail-a")).to_have_text("20")
    expect(page.locator("#detail-b")).to_have_text("5")
    expect(page.locator("#detail-operation")).to_have_text("Multiply")
    expect(page.locator("#detail-result")).to_have_text("100")
    expect(page.locator("#detail-created")).not_to_have_text("")
    page.screenshot(path=screenshot_dir / "calculation-read.png")

    # Cancel editing after changing form fields, without changing the database.
    open_edit(page, calculation_id)
    expect(page.locator("#operand-a")).to_have_value("20")
    expect(page.locator("#operand-b")).to_have_value("5")
    expect(page.locator("#operation")).to_have_value("multiply")
    fill_calculation(page, 99, 2, "subtract")
    page.get_by_role("button", name="Cancel edit", exact=True).click()
    expect(page.locator("#form-title")).to_have_text("Add calculation")
    assert_row(page, record, "20 × 5", 100)

    # Change the operation as well as the operands (polymorphic model update).
    open_edit(page, calculation_id)
    fill_calculation(page, 40, 2, "divide")
    with page.expect_response(
        lambda r: matches_response(r, "PUT", f"/calculations/{calculation_id}")
    ) as updated:
        page.get_by_role("button", name="Save changes", exact=True).click()

    assert updated.value.status == 200
    changed = updated.value.json()
    assert changed == {
        **record, "a": 40.0, "b": 2.0, "type": "divide", "result": 20.0
    }
    expect(page.locator("#action-message")).to_have_text("Calculation updated.")
    assert_row(page, changed, "40 ÷ 2", 20)
    page.screenshot(path=screenshot_dir / "calculation-edit.png")

    # A reload must fetch the saved results again from PostgreSQL.
    with page.expect_response(
        lambda r: matches_response(r, "GET", "/calculations")
    ) as browsed:
        page.reload()
    assert browsed.value.status == 200
    assert browsed.value.json() == [changed, retained]
    assert_row(page, changed, "40 ÷ 2", 20)
    assert_row(page, retained, "7 + 3", 10)

    delete_button = page.get_by_role(
        "button", name=f"Delete calculation {calculation_id}", exact=True
    )
    delete_button.click()
    expect(page.locator("#delete-confirmation")).to_be_visible()
    page.screenshot(path=screenshot_dir / "calculation-delete-confirmation.png")
    page.locator("#cancel-delete").click()
    expect(page.locator("#delete-confirmation")).to_be_hidden()
    assert_row(page, changed, "40 ÷ 2", 20)

    delete_button.click()
    with page.expect_response(
        lambda r: matches_response(r, "DELETE", f"/calculations/{calculation_id}")
    ) as deleted:
        page.get_by_role("button", name="Confirm delete", exact=True).click()

    assert deleted.value.status == 204
    expect(page.locator("#action-message")).to_have_text("Calculation deleted.")
    expect(view_row(page, calculation_id)).to_have_count(0)
    expect(page.locator("#history-count")).to_have_text("1 calculation")
    assert_row(page, retained, "7 + 3", 10)
    page.screenshot(path=screenshot_dir / "calculation-deleted.png")

    assert browser_api(page, "GET", f"/calculations/{calculation_id}")["status"] == 404
    assert browser_api(page, "GET", "/calculations")["data"] == [retained]


@pytest.mark.parametrize(
    "a,b,operation,expression,result",
    [
        (-2.5, 4.5, "add", "-2.5 + 4.5", 2),
        (10, 5, "subtract", "10 − 5", 5),
        (2.5, 4, "multiply", "2.5 × 4", 10),
        (5, 2, "divide", "5 ÷ 2", 2.5),
    ],
    ids=["add-negative-decimal", "subtract", "multiply-decimal", "divide-decimal"],
)
def test_calculation_supported_operations(dashboard, a, b, operation, expression, result):
    """Exercise every operation and verify the server-calculated result."""
    record = add_calculation(dashboard, a, b, operation)
    assert record["type"] == operation
    assert record["result"] == result
    assert_row(dashboard, record, expression, result)


@pytest.mark.parametrize(
    "a,b,operation,message,invalid_field",
    [
        ("", "5", "add", "Enter valid finite numbers for both operands.", "#operand-a"),
        ("10", "", "add", "Enter valid finite numbers for both operands.", "#operand-b"),
        ("10", "0", "divide", "Cannot divide by zero.", "#operand-b"),
        ("10", "5", "unsupported", "Select a valid operation.", "#operation"),
    ],
    ids=["missing-first", "missing-second", "division-by-zero", "unsupported-operation"],
)
def test_calculation_client_validation(dashboard, a, b, operation, message, invalid_field, screenshot_dir):
    """Reject invalid inputs before sending a create request."""
    page = dashboard
    if operation == "unsupported":
        # Simulate a tampered select option to exercise the JS allowlist.
        page.locator("#operation").evaluate(
            "(select) => select.add(new Option('Unsupported', 'unsupported'))"
        )

    fill_calculation(page, a, b, operation)
    posts = []
    page.on("request", lambda r: posts.append(r) if
            r.method == "POST" and r.url.endswith("/calculations") else None)
    page.get_by_role("button", name="Add calculation", exact=True).click()

    expect(page.locator("#form-error")).to_have_text(message)
    expect(page.locator(invalid_field)).to_have_attribute("aria-invalid", "true")
    expect(page.locator("#history-count")).to_have_text("0 calculations")
    assert not posts

    if operation == "divide":
        page.screenshot(path=screenshot_dir / "calculation-invalid-input.png")


def test_calculation_server_validation(dashboard, screenshot_dir):
    """Finite operands may yield an invalid result; handle actual HTTP 422."""
    page = dashboard
    original = add_calculation(page, 10, 5, "add")
    calculation_id = original["id"]
    message = "Invalid calculation. Check the operands, operation and result."

    fill_calculation(page, "1e308", "1e308", "multiply")
    with page.expect_response(
        lambda r: matches_response(r, "POST", "/calculations")
    ) as rejected:
        page.get_by_role("button", name="Add calculation", exact=True).click()

    assert rejected.value.status == 422
    expect(page.locator("#action-error")).to_have_text(message)
    expect(page.locator("#history-count")).to_have_text("1 calculation")
    page.screenshot(path=screenshot_dir / "calculation-server-error.png")

    open_edit(page, calculation_id)
    fill_calculation(page, "1e308", "1e308", "multiply")
    with page.expect_response(
        lambda r: matches_response(r, "PUT", f"/calculations/{calculation_id}")
    ) as rejected_update:
        page.get_by_role("button", name="Save changes", exact=True).click()

    assert rejected_update.value.status == 422
    expect(page.locator("#action-error")).to_have_text(message)
    assert_row(page, original, "10 + 5", 15)
    assert browser_api(page, "GET", "/calculations")["data"] == [original]


def test_calculation_missing_record_error(dashboard):
    """A stale row returns 404, displays an error and can be refreshed."""
    page = dashboard
    record = add_calculation(page, 8, 2, "divide")
    calculation_id = record["id"]
    # Simulate deletion by another authenticated client of the same account.
    assert browser_api(page, "DELETE", f"/calculations/{calculation_id}")["status"] == 204
    expect(view_row(page, calculation_id)).to_be_visible()

    with page.expect_response(
        lambda r: matches_response(r, "GET", f"/calculations/{calculation_id}")
    ) as response:
        page.get_by_role(
            "button", name=f"View calculation {calculation_id}", exact=True
        ).click()
    assert response.value.status == 404
    expect(page.locator("#action-error")).to_have_text("Calculation not found or unavailable.")
    expect(page.locator("#calculation-details")).to_be_hidden()
    page.get_by_role("button", name="Refresh", exact=True).click()
    expect(page.locator("#empty-history")).to_be_visible()


def test_calculation_unauthenticated_access(page, screenshot_dir):
    """An unauthenticated visitor sees no data; every BREAD API rejects access."""
    page.goto("/dashboard")
    expect(page.locator("#session-message")).to_have_text("Sign in to view your calculations.")
    expect(page.locator("#dashboard-content")).to_be_hidden()
    expect(page.locator("#dashboard-login")).to_be_visible()
    assert not token_present(page)

    payload = {"a": 10, "b": 5, "type": "add"}
    for method, path, data in [
        ("GET", "/calculations", None),
        ("GET", "/calculations/1", None),
        ("POST", "/calculations", payload),
        ("PUT", "/calculations/1", payload),
        ("DELETE", "/calculations/1", None),
    ]:
        assert browser_api(page, method, path, data)["status"] == 401

    page.screenshot(path=screenshot_dir / "calculation-unauthenticated.png")


def test_calculation_invalid_session(dashboard):
    """A rejected JWT removes stored credentials and previously visible data."""
    page = dashboard
    record = add_calculation(page, 10, 5, "add")
    expect(view_row(page, record["id"])).to_be_visible()
    page.evaluate("sessionStorage.setItem('calculator_access_token', 'invalid.token')")

    with page.expect_response(
        lambda r: matches_response(r, "GET", "/calculations")
    ) as rejected:
        page.get_by_role("button", name="Refresh", exact=True).click()

    assert rejected.value.status == 401
    expect(page.locator("#session-message")).to_have_text("Your session has ended. Please sign in again.")
    expect(page.locator("#dashboard-content")).to_be_hidden()
    expect(page.locator("#calculation-rows tr")).to_have_count(0)
    assert not token_present(page)


def test_calculation_dashboard_sign_out(dashboard):
    """Signing out hides the dashboard and removes the token from the tab."""
    page = dashboard
    add_calculation(page, 12, 3, "divide")
    page.get_by_role("button", name="Sign out", exact=True).click()
    expect(page.locator("#login-form")).to_be_visible()
    assert not token_present(page)

    page.goto("/dashboard")
    expect(page.locator("#session-message")).to_have_text("Sign in to view your calculations.")
    expect(page.locator("#dashboard-content")).to_be_hidden()
    assert browser_api(page, "GET", "/calculations")["status"] == 401


def test_calculation_user_ownership(dashboard, browser, live_server):
    """Distinct authenticated browser contexts cannot access each other's records."""
    owner_page = dashboard
    own = add_calculation(owner_page, 50, 2, "multiply")
    unique = uuid4().hex
    other_account = {
        "username": f"e2e_{unique}",
        "email": f"e2e_{unique}@example.com",
        "password": "E2eTestPassword!123",
    }

    other_context = browser.new_context(base_url=live_server)
    try:
        other_page = other_context.new_page()
        sign_in_dashboard(other_page, other_account)
        expect(other_page.locator("#empty-history")).to_be_visible()
        other = add_calculation(other_page, 9, 3, "divide")
        expect(other_page.locator("#history-count")).to_have_text("1 calculation")
        assert_row(other_page, other, "9 ÷ 3", 3)
        expect(view_row(other_page, own["id"])).to_have_count(0)

        # Attempt to read, overwrite or delete another user's known ID.
        path = f"/calculations/{own['id']}"
        for method, data in [
            ("GET", None),
            ("PUT", {"a": 1, "b": 1, "type": "add"}),
            ("DELETE", None),
        ]:
            response = browser_api(other_page, method, path, data)
            assert response["status"] == 404
            assert response["data"] == {"detail": "Calculation not found"}

        expect(view_row(owner_page, other["id"])).to_have_count(0)
        assert open_details(owner_page, own["id"]) == own
        expect(owner_page.locator("#detail-result")).to_have_text("100")
        assert browser_api(owner_page, "GET", "/calculations")["data"] == [own]
        assert browser_api(other_page, "GET", "/calculations")["data"] == [other]
    finally:
        other_context.close()
