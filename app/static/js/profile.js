const profileForm = document.querySelector("#profile-form");
const profileMessage = document.querySelector("#profile-message");
let currentUser;

async function loadProfile() {
  try {
    const [user, profile] = await Promise.all([
      JobPulse.api("/api/v1/users/me"),
      JobPulse.api("/api/v1/profile"),
    ]);
    currentUser = user;
    document.querySelector("#username").value = user.username;
    document.querySelector("#account-email").value = user.email;
    document.querySelector("#headline").value = profile.headline ?? "";
    document.querySelector("#profile-location").value = profile.location ?? "";
    document.querySelector("#years-experience").value = profile.years_experience ?? "";
    document.querySelector("#profile-website").value = profile.website ?? "";
    document.querySelector("#summary").value = profile.summary ?? "";
  } catch (error) {
    profileMessage.textContent = error.message;
    profileMessage.classList.add("error");
  }
}

profileForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const submit = profileForm.querySelector('button[type="submit"]');
  submit.disabled = true;
  profileMessage.textContent = "Saving your profile…";
  profileMessage.classList.remove("error");
  try {
    const username = document.querySelector("#username").value.trim();
    if (username !== currentUser.username) {
      await JobPulse.api(`/api/v1/users/${currentUser.id}/username`, {
        method: "PATCH",
        body: JSON.stringify({ new_username: username }),
      });
      currentUser.username = username;
    }
    const yearsValue = document.querySelector("#years-experience").value;
    await JobPulse.api("/api/v1/profile", {
      method: "PUT",
      body: JSON.stringify({
        headline: document.querySelector("#headline").value.trim() || null,
        location: document.querySelector("#profile-location").value.trim() || null,
        years_experience: yearsValue ? Number(yearsValue) : null,
        website: document.querySelector("#profile-website").value.trim() || null,
        summary: document.querySelector("#summary").value.trim() || null,
      }),
    });
    profileMessage.textContent = "Profile saved.";
  } catch (error) {
    profileMessage.textContent = error.message;
    profileMessage.classList.add("error");
  } finally {
    submit.disabled = false;
  }
});

document.querySelector("#otp-request-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = document.querySelector("#otp-message");
  message.textContent = "Requesting a reset code…";
  message.classList.remove("error");
  try {
    const result = await JobPulse.api("/api/v1/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email: currentUser.email }),
    });
    message.textContent = result.message;
    document.querySelector("#password-reset-form").hidden = false;
  } catch (error) {
    message.textContent = error.message;
    message.classList.add("error");
  }
});

document.querySelector("#password-reset-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = document.querySelector("#password-message");
  message.textContent = "Resetting password…";
  message.classList.remove("error");
  try {
    await JobPulse.api("/api/v1/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({
        email: currentUser.email,
        otp: document.querySelector("#otp").value,
        new_password: document.querySelector("#new-password").value,
      }),
    });
    message.textContent = "Password updated. Please sign in with your new password.";
    sessionStorage.removeItem("jobpulse_access_token");
    sessionStorage.removeItem("jobpulse_refresh_token");
    window.setTimeout(() => window.location.assign("/login"), 1200);
  } catch (error) {
    message.textContent = error.message;
    message.classList.add("error");
  }
});

document.querySelector("#signout-button").addEventListener("click", JobPulse.signOut);
loadProfile();
