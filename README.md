<div dir="rtl">

# مکامن | سامانه مدیریت تعمیرگاه و نوبت‌دهی خودرو

مکامن به مالکان خودرو کمک می‌کند تعمیرگاه مناسب را بر اساس موقعیت، تخصص و ظرفیت آزاد پیدا کنند و برای خودروی خود نوبت بگیرند. مدیر تعمیرگاه برنامه پذیرش و وضعیت مراجعه‌ها را مدیریت می‌کند و مدیر سامانه بر حساب‌ها، تعمیرگاه‌ها و گزارش‌های کاربران نظارت دارد.

**[راه‌اندازی سریع](#setup) · [نقش‌ها](#roles) · [تنظیمات](#config) · [API](#api) · [آزمون‌ها و CI](#ci) · [رفع اشکال](#help)**

<a id="setup"></a>

## راه‌اندازی سریع با Docker Compose

برای اجرای محلی، Git و Docker با افزونه Compose نسخه ۲ کافی است. در ویندوز، Docker Desktop را در حالت کانتینرهای لینوکس اجرا کنید. برای استفاده از ترمینال Ubuntu، توزیع خود را در **Settings → Resources → WSL Integration** فعال کنید.

۱. مخزن را از منوی **Code** در GitHub دریافت کنید. در ترمینال وارد ریشه مخزن شوید، همان پوشه‌ای که `docker-compose.yml`،`backend` و `frontend` کنار هم قرار دارند. دستورات زیر برای Bash در لینوکس، macOS یا WSL نوشته شده‌اند.

```bash
docker version
docker compose version
cp -n .env.example .env
```

در PowerShell برای ساخت فایل تنظیمات از دستور زیر استفاده کنید.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

۲. فایل `.env` را ویرایش کنید. برای اولین اجرای محلی، مقادیر `POSTGRES_DB`، `POSTGRES_USER`، `POSTGRES_PASSWORD` و `SECRET_KEY` را تنظیم کنید. برای رمز پایگاه و کلید برنامه دو مقدار تصادفی مستقل بسازید. در Bash با OpenSSL می‌توانید دستور زیر را دو بار اجرا کنید.

```bash
openssl rand -hex 32
```

کلیدهای زیر را در همان فایل تنظیم کنید. مقادیر داخل `< >` را با خروجی‌های جداگانه جایگزین کنید. هر کلید فقط یک بار در فایل باشد. برای رمز پایگاه از مقدار هگزادسیمال استفاده کنید تا نویسه‌های ویژه در نشانی اتصال تداخل ایجاد نکنند.

```dotenv
POSTGRES_DB=workshop
POSTGRES_USER=workshop
POSTGRES_PASSWORD=<random_hex_for_database>
SECRET_KEY=<random_hex_for_application>
APP_ENV=development
SEED_INITIAL_DATA=false
ADMIN_PHONE=
ADMIN_PASSWORD=
SMS_ENABLED=false
SMSIR_API_KEY=
SMSIR_LINE_NUMBER=
```

این تنظیمات برای شروع با داده‌های کاربری خالی است. برای ورود با حساب‌های نمونه، **پیش از اولین راه‌اندازی** بخش [داده‌های اولیه](#data) را بخوانید. برای ساخت مدیر سامانه نیز می‌توانید شماره و رمز مدیر را در همین مرحله تعیین کنید.

۳. پیکربندی را بررسی و سرویس‌ها را اجرا کنید.

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

۴. پس از آماده شدن بک‌اند، [وضعیت اتصال پایگاه داده](http://localhost:8000/health/db) را باز کنید. پاسخ مورد انتظار چنین است.

```json
{"status":"healthy","database":"connected"}
```

| سرویس | نشانی محلی |
|---|---|
| رابط کاربری | [localhost:5173](http://localhost:5173) |
| ثبت‌نام و ورود | [ثبت‌نام](http://localhost:5173/signup) · [ورود](http://localhost:5173/login) |
| مستندات تعاملی API | [Swagger UI](http://localhost:8000/docs) · [ReDoc](http://localhost:8000/redoc) |
| مشخصات ماشین‌خوان API | [OpenAPI JSON](http://localhost:8000/openapi.json) |
| سلامت برنامه | [health](http://localhost:8000/health) |
| PostgreSQL از سیستم میزبان | `127.0.0.1:5433` |

برای دنبال کردن لاگ‌ها از دستور اول و برای توقف سرویس‌ها از دستور دوم استفاده کنید. با `Ctrl+C` از نمایش لاگ خارج شوید.

```bash
docker compose logs -f backend frontend
docker compose down
```

توقف عادی، داده‌های volume یعنی `postgres_data` را حفظ می‌کند. گزینهٔ `-v` پایگاه داده را حذف می‌کند و می‌تواند باعث از دست رفتن اطلاعات شود.

<a id="roles"></a>

## نقش‌ها و امکانات

| نقش | امکانات |
|---|---|
| مهمان | مشاهده و جست‌وجوی تعمیرگاه‌ها، تخصص‌ها، تصاویر، امتیازها و نظرات عمومی |
| مالک خودرو (`CUSTOMER`) | ویرایش حساب، مدیریت چند خودرو، ثبت نوبت، تغییر زمان یا لغو در مهلت مجاز، مشاهدهٔ سوابق و ارزیابی تعمیرگاه |
| مدیر تعمیرگاه (`SHOP_MANAGER`) | ثبت و ویرایش تعمیرگاه، موقعیت روی نقشه، تصاویر و تخصص‌ها، برنامهٔ هفتگی، تعطیلات، ظرفیت، وضعیت مراجعه و ارزیابی مشتری |
| مدیر سامانه (`ADMIN`) | مدیریت حساب‌ها و وضعیت تعمیرگاه‌ها، تخصص‌ها، برندها و مدل‌های خودرو و رسیدگی به گزارش نظرات |

ثبت‌نام عمومی برای مالک خودرو و مدیر تعمیرگاه امکان‌پذیر است. نقش مدیر سامانه از طریق تنظیمات اولیه یا مدیر موجود ایجاد می‌شود. نقش ثبت‌شده در سرور، دسترسی کاربر را تعیین می‌کند.

## فناوری‌ها و ساختار مخزن

| بخش | فناوری |
|---|---|
| رابط کاربری | React، JavaScript، TypeScript، Vite، Leaflet |
| بک‌اند | Python 3.12، FastAPI، Pydantic، SQLAlchemy، Uvicorn |
| داده و مهاجرت | PostgreSQL 16 در Compose، PostgreSQL 17 در CI، Alembic، psycopg |
| احراز هویت و اعلان‌ها | JWT، bcrypt، APScheduler، SMS.ir |
| بررسی کیفیت و آزمون | Ruff، pytest، Node.js 24، Playwright و Chromium، GitHub Actions |

</div>

```text
.
├── .github/workflows/
│   ├── backend-ci.yml
│   └── frontend-ci.yml
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── db/
│   │   ├── modules/
│   │   ├── seeds/
│   │   ├── bootstrap.py
│   │   └── main.py
│   ├── alembic/
│   ├── scripts/check_backend.py
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── public/
│   ├── tests/
│   ├── package.json
│   └── package-lock.json
├── database/init/
├── docs/
├── scripts/ci.sh
├── .env.example
├── docker-compose.yml
└── requirements.txt
```

<div dir="rtl">

ماژول‌های بک‌اند در [backend/app/modules](backend/app/modules) بر اساس حوزه کاری جدا شده‌اند. [main.jsx](frontend/src/main.jsx) برنامه اصلی و [workshops-main.tsx](frontend/src/workshops-main.tsx) ورودی مستقل پنل تعمیرگاه را بارگذاری می‌کند. در محیط توسعه، Vite درخواست‌های API را به بک‌اند هدایت می‌کند.

<a id="config"></a>

## تنظیمات محیطی

| متغیر | کاربرد |
|---|---|
| `POSTGRES_DB`، `POSTGRES_USER`، `POSTGRES_PASSWORD` | نام پایگاه و مشخصات اتصال اولیه. Compose از این مقادیر برای ساخت `DATABASE_URL` بک‌اند استفاده می‌کند. |
| `SECRET_KEY` | کلید محرمانه برنامه. Compose برای شروع به مقدار غیرخالی نیاز دارد. |
| `ADMIN_PHONE`، `ADMIN_PASSWORD` | ایجاد مدیر اولیه. هر دو را مقداردهی کنید یا هر دو را خالی بگذارید. |
| `APP_ENV` | محیط اجرا. مقدار `production` مانع ایجاد داده نمایشی می‌شود. |
| `SEED_INITIAL_DATA`، `SEED_USER_PASSWORD` | کنترل ایجاد داده نمونه و تعیین رمز کاربران نمونه در اولین اجرا |
| `SMS_ENABLED` | با مقدار `true` ارسال واقعی پیامک و زمان‌بندی پردازش صف و یادآوری فعال می‌شود. |
| `SMSIR_API_KEY`، `SMSIR_LINE_NUMBER` | کلید سرویس و خط ارسال پیامک |
| `SMS_MAX_ATTEMPTS`، `SMS_RETRY_DELAY_SECONDS` | تعداد تلاش و فاصلهٔ تلاش مجدد برای ارسال پیامک |
| `SMS_POLL_SECONDS`، `REMINDER_POLL_SECONDS` | فاصله بررسی صف و یادآوری‌ها بر حسب ثانیه |
| `API_PROXY_TARGET` | مقصد درخواست‌های Vite. داخل Compose برابر `http://backend:8000` و در اجرای مستقیم پیش‌فرض `http://localhost:8000` است. |

شماره مدیر را به شکل شماره همراه ۱۱ رقمی ایران با پیش‌شماره `09` وارد کنید. رمز باید ۸ تا ۶۴ کاراکتر، شامل حرف و رقم و حداکثر ۷۲ بایت در UTF-8 باشد. راه‌اندازی مجدد رمز مدیر موجود را بازنویسی نمی‌کند. اگر شماره متعلق به حساب غیرمدیر باشد، برنامه از ارتقای خودکار آن حساب جلوگیری می‌کند.

**پیامک در توسعه و آزمون:** مقدار `SMS_ENABLED=false` را حفظ کنید. در این حالت درخواست کد بازیابی پاسخ `503` می‌دهد. برای آزمون بازیابی، از تست یکپارچه با فرستنده شبیه‌سازی‌شده استفاده کنید. فعال‌سازی واقعی سرویس ممکن است هزینه داشته باشد.

<a id="data"></a>

## پایگاه داده و داده‌های اولیه

- هنگام ایجاد volume خالی PostgreSQL، اسکریپت‌های [database/init](database/init) به ترتیب نام اجرا می‌شوند. تغییر این فایل‌ها باعث اجرای مجدد آن‌ها روی volume موجود نمی‌شود.
- بک‌اند پیش از Uvicorn ،[app.bootstrap](backend/app/bootstrap.py) را اجرا می‌کند. این مرحله منتظر اتصال می‌ماند، قفل راه‌اندازی می‌گیرد و مهاجرت‌ها را تا آخرین نسخه اعمال می‌کند.
- برای داده‌های نمایشی، در یک محیط توسعه خالی `SEED_INITIAL_DATA=true` و یک `SEED_USER_PASSWORD` مخصوص آزمایش تعیین کنید. پیش‌فرض Compose در صورت حذف متغیر اول `true` است. افزودن داده به نبود تعمیرگاه و حساب مدیر نمونه وابسته است. [راهنمای حساب‌های نمونه](docs/seed-data.md) را ببینید.
- تصاویر به‌صورت پیش‌فرض در `media` بک‌اند ذخیره می‌شوند. هنگام پشتیبان‌گیری فایل‌های رسانه را هم در نظر بگیرید.

برای مشاهده نسخه فعلی و تاریخچه مهاجرت‌ها در سرویس در حال اجرا از دستورات زیر استفاده کنید.

```bash
docker compose exec backend python -m alembic current
docker compose exec backend python -m alembic history
```

<a id="api"></a>

## راهنمای API

فهرست کامل مسیرها، پارامترها و مدل‌های پاسخ در [Swagger](http://localhost:8000/docs) موجود است:

| عملیات | مسیرهای منتخب |
|---|---|
| ثبت‌نام و ورود | `POST /auth/register`، `POST /auth/login` |
| حساب و نشست | `GET /auth/me`، `PATCH /auth/me`، `POST /auth/refresh`، `POST /auth/logout` |
| بازیابی رمز | `POST /auth/recovery/request` سپس `POST /auth/recovery/verify` و `POST /auth/recovery/complete` |
| خودرو و سوابق | `GET /vehicles`، `POST /vehicles`، `GET /vehicles/{vehicle_id}/appointment-history` |
| جست‌وجو و پیشنهاد | `GET /workshops`، `GET /workshops/suggestions`، `GET /workshops/{workshop_id}/availability` |
| برنامه و ظرفیت | `PUT /workshops/{workshop_id}/schedule`، `POST /workshops/{workshop_id}/slots/generate`، `PATCH /workshops/{workshop_id}/slots/{slot_id}` |
| نوبت‌ها | `POST /appointments`، `POST /appointments/{appointment_id}/cancel`، `POST /appointments/{appointment_id}/reschedule` |
| نظرات | `POST /reviews`، `GET /workshops/{workshop_id}/reviews`، `GET /appointments/{appointment_id}/customer-reviews` |
| اعلان‌ها | `GET /notifications`، `GET /notifications/unread-count`، `PATCH /notifications/{notification_id}/read` |
| مدیریت | `GET /admin/users`، `GET /admin/workshops`، `GET /admin/review-reports` |


<a id="ci"></a>

## اجرای آزمون‌ها و CI

برای اجرای محلی اسکریپت [scripts/ci.sh](scripts/ci.sh) از Bash در لینوکس یا WSL2، Python 3.12، Node.js 24، npm و Docker استفاده کنید. اجرای قبلی سرویس‌های Compose لازم نیست. هنگام اجرای هم‌زمان Vite یا استفاده از پوشه مشترک ویندوز، ممکن است فایل‌های خروجی قفل شوند. برای اجرای قابل تکرار، از یک کپی کاری تمیز استفاده کنید.

### آماده‌سازی یک‌باره

از ریشه مخزن اجرا کنید. روی Ubuntu 24.04 در صورت نیاز بسته `python3.12-venv` را نصب کنید.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m playwright install --with-deps chromium --only-shell
```

اگر Python پیش‌فرض توزیع نسخه دیگری دارد و `uv` نصب است، برای ساخت محیط به‌جای خط اول از `uv venv --python 3.12 --seed .venv` استفاده کنید. نصب کتابخانه‌های سیستمی Chromium ممکن است دسترسی مدیریتی بخواهد. اسکریپت پروژه را با حساب معمولی اجرا کنید.

فایل [requirements.txt](requirements.txt) وابستگی‌های Python بک‌اند، ابزارهای تست و Playwright را تجمیع می‌کند. نصب وابستگی‌های JavaScript با `npm ci` و [package-lock.json](frontend/package-lock.json) انجام می‌شود.

### اجرای کامل

```bash
source .venv/bin/activate
unset POSTGRES_TEST_SERVER_URL CI_CHROMIUM
bash scripts/ci.sh all
```

اسکریپت نسخه ابزارها را کنترل می‌کند، بررسی Python و Ruff، تست‌های Node و ساخت Vite را انجام می‌دهد. سپس برای اجرای آزمون‌ها PostgreSQL موقت را روی یک پورت آزاد بالا می‌آورد. برای هر مجموعه دیتابیس جدا می‌سازد، اسکیما و مهاجرت‌ها را اجرا می‌کند و پس از پایان آن را حذف می‌کند. آزمون مرورگر با FastAPI و Vite محلی اجرا می‌شود. کانتینری که اسکریپت ساخته است هنگام خروج متوقف می‌شود.

پیام `CI passed (all)` همراه با کد خروج صفر نشانه موفقیت است. در صورت شکست، اولین خطای واقعی پیش از پیام پایانی را بررسی کنید.

| اجرای انتخابی | دستور |
|---|---|
| هر دو مجموعه بک‌اند | `bash scripts/ci.sh backend` |
| آزمون‌های یکپارچه گردش کار | `bash scripts/ci.sh integration` |
| آزمون‌های رگرسیون، شامل دیتابیس و هم‌زمانی | `bash scripts/ci.sh regression` |
| فرانت‌اند، ساخت و مرورگر | `bash scripts/ci.sh frontend` |
| فقط تست‌های Node پس از نصب وابستگی‌های فرانت‌اند | `npm --prefix frontend test` |

**گزارش‌ها:** خروجی محلی JUnit در `backend/.pytest_cache/reports/` و گزارش‌ها و تصاویر مرورگر در `frontend/test-results/ci/` ذخیره می‌شوند. برای نگهداری لاگ کامل از دستورات زیر استفاده کنید.

```bash
set -o pipefail
bash scripts/ci.sh all 2>&1 | tee ci.log
```

### GitHub Actions

هر دو گردش کار با push، pull request یا اجرای دستی از تب Actions اجرا می‌شوند. گردش کار [Backend CI](.github/workflows/backend-ci.yml) دو کار مستقل integration و regression دارد. [Frontend CI](.github/workflows/frontend-ci.yml) تست‌های Node، ساخت و سناریوهای مرورگر را اجرا می‌کند. هر کار از پایگاه آزمایشی استفاده می‌کند. گزارش‌ها را می‌توانید تا ۷ روز از قسمت Artifacts اجرای مربوطه دریافت کنید.

<a id="help"></a>

## مستندات تکمیلی

- [راه‌اندازی خودکار و مهاجرت‌ها](docs/automatic-initialization.md)
- [داده‌ها و حساب‌های نمونه](docs/seed-data.md)
- [پیشنهاد تعمیرگاه](docs/workshop-suggestions.md)
- [لایه داده نوبت‌دهی](docs/reservation-data-layer.md)
- [اعلان‌ها](docs/notifications-api.md)
- [راهنمای فرانت‌اند](frontend/README.md)

</div>
