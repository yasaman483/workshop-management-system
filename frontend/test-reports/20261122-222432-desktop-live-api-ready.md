# desktop-live-api-ready

Recheck the desktop frontend and PostgreSQL API after the application startup and migrations have completed.

- Time (Asia/Tehran): 2026-11-22T22:24:32.884772+03:30
- Command: `python tests/live_api_smoke.py http://localhost:8000 http://localhost:5173`
- Result: PASS
- Exit code: 0

```text
PASS: original API connects to its PostgreSQL database.
PASS: all five account API routes are present in OpenAPI.
PASS: Docker frontend proxies /auth/me to the original API and returns its expected 401 JSON response.
PASS: frontend serves the Persian React entry page. No records were created or changed by this check.

```
