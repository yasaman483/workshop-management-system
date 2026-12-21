# vehicles-validation-errors

- Time (Asia/Tehran): 2026-11-25T20:38:48.409489+03:30
- URL: http://localhost:5174
- Result: FAIL
- Backend: original vehicles-development cd0eab6; disposable SQLite and original seed catalog.

```text
Traceback (most recent call last):
  File "D:\uni\Software Engineering\FrontEnd\tests\vehicles_smoke.py", line 241, in <module>
    case(page, notes)
  File "D:\uni\Software Engineering\FrontEnd\tests\vehicles_smoke.py", line 132, in validation_and_errors
    fill_car(page, left='7', serial='123', region='12')
  File "D:\uni\Software Engineering\FrontEnd\tests\vehicles_smoke.py", line 48, in fill_car
    page.get_by_label('برند خودرو', exact=True).select_option(label='Peugeot')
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
  - waiting for get_by_label("برند خودرو", exact=True)


```
