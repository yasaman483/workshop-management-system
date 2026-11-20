# responsive-routes

- Time (Asia/Tehran): 2026-11-19T19:51:37.967816+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:8080
- Result: FAIL

- /login: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 320x740.
- /signup: HTTP 200, RTL, visible heading, loaded assets, no horizontal overflow at 320x740.

Browser errors: none

```text
Traceback (most recent call last):
  File "D:\uni\Software Engineering\FrontEnd\tests\browser_smoke.py", line 216, in <module>
    case(page, notes)
  File "D:\uni\Software Engineering\FrontEnd\tests\browser_smoke.py", line 34, in responsive
    expect(page.get_by_role('heading', level=1)).to_be_visible()
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\sync_api\_generated.py", line 14844, in to_be_visible
    self._sync(
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\_sync_base.py", line 124, in _sync
    return task.result()
           ^^^^^^^^^^^^^
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\assertions.py", line 869, in to_be_visible
    await self._expect_impl(
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\assertions.py", line 122, in _expect_impl
    _record_soft_or_raise(
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\_assertions.py", line 50, in _record_soft_or_raise
    raise error
AssertionError: Locator expected to be visible
Actual value: None
Error: element(s) not found
Call log:
  - Expect "to_be_visible" get_by_role("heading", level=1) with timeout 5000ms
  - waiting for get_by_role("heading", level=1)

Aria snapshot:
- main:
  - link "مکامن، خانه":
    - /url: /customer
    - text: مکامن
  - textbox "جستجو":
    - /placeholder: جستجوی تعمیرگاه یا خدمات...
  - button "اعلان‌ها"
  - button "پروفایل"
  - paragraph: بهترین خدمات را برای خودروی خود پیدا کنید.
  - combobox "شهر":
    - option "شهر" [selected]
    - option "تهران"
    - option "مشهد"
    - option "اصفهان"
    - option "شیراز"
  - combobox "نوع خدمات":
    - option "نوع خدمات" [selected]
    - option "سرویس دوره‌ای"
    - option "تعویض روغن"
    - option "تعمیر موتور"
    - option "برق خودرو"
  - button "جستجوی تعمیرگاه"
  - heading "دسترسی سریع" [level=2]
  - button "رزرو نوبت"
  - button "خودروهای من"
  - button "نوبت‌های من"
  - button "سوابق خدمات"
  - heading "نوبت‌های پیش رو" [level=2]
  - article:
    - heading "هنوز نوبتی ثبت نکرده‌اید" [level=3]
    - text: بدون نوبت
    - paragraph: برای بررسی اولیه خودرو نوبت بگیرید.
    - button "رزرو نوبت"
  - heading "تعمیرگاه‌های پیشنهادی" [level=2]
  - article:
    - heading "تعمیرگاه‌های نزدیک شما" [level=3]
    - paragraph: جستجو بر اساس شهر و نوع خدمت
    - button "مشاهده و رزرو"
  - navigation "منوی اصلی":
    - button "خانه"
    - button "جستجو"
    - button "نوبت‌ها"
    - button "پروفایل"

```
