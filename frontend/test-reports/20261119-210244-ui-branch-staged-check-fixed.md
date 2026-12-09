# ui-branch-staged-check-fixed

Recheck staged integration after normalizing report whitespace; the previous failure affected historical log formatting only.

- Time (Asia/Tehran): 2026-11-19T21:02:44.415053+03:30
- Command: `git diff --cached --check`
- Result: FAIL
- Exit code: 2

```text
frontend/.dockerignore:9: new blank line at EOF.
frontend/.gitignore:9: new blank line at EOF.
frontend/public/fonts/OFL.txt:21: trailing whitespace.
+fonts, including any derivative works, can be bundled, embedded,

```
