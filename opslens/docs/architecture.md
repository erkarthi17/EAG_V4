# Architecture

```mermaid
flowchart LR
  P[Web page] -->|user selects text| CM[Context menu]
  CM --> SW[Service worker]
  SW -->|chrome.storage.session| SP[Side panel UI]
  SP -->|redact, review, explicit submit| API[FastAPI /api/v1/investigations]
  API --> SVC[Investigation service]
  SVC -->|prompt| LLM[LLM provider adapter]
  LLM --> M[Gemini / OpenAI-compatible / Anthropic]
  SVC -->|validate against Pydantic schema| API
  API -->|typed report or recoverable error| SP
```

## Extension (`extension/`)

- `service_worker.js`: registers the context menu, opens the side panel inside the click gesture, and stores the selection in `chrome.storage.session`.
- `sidepanel.*`: editable input, live sanitized preview, loading/result/error views, retry, copy and download. All model output is inserted with `textContent`.
- `redaction.js`: best-effort secret masking (mirrors the backend).
- `api_client.js`: single `fetch` to the backend with friendly error mapping.
- Permissions: `contextMenus`, `sidePanel`, `storage`, and host access to `http://localhost:8000` only.

## Backend (`backend/app/`)

- `api/investigations.py`: standard JSON route and newline-delimited streaming route; provider failure -> 502, timeout -> 504.
- `schemas/investigation.py`: Pydantic request and response models; the response model is the source of truth for the contract.
- `services/investigation_service.py`: system prompt, redaction of the outgoing prompt, JSON parse and schema validation. A schema failure gets one correction retry that includes the validation message.
- `llm/`: `LLMProvider` protocol plus mock, OpenAI-compatible (also used for Gemini) and Anthropic providers. Provider output streams to the client; one transient 429/503 retry is also allowed.
- `security/redaction.py`: server-side masking.
- `config.py`: settings from environment; `.env` takes priority over OS variables.

## Request flow

1. User selects text and chooses the menu item; the panel opens with the text.
2. The panel redacts and shows the sanitized payload; the user clicks submit.
3. The backend validates input, redacts again, builds the prompt and calls the provider.
4. Text streams to the panel as it arrives. The full reply is parsed and validated against `InvestigationResult`; only a valid report reaches the result view. If validation fails, one retry includes the schema error.
