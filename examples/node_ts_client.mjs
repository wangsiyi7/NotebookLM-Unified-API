// Minimal Node.js (>=18) / Web Client for NotebookLM-Unified-API
const API_BASE = process.env.NLM_GATEWAY_URL || "http://127.0.0.1:8788/v1";
const API_KEY = process.env.NLM_API_KEY || "";

async function nlmFetch(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (API_KEY) headers["X-API-Key"] = API_KEY;
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}

const caps = await nlmFetch("/capabilities");
console.log("Capabilities:", caps);
