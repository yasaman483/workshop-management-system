# customer-interactions

- Time (Asia/Tehran): 2026-11-25T20:41:03.341693+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:5174
- Result: PASS

- City/service filters return matching/empty states; a car can be added and survives reload.
- Booking uses the saved car, updates upcoming card, persists after reload, and can be cancelled; saved car can be removed.

Browser errors: none

API fixture: original vehicles-development source, commit cd0eab6, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
