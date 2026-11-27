# فرانت‌اند مکامن

پنج صفحهٔ React مطابق طرح‌های `UI`: ورود، ثبت‌نام، مشتری، مدیر تعمیرگاه و ادمین سیستم. برنامهٔ کاری مدیر از بازه‌های چهارساعتهٔ بدون هم‌پوشانی تشکیل می‌شود.

از عرض 1024 پیکسل، صفحات ورود و ثبت‌نام دو ستونه‌اند و داشبوردها نوار کناری راست، کارت‌های عریض و نوشته‌های مناسب دسکتاپ دارند. چیدمان موبایل و منوی پایین در عرض‌های کوچک حفظ می‌شود. تصویر آچار ارسالی کاربر بدون ویرایش در `public/images/wrench-logo.png` برای هویت بصری، کارت‌های آچار و favicon استفاده شده است. استایل دسکتاپ در `src/desktop.css` قرار دارد.

این پوشه برای قرارگیری در شاخهٔ `users-management-ui` مخزن `workshop-management-system` آماده شده است. تاریخچهٔ API از شاخهٔ `users-management-api`، کامیت `1d7d605`، در همین شاخهٔ محلی ادغام شده تا مسیرهای حساب کاربری موجود باشند. این آماده‌سازی به گیت‌هاب پوش نشده است.

## اجرای یکپارچه با Docker Compose

دستورها را از ریشهٔ مخزن، یک پوشه بالاتر از `frontend`، اجرا کنید. Docker Desktop باید روشن باشد. اگر `.env` ندارید، `.env.example` ریشه را کپی و مقادیر دیتابیس و `SECRET_KEY` را تنظیم کنید.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build -d
```

فرانت: <http://localhost:5173>؛ API: <http://localhost:8000/docs>.

در این مخزن، کانتینر فرانت روی پورت 5173 اجرا می‌شود و پراکسی `/auth` به `http://backend:8000` وصل است. کد فرانت با bind mount و Vite dev اجرا می‌شود؛ نیازی به کپی `dist` نیست. برای ساخت خروجی انتشار، `npm run build` را در پوشهٔ `frontend` اجرا کنید.

برای شناسایی تغییر فایل‌هایی که از ویندوز داخل Docker ویرایش می‌شوند، Compose متغیر `CHOKIDAR_USEPOLLING=true` را تنظیم می‌کند و Vite هر 500 میلی‌ثانیه فایل‌ها را بررسی می‌کند. مسیرهای محلی، گزارش‌ها و تست‌ها از این بررسی کنار گذاشته شده‌اند؛ این تنظیم مانع سرو شدن نسخهٔ قدیمی ماژول‌ها پس از ویرایش می‌شود. تست مستقیم سرور با `python tests/run_check.py role-live "Verify live UI and file watcher" python tests/live_role_ui.py` قابل اجراست؛ پاسخ حساب فقط در مرورگر آزمایشی شبیه‌سازی می‌شود و دیتابیس اصلی تغییر نمی‌کند.

اگر قبلاً همین برنامه را با پروژهٔ Compose به نام `workshop-management-system` اجرا کرده‌اید و می‌خواهید از همان دیتابیس و کانتینرها استفاده کنید، از همین نام و همان مقادیر `.env` استفاده کنید:

```sh
docker compose -p workshop-management-system up --build -d
```

اگر کانتینر فرانت نسخهٔ قدیمی قالب را با volume وابستگی‌های قدیمی دارد، آن volume موقت را هم از تصویر جدید بازسازی کنید:

```sh
docker compose -p workshop-management-system up --build -d --renew-anon-volumes frontend
```

## اجرای بدون Docker

از پوشهٔ `frontend` و با Node نسخهٔ 24:

```sh
npm ci
npm run dev
```

پراکسی در این حالت به `http://localhost:8000` متصل است. مقصد از `API_PROXY_TARGET` قابل تنظیم است. تنظیم Compose از آدرس سرویس `backend` در شبکهٔ Docker استفاده می‌کند.

## مسیرها و نقش‌ها

| صفحه | مسیر |
| --- | --- |
| ورود | `/login` |
| ثبت‌نام | `/signup` |
| مشتری | `/customer` |
| مدیر تعمیرگاه | `/manager` |
| ادمین سیستم | `/admin` |

داشبوردها نیاز به ورود با نقش سروری مناسب دارند. ثبت‌نام، ورود با شماره موبایل، پروفایل، تمدید و خروج از API واقعی استفاده می‌کنند. رمز و توکن در حافظهٔ پایدار مرورگر ذخیره نمی‌شوند. فرم ورود و ثبت‌نام گزینهٔ انتخاب نقش ندارد؛ ثبت‌نام فقط نام، نام خانوادگی، شماره تلفن و رمز را می‌فرستد و نقش پیش‌فرض توسط بک‌اند تعیین می‌شود. مسیر بعد از ورود از نقش پاسخ سرور مشخص می‌شود. عنوان نقش در بالای داشبورد و نوار کناری نمایش داده نمی‌شود. حساب ادمین با ابزار بک‌اند ساخته می‌شود:

```powershell
$adminPhone = Read-Host "شماره موبایل جدید برای ادمین"
docker compose exec backend python -m app.modules.auth.seed_admin --phone $adminPhone
```

فرم برنامهٔ کاری چند بازهٔ دقیقاً چهار ساعت، پایان خودکار، انتخاب روز و رد هم‌پوشانی دارد. API خودرو، نوبت، تعمیرگاه، آمار مدیریت و بازیابی رمز هنوز در شاخهٔ مرجع وجود ندارد؛ این بخش‌ها نمایشی و داده‌های محلی آن‌ها به شناسهٔ کاربر تفکیک شده‌اند.

## تست‌ها و گزارش‌ها

گزارش هر اجرا در `frontend/test-reports` نوشته می‌شود. تصاویر در `test-reports/screenshots` هستند. برای تست مرورگر، fixture را در یک پورت آزاد اجرا کنید تا داده‌های اصلی برنامه تغییر نکند. fixture به طور مستقیم از `../backend` استفاده و دیتابیس موقت SQLite ایجاد می‌کند. وابستگی‌های آن همان `backend/requirements.txt` است.

تست منطق مستقل با Node:

```sh
node --test tests/api.test.mjs tests/schedule.test.mjs
```

تست مرورگر با Python و Chrome:

```sh
python -m pip install -r tests/requirements.txt
python tests/browser_smoke.py http://localhost:5173
```

سناریوهای مرورگر باید روی محیط fixture اجرا شوند؛ حساب ادمین و غیرفعال آزمایشی را fixture ایجاد می‌کند. تست فقط‌خواندنی محیط واقعی نیز بدون ایجاد حساب یا تغییر رکورد قابل اجراست:

```sh
python tests/run_check.py live-api "Verify PostgreSQL API and frontend proxy" python tests/live_api_smoke.py http://localhost:8000 http://localhost:5173
```

قرارداد API در [docs/api-integration.md](docs/api-integration.md)، نتیجهٔ تست‌ها در [test-reports/README.md](test-reports/README.md) و طرح‌های اصلی در `UI` هستند. گزارش‌های تاریخی پیش از انتقال، آدرس اجرای مستقل 8080 را دارند؛ گزارش‌های `ui-branch-*` مربوط به این نسخهٔ منتقل‌شده هستند.
