# vehicles-unit-docker

Run vehicle, auth and schedule unit checks with Node inside Docker.

- Time (Asia/Tehran): 2026-11-25T20:35:40.361329+03:30
- Command: `docker compose -p makamen-vehicles-check -f .local/compose.vehicles-check.yaml exec -T frontend node --test tests/api.test.mjs tests/schedule.test.mjs tests/vehicles.test.mjs`
- Result: PASS
- Exit code: 0

```text
✔ normalize Persian and Arabic phones; use only server-defined roles (1.434871ms)
✔ concurrent unauthorized profile requests share one refresh and retry with new bearer token (59.280505ms)
✔ expired refresh fails once without an infinite retry (3.160184ms)
✔ invalid login does not attempt token refresh (1.209425ms)
✔ validation response and network failures produce readable errors (2.877749ms)
✔ logout accepts 204 and clears the in-memory bearer token (3.43659ms)
✔ each interval lasts exactly four hours, including minute offsets and midnight (2.528606ms)
✔ saving requires days and at least one exact four-hour interval (0.617629ms)
✔ adjacent intervals are valid while overlaps and duplicate intervals are rejected (10.033862ms)
✔ legacy four-hour schedules remain usable; longer legacy schedules require explicit resaving (2.289511ms)
✔ plate normalization preserves leading zeros and sends only the five writable fields (9.574549ms)
✔ vehicle operations use bearer authentication, exact routes and partial PATCH; DELETE accepts 204 (58.45707ms)
✔ vehicle conflicts never display the phone registration error; malformed responses and permission errors are readable (3.537348ms)
✔ expired vehicle requests share the existing refresh flow and retry once with the replacement token (2.885817ms)
ℹ tests 14
ℹ suites 0
ℹ pass 14
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 191.974522
```
