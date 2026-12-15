const accessToken = sessionStorage.getItem("jobpulse_access_token");
const preferencesForm = document.querySelector("#preferences-form");
const companyList = document.querySelector("#company-list");
const customCompanyList = document.querySelector("#custom-company-list");
const saveMessage = document.querySelector("#save-message");
const customCompanies = [];
let companies = [];
let selectedCompanyNames = new Set();
let initialMonitors = [];

if (!accessToken) {
  window.location.replace("/login");
}

function showMessage(element, message, isError = false) {
  element.textContent = message;
  element.classList.toggle("error", isError);
}

function splitList(value) {
  return value.split(/[,\n;]/).map((item) => item.trim()).filter(Boolean);
}

function setStep(step) {
  const stepId = ["preferences", "monitor", "payment"][step - 1];
  document.querySelectorAll(".wizard-step").forEach((section) => {
    section.hidden = section.id !== `${stepId}-step`;
  });
  document.querySelectorAll("[data-step-dot]").forEach((dot) => {
    dot.classList.toggle("active", Number(dot.dataset.stepDot) <= step);
  });
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function renderCompanies() {
  const search = document.querySelector("#company-search").value.trim().toLowerCase();
  const visibleCompanies = companies.filter((company) =>
    company.name.toLowerCase().includes(search)
  );
  companyList.replaceChildren();
  if (!visibleCompanies.length) {
    const empty = document.createElement("p");
    empty.textContent = "No configured companies found. You can request one below.";
    companyList.append(empty);
    return;
  }
  for (const company of visibleCompanies) {
    const row = document.createElement("label");
    row.className = "company-row";
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.dataset.companyId = String(company.id);
    checkbox.checked = selectedCompanyNames.has(company.name.toLowerCase());
    const details = document.createElement("span");
    details.className = "company-details";
    const name = document.createElement("strong");
    name.textContent = company.name;
    const status = document.createElement("small");
    status.textContent = company.monitorable
      ? `Connected: ${company.providers.join(", ")}`
      : "Awaiting supported job-board setup";
    details.append(name, status);
    row.append(checkbox, details);
    companyList.append(row);
  }
}

function renderCustomCompanies() {
  customCompanyList.replaceChildren();
  for (const [index, company] of customCompanies.entries()) {
    const row = document.createElement("div");
    row.className = "custom-company";
    const label = document.createElement("span");
    label.textContent = `${company.company_name} · ${company.company_website}`;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "text-button";
    remove.textContent = "Remove";
    remove.addEventListener("click", () => {
      customCompanies.splice(index, 1);
      renderCustomCompanies();
    });
    row.append(label, remove);
    customCompanyList.append(row);
  }
}

function applyPreferences(preferences) {
  document.querySelector("#desired-roles").value = preferences.desired_roles.join(", ");
  document.querySelector("#skills").value = preferences.skills.join(", ");
  document.querySelector("#locations").value = preferences.locations.join(", ");
  document.querySelector("#employment-types").value = preferences.employment_types.join(", ");
  document.querySelector("#minimum-salary").value = preferences.minimum_salary ?? "";
  document.querySelector("#remote-only").checked = preferences.remote_only;
  initialMonitors = preferences.company_monitors.filter((company) => company.is_active);
  selectedCompanyNames = new Set(
    initialMonitors.map((company) => company.company_name.toLowerCase())
  );
  if (initialMonitors.length) {
    document.querySelector('input[name="monitor-choice"][value="yes"]').checked = true;
    document.querySelector("#company-options").hidden = false;
  }
  renderCompanies();
}

async function loadOnboarding() {
  try {
    const [companyResponse, preferences] = await Promise.all([
      JobPulse.api("/api/v1/jobs/companies"),
      JobPulse.api("/api/v1/preferences"),
    ]);
    companies = companyResponse;
    applyPreferences(preferences);
  } catch (error) {
    showMessage(saveMessage, error.message, true);
    companyList.textContent = "Could not load companies.";
  }
}

document.querySelector("#company-search").addEventListener("input", renderCompanies);

document.querySelectorAll('input[name="monitor-choice"]').forEach((choice) => {
  choice.addEventListener("change", () => {
    document.querySelector("#company-options").hidden =
      document.querySelector('input[name="monitor-choice"]:checked').value !== "yes";
  });
});

companyList.addEventListener("change", (event) => {
  const checkbox = event.target;
  if (!(checkbox instanceof HTMLInputElement) || !checkbox.dataset.companyId) return;
  const company = companies.find((item) => item.id === Number(checkbox.dataset.companyId));
  if (!company) return;
  if (checkbox.checked) selectedCompanyNames.add(company.name.toLowerCase());
  else selectedCompanyNames.delete(company.name.toLowerCase());
});

document.querySelector("#add-company-button").addEventListener("click", async () => {
  const nameInput = document.querySelector("#new-company-name");
  const websiteInput = document.querySelector("#new-company-website");
  const name = nameInput.value.trim().replace(/\s+/g, " ");
  const website = websiteInput.value.trim();
  const urlMessage = document.querySelector("#url-message");
  if (!name || !website) {
    showMessage(urlMessage, "Enter both a company name and HTTPS website URL.", true);
    return;
  }
  if ([...companies, ...customCompanies].some((company) =>
    company.name?.toLowerCase() === name.toLowerCase()
      || company.company_name?.toLowerCase() === name.toLowerCase()
  )) {
    showMessage(urlMessage, "That company is already in your list.", true);
    return;
  }

  const addButton = document.querySelector("#add-company-button");
  addButton.disabled = true;
  showMessage(urlMessage, "Checking URL format and host…");
  try {
    const verification = await JobPulse.api("/api/v1/preferences/verify-company-url", {
      method: "POST",
      body: JSON.stringify({ website }),
    });
    customCompanies.push({
      company_name: name,
      company_website: verification.website,
      is_active: true,
    });
    selectedCompanyNames.add(name.toLowerCase());
    nameInput.value = "";
    websiteInput.value = "";
    renderCustomCompanies();
    showMessage(
      urlMessage,
      "URL format and host checks passed. The site was not visited; support setup may still be needed."
    );
  } catch (error) {
    showMessage(urlMessage, error.message, true);
  } finally {
    addButton.disabled = false;
  }
});

preferencesForm.addEventListener("submit", (event) => {
  event.preventDefault();
  showMessage(saveMessage, "");
  setStep(2);
});

document.querySelector("#back-to-preferences").addEventListener("click", () => {
  setStep(1);
});

document.querySelector("#save-preferences-button").addEventListener("click", async () => {
  const saveButton = document.querySelector("#save-preferences-button");
  const shouldMonitor =
    document.querySelector('input[name="monitor-choice"]:checked').value === "yes";
  const selectedCompanies = shouldMonitor
    ? companies
      .filter((company) => selectedCompanyNames.has(company.name.toLowerCase()))
      .map((company) => ({
        company_name: company.name,
        company_website: null,
        is_active: true,
      }))
    : [];
  const salaryValue = document.querySelector("#minimum-salary").value;
  const payload = {
    desired_roles: splitList(document.querySelector("#desired-roles").value),
    skills: splitList(document.querySelector("#skills").value),
    locations: splitList(document.querySelector("#locations").value),
    employment_types: splitList(document.querySelector("#employment-types").value),
    minimum_salary: salaryValue ? Number(salaryValue) : null,
    remote_only: document.querySelector("#remote-only").checked,
    company_monitors: shouldMonitor
      ? [...selectedCompanies, ...customCompanies]
      : [],
  };
  saveButton.disabled = true;
  showMessage(saveMessage, "Saving your preferences…");
  try {
    const saved = await JobPulse.api("/api/v1/preferences", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    initialMonitors = saved.company_monitors.filter((company) => company.is_active);
    const ready = initialMonitors.filter(
      (company) => company.monitoring_status === "enabled"
    ).length;
    const waiting = initialMonitors.length - ready;
    const summary = !shouldMonitor
      ? "You chose not to monitor companies. Your job preferences are saved."
      : initialMonitors.length
        ? `${initialMonitors.length} company ${initialMonitors.length === 1 ? "selected" : "companies selected"}; ${ready} currently connected${waiting ? ` and ${waiting} awaiting setup` : ""}.`
        : "No companies selected. You can add companies later from your preferences.";
    document.querySelector("#setup-summary").textContent = summary;
    customCompanies.length = 0;
    renderCustomCompanies();
    showMessage(saveMessage, "");
    setStep(3);
  } catch (error) {
    showMessage(saveMessage, error.message, true);
  } finally {
    saveButton.disabled = false;
  }
});

document.querySelector("#signout-button").addEventListener("click", JobPulse.signOut);

loadOnboarding();
