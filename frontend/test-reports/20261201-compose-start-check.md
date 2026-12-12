# گزارش اجرای محلی Docker Compose

- دستور اجرا: `docker compose up --build -d` و سپس `docker compose up --force-recreate -d`
- نتیجه: سرویس‌های `frontend`، `backend` و `db` بالا هستند؛ دیتابیس healthy و frontend healthy گزارش شد.
- بررسی HTTP: `http://localhost:5173/` پاسخ 200؛ `http://localhost:5173/workshops.html` پاسخ 200؛ `http://localhost:8000/health` پاسخ 200.
- وضعیت GitHub: هیچ push انجام نشد.
