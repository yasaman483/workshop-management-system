# complete-docker-build

Build and launch all five implemented React pages with Docker Compose.

- Time (Asia/Tehran): 2026-11-19T19:49:51.123000+03:30
- Command: `docker compose up --build -d`
- Result: PASS
- Exit code: 0

```text
 Image frontend-frontend Building
#1 [internal] load local bake definitions
#1 reading from stdin 541B done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 450B 0.0s done
#2 DONE 0.0s

#3 [internal] load metadata for docker.io/library/node:24-alpine
#3 DONE 0.1s

#4 [internal] load .dockerignore
#4 transferring context:
#4 transferring context: 98B done
#4 DONE 0.0s

#5 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#5 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#5 DONE 0.0s

#6 [internal] load build context
#6 transferring context: 46.74kB 0.0s done
#6 DONE 0.0s

#7 [3/8] COPY package.json package-lock.json ./
#7 CACHED

#8 [4/8] RUN npm ci
#8 CACHED

#9 [5/8] COPY index.html vite.config.js ./
#9 CACHED

#10 [2/8] WORKDIR /app
#10 CACHED

#11 [6/8] COPY public ./public
#11 CACHED

#12 [7/8] COPY src ./src
#12 DONE 0.0s

#13 [8/8] RUN npm run build
#13 0.507
#13 0.507 > makamen-frontend@1.0.0 build
#13 0.507 > vite build
#13 0.507
#13 0.881 vite v7.3.8 building client environment for production...
#13 0.985 transforming...
#13 2.405 ✓ 37 modules transformed.
#13 2.664 rendering chunks...
#13 2.681 computing gzip size...
#13 2.705 dist/index.html                   0.66 kB │ gzip:  0.42 kB
#13 2.705 dist/assets/index-BFGjDqE-.css   14.65 kB │ gzip:  3.93 kB
#13 2.705 dist/assets/index-CVLx5Bos.js   256.75 kB │ gzip: 78.44 kB
#13 2.705 ✓ built in 1.78s
#13 DONE 2.8s

#14 exporting to image
#14 exporting layers
#14 exporting layers 0.4s done
#14 exporting manifest sha256:2b230dd6dd7f5f4694877eda4ca1f9986253649ed4089e093f4d9ee06988d926 0.0s done
#14 exporting config sha256:d16c8a48beb0221109573b2fa85dee01670c90744ed561a4adc1a88ef95a9e84 0.0s done
#14 exporting attestation manifest sha256:61dd7cf05118249ceaa33031e386d2d0fc174840b4adf8c93ad1d799fc106568 0.0s done
#14 exporting manifest list sha256:6ee16a3d5696e23f1adb48fff3caa1eeaa9e2ff25813c47aae38ade73e0bc5c6 0.0s done
#14 naming to docker.io/library/frontend-frontend:latest
#14 naming to docker.io/library/frontend-frontend:latest done
#14 unpacking to docker.io/library/frontend-frontend:latest 0.1s done
#14 DONE 0.7s

#15 resolving provenance for metadata file
#15 DONE 0.0s
 Image frontend-frontend Built
 Container frontend-frontend-1 Recreate
 Container frontend-frontend-1 Recreated
 Container frontend-frontend-1 Starting
 Container frontend-frontend-1 Started

```
