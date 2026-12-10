# vehicles-validation-errors

- Time (Asia/Tehran): 2026-11-25T20:40:55.219647+03:30
- URL: http://localhost:5174
- Result: PASS
- Backend: original vehicles-development cd0eab6; disposable SQLite and original seed catalog.

Empty form/short plate blocked; injected 403/404/409/422/503 and offline errors keep form values and allow retry. Original API duplicate returns translated 409 without creating a second car.
