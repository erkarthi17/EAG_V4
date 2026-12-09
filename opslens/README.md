# OpsLens — AI Incident Investigation

Chrome (Manifest V3) extension + FastAPI backend. Select technical error text on any page, review/sanitize it in a side panel, and get a structured, evidence-grounded AI investigation report.

```
Webpage -> context menu -> Extension (service worker + side panel, redaction) -> FastAPI -> LLM provider
```

## What OpsLens does (and does not do)

OpsLens analyses the text **you select** on any web page (Stack Overflow, GitHub issues, CI logs, log viewers, ticket pages) and turns it into a structured report. Tested with the synthetic pages in `examples/pages/` and a real Stack Overflow question.

- **Reports what the selected text says.** The summary and evidence come only from your selection. Possible causes appear separately as unconfirmed hypotheses with qualitative confidence (low/medium/high), together with missing information, safe diagnostic steps, remediation options and limitations.
- **Classifies the input.** Every report has a category: `database`, `network`, `application`, `configuration` or `unknown`.
- **Flags non-incidents.** If the selection is a general or how-to question, documentation, or anything else that is not an error or log, the model is instructed to say so at the start of the summary ("This looks like a general question rather than an incident") and keep the steps generic. This is a prompt instruction, not a separate classifier, so it can occasionally be wrong. The fixed category list has no "general question" value, so such reports usually appear as `unknown` or `configuration`.
- **Does not read the page on its own.** It sees only the text you select and submit. If the selection omits the real error, the report cannot find it.
- **Does not verify anything.** It does not run commands, query systems or confirm causes. Output is AI-generated and may be wrong; treat it as an investigation aid and keep decisions with the engineer.

See [docs/](docs/) for requirements, architecture, the threat model and the decision record.

## Setup

### 1. Backend (Python 3.10+)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env     # defaults to LLM_PROVIDER=mock (no key needed)
uvicorn app.main:app --reload --port 8000
```

For real analysis, edit `backend/.env`: `LLM_PROVIDER=openai` (any OpenAI-compatible API; adjust `LLM_BASE_URL`/`LLM_MODEL`) or `LLM_PROVIDER=anthropic` (e.g. `LLM_MODEL=claude-haiku-4-5`), plus `LLM_API_KEY=...`. Restart the backend after editing `.env`. A no-card free option is Google Gemini: create a key at aistudio.google.com/apikey, then set `LLM_PROVIDER=openai`, `LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai`, `LLM_MODEL=gemini-3.1-flash-lite`. The free tier may use prompts to improve Google products, so use synthetic data only. The key stays on the backend only.

Run tests: `cd backend; pytest`

### 2. Extension (Chrome 114+)

1. Open `chrome://extensions`, enable **Developer mode**.
2. **Load unpacked** and select the `extension/` folder.
3. The backend URL is `http://localhost:8000` (see `extension/api_client.js` and `manifest.json` host permissions).

## Usage

1. Open a page with an error. Synthetic broken pages are in `examples/pages/` (open `index.html` in the browser, or serve them with `python -m http.server 8080 --directory examples/pages` and visit `http://localhost:8080`). Plain-text samples are in `examples/`.
2. Select the text, right-click, **Investigate with OpsLens**.
3. Edit the text, add optional context, check the sanitized preview.
4. Click **Send sanitized text for investigation** (nothing is sent before this).
5. Review the report; copy it or download as Markdown. Retry on failure.

## Design notes

- **Side panel** suits a persistent investigation workflow better than a popup.
- **Redaction** runs in the extension (user-visible) and again on the backend. It is best-effort and can miss secrets.
- **Validation:** Pydantic validates requests, and model output is validated against the response schema; invalid output yields a retryable 502, never a fake report.
- **Safe rendering:** report is built with `textContent`, never `innerHTML`.
- **Prompt injection:** input is passed as delimited untrusted data and the system prompt forbids following it (mitigation, not a guarantee).
- Incident text and prompts are not logged.

## Limitations

Single provider, localhost only, no history, no auth or rate limiting, regex-based redaction, and AI output may be wrong. Future: history, evaluation suite, RAG with citations, hosted deployment with auth.

## Potential capstone direction (planned)

OpsLens can serve as the starting point for the EAG V4 capstone: a customer-operations assistant for invoice and status enquiries. The strongest reuse is the user-facing review flow and backend foundation, while keeping the capstone's customer-operations workflow separate from incident investigation.

Reusable foundations include the Chrome side panel, explicit user submission, visible redaction, the typed FastAPI/provider boundary, structured model output, and human review. The capstone would add domain-specific capabilities:

- Answer invoice and ticket-status questions using synthetic documents and simulated CRM, invoice and ticketing APIs.
- Reconcile records with explicit matching rules, and ground answers in the records or documents used.
- Handle simulated events such as invoice or ticket updates as controlled workflow triggers.
- Present proposed actions and their supporting evidence for review; require human approval before any action is applied.
- Keep review decisions and workflow outcomes traceable, and evaluate behavior with synthetic scenarios.

This is a future direction, not part of the current OpsLens MVP. Today OpsLens analyzes selected text; it does not connect to business systems, reconcile records, process events, or implement an approval workflow. Those capabilities need their own requirements, tests and interfaces. The capstone can either add a distinct customer-operations workflow alongside incident investigation or reuse selected OpsLens components in a separate application if that keeps the boundaries clearer.

Use synthetic data only for demos.
