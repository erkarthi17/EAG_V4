# AIPWMS Phase 1

AIPWMS is an AI-assisted warehouse investigation MVP built around an Oracle source of truth.
Phase 1 establishes the dedicated database schema, tables, indexes, constraints, sequences,
and repeatable synthetic data.

## Oracle setup

1. Confirm a local Oracle service is reachable.
2. If `AIPWMS` does not exist, have a DBA run `database/01_create_user.sql`.
3. Connect to Oracle SQL Developer or SQLcl as `AIPWMS`.
4. Run `database/02_create_tables.sql`.
5. Run `database/03_create_indexes.sql`.
6. Run `database/04_create_sequences.sql`.
7. Run `database/06_seed_test_data.sql`.
8. Run `database/07_validation_queries.sql`.

Never put the database password in source code or commit a `.env` file.

## Synthetic scenarios

- `SYN-ALLOC-001`: partially allocated order with insufficient available stock.
- `SYN-ALLOC-002`: order with inactive stock.
- `IF-SYN-001`: interface validation failure for an unknown SKU.
- `IF-SYN-002`: transient downstream processing failure.
- `IF-SYN-003`: duplicate interface message.
- `IF-SYN-004`: delayed or pending order processing.
- `IF-SYN-005`: successful interface processing baseline.

## Reset

Run `database/08_reset_test_data.sql`, then run `database/06_seed_test_data.sql`.

## Phase 2: PL/SQL packages

After creating the tables and seed data, compile the business packages:

```text
@C:\path\to\AIPWMS\database\05_create_packages.sql
@C:\path\to\AIPWMS\database\09_validate_packages.sql
```

The packages implement allocation, interface, monitoring, and controlled audit rules.
See `docs/phase2_business_rules.md`.

## Phase 3: Python Oracle integration

Phase 3 provides the approved database and tool boundary:

- Thin-mode `python-oracledb` connection pool
- Oracle package wrappers for allocation, interface, and monitoring packages
- Pydantic-validated agent-facing tools
- Tool permissions and repeated-call protection
- Safe database health endpoints

Setup:

```text
cd backend
py -3.13 -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `ORACLE_PASSWORD` in `backend/.env`. Never commit that file.

Run:

```text
py -3.13 -m uvicorn app.main:app --reload
py -3.13 -m pytest -q
```

Endpoints:

- `GET /api/health`
- `GET /api/health/database`

See `docs/phase3_python_integration.md`.

## Phase 4: Specialist agents

Phase 4 provides the read-only domain specialist layer:

- `ALLOCATION_AGENT` investigates allocation shortages and reallocation eligibility.
- `INTERFACE_MONITORING_AGENT` investigates interface failures and reprocessing eligibility.
- `AgentRegistry` provides extensible agent lookup.
- Agent results include structured findings, evidence, and chronological execution trace events.

Both agents only execute approved tools from `ToolRegistry`. They cannot update allocation,
inventory, interface, or operational data.

Run specialist tests:

```text
cd backend
py -3.15 -m pytest -q
```

See `docs/phase4_specialist_agents.md`.

## Phase 5: Supervisor and agentic loop

Phase 5 provides bounded supervisor orchestration:

- Allocation, interface, and cross-module investigation routing
- Allocation and Interface specialist delegation
- Maximum iteration and tool-call limits
- Per-tool execution timeout
- Persistent in-memory interaction history and execution trace
- Evidence-based supervisor report aggregation
- Investigation, trace, and report REST endpoints

No operational WMS data is modified and no reprocessing or allocation action is executed.
Gemini integration belongs to Phase 6.

Endpoints:

- `POST /api/investigations`
- `GET /api/investigations/{investigation_id}`
- `GET /api/investigations/{investigation_id}/trace`
- `GET /api/investigations/{investigation_id}/report`

See `docs/phase5_supervisor_loop.md`.

## Phase 6: LLM integration

Phase 6 adds provider-independent evidence reporting:

- `LlmProvider` abstraction
- Deterministic mock provider
- Gemini provider using `google-genai`
- Planning and final-report LLM calls
- Retained provider/model/status information
- Pydantic validation of structured final reports
- Safe fallback when Gemini configuration or provider calls fail

Set `LLM_PROVIDER=mock` for deterministic local testing or `LLM_PROVIDER=gemini` with
`GEMINI_API_KEY` for Gemini. Never commit `.env`.

See `docs/phase6_llm_integration.md`.

## Phase 7: Frontend console

The React/Vite operational console is located in `frontend/`.

Start:

```text
cd backend
py -3.15 -m uvicorn app.main:app --host 127.0.0.1 --port 8000

cd ../frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

The console provides:

- Oracle/database status
- Operational metric cards
- Allocation, interface, and cross-module investigation forms
- Agent activity status
- Chronological execution trace
- Investigation report display

Validation:

```text
npm test
npm run build
```

See `docs/phase7_frontend_console.md`.

## Phase 8: Testing and documentation

Phase 8 adds:

- Backend unit and workflow tests
- Frontend component test
- Three Playwright browser journeys
- Oracle, Docker, Node, and Playwright capability evidence
- Demo and reset instructions
- Runtime validation report

Run the canonical suites:

```text
cd backend
py -3.15 -m pytest -q

cd ../frontend
npm test
npm run build
npm run test:e2e
```

See `docs/phase8_demo.md` and `docs/runtime-validation-report.md`.
