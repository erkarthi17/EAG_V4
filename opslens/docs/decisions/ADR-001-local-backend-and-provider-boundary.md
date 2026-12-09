# ADR-001: Local backend and provider boundary

Status: Accepted

## Context

The extension needs an LLM, but provider keys must not ship in extension code, and the MVP must stay small and demoable.

## Decision

- Run a local FastAPI backend; the extension calls `http://localhost:8000`. The provider key lives only in the backend environment.
- Put the model behind a small `LLMProvider` protocol with a mock, an OpenAI-compatible provider (also used for Gemini via its compatible endpoint) and an Anthropic provider. No routing or plugin framework.
- Use a side panel (Manifest V3) rather than a popup so the report stays visible while the user inspects the page.
- Use vanilla JS/HTML/CSS; no build step.
- Validate every model reply against the Pydantic response schema before it reaches the UI.

## Consequences

- Reviewers must start the backend locally; the mock provider lets them run without a key.
- Switching providers is a `.env` change.
- Localhost-only means no auth or rate limiting yet; both are required before any hosted deployment.
- Free-tier providers can return transient overload errors, so the provider retries once and the UI offers Retry.
