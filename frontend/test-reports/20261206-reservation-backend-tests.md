# تست‌های بک‌اند مرتبط با رزرو

- فرمان: `pytest -q tests/bookings/test_router.py tests/bookings/test_service.py tests/bookings/test_schemas.py tests/modules/vehicles/test_router.py`
- نتیجه: ۱۳۵ تست موفق، بدون شکست؛ مدت اجرا ۴۸٫۲۸ ثانیه.
- یک هشدار deprecation از `starlette.testclient` و وابستگی `httpx` ثبت شد؛ روی نتیجهٔ تست‌ها اثری نداشت.
