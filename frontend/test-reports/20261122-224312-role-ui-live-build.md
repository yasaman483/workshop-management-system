# role-ui-live-build

Rebuild the standalone preview after removing account role selection and dashboard role labels.

- Time (Asia/Tehran): 2026-11-22T22:43:12.404112+03:30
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
#3 DONE 0.0s

#4 [internal] load .dockerignore
#4 transferring context: 98B done
#4 DONE 0.0s

#5 [internal] load build context
#5 DONE 0.0s

#6 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#6 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#6 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 26.48kB 0.0s done
#5 DONE 0.0s

#7 [5/8] COPY index.html vite.config.js ./
#7 CACHED

#8 [2/8] WORKDIR /app
#8 CACHED

#9 [3/8] COPY package.json package-lock.json ./
#9 CACHED

#10 [4/8] RUN npm ci
#10 CACHED

#11 [6/8] COPY public ./public
#11 CACHED

#12 [7/8] COPY src ./src
#12 DONE 0.0s

#13 [8/8] RUN npm run build
#13 0.636
#13 0.636 > makamen-frontend@1.0.0 build
#13 0.636 > vite build
#13 0.636
#13 1.045 vite v7.3.8 building client environment for production...
#13 1.172 transforming...
#13 2.560 ✓ 42 modules transformed.
#13 2.814 rendering chunks...
#13 2.833 computing gzip size...
#13 2.855 dist/index.html                   0.66 kB │ gzip:  0.42 kB
#13 2.855 dist/assets/index-DkkDrhLX.css   24.87 kB │ gzip:  5.94 kB
#13 2.855 dist/assets/index-D7rGDfDy.js   264.64 kB │ gzip: 81.24 kB
#13 2.856 ✓ built in 1.75s
#13 DONE 2.9s

#14 exporting to image
#14 exporting layers
#14 exporting layers 0.5s done
#14 exporting manifest sha256:be54d479afe9ffa0b4f354a0230f87368e75b932e1174b973e39c124a871dc91 0.0s done
#14 exporting config sha256:af9877e90fbed31c24bc8e3b5954500ee481bc3ee39690705b81f217427fb516 0.0s done
#14 exporting attestation manifest sha256:52b6d3da6692c3c3eb3d6b8fb786ffb5ddc0e9e4cb2cb0db37f7de9aa8d1bc99 0.0s done
#14 exporting manifest list sha256:21c8427c6359cf3dc5aff8f7c062a9d5d2df9eeff0e72f2179bc972eba694d4c 0.0s done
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
