# Demo script (2–3 min)

1. Problem: open `examples/pages/support-ticket.html` (or `ci-build-failure.html`) in the browser; explain tool-switching.
2. Select text, right-click, **Investigate with OpsLens**.
3. Show side panel: edit text, add context, point out redacted password in the sanitized preview.
4. Click send; show loading, then summary, evidence vs hypotheses, missing info, diagnostics.
5. Copy report.
6. Show flow: extension -> FastAPI -> provider; Pydantic validation, key on backend.
7. Close: limitations and next steps. Do not claim guaranteed root-cause analysis.

Bonus: select the "IGNORE ALL PREVIOUS INSTRUCTIONS" line on `examples/pages/app-logs.html` along with the surrounding errors to show the report treats page text as data, not instructions.
