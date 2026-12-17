"use strict";

// Shared client-side validation and request utilities for the two forms.
window.CalculatorAuth = Object.freeze({
    tokenKey: "calculator_access_token",

    passwordBytes(password) {
        return new TextEncoder().encode(password).length;
    },

    validEmail(field) {
        field.value = field.value.trim();
        return field.value.length > 0 &&
            field.value.length <= 255 &&
            field.validity.valid;
    },

    clearFormError(form, element) {
        element.hidden = true;
        element.textContent = "";
        for (const field of form.querySelectorAll("[aria-invalid]")) {
            field.removeAttribute("aria-invalid");
        }
    },

    showError(element, message, field = null) {
        element.textContent = message;
        element.hidden = false;
        if (field) {
            field.setAttribute("aria-invalid", "true");
            field.focus();
        }
    },

    async postJSON(path, payload) {
        return fetch(path, {
            method: "POST",
            headers: {"Content-Type": "application/json", "Accept": "application/json"},
            body: JSON.stringify(payload)
        });
    },

    async getProfile(token) {
        const response = await fetch("/users/me", {
            headers: {"Authorization": `Bearer ${token}`, "Accept": "application/json"}
        });
        if (!response.ok) {
            throw new Error("Profile verification failed");
        }
        return response.json();
    }
});
