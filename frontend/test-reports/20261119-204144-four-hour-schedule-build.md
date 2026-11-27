# four-hour-schedule-build

Build and start an isolated Docker frontend on 8081 against the temporary API fixture on 8001; leave the user backend and database unchanged.

- Time (Asia/Tehran): 2026-11-19T20:41:44.451610+03:30
- Command: `docker compose -p makamen-schedule-check up --build -d`
- Result: PASS
- Exit code: 0

```text
 Image makamen-schedule-check-frontend Building
#1 [internal] load local bake definitions
#1 reading from stdin 569B done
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
#6 transferring context: 25.08kB 0.0s done
#6 DONE 0.0s

#7 [2/8] WORKDIR /app
#7 CACHED

#8 [3/8] COPY package.json package-lock.json ./
#8 CACHED

#9 [4/8] RUN npm ci
#9 CACHED

#10 [5/8] COPY index.html vite.config.js ./
#10 CACHED

#11 [6/8] COPY public ./public
#11 CACHED

#12 [7/8] COPY src ./src
#12 DONE 0.0s

#13 [8/8] RUN npm run build
#13 0.592
#13 0.592 > makamen-frontend@1.0.0 build
#13 0.592 > vite build
#13 0.592
#13 1.071 vite v7.3.8 building client environment for production...
#13 1.181 transforming...
#13 2.714 ✓ 41 modules transformed.
#13 2.956 rendering chunks...
#13 2.981 computing gzip size...
#13 3.007 dist/index.html                   0.66 kB │ gzip:  0.42 kB
#13 3.007 dist/assets/index-BHdoLrhV.css   15.15 kB │ gzip:  4.03 kB
#13 3.007 dist/assets/index-C6iUbgaU.js   263.65 kB │ gzip: 81.07 kB
#13 3.008 ✓ built in 1.89s
#13 DONE 3.1s

#14 exporting to image
#14 exporting layers
#14 exporting layers 0.4s done
#14 exporting manifest sha256:cc75adb69e3e758a9da84659823ed5355120bf97d22764c9a6c26c3b77d77330 0.0s done
#14 exporting config sha256:15ca1e69c7d44bd644202672cc60f6ffd55d9097e7aafb138dde525cbcc20129 0.0s done
#14 exporting attestation manifest sha256:90c662e06c21b4a6804f0bf76a7c6a6987d290ce5f770e56653bbc2fb0dab903 0.0s done
#14 exporting manifest list sha256:27cceb7ccb4651205c5168fb60cf9865ff067aec883aaf4aa325d9ebc7b4e2ad
#14 exporting manifest list sha256:27cceb7ccb4651205c5168fb60cf9865ff067aec883aaf4aa325d9ebc7b4e2ad 0.0s done
#14 naming to docker.io/library/makamen-schedule-check-frontend:latest done
#14 unpacking to docker.io/library/makamen-schedule-check-frontend:latest
#14 unpacking to docker.io/library/makamen-schedule-check-frontend:latest 0.2s done
#14 DONE 0.8s

#15 resolving provenance for metadata file
#15 DONE 0.0s
 Image makamen-schedule-check-frontend Built
 Network makamen-schedule-check_default Creating
 Network makamen-schedule-check_default Creating
 Network makamen-schedule-check_default Created
 Network makamen-schedule-check_default Created
 Container makamen-schedule-check-frontend-1 Creating
 Container makamen-schedule-check-frontend-1 Created
 Container makamen-schedule-check-frontend-1 Starting
 Container makamen-schedule-check-frontend-1 Started

```
