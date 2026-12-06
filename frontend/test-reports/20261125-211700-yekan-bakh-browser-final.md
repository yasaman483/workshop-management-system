# yekan-bakh-browser-final

Repeat the read-only all-page font verification with the glyph probe kept inside the visible viewport before inspecting actual font rendering; check both frontend ports.

- Time (Asia/Tehran): 2026-11-25T21:17:00.313412+03:30
- Command: `python -u .local/yekan_bakh_check.py`
- Result: PASS
- Exit code: 0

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
PASS: manager actual rendered Persian/Latin/digit glyph fonts: [('Yekan Bakh VF', 13)]
PASS: admin at 320px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: admin at 390px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: admin at 1440px all visible text and controls inherit Yekan Bakh; weights [400, 700, 900]
PASS: admin actual rendered Persian/Latin/digit glyph fonts: [('Yekan Bakh VF', 13)]
PASS: built frontend at 8080 also serves and renders the identical Yekan Bakh font.
No real accounts, vehicles, sessions or database records were created or changed.
```
