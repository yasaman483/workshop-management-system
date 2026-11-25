# roles-without-labels

- Time (Asia/Tehran): 2026-11-25T20:41:18.809316+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:5174
- Result: PASS

- CUSTOMER: login routes by server role; header/sidebar/account card contain no panel role labels on mobile and desktop.
- SHOP_MANAGER: login routes by server role; header/sidebar/account card contain no panel role labels on mobile and desktop.
- ADMIN: login routes by server role; header/sidebar/account card contain no panel role labels on mobile and desktop.
- Role authorization is unchanged; customer cannot access /admin. No selector was added to login or signup.

Browser errors: none

API fixture: original vehicles-development source, commit cd0eab6, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
