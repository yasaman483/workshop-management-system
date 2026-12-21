# postgres-api-live-smoke

Read-only verification of the original API with PostgreSQL, OpenAPI account routes, the Docker frontend proxy and Persian React entry page.

- Time (Asia/Tehran): 2026-11-19T20:31:50.206873+03:30
- Command: `python tests/live_api_smoke.py`
- Result: PASS
- Exit code: 0

```text
PASS: original API connects to its PostgreSQL database.

PASS: all five account API routes are present in OpenAPI.

PASS: Docker frontend proxies /auth/me to the original API and returns its expected 401 JSON response.

PASS: frontend serves the Persian React entry page. No records were created or changed by this check.


```
