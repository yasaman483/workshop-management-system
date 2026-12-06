# گزارش اجرای Compose شاخه workshops-management-ui

- دستور: `docker compose up --build -d`
- نتیجه: اجرا نشد.
- سرویس backend ساخته شد؛ ساخت frontend متوقف شد.
- خطا: دریافت image پایهٔ `node:22-alpine` از `auth.docker.io` پاسخ `403 Forbidden` داد.
- علت: دسترسی/احراز هویت Docker Hub در محیط؛ این خطا از `App.tsx` نیست.
- وضعیت سرویس‌ها: اجرای کامل Compose تأیید نشد.
