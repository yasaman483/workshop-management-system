# vehicles-current-proxy

Read-only check that the current 5173 frontend forwards vehicle routes to the existing backend; document that this backend still lacks vehicle routes.

- Time (Asia/Tehran): 2026-11-25T20:42:26.228579+03:30
- Command: `python -c import urllib.request,urllib.error,json; a=json.load(urllib.request.urlopen('http://localhost:8000/openapi.json')); print('Current backend vehicle paths present:', '/vehicles' in a['paths']); r=urllib.request.urlopen('http://localhost:5173/src/Vehicles.jsx'); assert r.status==200; print('Current frontend serves new Vehicles component'); req=urllib.request.Request('http://localhost:5173/vehicles'); exec('try:\n r=urllib.request.urlopen(req)\nexcept urllib.error.HTTPError as e:\n assert e.code==404 and e.headers.get_content_type()==\'application/json\'; print(\'Proxy reaches current backend: JSON 404 (API branch integration required)\')\nelse:\n assert r.headers.get_content_type()==\'application/json\'')`
- Result: PASS
- Exit code: 0

```text
Current backend vehicle paths present: False
Current frontend serves new Vehicles component
Proxy reaches current backend: JSON 404 (API branch integration required)
```
