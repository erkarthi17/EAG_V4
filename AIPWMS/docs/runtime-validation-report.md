# Runtime Validation Report

**Generated**: 2026-12-21T17:15:00Z
**Target**: C:\Users\user\OneDrive\Desktop\KK_Data\Git_Local\EAG_V4\EAG_V4\AIPWMS

## Summary

| Step | Status | Exit Code | Details |
|------|--------|-----------|---------|
| Backend startup | PASS | 0 | FastAPI started on port 8014; `/api/health` returned 200 |
| Backend integration/unit tests | PASS | 0 | 23 tests passed |
| Frontend component tests | PASS | 0 | 1 test passed |
| Frontend production build | PASS | 0 | Vite production build succeeded |
| Browser E2E | PASS | 0 | 3 Playwright Chromium journeys passed |
| Live Oracle integration | UNVERIFIED | n/a | `python-oracledb` and/or password are unavailable in the current package environment |

**Overall**: NEEDS_SIGNOFF

## Capability Verdict

```text
environment:
  docker: UNAVAILABLE — Docker executable or daemon not available
  node: AVAILABLE — v26.13.0
  playwright: AVAILABLE — Chromium and Playwright installed successfully
  infra-tier: PRIMARY(local Oracle)|FALLBACK(Docker unavailable) — existing local Oracle service is not container-managed
  browser-tier: PRIMARY(Playwright) — Chromium E2E passed
startup: PASS — py -3.15 -m uvicorn app.main:app --host 127.0.0.1 --port 8014, /api/health -> 200
integration: PASS — exit_code: 0, passed: 23, failed: 0, skipped: 0
e2e: PASS — exit_code: 0, passed: 3, failed: 0
overall: NEEDS_SIGNOFF — live Oracle package calls remain unverified
```

## Critical Journeys

1. Allocation shortage investigation: PASS in browser E2E with mocked API evidence.
2. Interface transient failure investigation: PASS in browser E2E with mocked API evidence.
3. Cross-module specialist delegation: PASS in browser E2E with mocked API evidence.

## Legacy Test Assets

No legacy AIPWMS test assets existed before Phase 8.

## Test Evidence

- Backend: `py -3.15 -m pytest -q`
- Frontend component: `npm test`
- Frontend build: `npm run build`
- Browser: `npm run test:e2e`
- HTML report: `frontend/playwright-report/index.html`

## Known Gaps

- Docker: container-managed Oracle validation was not attempted because Docker is unavailable.
- Live Oracle: browser/API behavior is isolated with route mocks; real `python-oracledb` calls remain unverified.
- Gemini: live provider output remains unverified because no runtime API key was configured.
- Database evidence is not yet proven against the synthetic Oracle records in an end-to-end browser run.
