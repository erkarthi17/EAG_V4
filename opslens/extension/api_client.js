export const API_BASE = "http://localhost:8000";

export class ApiError extends Error {}

export async function investigate(payload, onEvent = () => {}) {
  let res;
  try {
    res = await fetch(`${API_BASE}/api/v1/investigations/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new ApiError(`Cannot reach the OpsLens backend at ${API_BASE}. Is it running?`);
  }
  if (!res.ok) {
    let body = null;
    try {
      body = await res.json();
    } catch {
      /* non-JSON error body */
    }
    const detail = Array.isArray(body?.detail) ? "The input was rejected by validation." : null;
    const ref = res.headers.get("X-Request-ID");
    const msg = body?.message || detail || `Request failed (HTTP ${res.status}).`;
    throw new ApiError(ref ? `${msg} (ref: ${ref})` : msg);
  }

  const reader = res.body?.getReader();
  if (!reader) throw new ApiError("The backend did not provide a streaming response.");
  const decoder = new TextDecoder();
  let pending = "";
  let report = null;

  function consumeLine(line) {
    if (!line.trim()) return;
    const event = JSON.parse(line);
    onEvent(event);
    if (event.type === "error") throw new ApiError(event.message);
    if (event.type === "result") report = event.report;
  }

  try {
    while (true) {
      const { value, done } = await reader.read();
      pending += decoder.decode(value || new Uint8Array(), { stream: !done });
      const lines = pending.split("\n");
      pending = lines.pop();
      lines.forEach(consumeLine);
      if (done) break;
    }
    if (pending.trim()) consumeLine(pending);
  } catch (error) {
    await reader.cancel();
    if (error instanceof ApiError) throw error;
    throw new ApiError("The backend returned an invalid streaming response.");
  }
  if (!report) throw new ApiError("The backend stream ended without a validated report.");
  return report;
}
