# yekan-bakh-browser

Check all five pages and vehicle forms on 320/390/1440 widths, actual rendered Persian/Latin/digit font identity, weights 400/700/900, form controls, and both live frontend ports; account/catalog responses are mocked and no backend data is changed.

- Time (Asia/Tehran): 2026-11-25T21:16:39.459361+03:30
- Command: `python -u .local/yekan_bakh_check.py`
- Result: FAIL
- Exit code: 1

```text
PASS: login at 320px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: login at 390px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: login at 1440px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: login actual rendered Persian/Latin/digit glyph fonts: [('Yekan Bakh VF', 13)]
PASS: signup at 320px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: signup at 390px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: signup at 1440px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: signup actual rendered Persian/Latin/digit glyph fonts: [('Yekan Bakh VF', 13)]
PASS: customer at 320px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: customer at 390px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: customer at 1440px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: customer actual rendered Persian/Latin/digit glyph fonts: [('Yekan Bakh VF', 13)]
PASS: vehicle form at 320px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: vehicle form at 390px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: vehicle form at 1440px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: manager at 320px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: manager at 390px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: manager at 1440px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
Traceback (most recent call last):
  File "D:\uni\Software Engineering\FrontEnd\.local\yekan_bakh_check.py", line 70, in <module>
    assert fonts and all(font['isCustomFont'] and 'Yekan' in font['familyName'] for font in fonts), fonts
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: []
```
