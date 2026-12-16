# responsive-routes

- Time (Asia/Tehran): 2026-11-22T22:19:09.386183+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:5174
- Result: FAIL

- /login: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 320x740.
- /signup: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 320x740.

Browser errors: none

API fixture: original users-management-api source, commit 1d7d605, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 500 (Internal Server Error)


```text
Traceback (most recent call last):
  File "D:\uni\Software Engineering\FrontEnd\.local\users-management-ui\frontend\tests\browser_smoke.py", line 441, in <module>
    case(page, notes)
  File "D:\uni\Software Engineering\FrontEnd\.local\users-management-ui\frontend\tests\browser_smoke.py", line 56, in responsive
    login_as(page, {'/customer': 'CUSTOMER', '/manager': 'SHOP_MANAGER', '/admin': 'ADMIN'}[path])
  File "D:\uni\Software Engineering\FrontEnd\.local\users-management-ui\frontend\tests\browser_smoke.py", line 35, in login_as
    expect(page).to_have_url(BASE + path)
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\sync_api\_generated.py", line 21672, in to_have_url
    self._sync(
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\_sync_base.py", line 124, in _sync
    return task.result()
           ^^^^^^^^^^^^^
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\assertions.py", line 199, in to_have_url
    await self._expect_impl(
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\assertions.py", line 122, in _expect_impl
    _record_soft_or_raise(
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\_assertions.py", line 50, in _record_soft_or_raise
    raise error
AssertionError: Page URL expected to be 'http://localhost:5174/customer'
Actual value: http://localhost:5174/login
Call log:
  - Expect "to_have_url" with timeout 5000ms
    14 × locator resolved to <html lang="fa" dir="rtl">…</html>
       - unexpected value "http://localhost:5174/login"

Aria snapshot:
- main:
  - heading "مکامن" [level=1]
  - paragraph: راه‌حلی مطمئن برای خودروی شما
  - text: برای ادامه وارد حساب کاربری خود شوید
  - textbox "شماره تلفن": "09737388209"
  - textbox "رمز عبور": Passw0rd1
  - checkbox "مرا به خاطر بسپار"
  - text: مرا به خاطر بسپار
  - button "رمز عبور خود را فراموش کرده‌اید؟"
  - alert: ارتباط با سرویس حساب کاربری برقرار نشد. دوباره تلاش کنید.
  - button "ورود"
  - paragraph:
    - text: حساب کاربری ندارید؟
    - link "ثبت‌نام کنید":
      - /url: /signup
  - complementary "خدمات مکامن":
    - img "تعمیرکار در حال سرویس موتور خودرو"
    - heading "خودروی شما، شایسته بهترین مراقبت‌هاست" [level=2]
    - paragraph: با خدمات تخصصی و سرویس‌های باکیفیت، آسودگی خاطر و اطمینان را در هر مسیر تجربه کنید.

```
