# manager-registration

- Time (Asia/Tehran): 2026-11-19T21:01:07.799903+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:5174
- Result: PASS

- Manager registration posts SHOP_MANAGER, automatically logs in, loads /auth/me and opens /manager based on returned role.

Browser errors: none

API fixture: original users-management-api source, commit 1d7d605, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
