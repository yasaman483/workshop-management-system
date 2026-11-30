# گزارش build فرانت تعمیرگاه با Docker Compose

- شاخه: `workshops-management-ui`
- دستور: `docker compose build frontend`
- نتیجه: اجرا نشد.
- خطا: اتصال به `dockerDesktopLinuxEngine` برقرار نشد؛ Docker CLI نصب است اما Docker Engine در دسترس نیست.
- برداشت: build داخل کانتینر هم به‌دلیل اجرا نبودن Docker Engine بررسی نشد.
