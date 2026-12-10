# Manager booked appointments: build check

- Date: 2026-12-09
- Scope: frontend build after adding the manager's booked appointments section and API client call.
- Command: `docker exec workshop_frontend npm run build`
- Result: passed. Vite transformed 97 modules and generated the production bundle.
- Note: Vite reported that the main JavaScript chunk is slightly above 500 kB; this is a warning and the build completed successfully.
- Environment note: `npm` is not available in the host PowerShell PATH, so the build was run in the running frontend container.
- Backend files were not changed. No commit or push was made.
