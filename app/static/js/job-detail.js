const jobId = window.location.pathname.split("/").filter(Boolean).at(-1);
const jobMessage = document.querySelector("#job-message");
const jobPanel = document.querySelector("#job-detail");
let isSaved = false;

function setJobMessage(message, isError = false) {
  jobMessage.textContent = message;
  jobMessage.classList.toggle("error", isError);
}

async function loadJob() {
  try {
    const [job, saved] = await Promise.all([
      JobPulse.api(`/api/v1/jobs/${encodeURIComponent(jobId)}`),
      JobPulse.api("/api/v1/jobs/saved?limit=100"),
    ]);
    isSaved = saved.jobs.some((item) => item.id === job.id);
    document.querySelector("#job-title").textContent = job.title;
    document.querySelector("#job-company").textContent = `Company #${job.company_id}`;
    document.querySelector("#job-meta").textContent = [
      job.location,
      job.employment_type,
      job.posted_at ? new Date(job.posted_at).toLocaleDateString() : null,
    ].filter(Boolean).join(" · ");

    const applicationUrl = new URL(job.url);
    if (applicationUrl.protocol !== "https:" && applicationUrl.protocol !== "http:") {
      throw new Error("This job has an invalid application link.");
    }
    const applyLink = document.querySelector("#apply-link");
    applyLink.href = applicationUrl.href;
    document.querySelector("#job-description").textContent = job.description;
    const saveButton = document.querySelector("#save-job-button");
    saveButton.textContent = isSaved ? "Remove saved job" : "Save job";
    saveButton.addEventListener("click", async () => {
      saveButton.disabled = true;
      try {
        await JobPulse.api(`/api/v1/jobs/${job.id}/save`, {
          method: isSaved ? "DELETE" : "POST",
        });
        isSaved = !isSaved;
        saveButton.textContent = isSaved ? "Remove saved job" : "Save job";
      } catch (error) {
        setJobMessage(error.message, true);
      } finally {
        saveButton.disabled = false;
      }
    });
    jobPanel.hidden = false;
    setJobMessage("");
  } catch (error) {
    setJobMessage(error.message, true);
  }
}

document.querySelector("#signout-button").addEventListener("click", JobPulse.signOut);
loadJob();
