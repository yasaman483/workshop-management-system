# فرانت‌اند مکامن

فرانت React مکامن شامل جست‌وجوی عمومی تعمیرگاه، احراز هویت و داشبوردهای مالک خودرو، مدیر تعمیرگاه و مدیر سامانه است.

ورودی اصلی در `src/main.jsx` و مسیرهای نقش‌ها در `src/App.jsx` هستند. صفحهٔ مستقل `workshops.html` از `src/workshops-main.tsx` استفاده می‌کند. تنظیمات پراکسی هر دو در `vite.config.js` است.

پنل‌های مدیر سامانه در `src/admin/` و اجزای داشبورد تعمیرگاه در `src/manager/` هستند. برای فراخوانی API از `request` در `src/api.js` استفاده کنید تا نشست، تمدید توکن و مدیریت خطا مشترک بماند. قراردادهای نوع‌دار تعمیرگاه در `src/workshopApi.ts` قرار دارند. فایل‌های JSX و TSX در همین برنامه ساخته می‌شوند. ترتیب بارگذاری سبک‌های مشترک و سبک‌های اختصاصی داشبورد در `main.jsx` مشخص است.

تمام متن‌ها، دکمه‌ها و فرم‌ها از فونت متغیر Yekan Bakh در `public/fonts/YekanBakh-VF.ttf` استفاده می‌کنند. فایل فونت از نسخهٔ نصب‌شده روی سیستم گرفته شده و همراه برنامه، بدون وابستگی به سرویس بیرونی، بارگذاری می‌شود.

از عرض 1024 پیکسل، صفحات ورود و ثبت‌نام دو ستونه‌اند و داشبوردها نوار کناری راست، کارت‌های عریض و نوشته‌های مناسب دسکتاپ دارند. چیدمان موبایل و منوی پایین در عرض‌های کوچک حفظ می‌شود. تصویر آچار ارسالی کاربر بدون ویرایش در `public/images/wrench-logo.webp` برای هویت بصری، کارت‌های آچار و favicon استفاده شده است. استایل دسکتاپ در `src/desktop.css` قرار دارد.


مدیریت خودرو مطابق API شاخهٔ `vehicles-development` پیاده‌سازی شده است: برند و مدل وابسته، پلاک چهارقسمتی، ثبت، ویرایش و حذف با تأیید. برای ذخیرهٔ واقعی، بک‌اند حاوی مسیرهای خودرو و migration کاتالوگ باید اجرا یا ادغام شود؛ بک‌اند فعلی این checkout هنوز آن‌ها را ندارد. [راهنمای مدیریت خودرو](docs/vehicles.md).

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

داشبوردها نیاز به ورود با نقش سروری مناسب دارند. ثبت‌نام، ورود با شماره موبایل، پروفایل، تمدید و خروج از API واقعی استفاده می‌کنند. رمز و توکن در حافظهٔ پایدار مرورگر ذخیره نمی‌شوند. نوع حساب هنگام ثبت‌نام انتخاب می‌شود. مسیر داشبورد از نقش بازگشتی سرور تعیین می‌شود. بازیابی رمز در مسیر `/recover` به ارسال پیامک از بک‌اند نیاز دارد. حساب ادمین با ابزار بک‌اند ساخته می‌شود:

```powershell
$adminPhone = Read-Host "شماره موبایل جدید برای ادمین"
docker compose exec backend python -m app.modules.auth.seed_admin --phone $adminPhone
```

برنامهٔ هفتگی از بازه‌های چهارساعته پشتیبانی می‌کند و بازهٔ پایانی می‌تواند کوتاه‌تر باشد. خودروها، نوبت‌ها، تعمیرگاه‌ها و داده‌های پنل مدیریت از API خوانده می‌شوند.

## تست‌ها و گزارش‌ها

تست‌های فرانت و بیلد را از داخل پوشهٔ `frontend` اجرا کنید.

```sh
npm ci
npm test
npm run build
```

تست مرورگر با Playwright از طریق پراکسی Vite به API واقعی وصل می‌شود. برای اجرای آن به Node، Docker و یک محیط Python با وابستگی‌های بک‌اند و تست‌ها نیاز دارید. در PowerShell و از پوشهٔ `frontend` اجرا کنید. دستورها یک PostgreSQL موقت با داده‌های مرجع شهر، تخصص و خودرو می‌سازند.

```powershell
python -m pip install -r ../backend/requirements.txt -r tests/requirements.txt
python -m playwright install chromium
$env:WORKSHOP_CHECK_DATABASE = 'workshop_check_' + [guid]::NewGuid().ToString('N')
$fixture = $env:WORKSHOP_CHECK_DATABASE
$schema = (Resolve-Path ../database/init).Path
docker run --rm -d --name $fixture -e POSTGRES_PASSWORD=fixture -e "POSTGRES_DB=$fixture" -p 127.0.0.1::5432 --mount "type=bind,source=$schema,target=/docker-entrypoint-initdb.d,readonly" postgres:16-alpine
try {
    $port = (docker port $fixture 5432).Split(':')[-1]
    $env:DATABASE_URL = "postgresql+psycopg://postgres:fixture@127.0.0.1:${port}/$fixture"
    $env:SMS_ENABLED = 'false'
    $env:SEED_INITIAL_DATA = 'false'
    Push-Location ../backend
    try {
        python -m app.bootstrap
        if ($LASTEXITCODE) { throw 'Database initialization failed' }
    } finally { Pop-Location }
    python tests/run_browser.py "test-reports/$fixture"
    if ($LASTEXITCODE) { throw 'Browser tests failed' }
} finally {
    docker stop $fixture
}
```

تست فقط‌خواندنی زیر وضعیت دیتابیس و مسیر API فرانت را روی یک پروژهٔ در حال اجرا بررسی می‌کند.

```sh
python tests/run_check.py live-api "Verify PostgreSQL API and frontend proxy" python tests/live_api_smoke.py http://localhost:8000 http://localhost:5173
```

قرارداد API در [docs/api-integration.md](docs/api-integration.md)، نتیجهٔ تست‌ها در [test-reports/README.md](test-reports/README.md) و طرح‌های اصلی در `UI` هستند. گزارش‌های تاریخی پیش از انتقال، آدرس اجرای مستقل 8080 را دارند؛ گزارش‌های `ui-branch-*` مربوط به این نسخهٔ منتقل‌شده هستند.
