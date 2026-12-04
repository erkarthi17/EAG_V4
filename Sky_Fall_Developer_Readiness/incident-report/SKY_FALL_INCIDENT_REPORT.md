## Incident Report Template

```markdown
# SKY FALL Incident Report

## Timeline

- 02:36:41 - A successful login originated from 185.186.136.162.
- During the incident - A poisoned commit changed the configuration and dashboard code.
- During the incident - The stolen service token was revoked.
- During the incident - The schedule and dashboard were restored.
- At the end - A clean container replaced the poisoned container and Vega-7 stabilized.

## Root Cause

A stolen service token and weak deployment and container safeguards allowed harmful changes to reach the running system.

## Fix

- Revoked the service token.
- Preserved the poisoned commit.
- Restored the schedule and dashboard.
- Rebuilt and replaced the control container.

## Prevention

- Rotate secrets faster.
- Run tests before deployment.
- Keep secrets outside container images.
- Pin versions and require health checks.
- Audit security-sensitive commit changes.
```