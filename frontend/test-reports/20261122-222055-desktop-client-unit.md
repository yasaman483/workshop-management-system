# desktop-client-unit

Verify existing API-client and four-hour schedule logic remains intact after the desktop redesign.

- Time (Asia/Tehran): 2026-11-22T22:20:55.439304+03:30
- Command: `docker run --rm --mount type=bind,source=D:\uni\Software Engineering\FrontEnd\.local\users-management-ui\frontend,target=/checks -w /checks makamen-desktop-check-frontend node --test tests/api.test.mjs tests/schedule.test.mjs`
- Result: PASS
- Exit code: 0

```text
✔ normalize Persian and Arabic phones; use only server-defined roles (3.49965ms)
✔ concurrent unauthorized profile requests share one refresh and retry with new bearer token (78.416507ms)
✔ expired refresh fails once without an infinite retry (3.430975ms)
✔ invalid login does not attempt token refresh (1.383639ms)
✔ validation response and network failures produce readable errors (2.396764ms)
✔ logout accepts 204 and clears the in-memory bearer token (2.628903ms)
✔ each interval lasts exactly four hours, including minute offsets and midnight (6.520669ms)
✔ saving requires days and at least one exact four-hour interval (1.612531ms)
✔ adjacent intervals are valid while overlaps and duplicate intervals are rejected (19.934654ms)
✔ legacy four-hour schedules remain usable; longer legacy schedules require explicit resaving (2.361221ms)
ℹ tests 10
ℹ suites 0
ℹ pass 10
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 343.900906

```
