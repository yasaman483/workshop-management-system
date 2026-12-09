# yekan-bakh-compose-build

Build and serve the standalone frontend with the locally supplied Yekan Bakh variable font.

- Time (Asia/Tehran): 2026-11-25T21:16:28.903701+03:30
- Command: `docker compose up --build -d frontend`
- Result: PASS
- Exit code: 0

```text
 Image frontend-frontend Building
#1 [internal] load local bake definitions
#1 reading from stdin 541B done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 450B done
#2 DONE 0.0s

#3 [internal] load metadata for docker.io/library/node:24-alpine
#3 DONE 0.1s

#4 [internal] load .dockerignore
#4 transferring context: 98B done
#4 DONE 0.0s

#5 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#5 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#5 DONE 0.0s

#6 [internal] load build context
#6 transferring context: 121.38kB 0.0s done
#6 DONE 0.0s

#7 [2/8] WORKDIR /app
#7 CACHED

#8 [3/8] COPY package.json package-lock.json ./
#8 CACHED

#9 [4/8] RUN npm ci
#9 CACHED

#10 [5/8] COPY index.html vite.config.js ./
#10 DONE 0.0s

#11 [6/8] COPY public ./public
#11 DONE 0.0s

#12 [7/8] COPY src ./src
#12 DONE 0.0s

#13 [8/8] RUN npm run build
#13 0.325
#13 0.325 > makamen-frontend@1.0.0 build
#13 0.325 > vite build
#13 0.325
#13 0.521 vite v7.3.8 building client environment for production...
#13 0.604 transforming...
#13 1.549 ✓ 45 modules transformed.
#13 1.723 rendering chunks...
#13 1.732 computing gzip size...
#13 1.743 dist/index.html                   0.76 kB │ gzip:  0.46 kB
#13 1.743 dist/assets/index-YpZIqd4E.css   27.94 kB │ gzip:  6.55 kB
#13 1.743 dist/assets/index-j0bEimpY.js   274.81 kB │ gzip: 83.80 kB
#13 1.744 ✓ built in 1.19s
#13 DONE 1.8s

#14 exporting to image
#14 exporting layers
#14 exporting layers 0.3s done
#14 exporting manifest sha256:e2c6f353eaf02a3882ad5e73dfc60300862d684cd771b416562ecebbefb036b1 done
#14 exporting config sha256:b708accc1df33d2311e9dbf78113897666f50cba2685cfdb82f022512c75133e done
#14 exporting attestation manifest sha256:31c013e8528f0b6b9a95caadc9bb12e7b5dab9d44b1b0e92e2cc3b9e0d90fa37 0.0s done
#14 exporting manifest list sha256:c32b813dbbf2e9aca6adbfe3fdd0272f86f365c29f867c579758df0d25bc3ff3 done
#14 naming to docker.io/library/frontend-frontend:latest done
#14 unpacking to docker.io/library/frontend-frontend:latest 0.1s done
#14 DONE 0.4s

#15 resolving provenance for metadata file
#15 DONE 0.0s
 Image frontend-frontend Built
 Container frontend-frontend-1 Recreate
 Container frontend-frontend-1 Recreated
 Container frontend-frontend-1 Starting
 Container frontend-frontend-1 Started
```
