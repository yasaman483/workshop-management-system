# ui-branch-production-build

Compile the integrated frontend into production assets using dependencies installed in its Docker image.

- Time (Asia/Tehran): 2026-11-19T21:00:07.257826+03:30
- Command: `docker run --rm makamen-ui-check-frontend npm run build`
- Result: PASS
- Exit code: 0

```text

> makamen-frontend@1.0.0 build
> vite build

vite v7.3.8 building client environment for production...
transforming...
✓ 41 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.66 kB │ gzip:  0.42 kB
dist/assets/index-BHdoLrhV.css   15.15 kB │ gzip:  4.03 kB
dist/assets/index-C6iUbgaU.js   263.65 kB │ gzip: 81.07 kB
✓ built in 2.00s

```
