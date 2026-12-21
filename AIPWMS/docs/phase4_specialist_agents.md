# Phase 4 Specialist Agents

## Implemented agents

### Allocation Agent

`ALLOCATION_AGENT`:

- Validates an order ID.
- Executes `get_order_allocation_details`.
- Executes `get_allocation_shortages`.
- Extracts the likely PL/SQL failure reason.
- Reports reallocation eligibility.
- Returns evidence and an actual chronological tool trace.

The agent has no write operations and cannot change allocation or inventory records.

### Interface Monitoring Agent

`INTERFACE_MONITORING_AGENT`:

- Validates an interface header ID.
- Executes `get_interface_order_details`.
- Executes `check_reprocessing_eligibility`.
- Reports error code, failed attempts, and reprocessing eligibility.
- Returns evidence and an actual chronological tool trace.

The agent has no reprocessing operation and cannot update interface records.

## Registry

`AgentRegistry` supports registration and lookup by agent name. Names are normalized and
future specialist agents can be added without redesigning the tool or evidence models.

## Tool permissions

The existing `ToolRegistry` enforces each tool's allowed agent names. Allocation tools reject
interface-agent calls, and interface tools reject allocation-agent calls.

## Validation

```text
cd backend
py -3.15 -m pytest -q
py -3.15 -m py_compile app\agents\base.py app\agents\allocation_agent.py app\agents\interface_agent.py app\agents\agent_registry.py
```

Current unit suite: 10 tests pass. Live agent database evidence remains dependent on
`python-oracledb` installation and `ORACLE_PASSWORD` configuration.
