# vehicles-production-build

Build the React frontend with the vehicle UI and API proxy routes inside Docker.

- Time (Asia/Tehran): 2026-11-25T20:38:45.839189+03:30
- Command: `docker compose -p makamen-vehicles-check -f .local/compose.vehicles-check.yaml exec -T frontend npm run build`
- Result: PASS
- Exit code: 0

```text

> makamen-frontend@1.0.0 build
> vite build

vite v7.3.8 building client environment for production...
transforming...
✓ 45 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.66 kB │ gzip:  0.42 kB
dist/assets/index-C9axc1Yn.css   27.78 kB │ gzip:  6.51 kB
dist/assets/index-CG6wVjQ0.js   274.66 kB │ gzip: 83.79 kB
✓ built in 1.67s
```
