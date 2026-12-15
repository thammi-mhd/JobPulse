function renderJobCard(job, container, saved = false) {
  const card = document.createElement("article");
  card.className = "job-card";
  const title = document.createElement("h3");
  const link = document.createElement("a");
  link.href = `/jobs/${encodeURIComponent(job.id)}`;
  link.textContent = job.title;
  title.append(link);
  const metadata = document.createElement("p");
  const posted = job.posted_at
    ? new Date(job.posted_at).toLocaleDateString()
    : null;
  metadata.textContent = [
    job.location,
    job.employment_type,
    posted ? `Posted ${posted}` : null,
  ].filter(Boolean).join(" · ") || "Details available";
  const actions = document.createElement("div");
  actions.className = "card-actions";
  const view = document.createElement("a");
  view.className = "secondary-link";
  view.href = link.href;
  view.textContent = "View details";
  actions.append(view);

  const save = document.createElement("button");
  save.type = "button";
  save.className = "button-secondary";
  save.textContent = saved ? "Remove saved" : "Save job";
  save.addEventListener("click", async () => {
    save.disabled = true;
    try {
      await JobPulse.api(`/api/v1/jobs/${job.id}/save`, {
        method: saved ? "DELETE" : "POST",
      });
      await loadDashboard();
    } catch (error) {
      const message = document.querySelector("#dashboard-message");
      message.textContent = error.message;
      message.classList.add("error");
      save.disabled = false;
    }
  });
  actions.append(save);
  card.append(title, metadata, actions);
  container.append(card);
}

function renderJobList(container, jobs, emptyMessage, saved = false) {
  container.replaceChildren();
  if (!jobs.length) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = emptyMessage;
    container.append(empty);
    return;
  }
  for (const job of jobs) renderJobCard(job, container, saved);
}

async function loadDashboard() {
  const message = document.querySelector("#dashboard-message");
  message.textContent = "Loading your dashboard…";
  message.classList.remove("error");
  try {
    const [user, preferences, recommended, latest, saved] = await Promise.all([
      JobPulse.api("/api/v1/users/me"),
      JobPulse.api("/api/v1/preferences"),
      JobPulse.api("/api/v1/jobs/recommended?limit=20"),
      JobPulse.api("/api/v1/jobs?limit=20"),
      JobPulse.api("/api/v1/jobs/saved?limit=20"),
    ]);
    document.querySelector("#user-name").textContent = user.username;
    const preferenceParts = [
      ...preferences.desired_roles,
      ...preferences.locations,
    ];
    document.querySelector("#preference-summary").textContent = preferenceParts.length
      ? `Looking for ${preferenceParts.join(" · ")}`
      : "Add roles, skills, and locations to personalize your job feed.";
    renderJobList(
      document.querySelector("#recommended-jobs"),
      recommended.jobs,
      "No matching jobs have been collected yet. Add preferences or check back after a configured source syncs."
    );
    renderJobList(
      document.querySelector("#all-jobs"),
      latest.jobs,
      "There are no jobs in the database yet. Job listings appear after an administrator configures and syncs a supported source."
    );
    renderJobList(
      document.querySelector("#saved-jobs"),
      saved.jobs,
      "You have not saved any jobs yet.",
      true
    );
    message.textContent = "";
  } catch (error) {
    message.textContent = error.message;
    message.classList.add("error");
  }
}

document.querySelector("#signout-button").addEventListener("click", JobPulse.signOut);
loadDashboard();
