# vehicles-catalog-retry

- Time (Asia/Tehran): 2026-11-25T20:40:55.219647+03:30
- URL: http://localhost:5174
- Result: PASS
- Backend: original vehicles-development cd0eab6; disposable SQLite and original seed catalog.

List, brand and model failures expose independent retry actions. Model options follow the latest selected brand; type is derived from server model. Empty server catalog blocks unsupported manual records.
