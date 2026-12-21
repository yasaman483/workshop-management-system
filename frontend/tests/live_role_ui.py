"""Verify the real dev server response and file invalidation, without writing backend data."""
from pathlib import Path
import json
import time
import urllib.request
import uuid
from browser_support import REPORTS, launch
from playwright.sync_api import sync_playwright, expect

import sys
BASE = sys.argv[1] if len(sys.argv)>1 else 'http://localhost:5173'
shots = REPORTS / 'screenshots'
shots.mkdir(parents=True, exist_ok=True)


def source(path):
    with urllib.request.urlopen(BASE + path, timeout=15) as response:
        return response.read().decode('utf-8')


assert 'نوع حساب' in source('/src/Auth.jsx'), 'Account selector is missing'
assert 'roleLabel' not in source('/src/components.jsx'), 'Dev server still returns old dashboard role labels'
print('PASS: live Vite server serves the updated Auth and dashboard modules.')

probe = Path('src') / f'__watch_probe_{uuid.uuid4().hex}.js'
assert not probe.exists()
try:
    probe.write_text('export const value = "before-probe"; if (import.meta.hot) import.meta.hot.accept();\n', encoding='utf-8')
    route = '/src/' + probe.name
    assert 'before-probe' in source(route)
    probe.write_text('export const value = "after-probe"; if (import.meta.hot) import.meta.hot.accept();\n', encoding='utf-8')
    deadline = time.monotonic() + 12
    while 'after-probe' not in source(route):
        assert time.monotonic() < deadline, 'Vite failed to detect the host file change'
        time.sleep(.5)
finally:
    probe.unlink(missing_ok=True)
print('PASS: the same cached module URL updates after a source file edit without restarting or rebuilding.')

with sync_playwright() as p:
    browser = launch(p)
    for role, route in [('CUSTOMER', 'customer'), ('SHOP_MANAGER', 'manager'), ('ADMIN', 'admin')]:
        context = browser.new_context(viewport={'width': 1440, 'height': 1000}, locale='fa-IR')
        page = context.new_page()
        page.set_default_timeout(5000)
        # Mock only account responses in this isolated browser to inspect the real UI.
        # Real authentication and backend role routing are covered by browser_smoke.py.
        def account_response(request_route):
            path = request_route.request.url.split('/auth/', 1)[-1]
            body = {'access_token': 'isolated-ui-preview'} if path == 'refresh' else {
                'id': 900001, 'first_name': 'بررسی', 'last_name': 'نمایش',
                'phone': '09000000000', 'role': role, 'is_active': True,
            }
            request_route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
        context.route('**/auth/**', account_response)
        if role == 'CUSTOMER':
            for entry in ['login', 'signup']:
                page.goto(BASE + '/' + entry)
                expect(page.get_by_role('heading', level=1)).to_be_visible()
                expect(page.locator('input[name="role"]')).to_have_count(2 if entry == 'signup' else 0)
                if entry == 'signup':
                    page.screenshot(path=str(shots / 'role-live-signup.png'), full_page=True)
        page.goto(BASE + '/' + route)
        expect(page.locator('.dashboard, .manager-portal .app')).to_be_visible()
        expect(page.locator('.dashboard-heading')).to_have_text('به مکامن خوش آمدید')
        expect(page.locator('.topbar' if role=='SHOP_MANAGER' else '.dashboard-header')).not_to_contain_text('پنل')
        expect(page.locator('.sidebar-heading p')).to_have_count(0)
        expect(page.locator('input[value=ADMIN]')).to_have_count(0)
        page.screenshot(path=str(shots / f'role-live-{route}.png'), full_page=True)
        print(f'PASS: {role} dashboard displays no role title on the real dev server.')
        context.close()
    browser.close()
print('No real accounts, sessions or database records were created; only browser-local account replies were mocked for visual checks.')
