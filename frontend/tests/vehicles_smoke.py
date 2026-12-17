"""Browser checks against serve_vehicle_fixture.py, with one report per case."""
import datetime
from pathlib import Path
import secrets
import sys
import traceback
from playwright.sync_api import sync_playwright, expect

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:5174'
REPORTS = Path('test-reports')
SHOTS = REPORTS / 'screenshots'
SHOTS.mkdir(parents=True, exist_ok=True)
STAMP = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3, minutes=30)))
PASSWORD = 'Passw0rd1'


def account(page, role='CUSTOMER'):
    phone = '09' + str(secrets.randbelow(900000000) + 100000000)
    response = page.request.post(BASE + '/auth/register', data={
        'first_name': 'کاربر', 'last_name': 'آزمایشی', 'phone': phone, 'password': PASSWORD, 'role': role,
    })
    assert response.status == 201, response.text()
    return phone


def login(page, phone=None, role='CUSTOMER'):
    phone = phone or account(page, role)
    page.goto(BASE + '/login')
    page.get_by_label('شماره تلفن', exact=True).fill(phone)
    page.get_by_label('رمز عبور', exact=True).fill(PASSWORD)
    page.get_by_role('button', name='ورود', exact=True).click()
    expect(page).to_have_url(BASE + {'CUSTOMER': '/customer', 'SHOP_MANAGER': '/manager', 'ADMIN': '/admin'}[role])
    expect(page.locator('.dashboard')).to_be_visible()
    return phone


def open_cars(page):
    page.get_by_role('button', name='خودروهای من', exact=True).click()
    expect(page.get_by_role('button', name='افزودن خودرو', exact=True)).to_be_enabled()


def close(page):
    page.get_by_role('button', name='بستن', exact=True).click()


def fill_car(page, left='۰۱', serial='٠٠٢', region='۰۳'):
    page.get_by_label('برند خودرو', exact=True).select_option(label='Peugeot')
    expect(page.get_by_label('مدل خودرو', exact=True)).to_be_enabled()
    expect(page.get_by_label('مدل خودرو', exact=True).locator('option')).to_have_count(6)
    page.get_by_label('مدل خودرو', exact=True).select_option(label='206')
    page.get_by_label('دو رقم اول پلاک', exact=True).fill(left)
    page.get_by_label('حرف پلاک', exact=True).select_option(label='ب')
    page.get_by_label('سه رقم پلاک', exact=True).fill(serial)
    page.get_by_label('کد ایران', exact=True).fill(region)


def lifecycle(page, notes):
    requests = []
    page.on('request', lambda request: requests.append((request.method, request.url, request.post_data_json)) if request.method in ['POST', 'PATCH', 'DELETE'] and '/vehicles' in request.url else None)
    login(page)
    open_cars(page)
    expect(page.locator('.vehicle-card')).to_have_count(0)
    page.get_by_role('button', name='افزودن خودرو', exact=True).click()
    fill_car(page)
    expect(page.get_by_label('دو رقم اول پلاک', exact=True)).to_have_value('01')
    page.get_by_role('button', name='ثبت خودرو', exact=True).click()
    expect(page.locator('.vehicle-card')).to_have_count(1)
    expect(page.locator('.vehicle-card')).to_contain_text('Peugeot 206')
    assert requests[-1][2] == {'model_id': requests[-1][2]['model_id'], 'plate_left': '01', 'plate_letter': 'ب', 'plate_serial': '002', 'plate_region': '03'}
    page.reload()
    open_cars(page)
    expect(page.locator('.vehicle-plate')).to_have_attribute('aria-label', 'پلاک 01ب002-03')
    assert not page.evaluate("Object.keys(localStorage).some(key => key.startsWith('makamen.cars'))")
    notes.append('Original API: register/login, server catalog, create exact five-field payload with Persian/Arabic digit normalization, leading zeros, server list after reload; no local vehicle storage.')
    page.get_by_role('button', name='ویرایش خودرو', exact=True).click()
    expect(page.get_by_label('مدل خودرو', exact=True)).to_have_value(str(requests[-1][2]['model_id']))
    expect(page.get_by_role('button', name='ذخیره تغییرات', exact=True)).to_be_enabled()
    page.get_by_role('button', name='ذخیره تغییرات', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('تغییری')
    page.get_by_label('کد ایران', exact=True).fill('۰۴')
    page.get_by_role('button', name='ذخیره تغییرات', exact=True).click()
    expect(page.locator('.vehicle-plate')).to_have_attribute('aria-label', 'پلاک 01ب002-04')
    assert requests[-1][0] == 'PATCH' and requests[-1][2] == {'plate_region': '04'}
    page.get_by_role('button', name='ویرایش خودرو', exact=True).click()
    page.get_by_label('برند خودرو', exact=True).select_option(label='Saipa')
    expect(page.get_by_label('مدل خودرو', exact=True)).to_have_value('')
    expect(page.get_by_label('مدل خودرو', exact=True).locator('option')).to_have_count(9)
    page.get_by_label('مدل خودرو', exact=True).select_option(label='Quik')
    page.get_by_role('button', name='ذخیره تغییرات', exact=True).click()
    expect(page.locator('.vehicle-card')).to_contain_text('Saipa Quik')
    assert set(requests[-1][2]) == {'model_id'}
    notes.append('Edit prefills saved brand/model/plate, blocks unchanged PATCH, sends only changed plate_region or model_id, and resets the old model on brand change.')
    page.get_by_role('button', name='ویرایش خودرو', exact=True).click()
    for width in [320, 390, 1024, 1440, 1920]:
        page.set_viewport_size({'width': width, 'height': 1000})
        page.evaluate('document.fonts.ready')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.get_by_role('dialog').evaluate('(el) => el.scrollWidth <= el.clientWidth + 1'), f'Dialog overflow at {width}'
        assert page.locator('.vehicle-plate-inputs input').evaluate_all('''inputs => inputs.every(input => {
          const style = getComputedStyle(input), context = document.createElement('canvas').getContext('2d');
          context.font = style.font;
          return context.measureText(input.value).width <= input.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
        })'''), f'Plate digits clipped at {width}'
        page.screenshot(path=str(SHOTS / f'vehicles-edit-{width}.png'), full_page=True)
    page.get_by_role('button', name='انصراف', exact=True).click()
    page.screenshot(path=str(SHOTS / 'vehicles-list-desktop.png'), full_page=True)
    close(page)
    page.get_by_role('button', name='رزرو نوبت', exact=True).first.click()
    expect(page.get_by_label('خودرو', exact=True)).to_contain_text('Saipa Quik — 01ب002-04')
    close(page)
    open_cars(page)
    page.get_by_role('button', name='حذف خودرو', exact=True).click()
    page.get_by_role('button', name='انصراف از حذف', exact=True).click()
    expect(page.locator('.vehicle-card')).to_have_count(1)
    page.get_by_role('button', name='حذف خودرو', exact=True).click()
    page.route('**/vehicles/*', lambda route: route.fulfill(status=503, json={'detail': 'temporary'}) if route.request.method == 'DELETE' else route.continue_())
    page.get_by_role('button', name='تأیید حذف', exact=True).click()
    expect(page.get_by_role('alert')).to_be_visible()
    expect(page.locator('.vehicle-card')).to_have_count(1)
    page.unroute('**/vehicles/*')
    page.get_by_role('button', name='تأیید حذف', exact=True).click()
    expect(page.locator('.vehicle-card')).to_have_count(0)
    expect(page.get_by_role('dialog')).to_contain_text('هنوز خودرویی ثبت نکرده‌اید')
    page.reload()
    open_cars(page)
    expect(page.locator('.vehicle-card')).to_have_count(0)
    notes.append('No horizontal overflow at 320/390/1024/1440/1920; screenshot artifacts saved. Booking uses real vehicle labels. Delete requires confirmation, cancellation preserves the car, failed delete preserves it, successful 204 delete persists after reload.')


def validation_and_errors(page, notes):
    login(page)
    open_cars(page)
    page.get_by_role('button', name='افزودن خودرو', exact=True).click()
    page.get_by_role('button', name='ثبت خودرو', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('برند و مدل')
    fill_car(page, left='7', serial='123', region='12')
    page.get_by_role('button', name='ثبت خودرو', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('۲ رقم')
    page.get_by_label('دو رقم اول پلاک', exact=True).fill('88')
    for status in [409, 422, 403, 404, 503]:
        def fail_post(route):
            if route.request.method == 'POST': route.fulfill(status=status, json={'detail': 'backend internal text'})
            else: route.continue_()
        page.route('**/vehicles', fail_post)
        page.get_by_role('button', name='ثبت خودرو', exact=True).click()
        expect(page.get_by_role('alert')).to_be_visible()
        assert 'تلفن' not in page.get_by_role('alert').inner_text()
        expect(page.get_by_label('دو رقم اول پلاک', exact=True)).to_have_value('88')
        expect(page.get_by_role('button', name='ثبت خودرو', exact=True)).to_be_enabled()
        page.unroute('**/vehicles', fail_post)
    page.route('**/vehicles', lambda route: route.abort() if route.request.method == 'POST' else route.continue_())
    page.get_by_role('button', name='ثبت خودرو', exact=True).click()
    expect(page.get_by_role('alert')).to_be_visible()
    page.unroute('**/vehicles')
    page.get_by_role('button', name='ثبت خودرو', exact=True).click()
    expect(page.locator('.vehicle-card')).to_have_count(1)
    page.get_by_role('button', name='افزودن خودرو', exact=True).click()
    fill_car(page, left='88', serial='123', region='12')
    page.get_by_role('button', name='ثبت خودرو', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('پلاک قبلاً ثبت شده')
    notes.append('Empty form/short plate blocked; injected 403/404/409/422/503 and offline errors keep form values and allow retry. Original API duplicate returns translated 409 without creating a second car.')


def catalog_errors(page, notes):
    login(page)
    page.route('**/vehicles', lambda route: route.fulfill(status=503, json={'detail': 'temporary'}))
    page.route('**/vehicle-brands', lambda route: route.fulfill(status=503, json={'detail': 'temporary'}))
    page.get_by_role('button', name='خودروهای من', exact=True).click()
    expect(page.get_by_role('button', name='افزودن خودرو', exact=True)).to_be_disabled()
    expect(page.get_by_role('alert')).to_have_count(2)
    page.unroute('**/vehicles')
    page.unroute('**/vehicle-brands')
    page.get_by_role('button', name='دریافت دوباره خودروها', exact=True).click()
    page.get_by_role('button', name='دریافت دوباره برندها', exact=True).click()
    expect(page.get_by_role('button', name='افزودن خودرو', exact=True)).to_be_enabled()
    page.get_by_role('button', name='افزودن خودرو', exact=True).click()
    page.route('**/vehicle-brands/*/models', lambda route: route.fulfill(status=503, json={'detail': 'temporary'}))
    page.get_by_label('برند خودرو', exact=True).select_option(label='Peugeot')
    expect(page.get_by_role('alert')).to_be_visible()
    expect(page.get_by_label('مدل خودرو', exact=True)).to_be_disabled()
    page.unroute('**/vehicle-brands/*/models')
    page.get_by_role('button', name='دریافت دوباره مدل‌ها', exact=True).click()
    expect(page.get_by_label('مدل خودرو', exact=True).locator('option')).to_have_count(6)
    page.get_by_label('برند خودرو', exact=True).select_option(label='Saipa')
    page.get_by_label('برند خودرو', exact=True).select_option(label='Peugeot')
    expect(page.get_by_label('مدل خودرو', exact=True).locator('option')).to_have_count(6)
    page.get_by_label('مدل خودرو', exact=True).select_option(label='206')
    expect(page.locator('.vehicle-kind')).to_contain_text('سواری')
    page.get_by_role('button', name='انصراف', exact=True).click()
    close(page)
    page.route('**/vehicle-brands', lambda route: route.fulfill(json=[]))
    page.get_by_role('button', name='خودروهای من', exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('فهرست برندها هنوز در دسترس نیست')
    expect(page.get_by_role('button', name='افزودن خودرو', exact=True)).to_be_disabled()
    notes.append('List, brand and model failures expose independent retry actions. Model options follow the latest selected brand; type is derived from server model. Empty server catalog blocks unsupported manual records.')


def ownership(page, notes):
    first = login(page)
    open_cars(page)
    page.get_by_role('button', name='افزودن خودرو', exact=True).click()
    fill_car(page, left='44', serial='456', region='45')
    page.get_by_role('button', name='ثبت خودرو', exact=True).click()
    expect(page.locator('.vehicle-card')).to_have_count(1)
    car = page.evaluate("async () => { const r = await fetch('/auth/refresh', {method:'POST'}); const {access_token} = await r.json(); return (await (await fetch('/vehicles', {headers:{Authorization:'Bearer '+access_token}})).json())[0]; }")
    close(page)
    page.get_by_role('button', name='پروفایل', exact=True).first.click()
    page.get_by_role('button', name='خروج از حساب', exact=True).click()
    expect(page).to_have_url(BASE + '/login')
    login(page)
    open_cars(page)
    expect(page.locator('.vehicle-card')).to_have_count(0)
    # Use the current server session; never invent an owner_id in the UI.
    statuses = page.evaluate("""async id => {
      const {access_token} = await (await fetch('/auth/refresh', {method:'POST'})).json();
      const headers = {Authorization:'Bearer '+access_token, 'Content-Type':'application/json'};
      return await Promise.all(['GET','PATCH','DELETE'].map(async method => (await fetch('/vehicles/'+id, {method, headers, ...(method==='PATCH'?{body:JSON.stringify({plate_region:'46'})}:{})})).status));
    }""", car['id'])
    assert statuses == [404, 404, 404]
    close(page)
    login(page, phone=first)
    open_cars(page)
    expect(page.locator('.vehicle-plate')).to_have_attribute('aria-label', 'پلاک 44ب456-45')
    close(page)
    login(page, role='SHOP_MANAGER')
    expect(page.get_by_role('button', name='خودروهای من', exact=True)).to_have_count(0)
    status = page.evaluate("async () => { const {access_token} = await (await fetch('/auth/refresh', {method:'POST'})).json(); return (await fetch('/vehicles', {headers:{Authorization:'Bearer '+access_token}})).status; }")
    assert status == 403
    notes.append('Original API isolates owners: second account sees no first-account vehicles and GET/PATCH/DELETE return 404. First account data remains. SHOP_MANAGER has no vehicle controls and API returns 403.')


cases = [('vehicles-lifecycle', lifecycle), ('vehicles-validation-errors', validation_and_errors), ('vehicles-catalog-retry', catalog_errors), ('vehicles-ownership', ownership)]
failed = 0
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel='chrome', headless=True)
    for name, case in cases:
        if len(sys.argv) > 2 and name not in sys.argv[2:]: continue
        context = browser.new_context(viewport={'width': 1440, 'height': 1000})
        page = context.new_page()
        notes = []
        result = 'PASS'
        try:
            marker = context.request.get(BASE + '/auth/me')
            assert marker.headers.get('x-frontend-fixture') == 'vehicles-disposable', 'Refusing to write test data outside the disposable fixture.'
            case(page, notes)
        except Exception:
            result = 'FAIL'
            failed += 1
            notes.append('```text\n' + traceback.format_exc() + '\n```')
            page.screenshot(path=str(SHOTS / f'{name}-failure.png'), full_page=True)
        finally:
            context.close()
            report = REPORTS / f'{STAMP:%Y%m%d-%H%M%S}-{name}.md'
            report.write_text(f'# {name}\n\n- Time (Asia/Tehran): {STAMP.isoformat()}\n- URL: {BASE}\n- Result: {result}\n- Backend: original vehicles-development cd0eab6; disposable SQLite and original seed catalog.\n\n' + '\n\n'.join(notes) + '\n', encoding='utf-8')
            print(f'{result}: {name}; report: {report}')
    browser.close()
sys.exit(1 if failed else 0)
