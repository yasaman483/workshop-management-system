# Develop Compose startup check

- Command: `docker compose --project-name users-management-ui --project-directory <develop-checkout> -f <develop-checkout>/docker-compose.yml up -d --build`
- Result: frontend and backend images built; database, backend, and frontend containers started.
- Frontend smoke check: `GET http://localhost:5173` returned HTTP 200.
- Backend smoke check: `GET http://localhost:8000/docs` returned HTTP 200.
- Database container reported healthy.
- The stack uses the `develop` checkout at `D:\uni\Software Engineering\FrontEnd\.local\develop-workshops-fix`.
