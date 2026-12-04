# Workshop dashboard design and API check

- Date: 2026-12-03
- Build: `docker compose exec -T frontend npm run build` — PASS
- Browser viewport: 480 × 934, workshop preview page
- Dashboard frame: x=65, y=68, width=350, height=775 — matches the SVG screen bounds
- Public workshop API requests: `/workshops/cities` — 200; `/workshops/specialties` — 200
- Browser runtime errors: none
- Authenticated workshop write operations were not exercised in preview mode.
