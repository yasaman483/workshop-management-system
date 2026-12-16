# four-hour-schedule-unit

Verify exact four-hour durations, same-day limits, required fields, overlap rejection, adjacency and legacy data handling.

- Time (Asia/Tehran): 2026-11-19T20:41:51.238199+03:30
- Command: `docker run --rm --mount type=bind,source=D:\uni\Software Engineering\FrontEnd,target=/app -w /app node:24-alpine node --test tests/schedule.test.mjs`
- Result: PASS
- Exit code: 0

```text
✔ each interval lasts exactly four hours, including minute offsets and midnight (7.430169ms)
✔ saving requires days and at least one exact four-hour interval (1.897846ms)
✔ adjacent intervals are valid while overlaps and duplicate intervals are rejected (22.412771ms)
✔ legacy four-hour schedules remain usable; longer legacy schedules require explicit resaving (3.252916ms)
ℹ tests 4
ℹ suites 0
ℹ pass 4
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 316.274783

```
