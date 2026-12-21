# Phase 3 Python Oracle Integration

## Implemented

- `backend/app/config.py` loads Oracle settings from environment variables or `backend/.env`.
- `backend/app/database.py` owns Thin-mode `python-oracledb` pooling, bind-based package calls,
  SYS_REFCURSOR conversion, and safe health checks.
- `backend/app/services/wms_service.py` exposes approved methods for Oracle package procedures.
- `backend/app/tools.py` provides seven Pydantic-validated tools with agent permissions and
  repeated-identical-call protection.
- `backend/app/main.py` exposes application and database health endpoints.

The tools never construct or execute SQL. Every operational result comes from an approved PL/SQL
package through `WmsService`.

## Database configuration

Copy `backend/.env.example` to `backend/.env` and set `ORACLE_PASSWORD`. The current local
service is `freepdb1`; use `ORACLE_SERVICE_NAME` to override it.

No password is stored in source code or in the example file.

## Python runtime

The repository environment detected Python 3.15, but `python-oracledb` requires a compatible
runtime available from pip. A Python 3.13 runtime was installed for Phase 3 compatibility.
The package could not be downloaded by the current package environment, so live Oracle validation
is pending after dependency index access is restored.

## Available tools

| Tool | Service source | Allowed agents |
|---|---|---|
| `get_recent_order_activity` | Monitoring | Supervisor, Allocation, Interface |
| `get_allocation_shortages` | Monitoring | Supervisor, Allocation |
| `get_order_allocation_details` | Allocation | Supervisor, Allocation |
| `get_interface_order_errors` | Interface | Supervisor, Interface |
| `get_last_successful_interface_time` | Interface | Supervisor, Interface |
| `calculate_order_impact` | Allocation and monitoring | Supervisor, Allocation |
| `check_reprocessing_eligibility` | Interface | Supervisor, Interface |

## Validation

```text
cd backend
py -3.15 -m pytest -q
py -3.15 -m py_compile app\config.py app\database.py app\services\wms_service.py app\tools.py app\main.py
```

Current validation: six focused tests passed. Live package calls require
`python-oracledb` installation and `ORACLE_PASSWORD`.
