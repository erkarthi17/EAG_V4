export const API_BASE = "http://localhost:8000";

export class ApiError extends Error {}

export async function investigate(payload) {
  let res;
  try {
    res = await fetch(`${API_BASE}/api/v1/investigations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new ApiError(`Cannot reach the OpsLens backend at ${API_BASE}. Is it running?`);
  }
  let body = null;
  try {
    body = await res.json();
  } catch {
    /* non-JSON error body */
  }
  if (!res.ok) {
    const detail = Array.isArray(body?.detail) ? "The input was rejected by validation." : null;
    const ref = res.headers.get("X-Request-ID");
    const msg = body?.message || detail || `Request failed (HTTP ${res.status}).`;
    throw new ApiError(ref ? `${msg} (ref: ${ref})` : msg);
  }
  return body;
}
