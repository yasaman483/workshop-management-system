# accessibility-rebuild

Rebuild after adding a customer page heading and explicit accessible labels for booking time, car and workshop city fields.

- Time (Asia/Tehran): 2026-11-19T19:53:25.897064+03:30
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
#4 transferring context: 98B 0.0s done
#4 DONE 0.0s

#5 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#5 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#5 DONE 0.0s

#6 [internal] load build context
#6 transferring context: 36.29kB 0.0s done
#6 DONE 0.1s

#7 [4/8] RUN npm ci
#7 CACHED

#8 [5/8] COPY index.html vite.config.js ./
#8 CACHED

#9 [2/8] WORKDIR /app
#9 CACHED

#10 [3/8] COPY package.json package-lock.json ./
#10 CACHED

#11 [6/8] COPY public ./public
#11 CACHED

#12 [7/8] COPY src ./src
#12 DONE 0.1s

#13 [8/8] RUN npm run build
#13 0.499
#13 0.499 > makamen-frontend@1.0.0 build
#13 0.499 > vite build
#13 0.499
#13 0.899 vite v7.3.8 building client environment for production...
#13 1.077 transforming...
#13 2.469 ✓ 37 modules transformed.
#13 2.701 rendering chunks...
#13 2.723 computing gzip size...
#13 2.751 dist/index.html                   0.66 kB │ gzip:  0.42 kB
#13 2.751 dist/assets/index-CRqpvHIQ.css   14.67 kB │ gzip:  3.94 kB
#13 2.751 dist/assets/index--roCsdvA.js   256.85 kB │ gzip: 78.47 kB
#13 2.751 ✓ built in 1.79s
#13 DONE 2.8s

#14 exporting to image
#14 exporting layers
#14 exporting layers 0.4s done
#14 exporting manifest sha256:0487b753cc35e7769f545109f8a87c506be3ed8e140644667e6bc0a604da2364 0.0s done
#14 exporting config sha256:18f04d5d4491599924ebf7127266d239a70243439d8d4d4c9af85f44d069e9dc 0.0s done
#14 exporting attestation manifest sha256:ca5a908c79e45472de2ad1be69c67f6d53d5174b0dc51270e5dd844f4e3887df 0.0s done
#14 exporting manifest list sha256:14f92ef1ee95d60584dbf90c8ef633c852a86423d0244d4f4a7a97f16cfe3f6c 0.0s done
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
