# SKY FALL: Developer Readiness

## Folder Purpose

`sky_fall_developer_readiness` contains the completed pre-read incident-repair exercise that prepares learners for EAG V4.

It is separate from the main course modules. SKY FALL provides hands-on practice in:

- Python log analysis
- HTTP requests and bearer authentication
- Git history and evidence preservation
- JSON parsing and validation
- Node.js application repair and testing
- Docker containerization and deployment
- Incident reporting

This repository describes an educational scenario. Names and findings such as `arjun.rao`, `bea1228`, and `svc-uplink` belong to the exercise and must not be presented as real-world accusations.

## Scenario

At 03:30 on 6 November 2026, Vega-7 began tumbling. An unauthorized login was followed by uplink commands, configuration damage, and loss of the auto-booster.

The objective was to:

1. Identify the attacker and compromised account.
2. Stop unauthorized uplink access.
3. Preserve evidence in Git.
4. Restore the thruster schedule and dashboard code.
5. Replace the poisoned container with a clean deployment.
6. Produce a clear incident report.

## Key Findings

| Area | Finding |
|---|---|
| Attacker IP | `185.186.136.162` |
| Break-in time | `02:36:41` |
| Account used | `arjun.rao` |
| Stolen token label | `svc-uplink` |
| Poisoned commit | `bea1228` |
| Last good commit | `a0906d6` |
| Evidence branch | `evidence-1` |
| Clean container image | `vega-control:1.4.3` |

## Phase 1: Python

### Objective

Analyze the access log and identify the IP address that failed to authenticate repeatedly, came from outside the staff `10.20` range, and eventually produced a successful login.

### Concepts covered

- Variables and strings
- Numbers and arithmetic
- Lists and dictionary lookups
- `split()` and `replace()`
- `for` loops and `if` statements
- Counting and sorting
- File iteration
- Parser and runtime error diagnosis

### Core analysis pattern

```python
failures = {}

for line in open("access.log"):
    parts = line.split()
    ip = parts[1]
    status = parts[-1].replace("status=", "")

    if status != "200":
        failures[ip] = failures.get(ip, 0) + 1

for ip in sorted(failures, key=failures.get, reverse=True):
    print(ip, failures[ip])
```

### Outcome

- Attacker IP: `185.186.136.162`
- Successful login time: `02:36:41`
- Account: `arjun.rao`

## Phase 2: HTTP

### Objective

Identify and revoke the stolen bearer token used to send uplink commands.

### Concepts covered

- Client and server exchanges
- URL schemes, hosts, paths, ports, and queries
- GET and POST methods
- Status codes
- Headers and JSON bodies
- Authorization and bearer authentication
- HTTP request and response structure

### Suspicious activity

Requests from `185.186.136.162` carrying the stolen `svc-uplink` token were marked as suspicious. Requests with no bearer token or a different token were not marked.

### Stolen token

- Token ID: `tok_f316c6e710603c40`
- Token label: `svc-uplink`

### Revoke request

```http
POST /api/v1/tokens/revoke
Authorization: Bearer adm_4cf7b119bf7c19fe90a2
Content-Type: application/json
```

```json
{
  "token_id": "tok_f316c6e710603c40"
}
```

### Outcome

The revoke request returned `200 OK`. A replay of the attacker request received:

```text
401 Unauthorized
{"error":"token_revoked","message":"token revoked"}
```

## Phase 3: Git

### Objective

Find the poisoned commit, identify the files it changed, verify that the author line was unreliable, preserve evidence, and avoid destructive history operations.

### Concepts covered

- Working tree and staging area
- Repositories and commits
- Branches and SHAs
- `git log`, `git show`, `git diff`, and `git blame`
- Author and committer identity fields
- Remotes and force pushes
- Reversible and destructive Git operations

### Evidence-preserving command

```bash
git branch evidence-1 bea1228
```

### Poisoned commit

- Commit: `bea1228`
- Author name: `Arjun Rao`
- Author email: `arjun.rao6@mail-relay.example`
- Committer: `deploy-bot`
- Last good commit: `a0906d6`

Changed files:

- `dashboard/src/monitor.js`
- `dashboard/src/telemetry.js`
- `ground/config/thruster_schedule.json`

### Conclusion

The commit author line was forged or unreliable. Git author names are text and are not proof of identity.

The scenario associated the attack with the stolen service token rather than proving that Arjun Rao personally made the commit.

### Dangerous operations avoided

- `git reset --hard`
- `git push --force`
- `git rebase`
- `git commit --amend`
- `git filter-branch`
- `git gc --prune=now`
- `git branch -D`

## Phase 4: JSON

### Objective

Repair the thruster schedule, restore syntax and approved values, and prevent unsafe configuration from being uploaded.

### Concepts covered

- JSON objects and arrays
- JSON string, number, boolean, and null types
- Strict syntax and trailing commas
- JSON paths
- `JSON.parse` and `JSON.stringify`
- Parser errors
- Structural comparison
- Value validation

### Restored values

| Path | Approved value |
|---|---|
| `limits.min_perigee_km` | `380` |
| `burns[0].duration_s` | `73` |
| `burns[2].enabled` | `true` |
| `burns[4].delta_v_mps` | `1.4` |

### Safety rules

- Minimum perigee must remain at least `300 km`.
- Delta-v values must be non-negative and within the configured maximum.
- Safe mode must remain enabled.
- Burns that should fire must have a positive duration.

Valid JSON is not necessarily safe. Syntax was validated before operational values were compared and uploaded.

### Outcome

The repaired thruster schedule passed parsing and was accepted by the ground station.

## Phase 5: Node.js and Frontend

### Objective

Repair the dashboard's telemetry and auto-booster code, run tests, verify sample frames, and deploy only a tested build.

### Concepts covered

- Node.js outside the browser
- JavaScript variables, functions, objects, arrays, and comparisons
- CommonJS `module.exports` and `require`
- npm scripts and `package.json`
- JSON parsing
- Stack traces
- Fail-safe handling
- Frontend fetches
- Test-before-deploy workflows

### Telemetry repair

Restored numeric fields in `dashboard/src/telemetry.js`:

- `altitude_km`
- `perigee_km`

The parser also retained attitude and battery fields.

### Monitor repair

Restored in `dashboard/src/monitor.js`:

- `MIN_ALT_KM = 400`
- `config.autoBooster = true`
- Missing-frame and invalid-altitude guards
- Low-altitude comparison

```javascript
if (!frame || !Number.isFinite(frame.altitude_km)) return;

if (frame.altitude_km < MIN_ALT_KM) {
    booster.fire();
}
```

### Verification

- 9 dashboard tests ran.
- 9 tests passed.
- Malformed JSON was skipped safely.
- Two low-altitude readings triggered two booster actions.
- The live dashboard deployment succeeded.

## Phase 6: Containers

### Objective

Replace the poisoned `vega-control:1.4.2` container with a clean, pinned, health-monitored image.

### Concepts covered

- Images versus containers
- Image layers
- Dockerfiles
- Build context and `.dockerignore`
- Exact image tags and base-image versions
- Non-root users
- Health checks
- Runtime environment variables and secrets
- Container swaps

### Findings from the old container

- Container status: unhealthy
- Process user: `root`
- Base image: unpinned `node:22`
- No useful health check
- Poised height check and dashboard code remained active
- A revoked token was embedded in an old image layer

### Dockerfile outcome

```dockerfile
FROM node:22.11.0
WORKDIR /app

COPY package*.json ./
RUN npm ci --omit=dev

COPY . .
ENV NODE_ENV=production

USER node
HEALTHCHECK CMD wget -qO- http://localhost:8080/health
CMD ["node", "src/server.js"]
```

The Dockerfile contains no token or other secret.

### Build-context protection

`.dockerignore` contains:

```text
node_modules
.git
*.log
.env
```

### Secret delivery

The token remains outside the image and is passed when the container starts:

```bash
docker run -d \
  --name vega-control \
  -p 8080:8080 \
  --env-file .env \
  vega-control:1.4.3
```

### Replacement order

1. Inspect the old container and image.
2. Build the clean replacement image.
3. Verify that no secret or warning remains.
4. Stop the old container.
5. Remove the old container.
6. Start `vega-control:1.4.3` with the runtime secret.
7. Wait for status `healthy`.

### Outcome

- Clean image: `vega-control:1.4.3`
- Container name: `vega-control`
- Runtime secret: supplied with `--env-file`
- Image does not contain the secret
- Container runs as `node`
- Container health check is present
- The replacement reports healthy

## Phase 7: Debrief

### Incident timeline

- `02:36:41` - A successful login originated from `185.186.136.162`.
- The attacker used a stolen bearer token.
- A poisoned commit altered the configuration and dashboard code.
- The stolen token was revoked.
- The thruster schedule was restored.
- The dashboard code was repaired and tested.
- A clean container replaced the poisoned container.
- Vega-7 stabilized and began to climb.

### Root cause

The incident was possible because a service token was exposed or stolen, security-sensitive changes reached the running environment, author metadata was forgeable, and deployment controls did not prevent or detect the bad state early enough.

### Fix

- Revoked the stolen token.
- Preserved evidence in Git.
- Restored the thruster schedule.
- Repaired telemetry and auto-booster code.
- Ran tests before deployment.
- Rebuilt the container without embedded secrets.
- Replaced the old container with a healthy clean container.

### Prevention

- Implement faster token revocation and rotation.
- Add commit author/committer verification for sensitive changes.
- Require tests before deployment.
- Validate JSON syntax and operational values.
- Keep secrets outside image layers.
- Pin base and application versions.
- Run containers with least privilege.
- Require health checks for live services.
- Preserve evidence before rewriting Git history.
- Use a repeatable and auditable rebuild-and-swap procedure.

## Skills Demonstrated

- Python log processing
- HTTP request and response analysis
- Bearer-token authentication
- Git history, diffs, evidence, and branches
- JSON parsing and structural validation
- JavaScript and Node.js repair
- npm test execution
- Dockerfiles and build contexts
- Container health and runtime configuration
- Incident timeline, root-cause, fix, and prevention reporting

## Evidence to Retain

- Python findings and log-analysis code
- HTTP suspicious-request list
- Revocation request and verification response
- Git poison commit and evidence branch
- Restored JSON schedule
- Node.js test output
- Docker build and history output
- Healthy container status
- Incident report

## Recommended Folder Structure

```text
sky_fall_developer_readiness/
├── README.md
├── evidence/
│   ├── incident-timeline.md
│   ├── git-evidence.md
│   └── restored-values.md
├── screenshots/
│   ├── python-log-analysis.png
│   ├── revoked-token.png
│   ├── docker-history.png
│   └── healthy-container.png
├── artifacts/
│   ├── thruster_schedule.json
│   ├── Dockerfile
│   └── .dockerignore
└── incident-report/
    └── SKY_FALL_INCIDENT_REPORT.md
```