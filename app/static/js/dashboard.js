"use strict";

const auth = window.CalculatorAuth;
const byId = (id) => document.getElementById(id);
const form = byId("calculation-form");
const formError = byId("form-error");
const operandA = byId("operand-a");
const operandB = byId("operand-b");
const operation = byId("operation");
const rows = byId("calculation-rows");
const operations = Object.freeze({
    add: { label: "Add", symbol: "+" },
    subtract: { label: "Subtract", symbol: "−" },
    multiply: { label: "Multiply", symbol: "×" },
    divide: { label: "Divide", symbol: "÷" }
});

let editingId = null;
let pendingDeleteId = null;
let busy = false;

class ApiError extends Error {
    constructor(status) {
        super("Calculation request failed");
        this.status = status;
    }
}

async function api(path, method = "GET", payload) {
    const token = sessionStorage.getItem(auth.tokenKey);
    if (!token) {
        throw new ApiError(401);
    }

    const headers = {"Authorization": `Bearer ${token}`, "Accept": "application/json"};
    const options = {method, headers, cache: "no-store"};
    if (payload !== undefined) {
        headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(payload);
    }

    const response = await fetch(path, options);
    if (!response.ok) {
        throw new ApiError(response.status);
    }
    return response.status === 204 ? null : response.json();
}

function messageFor(error) {
    switch (error.status) {
        case 403:
        case 404:
            return "Calculation not found or unavailable.";
        case 400:
        case 422:
            return "Invalid calculation. Check the operands, operation and result.";
        case 503:
            return "The service is temporarily unavailable. Please try again.";
        default:
            return "Unable to complete the request. Please try again.";
    }
}

function clearNotices() {
    for (const id of ["action-message", "action-error"]) {
        byId(id).hidden = true;
        byId(id).textContent = "";
    }
    auth.clearFormError(form, formError);
}

function showNotice(id, message) {
    byId(id).textContent = message;
    byId(id).hidden = false;
}

function resetForm() {
    editingId = null;
    form.reset();
    auth.clearFormError(form, formError);
    byId("form-title").textContent = "Add calculation";
    byId("save-calculation").textContent = "Add calculation";
    byId("cancel-edit").hidden = true;
}

function dismissDelete() {
    pendingDeleteId = null;
    byId("delete-confirmation").hidden = true;
    byId("delete-message").textContent = "";
}

function hideDetails() {
    byId("calculation-details").hidden = true;
    for (const id of ["detail-id", "detail-a", "detail-b", "detail-operation", "detail-result", "detail-created"]) {
        byId(id).textContent = "";
    }
}

function showAuthMessage(message) {
    byId("dashboard-content").hidden = true;
    byId("dashboard-account").hidden = true;
    byId("dashboard-username").textContent = "";
    byId("dashboard-auth").hidden = false;
    byId("session-message").textContent = message;
    byId("dashboard-login").hidden = false;
    rows.replaceChildren();
    byId("calculation-table").hidden = true;
    byId("history-count").textContent = "";
    resetForm();
    dismissDelete();
    hideDetails();
    clearNotices();
}

function endSession(message) {
    sessionStorage.removeItem(auth.tokenKey);
    showAuthMessage(message);
}

function setBusy(value) {
    busy = value;
    for (const element of document.querySelectorAll("[data-action]")) {
        element.disabled = value;
    }
    for (const field of [operandA, operandB, operation]) {
        field.disabled = value;
    }
}

async function runAction(action, errorTarget = "action-error") {
    if (busy) {
        return;
    }
    clearNotices();
    setBusy(true);
    try {
        await action();
    } catch (error) {
        if (error.status === 401) {
            endSession("Your session has ended. Please sign in again.");
        } else {
            showNotice(errorTarget, messageFor(error));
        }
    } finally {
        setBusy(false);
    }
}

function validPayload() {
    auth.clearFormError(form, formError);
    const fields = [operandA, operandB];

    for (const field of fields) {
        if (!field.value.trim() || !Number.isFinite(field.valueAsNumber) || !field.validity.valid) {
            auth.showError(formError, "Enter valid finite numbers for both operands.", field);
            return null;
        }
    }

    if (!Object.hasOwn(operations, operation.value)) {
        auth.showError(formError, "Select a valid operation.", operation);
        return null;
    }

    if (operation.value === "divide" && operandB.valueAsNumber === 0) {
        auth.showError(formError, "Cannot divide by zero.", operandB);
        return null;
    }

    return {a: operandA.valueAsNumber, b: operandB.valueAsNumber, type: operation.value};
}

function appendCell(row, value) {
    const cell = document.createElement("td");
    cell.textContent = String(value);
    row.append(cell);
    return cell;
}

function actionButton(id, label, callback) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = label === "Delete" ? "text-button delete-button" : "text-button";
    button.textContent = label;
    button.setAttribute("aria-label", `${label} calculation ${id}`);
    button.dataset.action = "";
    button.disabled = busy;
    button.addEventListener("click", callback);
    return button;
}

function renderHistory(calculations) {
    rows.replaceChildren();

    for (const calculation of calculations) {
        const row = document.createElement("tr");
        row.dataset.calculationId = calculation.id;
        const symbol = operations[calculation.type]?.symbol ?? calculation.type;
        appendCell(row, calculation.id);
        appendCell(row, `${calculation.a} ${symbol} ${calculation.b}`);
        appendCell(row, calculation.result);
        const actions = appendCell(row, "");
        const group = document.createElement("div");
        group.className = "row-actions";
        group.append(
            actionButton(calculation.id, "View", () => viewCalculation(calculation.id)),
            actionButton(calculation.id, "Edit", () => editCalculation(calculation.id)),
            actionButton(calculation.id, "Delete", () => requestDelete(calculation.id))
        );
        actions.append(group);
        rows.append(row);
    }

    byId("history-count").textContent = `${calculations.length} calculation${calculations.length === 1 ? "" : "s"}`;
    byId("empty-history").hidden = calculations.length !== 0;
    byId("calculation-table").hidden = calculations.length === 0;
}

async function loadHistory() {
    const calculations = await api("/calculations");
    renderHistory(calculations);
}

function showDetails(calculation) {
    const details = {
        "detail-id": calculation.id,
        "detail-a": calculation.a,
        "detail-b": calculation.b,
        "detail-operation": operations[calculation.type]?.label ?? calculation.type,
        "detail-result": calculation.result,
        "detail-created": new Date(calculation.created_at).toLocaleString()
    };
    for (const [id, value] of Object.entries(details)) {
        byId(id).textContent = String(value);
    }
    byId("calculation-details").hidden = false;
}

function viewCalculation(id) {
    runAction(async () => {
        dismissDelete();
        hideDetails();
        const calculation = await api(`/calculations/${id}`);
        showDetails(calculation);
    });
}

function editCalculation(id) {
    runAction(async () => {
        dismissDelete();
        hideDetails();
        const calculation = await api(`/calculations/${id}`);
        editingId = calculation.id;
        operandA.value = calculation.a;
        operandB.value = calculation.b;
        operation.value = calculation.type;
        byId("form-title").textContent = `Edit calculation #${editingId}`;
        byId("save-calculation").textContent = "Save changes";
        byId("cancel-edit").hidden = false;
    }).then(() => {
        if (editingId === id) {
            operandA.focus();
        }
    });
}

function requestDelete(id) {
    if (busy) {
        return;
    }
    clearNotices();
    pendingDeleteId = id;
    byId("delete-message").textContent = `Calculation #${id} will be permanently removed.`;
    byId("delete-confirmation").hidden = false;
    byId("cancel-delete").focus();
}

form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (busy) {
        return;
    }
    clearNotices();
    const payload = validPayload();
    if (!payload) {
        return;
    }

    runAction(async () => {
        const id = editingId;
        const path = id === null ? "/calculations" : `/calculations/${id}`;
        // The API calculates the result and derives ownership from the JWT.
        await api(path, id === null ? "POST" : "PUT", payload);
        resetForm();
        hideDetails();
        dismissDelete();
        showNotice("action-message", id === null ? "Calculation added." : "Calculation updated.");
        await loadHistory();
    });
});

byId("confirm-delete").addEventListener("click", () => {
    if (busy || pendingDeleteId === null) {
        return;
    }
    runAction(async () => {
        const id = pendingDeleteId;
        await api(`/calculations/${id}`, "DELETE");
        if (editingId === id) {
            resetForm();
        }
        hideDetails();
        dismissDelete();
        showNotice("action-message", "Calculation deleted.");
        await loadHistory();
    });
});

byId("cancel-delete").addEventListener("click", dismissDelete);
byId("cancel-edit").addEventListener("click", resetForm);
byId("close-details").addEventListener("click", hideDetails);
byId("refresh-calculations").addEventListener("click", () => runAction(loadHistory));
byId("dashboard-logout").addEventListener("click", () => {
    endSession("Sign in to view your calculations.");
    window.location.assign("/login");
});

async function initializeDashboard() {
    try {
        if (!sessionStorage.getItem(auth.tokenKey)) {
            showAuthMessage("Sign in to view your calculations.");
            return;
        }

        const profile = await api("/users/me");
        byId("dashboard-username").textContent = profile.username;
        byId("dashboard-auth").hidden = true;
        byId("dashboard-content").hidden = false;
        byId("dashboard-account").hidden = false;
        await runAction(loadHistory);
    } catch (error) {
        if (error.status === 401) {
            endSession("Your session has ended. Please sign in again.");
        } else {
            showAuthMessage("Unable to verify your session. Please sign in again.");
        }
    }
}

initializeDashboard();
