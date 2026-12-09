# account-isolation

- Time (Asia/Tehran): 2026-11-19T20:21:40.360667+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:8080
- Result: PASS

- Local demo records are scoped by /auth/me user ID: a second authenticated account cannot see the first account car; signing back in restores the original record.

Browser errors: none

API fixture: original users-management-api source, commit 1d7d605, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
