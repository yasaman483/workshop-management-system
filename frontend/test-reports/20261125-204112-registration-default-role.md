# registration-default-role

- Time (Asia/Tehran): 2026-11-25T20:41:12.587472+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:5174
- Result: PASS

- Public signup exposes no role field, posts only name/phone/password, uses the backend default CUSTOMER role and opens the server-selected dashboard. Desktop and mobile signup screenshots updated.

Browser errors: none

API fixture: original vehicles-development source, commit cd0eab6, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
