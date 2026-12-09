# Threat model (MVP)

| Threat | Mitigation | Residual risk |
|---|---|---|
| Prompt injection in a log or page (e.g. "ignore previous instructions") | Input wrapped in tags and declared untrusted in the system prompt; output must match a strict schema; the extension takes no actions from the output | A model can still be influenced in wording; humans review the report |
| User submits credentials or internal details | Regex redaction in the extension (visible preview) and again on the server; explicit submit; warning that redaction is best-effort | Redaction can miss secrets; users must review |
| Malformed or unsupported model output | JSON parse plus Pydantic validation; failures return a retryable 502, never a fake report | Valid-looking but wrong content |
| Provider key leakage | Key only in `backend/.env` (git-ignored); never in the extension or manifest; `.env.example` committed instead | Local machine compromise |
| Malicious content rendered as HTML | All dynamic text set with `textContent`; no `innerHTML` | None known |
| Oversized input consuming resources | 8000-char text limit, 1000-char context limit, 64 KB body limit, provider timeout | No rate limiting or auth (localhost only) |
| Other sites calling the local API | CORS allows only `chrome-extension://` and localhost origins | Local processes can still call the API |
| Incident data retained or logged | Raw text and prompts are not logged; provider failure logs contain type and status only | The provider's own retention policy (free tiers may use prompts for product improvement) |

## Out of scope

Authentication, rate limiting, TLS and hosted deployment. A hosted endpoint would require HTTPS, auth and quotas.
