# SKY FALL Incident Timeline

This timeline documents the educational SKY FALL incident-repair exercise. The names and findings below belong to the simulation.

## Timeline

| Time | Event | Evidence |
|---|---|---|
| 02:36:41 | Successful login from `185.186.136.162` | Python access-log analysis |
| During the incident | The attacker used a stolen bearer token | HTTP timeline in the Phase 2 widget |
| During the incident | The stolen `svc-uplink` token was revoked | `200 OK` revoke response; later replay received `401 token revoked` |
| Around 03:08 | Poisoned commit `bea1228` appeared | Git history and `git show bea1228` |
| During the incident | The thruster schedule was found to contain unsafe values | Structural comparison in the JSON phase |
| During the incident | The thruster schedule was restored | The ground station accepted the corrected schedule |
| During the incident | The Node.js dashboard code was repaired | 9 dashboard tests passed |
| During the incident | The control container was unhealthy and running poisoned files | `docker ps`, `docker logs`, and `docker exec` |
| During the incident | A clean container image was built | `vega-control:1.4.3` built without warnings |
| At the end | The old container was replaced | The replacement became the same `vega-control` container name |
| At the end | The replacement container reported healthy | Docker health status and incident completion state |
| 04:30 | Vega-7 stabilized | Booster fired and Vega-7 began to climb |

## Key Incident Values

- Attacker IP: `185.186.136.162`
- Break-in time: `02:36:41`
- Account: `arjun.rao`
- Stolen token label: `svc-uplink`
- Stolen token ID: `tok_f316c6e710603c40`
- Poisoned commit: `bea1228`
- Last good commit: `a0906d6`
- Evidence branch: `evidence-1`
- Clean image: `vega-control:1.4.3`

## Incident Sequence

1. Repeated failures and then a successful login identified a suspicious source IP.
2. HTTP exchanges showed that the source used a stolen bearer token.
3. The token was revoked.
4. Git evidence linked the next harmful change to commit `bea1228`.
5. The thruster schedule and dashboard code were restored.
6. The old container was inspected and rebuilt safely.
7. The clean container replaced the poisoned container and became healthy.

## Evidence Sources

- Python access-log analysis
- HTTP request and response timeline
- Git log, diff, and commit metadata
- JSON structural comparison
- npm test output
- Docker history, logs, and status output