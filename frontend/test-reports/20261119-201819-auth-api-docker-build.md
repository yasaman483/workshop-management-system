# auth-api-docker-build

Build the frontend with real users-management-api integration and same-origin auth proxy.

- Time (Asia/Tehran): 2026-11-19T20:18:19.369105+03:30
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
#3 DONE 0.3s

#4 [internal] load .dockerignore
#4 transferring context: 98B 0.0s done
#4 DONE 0.0s

#5 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#5 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#5 DONE 0.0s

#6 [internal] load build context
#6 transferring context: 30.88kB 0.0s done
#6 DONE 0.0s

#7 [2/8] WORKDIR /app
#7 CACHED

#8 [3/8] COPY package.json package-lock.json ./
#8 CACHED

#9 [4/8] RUN npm ci
#9 CACHED

#10 [5/8] COPY index.html vite.config.js ./
#10 DONE 0.1s

#11 [6/8] COPY public ./public
#11 DONE 0.1s

#12 [7/8] COPY src ./src
#12 DONE 0.0s

#13 [8/8] RUN npm run build
#13 0.408
#13 0.408 > makamen-frontend@1.0.0 build
#13 0.408 > vite build
#13 0.408
#13 0.832 vite v7.3.8 building client environment for production...
#13 0.942 transforming...
#13 2.381 ✓ 39 modules transformed.
#13 2.621 rendering chunks...
#13 2.634 computing gzip size...
#13 2.649 dist/index.html                   0.66 kB │ gzip:  0.42 kB
#13 2.649 dist/assets/index-FO_ee20X.css   14.75 kB │ gzip:  3.95 kB
#13 2.649 dist/assets/index-D1511tdG.js   261.43 kB │ gzip: 80.27 kB
#13 2.649 ✓ built in 1.76s
#13 DONE 2.7s

#14 exporting to image
#14 exporting layers
#14 exporting layers 0.5s done
#14 exporting manifest sha256:96d35897bf569392dd65bafc1c839eb8e993aec8265e2fab37df9ab9781c197f 0.0s done
#14 exporting config sha256:50c7ec6ac541ddba31cae2e256b75349b88cb1c04064045460247131361158b1 0.0s done
#14 exporting attestation manifest sha256:7a7726c0679b8e39f69cbff1742fcf49f1be278a0751bd4147677709f895ff97 0.0s done
#14 exporting manifest list sha256:bd6002267f856aec77f48d5a92c7de3db315e49bec1567ca90dc001ed6b5e3fa 0.0s done
#14 naming to docker.io/library/frontend-frontend:latest done
#14 unpacking to docker.io/library/frontend-frontend:latest
#14 unpacking to docker.io/library/frontend-frontend:latest 0.2s done
#14 DONE 0.7s

#15 resolving provenance for metadata file
#15 DONE 0.0s
 Image frontend-frontend Built
 Container frontend-frontend-1 Recreate
 Container frontend-frontend-1 Recreated
 Container frontend-frontend-1 Starting
 Container frontend-frontend-1 Started

```
