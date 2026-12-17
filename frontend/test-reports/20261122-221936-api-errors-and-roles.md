# api-errors-and-roles

- Time (Asia/Tehran): 2026-11-22T22:19:36.365413+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:5174
- Result: FAIL

- Real backend responses for disabled account (403) and lockout (429) appear in Persian; unauthenticated admin access redirects to login.

Browser errors: none

API fixture: original users-management-api source, commit 1d7d605, disposable SQLite; real HTTP requests through the Docker frontend proxy. Missing-session 401 and deliberate error responses are expected.

Expected HTTP failure console entries:
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 403 (Forbidden)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 429 (Too Many Requests)
- Failed to load resource: the server responded with a status of 401 (Unauthorized)
- Failed to load resource: the server responded with a status of 500 (Internal Server Error)


```text
Traceback (most recent call last):
  File "D:\uni\Software Engineering\FrontEnd\.local\users-management-ui\frontend\tests\browser_smoke.py", line 441, in <module>
    case(page, notes)
  File "D:\uni\Software Engineering\FrontEnd\.local\users-management-ui\frontend\tests\browser_smoke.py", line 256, in api_errors_and_roles
    expect(page).to_have_url(BASE + '/login')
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
AssertionError: Page URL expected to be 'http://localhost:5174/login'
Actual value: http://localhost:5174/manager
Call log:
  - Expect "to_have_url" with timeout 5000ms
    13 × locator resolved to <html lang="fa" dir="rtl">…</html>
       - unexpected value "http://localhost:5174/manager"

Aria snapshot:
- main:
  - link "مکامن، خانه":
    - /url: /manager
    - text: مکامن
  - textbox "جستجو":
    - /placeholder: جستجو...
  - button "اعلان‌ها"
  - button "پروفایل"
  - heading "تعمیرگاه من" [level=1]
  - text: در حال تکمیل
  - paragraph: با تکمیل مشخصات، تعمیرگاه شما برای مشتریان قابل نمایش خواهد بود.
  - progressbar "میزان تکمیل اطلاعات"
  - text: میزان تکمیل اطلاعات ۰٪
  - button "تکمیل اطلاعات تعمیرگاه ←"
  - heading "نمای کلی تعمیرگاه" [level=2]
  - article:
    - strong: ۰
    - text: نوبت‌های امروز
  - article:
    - strong: ۰
    - text: خدمات ثبت‌شده
  - article:
    - strong: ۰
    - text: ظرفیت هر بازه
  - heading "دسترسی سریع" [level=2]
  - button "اطلاعات تعمیرگاه"
  - button "برنامه کاری"
  - button "تخصص‌ها و خدمات"
  - button "آدرس و موقعیت"
  - heading "تنظیمات تعمیرگاه" [level=2]
  - button "مشاهده همه"
  - article:
    - heading "تصاویر تعمیرگاه" [level=3]
    - paragraph: برای معرفی بهتر، تصاویر تعمیرگاه را اضافه کنید.
    - button "افزودن ›"
  - article:
    - heading "ظرفیت و زمان‌های پذیرش" [level=3]
    - paragraph: تعداد پذیرش در هر بازه زمانی را مشخص کنید.
    - button "تنظیم ›"
  - heading "نوبت‌های امروز" [level=2]
  - button "مشاهده همه"
  - paragraph: برای امروز نوبتی ثبت نشده است.
  - dialog "پروفایل":
    - heading "پروفایل" [level=2]
    - button "بستن"
    - paragraph: صبا حیدری
    - paragraph: "09475161784"
    - paragraph: مدیر تعمیرگاه
    - alert: ارتباط با سرویس حساب کاربری برقرار نشد. دوباره تلاش کنید.
    - button "خروج از حساب"
  - navigation "منوی اصلی":
    - button "خانه"
    - button "نوبت‌ها"
    - button "خدمات"
    - button "پروفایل"

```
