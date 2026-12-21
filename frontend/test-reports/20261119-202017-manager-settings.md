# manager-settings

- Time (Asia/Tehran): 2026-11-19T20:20:17.905900+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:8080
- Result: PASS

- Workshop details, address, services, work days and capacity save; invalid work hours rejected; progress reaches 100% and survives reload.
- Image input rejects an invalid file, previews a PNG and supports removal.

Browser errors: none

API fixture: original users-management-api source, commit 1d7d605, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
