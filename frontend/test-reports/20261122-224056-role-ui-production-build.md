# role-ui-production-build

Verify the updated account forms and shared dashboard compile into production output.

- Time (Asia/Tehran): 2026-11-22T22:40:56.225182+03:30
- Command: `docker run --rm makamen-role-check-frontend npm run build`
- Result: PASS
- Exit code: 0

```text

> makamen-frontend@1.0.0 build
> vite build

vite v7.3.8 building client environment for production...
transforming...
✓ 42 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.66 kB │ gzip:  0.42 kB
dist/assets/index-RkTjGZRa.css   25.05 kB │ gzip:  5.98 kB
dist/assets/index-6ja3XtgN.js   264.64 kB │ gzip: 81.24 kB
✓ built in 2.12s

```
