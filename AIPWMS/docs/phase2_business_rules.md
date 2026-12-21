# Phase 2 PL/SQL Business Rules

## Implemented packages

### PKG_AIPWMS_ALLOCATION

- Retrieves order and line allocation details.
- Retrieves generation shortages.
- Classifies allocation failures:
  - Invalid or unmastered SKU
  - Inactive stock
  - Insufficient available stock
  - Existing reservations
- Checks stock availability.
- Checks whether another allocation attempt is eligible.
- Retrieves allocation history.

### PKG_AIPWMS_INTERFACE

- Lists interface failures.
- Retrieves interface headers and lines.
- Retrieves process history.
- Classifies interface status and inactivity.
- Retrieves the last successful interface time.
- Applies reprocessing eligibility rules:
  - Successful and duplicate messages are not eligible.
  - Validation errors require correction.
  - Transient failures are eligible only within three failed attempts.
  - Pending messages require processing gates.

### PKG_AIPWMS_MONITORING

- Returns recent order activity.
- Lists new orders.
- Lists open allocation shortages.
- Lists pending interface orders.
- Uses a configurable 30-minute processing inactivity threshold.
- Returns open operational exceptions by severity.

### PKG_AIPWMS_AUDIT

- Starts investigations.
- Records agent/tool executions.
- Completes investigations.
- Retrieves investigation and execution history.

The audit package is the only Phase 2 package that performs writes. Read-only analysis
packages do not commit transactions. Audit procedures explicitly commit controlled audit
records.

## Simplified MVP assumptions

- Reserved quantity is deducted from the available quantity by the inventory data model.
- The rules do not reproduce a specific Blue Yonder Dispatcher implementation.
- Invalid SKU is inferred when no inventory row exists for a SKU.
- Inactive stock is inferred from inventory with `STOCK_STATUS = 'INACTIVE'`.
- Transient interface retry limit is three failed attempts.
- Interface inactivity threshold defaults to 30 minutes.

## Validation

Run while connected as `AIPWMS`:

```text
@C:\path\to\AIPWMS\database\05_create_packages.sql
@C:\path\to\AIPWMS\database\09_validate_packages.sql
```
