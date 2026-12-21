# Phase 7 Frontend Console

## Implemented

- React 19 + TypeScript + Vite operational dashboard
- Oracle health indicator
- Operational metrics for monitored orders and exceptions
- Allocation, interface, and cross-module investigation form
- Supervisor and specialist agent activity panel
- Expandable chronological execution trace
- Investigation report panel
- FastAPI REST API client

## API integration

The frontend defaults to `http://127.0.0.1:8000`. Override with:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Copy `frontend/.env.example` to `frontend/.env.local` when a different backend host is used.

## Validation

Frontend:

```text
cd frontend
npm test
npm run build
npm run dev -- --host 127.0.0.1 --port 5173
```

Backend:

```text
cd backend
py -3.15 -m pytest -q
py -3.15 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Current validation:

- 1 frontend component test passed.
- Vite production build passed.
- 23 backend tests passed.
- Dashboard, database-health, and frontend development server endpoints responded.
- Live Oracle metrics remain unavailable until `python-oracledb` and credentials are configured.
