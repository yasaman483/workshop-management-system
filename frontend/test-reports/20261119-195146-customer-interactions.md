# customer-interactions

- Time (Asia/Tehran): 2026-11-19T19:51:46.176868+03:30
- Browser: installed Google Chrome, headless, fresh isolated context
- Target: http://localhost:8080
- Result: FAIL

- City/service filters return matching/empty states; a car can be added and survives reload.

Browser errors: none

```text
Traceback (most recent call last):
  File "D:\uni\Software Engineering\FrontEnd\tests\browser_smoke.py", line 216, in <module>
    case(page, notes)
  File "D:\uni\Software Engineering\FrontEnd\tests\browser_smoke.py", line 114, in customer
    page.get_by_label('ساعت', exact=True).select_option('10:00')
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\sync_api\_generated.py", line 13201, in select_option
    self._sync(
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\_sync_base.py", line 124, in _sync
    return task.result()
           ^^^^^^^^^^^^^
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\locator.py", line 779, in select_option
    return await self._frame.select_option(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\frame.py", line 1051, in select_option
    await self._channel.selectOption(
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\channel_owner.py", line 398, in _mapped
    return mapper(await awaitable)
                  ^^^^^^^^^^^^^^^
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\channel_owner.py", line 387, in finish
    raise e from None
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\channel_owner.py", line 352, in finish
    result = await zone.run_async(lambda: awaitable)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\Lenovo\AppData\Local\Programs\Python\Python312\Lib\site-packages\playwright\_impl\utils\zones.py", line 58, in run_async
    return await func()
           ^^^^^^^^^^^^
playwright._impl._errors.TimeoutError: Locator.select_option: Timeout 30000ms exceeded.
Call log:
  - waiting for get_by_label("ساعت", exact=True)


```
