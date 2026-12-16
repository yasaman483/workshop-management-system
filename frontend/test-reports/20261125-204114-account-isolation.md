# account-isolation

- Time (Asia/Tehran): 2026-11-25T20:41:14.034040+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:5174
- Result: PASS

- Vehicle records belong to the server-authenticated account: a second account cannot see the first account car; signing back in reloads the original server record.

Browser errors: none

API fixture: original vehicles-development source, commit cd0eab6, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
