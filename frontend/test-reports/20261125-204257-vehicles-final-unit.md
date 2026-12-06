# vehicles-final-unit

Run all 15 auth, scheduling and vehicle checks, including scoped session-expiry errors.

- Time (Asia/Tehran): 2026-11-25T20:42:57.442874+03:30
- Command: `docker compose -p makamen-vehicles-check -f .local/compose.vehicles-check.yaml exec -T frontend node --test tests/api.test.mjs tests/schedule.test.mjs tests/vehicles.test.mjs`
- Result: PASS
- Exit code: 0

```text
✔ normalize Persian and Arabic phones; use only server-defined roles (1.309378ms)
✔ concurrent unauthorized profile requests share one refresh and retry with new bearer token (40.903445ms)
✔ expired refresh fails once without an infinite retry (1.984307ms)
✔ invalid login does not attempt token refresh (0.753447ms)
✔ validation response and network failures produce readable errors (1.695759ms)
✔ logout accepts 204 and clears the in-memory bearer token (1.38823ms)
✔ each interval lasts exactly four hours, including minute offsets and midnight (2.167222ms)
✔ saving requires days and at least one exact four-hour interval (0.45204ms)
✔ adjacent intervals are valid while overlaps and duplicate intervals are rejected (7.377659ms)
✔ legacy four-hour schedules remain usable; longer legacy schedules require explicit resaving (1.168134ms)
✔ plate normalization preserves leading zeros and sends only the five writable fields (2.109682ms)
✔ vehicle operations use bearer authentication, exact routes and partial PATCH; DELETE accepts 204 (41.70012ms)
✔ vehicle conflicts never display the phone registration error; malformed responses and permission errors are readable (3.167909ms)
✔ expired vehicle requests share the existing refresh flow and retry once with the replacement token (3.328883ms)
✔ expired refresh on a vehicle request reports session expiry instead of incorrect phone credentials (0.884153ms)
ℹ tests 15
ℹ suites 0
ℹ pass 15
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 141.735929
```
