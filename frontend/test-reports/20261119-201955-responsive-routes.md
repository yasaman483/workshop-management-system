# responsive-routes

- Time (Asia/Tehran): 2026-11-19T20:19:55.206201+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:8080
- Result: PASS

- /login: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 320x740.
- /signup: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 320x740.
- /customer: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 320x740.
- /manager: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 320x740.
- /admin: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 320x740.
- /login: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 390x844.
- /signup: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 390x844.
- /customer: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 390x844.
- /manager: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 390x844.
- /admin: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 390x844.
- /login: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 1440x1000.
- /signup: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 1440x1000.
- /customer: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 1440x1000.
- /manager: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 1440x1000.
- /admin: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 1440x1000.
- Unknown route displays a readable return link.

Browser errors: none

API fixture: original users-management-api source, commit 1d7d605, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
