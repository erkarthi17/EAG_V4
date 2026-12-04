# SKY FALL Restored Values

This file records the operational values restored after the SKY FALL JSON and application repair.

## Thruster Schedule

The approved schedule is restored from the last good commit, `a0906d6`.

| JSON path | Poisoned value | Approved value | Status |
|---|---:|---:|---|
| `limits.min_perigee_km` | `120` | `380` | Restored |
| `burns[0].duration_s` | `0` | `73` | Restored |
| `burns[2].enabled` | `false` | `true` | Restored |
| `burns[4].delta_v_mps` | `-1.4` | `1.4` | Restored |

## Syntax Repairs

The poisoned JSON file also contained:

- A missing comma after `B-02.duration_s`
- A trailing comma after the `B-04.enabled` value

Both syntax issues were removed before validation.

## Operational Safety Rules

- `delta_v_mps` for each burn must be at least `0` and no greater than `limits.max_delta_v_mps`.
- `limits.min_perigee_km` must be at least `300 km`.
- `safe_mode.enabled` must be `true`.
- A burn that should fire must have `duration_s` greater than `0`.

## Dashboard Values

| File | Restored setting |
|---|---|
| `dashboard/src/monitor.js` | `MIN_ALT_KM = 400` |
| `dashboard/src/monitor.js` | `config.autoBooster = true` |
| `dashboard/src/monitor.js` | Fire when `altitude_km < MIN_ALT_KM` |
| `dashboard/src/telemetry.js` | Parse `altitude_km` as a number |
| `dashboard/src/telemetry.js` | Parse `perigee_km` as a number |

## Verification

- JSON parsing succeeded.
- JSON values were compared structurally with the approved schedule.
- 9 Node.js dashboard tests passed.
- The sample telemetry run fired the booster only for readings below `400 km`.
- The ground station accepted the schedule.

## Container Values

| Setting | Approved value |
|---|---|
| Application image | `vega-control:1.4.3` |
| Base image | `node:22.11.0` |
| Container user | `node` |
| Health endpoint | `/health` |
| Secret delivery | `--env-file .env` |
| Secret in image | Not present |
| Container status | Healthy |

## Restoration Principle

A valid JSON file is not automatically safe. Syntax validation and structural comparison must be followed by operational value checks before upload or deployment.