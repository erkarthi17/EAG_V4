# Phase 1 Environment Discovery

## Detected environment

| Item | Result |
|---|---|
| Project | AIPWMS |
| Operating system | Windows |
| Python | 3.15.2 |
| Node.js | 26.13.0 |
| npm | 11.20.0 |
| Oracle database | Oracle AI Database 26ai Free, `23.26.4.0.0` |
| Oracle connection name | `APIWMS` |
| Database name / service | `FREEPDB1` / `freepdb1` |
| Connected session user | `AIPWMS` |
| AUTOCOMMIT | OFF |

The SQL Developer client version is not the same as the Oracle Database version.
The baseline scripts use Oracle 19c-compatible SQL and PL/SQL constructs.

## Access and schema

The active `AIPWMS` connection already has a dedicated schema/user and has:

- `CREATE SESSION`
- `CREATE TABLE`
- `CREATE VIEW`
- `CREATE SEQUENCE`
- `CREATE PROCEDURE`
- `CREATE TRIGGER`

The connected account does not have `CREATE USER`, so it could not be used to create or
replace the schema. `01_create_user.sql` is retained as a DBA setup script for a fresh
machine or environment.

## Phase 1 completion

Phase 1 created and validated:

- Twelve Oracle tables.
- Project-specific indexes and check constraints.
- Eleven sequences.
- Repeatable synthetic WMS records.
- Allocation shortage, inactive stock, interface validation, transient failure,
  duplicate message, and delayed processing scenarios.

## SQLcl commands

Run these while connected as `AIPWMS`:

```text
@C:\path\to\AIPWMS\database\02_create_tables.sql
@C:\path\to\AIPWMS\database\03_create_indexes.sql
@C:\path\to\AIPWMS\database\04_create_sequences.sql
@C:\path\to\AIPWMS\database\06_seed_test_data.sql
@C:\path\to\AIPWMS\database\07_validation_queries.sql
```

To restore only the synthetic operational and audit data:

```text
@C:\path\to\AIPWMS\database\08_reset_test_data.sql
@C:\path\to\AIPWMS\database\06_seed_test_data.sql
```
