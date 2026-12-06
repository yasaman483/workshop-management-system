# vehicles-ownership

- Time (Asia/Tehran): 2026-11-25T20:38:48.409489+03:30
- URL: http://localhost:5174
- Result: PASS
- Backend: original vehicles-development cd0eab6; disposable SQLite and original seed catalog.

Original API isolates owners: second account sees no first-account vehicles and GET/PATCH/DELETE return 404. First account data remains. SHOP_MANAGER has no vehicle controls and API returns 403.
