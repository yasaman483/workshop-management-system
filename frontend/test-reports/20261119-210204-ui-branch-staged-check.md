# ui-branch-staged-check

Check the staged monorepo integration for whitespace errors before its local commit.

- Time (Asia/Tehran): 2026-11-19T21:02:04.972500+03:30
- Command: `git diff --cached --check`
- Result: FAIL
- Exit code: 2

```text
frontend/.dockerignore:9: new blank line at EOF.
frontend/.gitignore:9: new blank line at EOF.
frontend/public/fonts/OFL.txt:21: trailing whitespace.
+fonts, including any derivative works, can be bundled, embedded,
frontend/test-reports/20261119-194251-initial-docker-build.md:11: trailing whitespace.
+ Image frontend-frontend Building
frontend/test-reports/20261119-194251-initial-docker-build.md:34: trailing whitespace.
+   9 |
frontend/test-reports/20261119-194312-react-compose-build.md:11: trailing whitespace.
+ Image frontend-frontend Building
frontend/test-reports/20261119-194312-react-compose-build.md:54: trailing whitespace.
+#9 6.385
frontend/test-reports/20261119-194312-react-compose-build.md:56: trailing whitespace.
+#9 6.385
frontend/test-reports/20261119-194312-react-compose-build.md:59: trailing whitespace.
+#9 6.391
frontend/test-reports/20261119-194312-react-compose-build.md:82: trailing whitespace.
+#13 0.556
frontend/test-reports/20261119-194312-react-compose-build.md:85: trailing whitespace.
+#13 0.556
frontend/test-reports/20261119-194312-react-compose-build.md:112: trailing whitespace.
+ Image frontend-frontend Built
frontend/test-reports/20261119-194312-react-compose-build.md:113: trailing whitespace.
+ Network frontend_default Creating
frontend/test-reports/20261119-194312-react-compose-build.md:114: trailing whitespace.
+ Network frontend_default Creating
frontend/test-reports/20261119-194312-react-compose-build.md:115: trailing whitespace.
+ Network frontend_default Created
frontend/test-reports/20261119-194312-react-compose-build.md:116: trailing whitespace.
+ Network frontend_default Created
frontend/test-reports/20261119-194312-react-compose-build.md:117: trailing whitespace.
+ Container frontend-frontend-1 Creating
frontend/test-reports/20261119-194312-react-compose-build.md:118: trailing whitespace.
+ Container frontend-frontend-1 Created
frontend/test-reports/20261119-194312-react-compose-build.md:119: trailing whitespace.
+ Container frontend-frontend-1 Starting
frontend/test-reports/20261119-194312-react-compose-build.md:120: trailing whitespace.
+ Container frontend-frontend-1 Started
frontend/test-reports/20261119-194951-complete-docker-build.md:11: trailing whitespace.
+ Image frontend-frontend Building
frontend/test-reports/20261119-194951-complete-docker-build.md:55: trailing whitespace.
+#13 0.507
frontend/test-reports/20261119-194951-complete-docker-build.md:58: trailing whitespace.
+#13 0.507
frontend/test-reports/20261119-194951-complete-docker-build.md:84: trailing whitespace.
+ Image frontend-frontend Built
frontend/test-reports/20261119-194951-complete-docker-build.md:85: trailing whitespace.
+ Container frontend-frontend-1 Recreate
frontend/test-reports/20261119-194951-complete-docker-build.md:86: trailing whitespace.
+ Container frontend-frontend-1 Recreated
frontend/test-reports/20261119-194951-complete-docker-build.md:87: trailing whitespace.
+ Container frontend-frontend-1 Starting
frontend/test-reports/20261119-194951-complete-docker-build.md:88: trailing whitespace.
+ Container frontend-frontend-1 Started
frontend/test-reports/20261119-195137-responsive-routes.md:32: trailing whitespace.
+Error: element(s) not found
frontend/test-reports/20261119-195137-responsive-routes.md:83: new blank line at EOF.
frontend/test-reports/20261119-195146-customer-interactions.md:45: new blank line at EOF.
frontend/test-reports/20261119-195217-manager-settings.md:45: new blank line at EOF.
frontend/test-reports/20261119-195325-accessibility-rebuild.md:11: trailing whitespace.
+ Image frontend-frontend Building
frontend/test-reports/20261119-195325-accessibility-rebuild.md:55: trailing whitespace.
+#13 0.499
frontend/test-reports/20261119-195325-accessibility-rebuild.md:58: trailing whitespace.
+#13 0.499
frontend/test-reports/20261119-195325-accessibility-rebuild.md:84: trailing whitespace.
+ Image frontend-frontend Built
frontend/test-reports/20261119-195325-accessibility-rebuild.md:85: trailing whitespace.
+ Container frontend-frontend-1 Recreate
frontend/test-reports/20261119-195325-accessibility-rebuild.md:86: trailing whitespace.
+ Container frontend-frontend-1 Recreated
frontend/test-reports/20261119-195325-accessibility-rebuild.md:87: trailing whitespace.
+ Container frontend-frontend-1 Starting
frontend/test-reports/20261119-195325-accessibility-rebuild.md:88: trailing whitespace.
+ Container frontend-frontend-1 Started
frontend/test-reports/20261119-195530-visual-refinement-build.md:11: trailing whitespace.
+ Image frontend-frontend Building
frontend/test-reports/20261119-195530-visual-refinement-build.md:57: trailing whitespace.
+#13 0.494
frontend/test-reports/20261119-195530-visual-refinement-build.md:60: trailing whitespace.
+#13 0.494
frontend/test-reports/20261119-195530-visual-refinement-build.md:86: trailing whitespace.
+ Image frontend-frontend Built
frontend/test-reports/20261119-195530-visual-refinement-build.md:87: trailing whitespace.
+ Container frontend-frontend-1 Recreate
frontend/test-reports/20261119-195530-visual-refinement-build.md:88: trailing whitespace.
+ Container frontend-frontend-1 Recreated
frontend/test-reports/20261119-195530-visual-refinement-build.md:89: trailing whitespace.
+ Container frontend-frontend-1 Starting
frontend/test-reports/20261119-195530-visual-refinement-build.md:90: trailing whitespace.
+ Container frontend-frontend-1 Started
frontend/test-reports/20261119-201819-auth-api-docker-build.md:11: trailing whitespace.
+ Image frontend-frontend Building
frontend/test-reports/20261119-201819-auth-api-docker-build.md:54: trailing whitespace.
+#13 0.408
frontend/test-reports/20261119-201819-auth-api-docker-build.md:57: trailing whitespace.
+#13 0.408
frontend/test-reports/20261119-201819-auth-api-docker-build.md:83: trailing whitespace.
+ Image frontend-frontend Built
frontend/test-reports/20261119-201819-auth-api-docker-build.md:84: trailing whitespace.
+ Container frontend-frontend-1 Recreate
frontend/test-reports/20261119-201819-auth-api-docker-build.md:85: trailing whitespace.
+ Container frontend-frontend-1 Recreated
frontend/test-reports/20261119-201819-auth-api-docker-build.md:86: trailing whitespace.
+ Container frontend-frontend-1 Starting
frontend/test-reports/20261119-201819-auth-api-docker-build.md:87: trailing whitespace.
+ Container frontend-frontend-1 Started
frontend/test-reports/20261119-201955-responsive-routes.md:33: new blank line at EOF.
frontend/test-reports/20261119-202009-authentication.md:19: new blank line at EOF.
frontend/test-reports/20261119-202015-customer-interactions.md:17: new blank line at EOF.
frontend/test-reports/20261119-202017-manager-settings.md:17: new blank line at EOF.
frontend/test-reports/20261119-202020-admin-panels.md:17: new blank line at EOF.
frontend/test-reports/20261119-202022-api-errors-and-roles.md:29: new blank line at EOF.
frontend/test-reports/20261119-202031-manager-registration.md:16: new blank line at EOF.
frontend/test-reports/20261119-202140-account-isolation.md:17: new blank line at EOF.
frontend/test-reports/20261119-203041-backend-compose-start.md:11: trailing whitespace.
+ Image workshop-management-system-backend Building
frontend/test-reports/20261119-203041-backend-compose-start.md:152: trailing whitespace.
+#9 43.70
frontend/test-reports/20261119-203041-backend-compose-start.md:175: trailing whitespace.
+ Image workshop-management-system-backend Built
frontend/test-reports/20261119-203041-backend-compose-start.md:176: trailing whitespace.
+ Network workshop-management-system_default Creating
frontend/test-reports/20261119-203041-backend-compose-start.md:177: trailing whitespace.
+ Volume workshop-management-system_postgres_data Creating
frontend/test-reports/20261119-203041-backend-compose-start.md:178: trailing whitespace.
+ Network workshop-management-system_default Creating
frontend/test-reports/20261119-203041-backend-compose-start.md:179: trailing whitespace.
+ Volume workshop-management-system_postgres_data Creating
frontend/test-reports/20261119-203041-backend-compose-start.md:180: trailing whitespace.
+ Volume workshop-management-system_postgres_data Created
frontend/test-reports/20261119-203041-backend-compose-start.md:181: trailing whitespace.
+ Volume workshop-management-system_postgres_data Created
frontend/test-reports/20261119-203041-backend-compose-start.md:182: trailing whitespace.
+ Network workshop-management-system_default Created
frontend/test-reports/20261119-203041-backend-compose-start.md:183: trailing whitespace.
+ Network workshop-management-system_default Created
frontend/test-reports/20261119-203041-backend-compose-start.md:184: trailing whitespace.
+ Container workshop_db Creating
frontend/test-reports/20261119-203041-backend-compose-start.md:185: trailing whitespace.
+ Container workshop_db Created
frontend/test-reports/20261119-203041-backend-compose-start.md:186: trailing whitespace.
+ Container workshop_backend Creating
frontend/test-reports/20261119-203041-backend-compose-start.md:187: trailing whitespace.
+ Container workshop_backend Created
frontend/test-reports/20261119-203041-backend-compose-start.md:188: trailing whitespace.
+ Container workshop_db Starting
frontend/test-reports/20261119-203041-backend-compose-start.md:189: trailing whitespace.
+ Container workshop_db Started
frontend/test-reports/20261119-203041-backend-compose-start.md:190: trailing whitespace.
+ Container workshop_db Waiting
frontend/test-reports/20261119-203041-backend-compose-start.md:191: trailing whitespace.
+ Container workshop_db Healthy
frontend/test-reports/20261119-203041-backend-compose-start.md:192: trailing whitespace.
+ Container workshop_backend Starting
frontend/test-reports/20261119-203041-backend-compose-start.md:193: trailing whitespace.
+ Container workshop_backend Started
frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:1: trailing whitespace.
+# postgres-api-live-smoke

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:2: trailing whitespace.
+

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:3: trailing whitespace.
+Read-only verification of the original API with PostgreSQL, OpenAPI account routes, the Docker frontend proxy and Persian React entry page.

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:4: trailing whitespace.
+

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:5: trailing whitespace.
+- Time (Asia/Tehran): 2026-11-19T20:31:50.206873+03:30

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:6: trailing whitespace.
+- Command: `python tests/live_api_smoke.py`

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:7: trailing whitespace.
+- Result: PASS

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:8: trailing whitespace.
+- Exit code: 0

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:9: trailing whitespace.
+

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:10: trailing whitespace.
+```text

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:11: trailing whitespace.
+PASS: original API connects to its PostgreSQL database.


frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:12: trailing whitespace.
+PASS: all five account API routes are present in OpenAPI.


frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:13: trailing whitespace.
+PASS: Docker frontend proxies /auth/me to the original API and returns its expected 401 JSON response.


frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:14: trailing whitespace.
+PASS: frontend serves the Persian React entry page. No records were created or changed by this check.


frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:15: trailing whitespace.
+

frontend/test-reports/20261119-203150-postgres-api-live-smoke.md:16: trailing whitespace.
+```

frontend/test-reports/20261119-204144-four-hour-schedule-build.md:11: trailing whitespace.
+ Image makamen-schedule-check-frontend Building
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:55: trailing whitespace.
+#13 0.592
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:58: trailing whitespace.
+#13 0.592
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:85: trailing whitespace.
+ Image makamen-schedule-check-frontend Built
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:86: trailing whitespace.
+ Network makamen-schedule-check_default Creating
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:87: trailing whitespace.
+ Network makamen-schedule-check_default Creating
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:88: trailing whitespace.
+ Network makamen-schedule-check_default Created
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:89: trailing whitespace.
+ Network makamen-schedule-check_default Created
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:90: trailing whitespace.
+ Container makamen-schedule-check-frontend-1 Creating
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:91: trailing whitespace.
+ Container makamen-schedule-check-frontend-1 Created
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:92: trailing whitespace.
+ Container makamen-schedule-check-frontend-1 Starting
frontend/test-reports/20261119-204144-four-hour-schedule-build.md:93: trailing whitespace.
+ Container makamen-schedule-check-frontend-1 Started
frontend/test-reports/20261119-204203-manager-settings.md:17: new blank line at EOF.
frontend/test-reports/20261119-204206-four-hour-schedule.md:17: new blank line at EOF.
frontend/test-reports/20261119-204329-four-hour-schedule-release.md:11: trailing whitespace.
+ Image frontend-frontend Building
frontend/test-reports/20261119-204329-four-hour-schedule-release.md:75: trailing whitespace.
+ Image frontend-frontend Built
frontend/test-reports/20261119-204329-four-hour-schedule-release.md:76: trailing whitespace.
+ Container frontend-frontend-1 Recreate
frontend/test-reports/20261119-204329-four-hour-schedule-release.md:77: trailing whitespace.
+ Container frontend-frontend-1 Recreated
frontend/test-reports/20261119-204329-four-hour-schedule-release.md:78: trailing whitespace.
+ Container frontend-frontend-1 Starting
frontend/test-reports/20261119-204329-four-hour-schedule-release.md:79: trailing whitespace.
+ Container frontend-frontend-1 Started
frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:1: trailing whitespace.
+# four-hour-schedule-live-smoke

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:2: trailing whitespace.
+

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:3: trailing whitespace.
+Read-only check of the normal frontend, original API and PostgreSQL after the schedule update.

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:4: trailing whitespace.
+

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:5: trailing whitespace.
+- Time (Asia/Tehran): 2026-11-19T20:43:32.877990+03:30

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:6: trailing whitespace.
+- Command: `python tests/live_api_smoke.py`

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:7: trailing whitespace.
+- Result: PASS

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:8: trailing whitespace.
+- Exit code: 0

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:9: trailing whitespace.
+

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:10: trailing whitespace.
+```text

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:11: trailing whitespace.
+PASS: original API connects to its PostgreSQL database.


frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:12: trailing whitespace.
+PASS: all five account API routes are present in OpenAPI.


frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:13: trailing whitespace.
+PASS: Docker frontend proxies /auth/me to the original API and returns its expected 401 JSON response.


frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:14: trailing whitespace.
+PASS: frontend serves the Persian React entry page. No records were created or changed by this check.


frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:15: trailing whitespace.
+

frontend/test-reports/20261119-204332-four-hour-schedule-live-smoke.md:16: trailing whitespace.
+```

frontend/test-reports/20261119-205927-ui-branch-image-build.md:11: trailing whitespace.
+ Image makamen-ui-check-frontend Building
frontend/test-reports/20261119-205927-ui-branch-image-build.md:69: trailing whitespace.
+ Image makamen-ui-check-frontend Built
frontend/test-reports/20261119-210023-responsive-routes.md:33: new blank line at EOF.
frontend/test-reports/20261119-210041-authentication.md:19: new blank line at EOF.
frontend/test-reports/20261119-210048-customer-interactions.md:17: new blank line at EOF.
frontend/test-reports/20261119-210052-manager-settings.md:17: new blank line at EOF.
frontend/test-reports/20261119-210057-admin-panels.md:17: new blank line at EOF.
frontend/test-reports/20261119-210059-api-errors-and-roles.md:29: new blank line at EOF.
frontend/test-reports/20261119-210107-manager-registration.md:16: new blank line at EOF.
frontend/test-reports/20261119-210110-account-isolation.md:17: new blank line at EOF.
frontend/test-reports/20261119-210116-four-hour-schedule.md:17: new blank line at EOF.

```
