# مدیریت خودرو

از صفحهٔ مشتری، «خودروهای من» را باز کنید. فهرست خودروها و فرم ثبت و ویرایش برای دسکتاپ طراحی شده‌اند و در موبایل زیر هم قرار می‌گیرند.

- برندها از سرور دریافت می‌شوند. با انتخاب برند، فقط مدل‌های همان برند نمایش داده می‌شوند؛ تغییر برند انتخاب مدل قبلی را پاک می‌کند.
- نوع خودرو از مدل انتخاب‌شده مشخص می‌شود و فیلد ورودی جدا ندارد.
- پلاک شامل دو رقم، حرف، سه رقم و کد دو رقمی ایران است. اعداد فارسی و عربی به انگلیسی تبدیل می‌شوند و صفر ابتدای هر بخش حفظ می‌شود.
- ثبت فقط `model_id` و چهار بخش پلاک را ارسال می‌کند. ویرایش فقط فیلدهای تغییرکرده را با `PATCH` می‌فرستد.
- حذف نیاز به تأیید داخل همان کارت دارد. کارت فقط بعد از موفقیت پاسخ سرور حذف می‌شود.
- خطاهای سرور و شبکه در فرم نمایش داده می‌شوند. اطلاعات خودرو در `localStorage` ذخیره نمی‌شود و داده‌های نمایشی قدیمی به سرور منتقل نمی‌شوند.
- فهرست خودرو در فرم رزرو موجود هم از سرور خوانده می‌شود؛ خود رزرو همچنان قابلیت نمایشی قبلی است.

## بک‌اند مورد نیاز

قرارداد از شاخهٔ `vehicles-development` مخزن `yasaman483/workshop-management-system`، کامیت `cd0eab6426312705c8d9befac34f9167bfe520b5` گرفته شده است:

- [Schema](https://github.com/yasaman483/workshop-management-system/blob/cd0eab6426312705c8d9befac34f9167bfe520b5/backend/app/modules/vehicles/schemas.py)
- [Router](https://github.com/yasaman483/workshop-management-system/blob/cd0eab6426312705c8d9befac34f9167bfe520b5/backend/app/modules/vehicles/router.py)

| عملیات | مسیر |
| --- | --- |
| دریافت خودروها | `GET /vehicles` |
| ثبت | `POST /vehicles` |
| ویرایش | `PATCH /vehicles/{id}` |
| حذف | `DELETE /vehicles/{id}` |
| برندها | `GET /vehicle-brands` |
| مدل‌های برند | `GET /vehicle-brands/{brand_id}/models` |

تمام درخواست‌ها از همان کلاینت حساب کاربری، توکن Bearer و سازوکار تمدید نشست استفاده می‌کنند. پراکسی‌های Vite برای توسعه و preview به `API_PROXY_TARGET` متصل‌اند. مدیریت خودرو طبق بک‌اند فقط برای `CUSTOMER` است.

**بک‌اند فعلی checkout شاخهٔ `users-management-ui` هنوز مسیرهای خودرو را ندارد.** این تغییر فقط فرانت را اضافه می‌کند؛ برای ذخیرهٔ واقعی باید بک‌اند حاوی API خودرو و migration کاتالوگ از شاخهٔ بالا اجرا یا در شاخهٔ پروژه ادغام شود. صرفاً restart کردن بک‌اند قدیمی این مسیرها را ایجاد نمی‌کند. نسخهٔ API را در `/docs` بررسی کنید: مسیرهای `/vehicles` و `/vehicle-brands` باید موجود باشند. کد بک‌اند و دیتابیس فعلی در این کار تغییر نکرده‌اند.

در اجرای یکپارچه، بعد از آماده شدن بک‌اند صحیح:

```powershell
cd "D:\uni\Software Engineering\FrontEnd\.local\users-management-ui"
docker compose -p workshop-management-system up -d
```

فرانت روی <http://localhost:5173> است. وابستگی جدیدی اضافه نشده و برای تغییرات React/CSS نیازی به build مجدد این سرویس توسعه نیست. نسخهٔ مستقل پورت 8080 خروجی build را سرو می‌کند و برای نمایش تغییرات آن باید `docker compose up --build -d` از ریشهٔ `FrontEnd` اجرا شود.

## فایل‌ها و تست

`src/Vehicles.jsx` نمایش فهرست و فرم‌ها، `src/vehicles.js` قرارداد و اعتبارسنجی، `src/vehicles.css` ظاهر، و `src/api.js` درخواست‌های مشترک را نگه می‌دارند. صفحهٔ مشتری این بخش را از دسترسی سریع باز می‌کند.

تست‌های مستقل:

```sh
node --test tests/api.test.mjs tests/schedule.test.mjs tests/vehicles.test.mjs
```

تست مرورگر به Python، Playwright و Chrome نصب‌شده نیاز دارد. برای اجرای fixture، مسیر یک checkout از بک‌اند اصلی `vehicles-development` را بدهید؛ این ابزار SQLite موقت و کاتالوگ اصلی migration را استفاده می‌کند و به دیتابیس اصلی وصل نمی‌شود:

```sh
python tests/serve_vehicle_fixture.py /path/to/vehicles-development/backend 8001
```

فرانت آزمایشی را با `API_PROXY_TARGET` متصل به همان fixture اجرا کنید، سپس:

```sh
python tests/vehicles_smoke.py http://localhost:5174
```

تست پیش از هر نوشتن، هدر مخصوص fixture را بررسی می‌کند و روی سرویس عادی اجرا نمی‌شود. هر سناریو گزارش جدا در `test-reports` دارد. تست‌های مرورگر قبلی مرتبط با خودرو نیز برای قرارداد جدید به‌روز شده‌اند و به همین fixture احتیاج دارند. نتایج این اجرا در [گزارش مدیریت خودرو](../test-reports/vehicles-review.md) جمع شده‌اند.
