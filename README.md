# Workshop Management System

فرانت‌اند فارسی React در `frontend`، API در `backend` و طرح دیتابیس در `database` قرار دارد.

در ریشهٔ مخزن، `.env.example` را در صورت نبودن `.env` کپی و تنظیم کنید؛ سپس Docker Compose را اجرا کنید:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build -d
```

- برنامه: <http://localhost:5173>
- مستندات API: <http://localhost:8000/docs>
- [راهنمای فرانت و تست‌ها](frontend/README.md)

برای استفاده از دیتابیس اجرای محلی موجود، همان نام پروژهٔ Compose و همان تنظیمات `.env` را حفظ کنید؛ نام اجرای قبلی در این محیط `workshop-management-system` است.

راهنمای کامل رزرو و خروجی واقعی تست‌ها در [گزارش HTML فارسی](docs/reservation-completion.html) و قرارداد فنی در [سند لایه داده](docs/reservation-data-layer.md) قرار دارد. فایل `.env`، وابستگی‌ها و داده‌های موقت دیتابیس تست در Git ثبت نمی‌شوند؛ شواهد موفق و بدون اطلاعات ورود در `backend/docs/evidence/` نگه‌داری می‌شوند.

## قوانین زمان نوبت و تست بک‌اند

- تاریخ و ساعت بازه‌ها بر اساس `Asia/Tehran` تفسیر می‌شوند.
- ثبت نوبت و جابه‌جایی به یک بازه فقط قبل از شروع آن مجاز است؛ در لحظه شروع هم رد می‌شود. این قانون هم در سرویس رزرو و هم در تریگر PostgreSQL اعمال می‌شود.
- تریگر، زمان واقعی پس از دریافت قفل را بررسی می‌کند. شروع زودتر تراکنش، مجوز رزرو بازه‌ای که اکنون شروع شده ایجاد نمی‌کند. خطای زمانی `CR003` در API به پاسخ `409` تبدیل می‌شود.
- مهلت لغو و تغییر زمان در سرویس، نسبت به شروع بازه فعلی و با مقدار `change_deadline_hours` تعمیرگاه بررسی می‌شود؛ دقیقاً در مرز مهلت مجاز است و پس از آن رد می‌شود. فقط وضعیت `BOOKED` نوبت فعال محسوب می‌شود.
- migration با شناسه `0005_booking_start_deadline` تابع کنترل ظرفیت را برای دیتابیس موجود جایگزین می‌کند؛ نوبت‌های موجود را حذف یا لغو نمی‌کند. فایل init نیز برای نصب جدید همین قانون را دارد.
- migration با شناسه `0006_guard_capacity_reduction` کاهش ظرفیت به کمتر از تعداد نوبت‌های فعال را با خطای `CR004` رد می‌کند؛ کاهش تا تعداد رزروهای موجود و افزایش ظرفیت مجاز است. این کنترل با رزرو هم‌زمان روی همان رکورد بازه هماهنگ است.

اعمال migration روی دیتابیس اجرای محلی:

```bash
docker compose exec backend alembic upgrade head
```

Compose محلی وابستگی‌های `backend/requirements-dev.txt` را هنگام build نصب می‌کند. دستور زیر ابتدا کل تست‌های بک‌اند را با SQLite و سپس تست‌های اختصاصی PostgreSQL، migration و HTTP واقعی را اجرا می‌کند. دیتابیس تست مستقل و موقت است؛ کاربر اتصال باید مجوز ساخت دیتابیس و نصب افزونه‌های SQL پروژه را داشته باشد.

```bash
docker compose exec backend bash scripts/check_bookings.sh
python3 backend/scripts/build_reservation_report.py
```
