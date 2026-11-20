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

شاخهٔ محلی `users-management-ui` شامل API موجود و فرانت آماده‌شده است. هیچ تغییر این آماده‌سازی به گیت‌هاب ارسال نشده است. فایل `.env`، وابستگی‌ها، خروجی ساخت و داده‌های موقت تست در Git ثبت نمی‌شوند.
