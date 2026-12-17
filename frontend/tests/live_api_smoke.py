"""Read-only smoke check for the real PostgreSQL-backed API and frontend proxy."""
import json
import sys
import urllib.error
import urllib.request

backend = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000'
frontend = sys.argv[2] if len(sys.argv) > 2 else 'http://localhost:8080'


def get_json(path):
    with urllib.request.urlopen(path, timeout=15) as response:
        assert response.status == 200
        return json.load(response)


health = get_json(backend + '/health/db')
assert health.get('status') == 'healthy' and health.get('database') == 'connected', 'API cannot connect to PostgreSQL'
print('PASS: original API connects to its PostgreSQL database.')

paths = get_json(backend + '/openapi.json')['paths']
for path in ['/auth/register', '/auth/login', '/auth/refresh', '/auth/logout', '/auth/me']:
    assert path in paths, f'Missing API route: {path}'
print('PASS: all five account API routes are present in OpenAPI.')

try:
    urllib.request.urlopen(frontend + '/auth/me', timeout=15)
    raise AssertionError('Unauthenticated /auth/me must reject access')
except urllib.error.HTTPError as error:
    assert error.code == 401, f'Frontend API proxy returned HTTP {error.code}'
    assert json.load(error).get('detail') == 'Not authenticated'
print('PASS: Docker frontend proxies /auth/me to the original API and returns its expected 401 JSON response.')

with urllib.request.urlopen(frontend, timeout=15) as response:
    html = response.read().decode('utf-8')
    assert response.status == 200 and 'lang="fa"' in html and 'id="root"' in html
print('PASS: frontend serves the Persian React entry page. No records were created or changed by this check.')
