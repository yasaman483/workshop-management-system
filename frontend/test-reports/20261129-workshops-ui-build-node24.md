# گزارش build شاخه workshops-management-ui

- مقایسهٔ قرارداد API و UI: مسیرهای `/auth` و `/workshops` با پراکسی Vite و routeهای بک‌اند هم‌خوان‌اند.
- دستور نصب وابستگی: `docker run --rm ... node:24-alpine npm ci`
- نتیجه نصب: موفق؛ ۳۶ بسته نصب شد و آسیب‌پذیری گزارش نشد.
- دستور build: `docker run --rm ... node:24-alpine npm run build`
- نتیجه build: موفق؛ `tsc -b` و `vite build` بدون خطا تمام شدند.
- نتیجه: در `App.tsx` خطای کامپایل TypeScript/Vite پیدا نشد.
