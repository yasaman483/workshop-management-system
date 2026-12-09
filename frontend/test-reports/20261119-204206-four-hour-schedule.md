# four-hour-schedule

- Time (Asia/Tehran): 2026-11-19T20:42:06.867070+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:8081
- Result: PASS

- Four-hour minute-offset intervals, automatic read-only ends, empty day/interval validation, overlap/duplicate rejection, adjacent intervals, persisted days/times and dialog layout at 320/390/1440px passed.
- 20:00-24:00 boundary is accepted; intervals ending the next day are blocked; deleting a slot persists. Legacy 08:00-18:00 data is untouched until explicit resaving and then stored as four-hour slots.

Browser errors: none

API fixture: original users-management-api source, commit 1d7d605, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
