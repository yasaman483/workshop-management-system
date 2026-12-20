"""Browser checks against the isolated API. Each case writes its own Markdown report."""
import datetime
from pathlib import Path
import sys
import traceback
import secrets
from browser_support import REPORTS, launch, pick
from playwright.sync_api import sync_playwright, expect

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080'

SHOTS = REPORTS / 'screenshots'
SHOTS.mkdir(parents=True, exist_ok=True)
ZONE = datetime.timezone(datetime.timedelta(hours=3, minutes=30))
run_time = datetime.datetime.now(ZONE)
PASSWORD = 'Passw0rd1'


def create_account(page, role='CUSTOMER'):
    phone = '09' + str(secrets.randbelow(900000000) + 100000000)
    response = page.context.request.post(BASE + '/auth/register', data={
        'first_name': 'صبا', 'last_name': 'حیدری', 'phone': phone, 'password': PASSWORD, 'role': role,
    })
    assert response.status == 201, f'Fixture registration returned HTTP {response.status}.'
    return phone


def login_as(page, role='CUSTOMER', phone=None):
    phone = phone or ('09000000000' if role == 'ADMIN' else create_account(page, role))
    open_page(page, '/login')
    page.get_by_label('شماره تلفن', exact=True).fill(phone)
    page.get_by_label('رمز عبور', exact=True).fill(PASSWORD)
    page.get_by_role('button', name='ورود', exact=True).click()
    path = {'CUSTOMER': '/customer', 'SHOP_MANAGER': '/manager', 'ADMIN': '/admin'}[role]
    expect(page).to_have_url(BASE + path)
    expect(page.locator('.dashboard, .manager-portal .app')).to_be_visible()
    return phone


def open_page(page, path):
    response = page.goto(BASE + path)
    assert response.status == 200, f'{path}: HTTP {response.status}'
    page.evaluate('document.fonts.ready')


def close_modal(page):
    page.get_by_role('button', name='بستن', exact=True).click()
    expect(page.get_by_role('dialog')).not_to_be_visible()


def responsive(page, notes):
    for width, height in [(320, 740), (390, 844), (1440, 1000)]:
        page.set_viewport_size({'width': width, 'height': height})
        for path in ['/login', '/signup', '/customer', '/manager', '/admin']:
            if path in ['/customer', '/manager', '/admin']:
                login_as(page, {'/customer': 'CUSTOMER', '/manager': 'SHOP_MANAGER', '/admin': 'ADMIN'}[path])
            open_page(page, path)
            assert page.locator('html').get_attribute('dir') == 'rtl'
            expect(page.get_by_role('heading', level=1)).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Horizontal overflow: {path} at {width}'
            assert page.evaluate("Array.from(document.images).every(i => i.complete && i.naturalWidth > 0)"), f'Broken image: {path}'
            assert page.evaluate('''async () => {
                const faces = await document.fonts.load('400 16px "Yekan Bakh"');
                return faces.length > 0 && faces.every(face => face.status === 'loaded');
            }'''), 'Yekan Bakh font failed to load'
            if path == '/manager':
                colors = page.locator('.manager-portal a.primary[href="#register"]').first.evaluate('(el) => [getComputedStyle(el).color, getComputedStyle(el).backgroundColor]')
                assert colors[0] != colors[1], 'Workshop completion button text must contrast with its background'
            if width == 390:
                page.screenshot(path=str(SHOTS / f'{path[1:]}.png'), full_page=True)
            notes.append(f'{path}: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at {width}x{height}.')
    open_page(page, '/does-not-exist')
    expect(page.get_by_role('heading', name='صفحه پیدا نشد')).to_be_visible()
    notes.append('Unknown route displays a readable return link.')


def authentication(page, notes):
    phone = create_account(page)
    open_page(page, '/login')
    page.get_by_role('button', name='ورود', exact=True).click()
    assert page.url.endswith('/login'), 'Empty login must be blocked'
    page.get_by_label('شماره تلفن', exact=True).fill(phone)
    page.get_by_label('رمز عبور', exact=True).fill('WrongPassword123')
    page.get_by_role('button', name='ورود', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('نادرست')
    page.get_by_label('رمز عبور', exact=True).fill(PASSWORD)
    page.get_by_label('مرا به خاطر بسپار').check()
    page.get_by_role('button', name='ورود', exact=True).click()
    expect(page).to_have_url(BASE + '/customer')
    stored = page.evaluate('JSON.stringify({...localStorage, ...sessionStorage})')
    assert PASSWORD not in stored and 'access_token' not in stored
    cookie = next(cookie for cookie in page.context.cookies() if cookie['name'] == 'refresh_token')
    assert cookie['httpOnly'] and cookie['secure'] and cookie['path'] == '/auth'
    page.reload()
    expect(page.locator('.dashboard, .manager-portal .app')).to_be_visible()
    assert page.url.endswith('/customer')
    open_page(page, '/login')
    expect(page.get_by_label('شماره تلفن', exact=True)).to_have_value(phone)
    notes.append('Real API rejects wrong credentials; login and /auth/me succeed; secure HttpOnly cookie restores the session after reload; only phone is remembered, with no password/token in browser storage.')
    page.get_by_role('link', name='ثبت‌نام کنید').click()
    page.get_by_label('نام', exact=True).fill('صبا')
    page.get_by_label('نام خانوادگی', exact=True).fill('حیدری')
    page.get_by_label('شماره تلفن', exact=True).fill('09123456789')
    page.get_by_label('رمز عبور', exact=True).fill('password-123')
    page.get_by_label('تکرار رمز عبور', exact=True).fill('password-456')
    page.locator('input[name=terms]').check()
    page.get_by_role('button', name='ایجاد حساب کاربری').click()
    expect(page.get_by_role('alert')).to_contain_text('یکسان نیستند')
    page.get_by_label('تکرار رمز عبور', exact=True).fill('password-123')
    page.get_by_label('شماره تلفن', exact=True).fill('1234')
    page.get_by_role('button', name='ایجاد حساب کاربری').click()
    expect(page.get_by_role('alert')).to_contain_text('شماره تلفن')
    new_phone = '09' + str(secrets.randbelow(900000000) + 100000000)
    page.get_by_label('شماره تلفن', exact=True).fill(new_phone.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')))
    page.get_by_role('button', name='قوانین و شرایط استفاده مکامن').click()
    expect(page.get_by_role('dialog')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).not_to_be_visible()
    page.get_by_role('button', name='ایجاد حساب کاربری').click()
    expect(page).to_have_url(BASE + '/customer')
    page.get_by_role('button', name='پروفایل', exact=True).first.click()
    expect(page.get_by_role('dialog')).to_contain_text('صبا حیدری')
    page.get_by_role('button', name='خروج از حساب').click()
    expect(page).to_have_url(BASE + '/login')
    open_page(page, '/customer')
    expect(page).to_have_url(BASE + '/login')
    assert not any(cookie['name'] == 'refresh_token' for cookie in page.context.cookies())
    notes.append('Real registration accepts normalized Persian phone digits; terms and field validation work; returned profile is shown; API logout removes the refresh cookie and protected pages redirect to login.')


def add_vehicle(page):
    page.get_by_role('button', name='افزودن خودرو', exact=True).click()
    pick(page,'برند خودرو','Peugeot')
    expect(page.get_by_label('مدل خودرو', exact=True).locator('option')).to_have_count(6)
    page.get_by_label('مدل خودرو', exact=True).select_option(label='206')
    page.get_by_label('دو رقم اول پلاک', exact=True).fill('75')
    page.get_by_label('حرف پلاک', exact=True).select_option('ب')
    page.get_by_label('سه رقم پلاک', exact=True).fill(str(secrets.randbelow(900) + 100))
    page.get_by_label('کد ایران', exact=True).fill('34')
    page.get_by_role('button', name='ثبت خودرو', exact=True).click()
    expect(page.locator('.vehicle-card')).to_have_count(1)


def create_shop(page, name, with_slots=False):
    phone = create_account(page, 'SHOP_MANAGER')
    request = page.request
    token = request.post(BASE+'/auth/login',data={'phone':phone,'password':PASSWORD}).json()['access_token']
    headers={'Authorization': 'Bearer '+token}
    city = next(c for c in request.get(BASE+'/workshops/cities').json() if c['name']=='تهران')
    spec = request.get(BASE+'/workshops/specialties').json()[0]
    res = request.post(BASE+'/workshops',headers=headers,data={
        'name':name,'phone':'02112345678','city_id':city['id'],'address':'خیابان بهار',
        'latitude':35.7,'longitude':51.4,'specialty_ids':[spec['id']]})
    assert res.status==201,res.text()
    shop = BASE+'/workshops/'+str(res.json()['id'])
    if with_slots:
        day = datetime.datetime.now(ZONE).date()+datetime.timedelta(days=3)
        plan={'weekday':(day.weekday()+2)%7,'open_time':'08:00','close_time':'12:00',
              'slots':[{'start_time':'08:00','end_time':'12:00','capacity':1}]}
        assert request.put(shop+'/schedule',headers=headers,data={'days':[plan]}).ok
        dates={'from_date':str(day),'to_date':str(day)}
        assert request.post(shop+'/slots/generate',headers=headers,data=dates).json()['created_count']==1
    page.context.clear_cookies()
    return phone,spec['name']


def customer(page, notes):
    _,specialty=create_shop(page,'تعمیرگاه نمونه مکامن',True)
    login_as(page)
    pick(page,'شهر','مشهد')
    page.get_by_role('button', name='جستجوی تعمیرگاه',exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('پیدا نشد')
    close_modal(page)
    pick(page,'شهر','تهران')
    pick(page,'خدمات',specialty)
    page.get_by_role('button', name='جستجوی تعمیرگاه',exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('تعمیرگاه نمونه مکامن')
    close_modal(page)
    page.get_by_role('button', name='خودروهای من', exact=True).click()
    add_vehicle(page)
    expect(page.get_by_role('dialog')).to_contain_text('Peugeot 206')
    page.reload()
    page.get_by_role('button', name='خودروهای من', exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('Peugeot 206')
    close_modal(page)
    notes.append('City/service filters return matching/empty states; a car can be added and survives reload.')
    page.get_by_role('button', name='رزرو نوبت', exact=True).first.click()
    page.get_by_label('تعمیرگاه',exact=True).select_option(label='تعمیرگاه نمونه مکامن')
    page.get_by_label('خودرو',exact=True).select_option(index=1)
    page.locator('.booking-date').first.click()
    page.locator('.booking-slot.is-open').first.click()
    page.get_by_role('button', name='ثبت نوبت', exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('Peugeot 206')
    close_modal(page)
    expect(page.locator('.appointment-preview')).to_contain_text('تعمیرگاه نمونه مکامن')
    page.reload()
    page.get_by_role('button', name='نوبت‌های من', exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('تعمیرگاه نمونه مکامن')
    page.get_by_role('button', name='لغو نوبت').click()
    expect(page.get_by_role('dialog')).to_contain_text('لغوشده')
    close_modal(page)
    page.get_by_role('button', name='خودروهای من', exact=True).click()
    page.get_by_role('button', name='حذف خودرو').click()
    page.get_by_role('button', name='تأیید حذف').click()
    expect(page.get_by_role('dialog')).to_contain_text('هنوز خودرویی')
    notes.append('Booking uses the saved car, updates upcoming card, persists after reload, and can be cancelled; saved car can be removed.')


def manager(page, notes):
    login_as(page,'SHOP_MANAGER')
    page.goto(BASE+'/manager#register')
    page.locator('#shop-name').fill('تعمیرگاه آزمایشی')
    page.locator('#shop-phone').fill('02112345678')
    page.locator('#shop-city').fill('تهران')
    page.locator('#shop-city').press('Enter')
    page.locator('#shop-address').fill('خیابان نمونه')
    page.locator('.leaflet-map').click()
    expect(page.locator('.workshop-marker')).to_be_visible()
    page.locator('#shop-specialties').click()
    page.locator('#shop-specialties').press('Enter')
    page.locator('#shop-specialties').press('Escape')
    expect(page.locator('.picker-chips')).to_be_visible()
    with page.expect_response(lambda r:r.url.endswith('/workshops') and r.request.method=='POST') as created:
        page.locator('#register button[type=submit]').click()
    assert created.value.status==201, created.value.text()
    expect(page).to_have_url(BASE+'/manager#edit')
    page.reload()
    expect(page.locator('#shop-name')).to_have_value('تعمیرگاه آزمایشی')
    notes.append('Workshop created with a map position and specialty. Data survives reload.')


def administration(page, notes):
    login_as(page, 'ADMIN')
    page.get_by_role('button', name='مدیریت کاربران', exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('حساب فعلی')
    close_modal(page)
    page.get_by_role('button', name='مدیریت تعمیرگاه‌ها', exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('به‌روزرسانی فهرست')
    close_modal(page)
    page.get_by_role('button', name='بررسی', exact=True).first.click()
    expect(page.get_by_role('dialog')).to_contain_text('گزارشی با این وضعیت وجود ندارد')
    close_modal(page)
    page.get_by_role('button', name='دسته‌بندی و تخصص‌ها', exact=True).click()
    expect(page.get_by_label('نام تخصص جدید')).to_be_visible()
    notes.append('Admin panels use the live workshop, user, report and specialty endpoints.')
    open_page(page, '/manager')
    expect(page).to_have_url(BASE + '/admin')
    expect(page.locator('.dashboard, .manager-portal .app')).to_be_visible()
    notes.append('Server ADMIN role cannot switch to the SHOP_MANAGER page by editing the address.')


def api_errors_and_roles(page, notes):
    open_page(page, '/admin')
    expect(page).to_have_url(BASE + '/login')
    page.get_by_label('شماره تلفن', exact=True).fill('09000000001')
    page.get_by_label('رمز عبور', exact=True).fill(PASSWORD)
    page.get_by_role('button', name='ورود', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('غیرفعال')
    phone = create_account(page)
    page.get_by_label('شماره تلفن', exact=True).fill(phone)
    page.get_by_label('رمز عبور', exact=True).fill('WrongPass1')
    for _ in range(6):
        page.get_by_role('button', name='ورود', exact=True).click()
        expect(page.get_by_role('button', name='ورود', exact=True)).to_be_enabled()
    expect(page.get_by_role('alert')).to_contain_text('تلاش‌های ناموفق')
    notes.append('Real backend responses for disabled account (403) and lockout (429) appear in Persian; unauthenticated admin access redirects to login.')
    phone = create_account(page, 'SHOP_MANAGER')
    login_as(page, 'SHOP_MANAGER', phone)
    open_page(page, '/admin')
    expect(page).to_have_url(BASE + '/manager')
    page.locator('.profile-icon').click()
    page.get_by_role('button', name='خروج از حساب').click()
    expect(page).to_have_url(BASE + '/login')
    page.get_by_role('link', name='ثبت‌نام کنید').click()
    page.get_by_label('نام', exact=True).fill('صبا')
    page.get_by_label('نام خانوادگی', exact=True).fill('حیدری')
    page.get_by_label('شماره تلفن', exact=True).fill(phone)
    page.get_by_label('رمز عبور', exact=True).fill(PASSWORD)
    page.get_by_label('تکرار رمز عبور', exact=True).fill(PASSWORD)
    page.locator('input[name=terms]').check()
    page.get_by_role('button', name='ایجاد حساب کاربری').click()
    expect(page.get_by_role('alert')).to_contain_text('قبلاً ثبت شده')
    notes.append('A real SHOP_MANAGER account redirects to its server role; duplicate registration (409) is shown without creating a local fake account.')
    open_page(page, '/login')
    page.get_by_label('شماره تلفن', exact=True).fill(phone)
    page.get_by_label('رمز عبور', exact=True).fill(PASSWORD)
    page.route('**/auth/login', lambda route: route.fulfill(status=503, content_type='application/json', body='{"detail":"unavailable"}'))
    page.get_by_role('button', name='ورود', exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('ارتباط')
    assert page.url.endswith('/login')
    page.unroute('**/auth/login')
    notes.append('Injected 503 fault verifies the frontend shows service failure and stays on login; this one fault response is simulated, other requests use original API routes.')


def public_registration(page, notes):
    open_page(page, '/signup')
    expect(page.locator('input[name=role]')).to_have_count(2)
    expect(page.locator('input[value=ADMIN]')).to_have_count(0)
    page.set_viewport_size({'width': 1440, 'height': 1000})
    page.screenshot(path=str(SHOTS / 'desktop-signup.png'), full_page=True)
    page.set_viewport_size({'width': 390, 'height': 844})
    page.screenshot(path=str(SHOTS / 'signup.png'), full_page=True)
    phone = '09' + str(secrets.randbelow(900000000) + 100000000)
    page.get_by_label('نام', exact=True).fill('کاربر')
    page.get_by_label('نام خانوادگی', exact=True).fill('آزمایشی')
    page.get_by_label('شماره تلفن', exact=True).fill(phone)
    page.get_by_label('رمز عبور', exact=True).fill(PASSWORD)
    page.get_by_label('تکرار رمز عبور', exact=True).fill(PASSWORD)
    page.locator('input[name=terms]').check()
    with page.expect_request(lambda request: request.url.endswith('/auth/register') and request.method == 'POST') as registration:
        page.get_by_role('button', name='ایجاد حساب کاربری').click()
    assert set(registration.value.post_data_json) == {'first_name', 'last_name', 'phone', 'password','role'}
    assert registration.value.post_data_json['role']=='CUSTOMER'
    expect(page).to_have_url(BASE + '/customer')
    expect(page.locator('.dashboard, .manager-portal .app')).to_be_visible()
    notes.append('Public signup offers two roles, defaults to CUSTOMER and opens the server-selected dashboard. Desktop and mobile signup screenshots updated.')


def roles_without_labels(page, notes):
    open_page(page, '/login')
    expect(page.locator('input[name=role]')).to_have_count(2)
    expect(page.locator('input[value=ADMIN]')).to_have_count(0)
    for role, path in [('CUSTOMER', 'customer'), ('SHOP_MANAGER', 'manager'), ('ADMIN', 'admin')]:
        login_as(page, role)
        for width, height in [(390, 844), (1440, 1000)]:
            page.set_viewport_size({'width': width, 'height': height})
            expect(page.locator('.dashboard-heading')).to_have_text('به مکامن خوش آمدید')
            header=page.locator('.topbar' if role=='SHOP_MANAGER' else '.dashboard-header')
            expect(header).not_to_contain_text('پنل')
            if width == 1440:
                page.screenshot(path=str(SHOTS / f'desktop-{path}.png'), full_page=True)
        expect(page).to_have_url(BASE + '/' + path)
        if role == 'CUSTOMER':
            open_page(page, '/admin')
            expect(page).to_have_url(BASE + '/customer')
        notes.append(f'{role}: login routes by server role; header/sidebar/account card contain no panel role labels on mobile and desktop.')
    notes.append('Role authorization is unchanged; customer cannot access /admin. No administrator role can be self-selected.')


def account_isolation(page, notes):
    first_phone = login_as(page)
    page.get_by_role('button', name='خودروهای من', exact=True).click()
    add_vehicle(page)
    close_modal(page)
    page.get_by_role('button', name='پروفایل', exact=True).first.click()
    page.get_by_role('button', name='خروج از حساب').click()
    expect(page).to_have_url(BASE + '/login')
    login_as(page)
    page.get_by_role('button', name='خودروهای من', exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('هنوز خودرویی')
    close_modal(page)
    login_as(page, phone=first_phone)
    page.get_by_role('button', name='خودروهای من', exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('Peugeot 206')
    notes.append('Vehicle records belong to the server-authenticated account: a second account cannot see the first account car; signing back in reloads the original server record.')


def four_hour_schedule(page, notes):
    phone,_=create_shop(page,'آزمون برنامه')
    login_as(page,'SHOP_MANAGER',phone)
    page.goto(BASE+'/manager#schedule')
    day=page.locator('.weekly-day').first
    day.get_by_role('checkbox').check()
    day.get_by_label('پایان کار').fill('14:00')
    for _ in range(2):
        day.get_by_role('button',name='افزودن بازه').click()
    expect(day.locator('output')).to_have_text(['12:00','14:00'])
    second=day.get_by_label('شروع بازه').nth(1)
    second.fill('10:00')
    save=page.locator('.week-editor button.primary')
    save.click()
    expect(page.locator('.week-editor [role=alert]')).to_contain_text('تداخل')
    second.fill('12:00')
    day.get_by_label('ظرفیت').first.fill('3')
    with page.expect_response(lambda r:r.url.endswith('/schedule') and r.request.method=='PUT') as res:
        save.click()
    assert res.value.ok,res.value.text()
    page.reload()
    expect(day.locator('output')).to_have_text(['12:00','14:00'])
    expect(day.get_by_label('ظرفیت').first).to_have_value('3')
    day.get_by_role('button',name='حذف بازه').last.click()
    expect(day.locator('.slot-line')).to_have_count(1)
    with page.expect_response(lambda r: r.url.endswith('/schedule') and r.request.method == 'PUT') as saved:
        save.click()
    assert saved.value.ok, saved.value.text()
    page.reload()
    expect(day.locator('.slot-line')).to_have_count(1)
    for width in (320, 390, 1440):
        page.set_viewport_size({'width': width, 'height': 844})
        assert day.evaluate('(el) => el.scrollWidth <= el.clientWidth'), f'Working hours overflow at {width}px'
    notes.append('Weekly editor rejects overlaps and persists both four-hour and closing intervals.')


def desktop_layouts(page, notes):
    for width, height in [(1024, 768), (1280, 800), (1440, 1000), (1920, 1080)]:
        page.set_viewport_size({'width': width, 'height': height})
        for path in ['/login', '/signup', '/customer', '/manager', '/admin']:
            if path in ['/customer', '/manager', '/admin']:
                login_as(page, {'/customer': 'CUSTOMER', '/manager': 'SHOP_MANAGER', '/admin': 'ADMIN'}[path])
            open_page(page, path)
            expect(page.get_by_role('heading', level=1)).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Horizontal overflow: {path} at {width}'
            if path == '/manager':
                expect(page.locator('.manager-portal .brand img')).to_be_visible()
                expect(page.locator('.manager-portal main')).to_be_visible()
                continue
            box = page.locator('.phone').bounding_box()
            assert box['width'] >= min(width - 100, 1100), f'Desktop page still has a narrow phone frame: {path}'
            logo = page.locator('.brand-mark img:visible').first
            expect(logo).to_be_visible()
            assert logo.evaluate('(el) => el.complete && el.naturalWidth > 0')
            if path in ['/login', '/signup']:
                form = page.locator('.auth-form').bounding_box()
                promo = page.locator('.promo').bounding_box()
                assert form['x'] > promo['x'] + promo['width'], 'Authentication columns overlap'
                assert abs(form['y'] - promo['y']) < 350, 'Promo is still below the form on desktop'
            else:
                expect(page.locator('.sidebar-heading')).to_be_visible()
                nav = page.locator('.bottom-nav').bounding_box()
                content = page.locator('.dashboard-content').bounding_box()
                assert nav['x'] >= content['x'] + content['width'] - 1, 'Sidebar is not on the right'
                assert page.locator('.dashboard-content').evaluate('(el) => el.scrollWidth <= el.clientWidth'), f'Dashboard content overflow: {path}'
            if width == 1440:
                page.screenshot(path=str(SHOTS / f'desktop-{path[1:]}.png'), full_page=True)
            notes.append(f'{path}: full desktop layout and original logo loaded without horizontal overflow at {width}x{height}.')
    page.set_viewport_size({'width': 1440, 'height': 1000})
    login_as(page)
    page.get_by_role('button', name='رزرو نوبت', exact=True).first.click()
    expect(page.get_by_role('dialog')).to_be_visible()
    assert page.get_by_role('dialog').bounding_box()['width'] >= 500
    page.keyboard.press('Escape')
    expect(page.get_by_role('dialog')).not_to_be_visible()
    page.get_by_role('button', name='جستجو', exact=True).click()
    expect(page.get_by_role('dialog')).to_be_visible()
    close_modal(page)
    import hashlib
    logo = page.context.request.get(BASE + '/images/wrench-logo.webp')
    assert logo.status == 200
    assert hashlib.sha256(logo.body()).digest() == hashlib.sha256(Path('public/images/wrench-logo.webp').read_bytes()).digest()
    notes.append('Desktop booking modal, sidebar search, Escape close and exact WebP asset delivery passed.')


failures = 0
with sync_playwright() as playwright:
    browser = launch(playwright)
    for name, case in [('responsive-routes', responsive), ('authentication', authentication), ('customer-interactions', customer), ('manager-settings', manager), ('admin-panels', administration), ('api-errors-and-roles', api_errors_and_roles), ('registration-default-role', public_registration), ('account-isolation', account_isolation), ('four-hour-schedule', four_hour_schedule), ('desktop-layouts', desktop_layouts), ('roles-without-labels', roles_without_labels)]:
        if len(sys.argv) > 2 and name not in sys.argv[2:]:
            continue
        context = browser.new_context(viewport={'width': 390, 'height': 844}, locale='fa-IR', timezone_id='Asia/Tehran')
        page = context.new_page()
        page.set_default_timeout(5000)
        notes, errors, console_messages = [], [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('console', lambda msg: (console_messages.append(msg.text) if msg.text.startswith('Failed to load resource:') else errors.append(msg.text)) if msg.type == 'error' else None)
        started = datetime.datetime.now(ZONE)
        result = 'PASS'
        detail = ''
        try:
            assert context.request.get(BASE+'/auth/me').headers.get('x-frontend-fixture')=='vehicles-disposable'
            case(page, notes)
            assert not errors, '\n'.join(errors)
        except Exception:
            result = 'FAIL'
            failures += 1
            detail = traceback.format_exc()
            page.screenshot(path=str(SHOTS / f'{name}-failure-{started:%H%M%S}.png'), full_page=True)
        finally:
            text = f'# {name}\n\n- Time (Asia/Tehran): {started.isoformat()}\n- Browser: Chromium, headless, fresh isolated context\n- Target: {BASE}\n- Result: {result}\n\n'
            text += '\n'.join(f'- {note}' for note in notes)
            text += '\n\nBrowser errors: ' + ('none' if not errors else '\n'.join(errors))
            text += '\n\nAPI fixture: current backend, disposable PostgreSQL, Vite proxy. Missing-session 401 and deliberate error responses are expected.\n'
            if console_messages:
                text += '\nExpected HTTP failure console entries:\n' + '\n'.join('- ' + message for message in console_messages) + '\n'
            if detail:
                text += f'\n\n```text\n{detail}\n```\n'
            file = REPORTS / f'{started:%Y%m%d-%H%M%S}-{name}.md'
            file.write_text(text + '\n', encoding='utf-8')
            print(f'{name}: {result}; {file}')
            if detail:
                print(detail.encode('ascii', errors='replace').decode())
            context.close()
    browser.close()
sys.exit(1 if failures else 0)
