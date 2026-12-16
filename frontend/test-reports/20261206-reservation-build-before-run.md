# تست build فرانت رزرو — پیش از اجرای استک

- فرمان: `docker compose -p reservation-api-test -f docker-compose.yml -f docker-compose.test.yml run --rm --no-deps frontend npm run build`
- نتیجه: موفق؛ Vite نسخهٔ 7.3.8، تعداد ۹۳ ماژول را تبدیل کرد و build را در ۱٫۹۴ ثانیه تمام کرد.
- هدف: بررسی خطای syntax و ساخت bundle فرانت، پیش از اجرای استک آزمایشی.
- وضعیت: هیچ فایل source به‌خاطر build تغییر نکرد.
