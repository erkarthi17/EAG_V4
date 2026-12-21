# Phase 5 Supervisor and Agentic Loop

## Implemented

`SupervisingAgent` orchestrates read-only specialist investigations:

- `allocation`: delegates to `ALLOCATION_AGENT`
- `interface`: delegates to `INTERFACE_MONITORING_AGENT`
- `cross-module`: delegates to both specialists

The supervisor:

- Validates the objective and required identifiers.
- Generates an investigation ID.
- Records interaction history and chronological trace events.
- Enforces configured iteration and tool-call limits.
- Executes specialist tools under a configurable timeout.
- Stops repeated identical tool calls through `ToolRegistry`.
- Produces a consolidated report without changing operational WMS data.

## Interaction history

Investigation state retains:

- Initial request
- Agent selection events
- Specialist agent results
- Report generation
- Completion status

The default store is process memory. Phase 6/8 may add persistent database-backed history;
the Oracle audit package is not modified in this phase.

## REST endpoints

- `POST /api/investigations`
- `GET /api/investigations/{investigation_id}`
- `GET /api/investigations/{investigation_id}/trace`
- `GET /api/investigations/{investigation_id}/report`

## Validation

```text
cd backend
py -3.15 -m pytest -q
py -3.15 -m py_compile app\agents\base.py app\agents\allocation_agent.py app\agents\interface_agent.py app\agents\agent_registry.py app\agents\supervisor_agent.py app\tools.py app\main.py
py -3.15 -m uvicorn app.main:app --host 127.0.0.1 --port 8011
```

Current validation: 18 tests pass. POST/trace/report endpoints respond successfully.

Live database evidence is not available until `python-oracledb` is installed and
`ORACLE_PASSWORD` is configured. The runtime trace correctly reports
`database_operation_failed` when Oracle is unavailable; it does not fabricate evidence.

Gemini/provider integration and real multi-LLM agentic calls begin in Phase 6.
