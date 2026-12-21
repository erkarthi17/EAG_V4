# AIPWMS Phase 8 Demo

## Prerequisites

1. Oracle Database 26ai Free is reachable.
2. The AIPWMS schema and Phase 1/2 scripts are installed.
3. `ORACLE_PASSWORD` is set in `backend/.env`.
4. `python-oracledb` is available for live Oracle calls.
5. Node.js 26.13.0 or a compatible current Node runtime is available.

## Start the application

Terminal 1:

```text
cd backend
py -3.15 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```text
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173`.

## Demo scenarios

### Allocation shortage

1. Select `Allocation`.
2. Enter `SYN-ALLOC-001`.
3. Start the investigation.
4. Confirm shortage/evidence, agent trace, and recovery eligibility.

### Interface transient failure

1. Select `Interface`.
2. Enter `IF-SYN-002`.
3. Start the investigation.
4. Confirm the transient error and reprocessing eligibility.

### Cross-module investigation

1. Select `Cross-module`.
2. Enter `SYN-ALLOC-001` and `IF-SYN-002`.
3. Start the investigation.
4. Confirm that both specialist agents are represented in the trace.

## Reset Oracle data

Run while connected as `AIPWMS`:

```text
@C:\path\to\AIPWMS\database\08_reset_test_data.sql
@C:\path\to\AIPWMS\database\06_seed_test_data.sql
```

No allocation, inventory, interface, or incident operation is performed by the application.
