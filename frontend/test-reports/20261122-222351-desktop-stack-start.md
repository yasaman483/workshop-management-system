# desktop-stack-start

Start the existing application services after detecting the main frontend, API and database containers were stopped; retain the same Compose project and volumes.

- Time (Asia/Tehran): 2026-11-22T22:23:51.003513+03:30
- Command: `docker compose --env-file ../.env -f ../docker-compose.yml -p workshop-management-system up -d`
- Result: PASS
- Exit code: 0

```text
 Container workshop_db Starting
 Container workshop_db Started
 Container workshop_db Waiting
 Container workshop_db Healthy
 Container workshop_backend Starting
 Container workshop_backend Started
 Container workshop_frontend Starting
 Container workshop_frontend Started

```
