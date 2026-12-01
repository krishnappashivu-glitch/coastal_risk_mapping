const API_BASE = "/api";

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || `Request failed (${response.status})`);
  }
  return data;
}

function getStats() {
  return apiRequest("/stats");
}

function getLocations() {
  return apiRequest("/locations");
}

function getPredictions() {
  return apiRequest("/predictions");
}

function runScenario(payload) {
  return apiRequest("/scenario", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

function getShorelineData() {
  return apiRequest("/shoreline");
}

function predictRisk(payload) {
  return apiRequest("/predict", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

function addLocation(payload) {
  return apiRequest("/locations", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

function deleteLocation(id) {
  return apiRequest(`/locations/${encodeURIComponent(id)}`, {
    method: "DELETE"
  });
}

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[character]);
}

function normalizeRiskLevel(value) {
  const risk = String(value ?? "").trim().toLowerCase().replace(/\s+risk$/, "");
  if (risk === "high") return "High Risk";
  if (risk === "medium") return "Medium Risk";
  if (risk === "low") return "Low Risk";
  return "Unknown Risk";
}

function getRiskBadge(value) {
  const risk = normalizeRiskLevel(value);
  const className = risk === "High Risk" ? "badge-high"
    : risk === "Medium Risk" ? "badge-medium"
      : risk === "Low Risk" ? "badge-low" : "badge-secondary";
  return `<span class="${className}">${escapeHTML(risk)}</span>`;
}

function formatNumber(value, digits = 1) {
  const number = Number(value);
  return Number.isFinite(number)
    ? number.toLocaleString(undefined, { maximumFractionDigits: digits })
    : "—";
}

function formatProbability(value) {
  const number = Number(value);
  return Number.isFinite(number) ? `${number.toFixed(1)}%` : "—";
}

document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("sidebarToggle");
  const sidebar = document.getElementById("sidebar");
  if (toggle && sidebar) {
    toggle.addEventListener("click", () => {
      if (window.matchMedia("(max-width: 767.98px)").matches) {
        sidebar.classList.toggle("mobile-open");
      } else {
        sidebar.classList.toggle("collapsed");
      }
    });
  }
});
