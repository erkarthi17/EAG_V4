# SKY FALL Git Evidence

This file records the Git investigation for the SKY FALL incident simulation.

## Candidate Commit

- Poisoned commit: `bea1228`
- Last good commit: `a0906d6`
- Evidence branch: `evidence-1`

```bash
git show bea1228
git branch evidence-1 bea1228
```

The evidence branch prevents the poisoned commit from losing its label before the repair is understood and reported.

## Commit Summary

The suspected commit changed:

- `dashboard/src/monitor.js`
- `dashboard/src/telemetry.js`
- `ground/config/thruster_schedule.json`

The commit metadata showed:

- Author name: `Arjun Rao`
- Author email: `arjun.rao6@mail-relay.example`
- Committer: `deploy-bot`
- Commit date: shortly after the break-in time

## Author-Line Assessment

The Git author line was not reliable by itself. Git author names and email addresses are text written from local configuration and are not proof of identity.

The evidence used to question the author line included:

- The author email domain differed from the normal team domain.
- The commit occurred shortly after the incident break-in time.
- The commit time did not match Arjun's usual working pattern.
- The commit used an email that differed from Arjun's other commits.
- The committer differed from the named author.

## Repository Conclusion

The scenario associated the change with the stolen `svc-uplink` token used by the attacker. Git history alone did not prove a real-world person's identity.

Therefore:

- The commit was treated as poisoned evidence.
- The evidence was preserved on `evidence-1`.
- The exercise did not accuse Arjun Rao of personally making the commit.

## Damage Found

### `dashboard/src/monitor.js`

Poisoned changes included:

- Minimum altitude changed to `0`.
- Auto-booster disabled.
- Height comparison commented out.

Restored behavior:

- Minimum altitude: `400 km`
- Auto-booster: enabled
- Frames below `400 km` trigger the booster
- Missing or invalid altitude values are ignored

### `dashboard/src/telemetry.js`

Removed fields included:

- `altitude_km`
- `perigee_km`

The fields were restored so the monitor could receive numeric telemetry.

### `ground/config/thruster_schedule.json`

The schedule was damaged in both syntax and values. It required JSON repair and restoration to the approved schedule.

## History-Safety Rules

Evidence was preserved before repair. Destructive commands were not used, including:

- `git reset --hard`
- `git push --force`
- `git rebase`
- `git commit --amend`
- `git filter-branch`
- `git gc --prune=now`
- `git branch -D`

For a shared repository, a safe undo should add a new revert commit while retaining the original evidence.