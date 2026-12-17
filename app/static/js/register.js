"use strict";

const registerForm = document.getElementById("register-form");
const registerError = document.getElementById("form-error");
const registerSuccess = document.getElementById("form-success");
const registerButton = document.getElementById("submit-button");
const usernameField = document.getElementById("username");
const emailField = document.getElementById("email");
const passwordField = document.getElementById("password");
const confirmField = document.getElementById("confirm-password");
const auth = window.CalculatorAuth;

registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    auth.clearFormError(registerForm, registerError);
    registerSuccess.hidden = true;

    const username = usernameField.value.trim();
    const password = passwordField.value;

    if (username.length < 3 || username.length > 50) {
        auth.showError(registerError, "Username must be between 3 and 50 characters.", usernameField);
        return;
    }
    if (!auth.validEmail(emailField)) {
        auth.showError(registerError, "Enter a valid email address.", emailField);
        return;
    }
    if ([...password].length < 8) {
        auth.showError(registerError, "Password must be at least 8 characters.", passwordField);
        return;
    }
    if (auth.passwordBytes(password) > 72) {
        auth.showError(registerError, "Password must not exceed 72 UTF-8 bytes.", passwordField);
        return;
    }
    if (password !== confirmField.value) {
        auth.showError(registerError, "Passwords do not match.", confirmField);
        return;
    }

    registerButton.disabled = true;
    registerButton.textContent = "Creating account…";

    try {
        const response = await auth.postJSON("/register", {
            username,
            email: emailField.value,
            password
        });

        if (response.ok) {
            registerForm.reset();
            registerSuccess.textContent = "Registration successful. You can now sign in.";
            registerSuccess.hidden = false;
        } else if (response.status === 409) {
            auth.showError(registerError, "Username or email already exists.");
        } else if (response.status === 422 || response.status === 400) {
            auth.showError(registerError, "Please check your registration details.");
        } else {
            auth.showError(registerError, "Unable to register. Please try again.");
        }
    } catch {
        auth.showError(registerError, "Unable to connect. Please try again.");
    } finally {
        registerButton.disabled = false;
        registerButton.textContent = "Create account";
    }
});
