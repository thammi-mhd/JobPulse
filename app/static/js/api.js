(function () {
  function clearSession() {
    sessionStorage.removeItem("jobpulse_access_token");
    sessionStorage.removeItem("jobpulse_refresh_token");
    window.location.replace("/login");
  }

  async function send(path, options) {
    const token = sessionStorage.getItem("jobpulse_access_token");
    const response = await fetch(path, {
      ...options,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
    });
    return response;
  }

  async function refreshSession() {
    const refreshToken = sessionStorage.getItem("jobpulse_refresh_token");
    if (!refreshToken) return false;
    const response = await fetch("/api/v1/auth/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!response.ok) return false;
    const tokens = await response.json();
    sessionStorage.setItem("jobpulse_access_token", tokens.access_token);
    if (tokens.refresh_token) {
      sessionStorage.setItem("jobpulse_refresh_token", tokens.refresh_token);
    }
    return true;
  }

  async function api(path, options = {}) {
    if (!sessionStorage.getItem("jobpulse_access_token")) {
      clearSession();
      throw new Error("Please sign in again.");
    }
    let response = await send(path, options);
    if (response.status === 401 && await refreshSession()) {
      response = await send(path, options);
    }
    if (response.status === 401) {
      clearSession();
      throw new Error("Please sign in again.");
    }
    const body = await response.json();
    if (!response.ok) {
      const detail = typeof body.detail === "string"
        ? body.detail
        : Array.isArray(body.detail)
          ? body.detail.map((item) => item.msg).join(", ")
          : `Request failed (${response.status})`;
      throw new Error(detail);
    }
    return body;
  }

  async function signOut() {
    const refreshToken = sessionStorage.getItem("jobpulse_refresh_token");
    try {
      if (refreshToken) {
        await fetch("/api/v1/auth/logout", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });
      }
    } finally {
      sessionStorage.removeItem("jobpulse_access_token");
      sessionStorage.removeItem("jobpulse_refresh_token");
      window.location.assign("/login");
    }
  }

  window.JobPulse = { api, signOut };
})();
