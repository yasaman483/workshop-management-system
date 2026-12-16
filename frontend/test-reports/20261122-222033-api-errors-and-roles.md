# api-errors-and-roles

- Time (Asia/Tehran): 2026-11-22T22:20:33.186333+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:5174
- Result: PASS

- Real backend responses for disabled account (403) and lockout (429) appear in Persian; unauthenticated admin access redirects to login.
- A real SHOP_MANAGER account redirects to its server role; duplicate registration (409) is shown without creating a local fake account.
- Injected 503 fault verifies the frontend shows service failure and stays on login; this one fault response is simulated, other requests use original API routes.

Browser errors: none

API fixture: original users-management-api source, commit 1d7d605, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 403 (Forbidden)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 429 (Too Many Requests)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 409 (Conflict)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 503 (Service Unavailable)
