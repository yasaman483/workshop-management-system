# Searchable city and specialty fields

- Date: 2026-12-03
- Build: `docker compose exec -T frontend npm run build` — PASS
- Browser check: city query `تهران` returned one matching city; specialty query `تعویض` returned 46 matching specialties.
- Selection: city selection populated the form field; specialty selection added a selected chip.
- Removed standalone city and specialty list sections — PASS
- Browser runtime errors: none
- Backend write operations were not exercised in preview mode.
