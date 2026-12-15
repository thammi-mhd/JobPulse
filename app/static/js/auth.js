function showMessage(element, message, isError = false) {
  element.textContent = message;
  element.classList.toggle("error", isError);
}

async function responseMessage(response) {
  const body = await response.json().catch(() => ({}));
  if (typeof body.detail === "string") return body.detail;
  if (Array.isArray(body.detail)) return body.detail.map((item) => item.msg).join(", ");
  return `Request failed (${response.status})`;
}

async function saveSession(form, messageElement, endpoint) {
  const formData = new FormData(form);
  const response = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(Object.fromEntries(formData)),
  });
  if (!response.ok) {
    showMessage(messageElement, await responseMessage(response), true);
    return false;
  }
  const tokens = await response.json();
  sessionStorage.setItem("jobpulse_access_token", tokens.access_token);
  if (tokens.refresh_token) {
    sessionStorage.setItem("jobpulse_refresh_token", tokens.refresh_token);
  }
  return true;
}

async function routeAfterLogin(messageElement) {
  try {
    const response = await fetch("/api/v1/preferences", {
      headers: {
        Authorization: `Bearer ${sessionStorage.getItem("jobpulse_access_token")}`,
      },
    });
    const body = await response.json();
    if (!response.ok) {
      throw new Error(typeof body.detail === "string" ? body.detail : "Could not load your profile.");
    }
    window.location.assign(body.onboarding_completed ? "/dashboard" : "/onboarding");
  } catch (error) {
    showMessage(messageElement, error.message, true);
  }
}

const signupForm = document.querySelector("#signup-form");
if (signupForm) {
  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = document.querySelector("#signup-message");
    const formData = new FormData(signupForm);
    const response = await fetch("/api/v1/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.fromEntries(formData)),
    });
    if (!response.ok) {
      showMessage(message, await responseMessage(response), true);
      return;
    }
    if (await saveSession(signupForm, message, "/api/v1/auth/login")) {
      window.location.assign("/onboarding");
    } else {
      const signInError = message.textContent;
      showMessage(
        message,
        `Account created, but sign-in failed: ${signInError}. Start Redis if the rate limiter is unavailable, then sign in.`,
        true,
      );
    }
  });
}

const loginForm = document.querySelector("#login-form");
if (loginForm) {
  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = document.querySelector("#login-message");
    if (await saveSession(loginForm, message, "/api/v1/auth/login")) {
      await routeAfterLogin(message);
    }
  });
}
