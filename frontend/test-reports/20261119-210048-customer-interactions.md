# customer-interactions

- Time (Asia/Tehran): 2026-11-19T21:00:48.329454+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:5174
- Result: PASS

- City/service filters return matching/empty states; a car can be added and survives reload.
- Booking uses the saved car, updates upcoming card, persists after reload, and can be cancelled; saved car can be removed.

Browser errors: none

API fixture: original users-management-api source, commit 1d7d605, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
