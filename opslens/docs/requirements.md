# Requirements

OpsLens is a Chrome extension plus FastAPI backend that turns selected technical error text into a structured, evidence-grounded investigation report. It is an aid for engineers; decisions stay with the human.

## Problem

Engineers meet errors, stack traces and logs on web pages and lose time switching tools and separating likely causes from guesses.

## MVP scope (P0)

| ID | Requirement | Status |
|---|---|---|
| PR-01 | Context-menu entry "Investigate with OpsLens" | Done |
| PR-02 | Side panel opens with the selected text | Done |
| PR-03 | Selected text is editable | Done |
| PR-04 | Optional context and environment fields | Done |
| PR-05 | Nothing is sent until the user clicks submit | Done |
| PR-06 | Best-effort secret redaction with visible sanitized preview | Done |
| PR-07 | Empty and oversized input rejected (8000 chars; 64 KB body) | Done |
| PR-08 | `POST /api/v1/investigations` with typed request and response | Done |
| PR-09 | Evidence separated from hypotheses | Done |
| PR-10 | Network, API and model failures are recoverable, with retry | Done |
| PR-11 | Copy report as Markdown | Done |
| PR-12 | Model output rendered as text only (no `innerHTML`) | Done |
| PR-13 | Setup documentation (README) | Done |
| PR-14 | Demo with synthetic data | Script ready, recording pending |

## P1

| ID | Requirement | Status |
|---|---|---|
| PR-15 | Download report as `.md` | Done |
| - | Request ID for debugging (`X-Request-ID` header, shown as "ref" in errors, logged without incident content) | Done |

## Out of scope for the MVP

RAG/vector DB, MCP, multi-agent orchestration, history/accounts, autonomous remediation, dashboards, cloud deployment, a frontend framework, multi-provider routing, enterprise tenancy.

## Success criteria

A reviewer can install the extension and backend from the README, investigate a synthetic error from a real web page, and see a validated report where evidence, hypotheses, missing information, diagnostic steps, remediation options and limitations are visibly separate.
