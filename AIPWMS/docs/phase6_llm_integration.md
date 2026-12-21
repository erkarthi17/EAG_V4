# Phase 6 LLM Integration

## Implemented

- `app/llm/base.py`: provider-independent response and tool-call types.
- `app/llm/mock_provider.py`: deterministic offline provider.
- `app/llm/gemini_provider.py`: Gemini provider with optional structured JSON schema.
- `app/llm/provider.py`: environment-selected provider factory.
- `app/llm/report.py`: Pydantic schema for structured investigation reports.
- Supervisor planning and final-report calls with retained interaction history.

The provider receives only the request objective, identifiers, specialist evidence, and
database-derived findings. It must not construct SQL or update operational data.

## Multiple LLM calls

Each investigation requests:

1. A planning response before specialist delegation.
2. A final structured report after specialist evidence has been collected.

Both calls are represented in `llm_calls`, conversation history, and the execution trace.
Subsequent calls receive prior planning context and current evidence.

## Provider setup

For local deterministic testing:

```text
LLM_PROVIDER=mock
```

For Gemini:

```text
LLM_PROVIDER=gemini
GEMINI_API_KEY=<configured-secret>
GEMINI_MODEL=gemini-2.0-flash
```

Install dependencies and start the API:

```text
cd backend
py -3.15 -m pip install -r requirements.txt
py -3.15 -m uvicorn app.main:app --host 127.0.0.1 --port 8012
```

Gemini API and `google-genai` package availability remain external prerequisites.
Missing Gemini configuration falls back safely to the mock provider.

## Validation

Current validation:

- 23 backend tests pass.
- Mock provider planning and final-report calls pass.
- Two LLM trace events were confirmed through the live API.
- Structured report validation rejects missing required fields.
- Live Gemini output and live Oracle evidence require external credentials/dependencies.
