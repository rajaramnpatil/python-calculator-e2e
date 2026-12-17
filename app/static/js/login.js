"use strict";

const loginForm = document.getElementById("login-form");
const loginError = document.getElementById("form-error");
const loginButton = document.getElementById("submit-button");
const loginEmail = document.getElementById("email");
const loginPassword = document.getElementById("password");
const profilePanel = document.getElementById("account-profile");
const registrationLink = document.getElementById("register-link");
const intro = document.getElementById("login-intro");
const auth = window.CalculatorAuth;

function showProfile(profile) {
    document.getElementById("profile-username").textContent = profile.username;
    document.getElementById("profile-email").textContent = profile.email;
    loginForm.hidden = true;
    registrationLink.hidden = true;
    intro.hidden = true;
    profilePanel.hidden = false;
}

function showLoginForm() {
    // Remove all local access to the token on sign-out.
    sessionStorage.removeItem(auth.tokenKey);
    profilePanel.hidden = true;
    loginForm.hidden = false;
    registrationLink.hidden = false;
    intro.hidden = false;
    loginForm.reset();
    auth.clearFormError(loginForm, loginError);
}

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    auth.clearFormError(loginForm, loginError);

    if (!auth.validEmail(loginEmail)) {
        auth.showError(loginError, "Enter a valid email address.", loginEmail);
        return;
    }
    if (!loginPassword.value) {
        auth.showError(loginError, "Enter your password.", loginPassword);
        return;
    }
    if (auth.passwordBytes(loginPassword.value) > 72) {
        auth.showError(loginError, "Password must not exceed 72 UTF-8 bytes.", loginPassword);
        return;
    }

    loginButton.disabled = true;
    loginButton.textContent = "Signing in…";

    try {
        const response = await auth.postJSON("/login", {
            email: loginEmail.value,
            password: loginPassword.value
        });

        if (response.status === 401) {
            auth.showError(loginError, "Invalid email or password.");
            return;
        }
        if (!response.ok) {
            auth.showError(loginError, "Unable to sign in. Please check your details and try again.");
            return;
        }

        const data = await response.json();
        if (typeof data.access_token !== "string" || !data.access_token ||
            data.token_type !== "bearer") {
            throw new Error("Invalid login response");
        }

        // Prove the token works with an authenticated API request.
        const profile = await auth.getProfile(data.access_token);
        sessionStorage.setItem(auth.tokenKey, data.access_token);
        loginForm.reset();
        showProfile(profile);
    } catch {
        auth.showError(loginError, "Unable to sign in. Please try again.");
    } finally {
        loginButton.disabled = false;
        loginButton.textContent = "Sign in";
    }
});

document.getElementById("logout-button").addEventListener("click", showLoginForm);

// Restore a still-valid session on a same-tab page reload.
(async () => {
    try {
        const token = sessionStorage.getItem(auth.tokenKey);
        if (token) {
            showProfile(await auth.getProfile(token));
        }
    } catch {
        showLoginForm();
        auth.showError(loginError, "Your session has ended. Please sign in again.");
    }
})();
