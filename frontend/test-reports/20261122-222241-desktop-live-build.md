# desktop-live-build

Build and start the standalone frontend with the verified desktop layout and supplied logo.

- Time (Asia/Tehran): 2026-11-22T22:22:41.510870+03:30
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
#2 DONE 0.1s

#3 [internal] load metadata for docker.io/library/node:24-alpine
#3 DONE 0.1s

#4 [internal] load .dockerignore
#4 transferring context: 98B 0.0s done
#4 DONE 0.0s

#5 [internal] load build context
#5 DONE 0.0s

#6 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#6 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#6 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 2.09MB 0.2s done
#5 DONE 0.2s

#7 [2/8] WORKDIR /app
#7 CACHED

#8 [3/8] COPY package.json package-lock.json ./
#8 CACHED

#9 [4/8] RUN npm ci
#9 CACHED

#10 [5/8] COPY index.html vite.config.js ./
#10 CACHED

#11 [6/8] COPY public ./public
#11 DONE 0.1s

#12 [7/8] COPY src ./src
#12 DONE 0.1s

#13 [8/8] RUN npm run build
#13 1.136
#13 1.136 > makamen-frontend@1.0.0 build
#13 1.136 > vite build
#13 1.136
#13 1.574 vite v7.3.8 building client environment for production...
#13 1.691 transforming...
#13 3.229 ✓ 42 modules transformed.
#13 3.474 rendering chunks...
#13 3.489 computing gzip size...
#13 3.506 dist/index.html                   0.66 kB │ gzip:  0.42 kB
#13 3.506 dist/assets/index-RkTjGZRa.css   25.05 kB │ gzip:  5.98 kB
#13 3.506 dist/assets/index-RrdgEaMT.js   265.11 kB │ gzip: 81.34 kB
#13 3.508 ✓ built in 1.88s
#13 DONE 3.6s

#14 exporting to image
#14 exporting layers
#14 exporting layers 0.5s done
#14 exporting manifest sha256:a002936f888dc10ed287a2fe6701f9e26850e3e8929be4e3ff05e316fce4b54d 0.0s done
#14 exporting config sha256:281a858484223b6d6bda7f8a6477d98dbd336c781126816458c8d75168621863 0.0s done
#14 exporting attestation manifest sha256:5254d31b780ba8fdc19ff55b03f06083cc716802f853889926ccda2aa3b018b2 0.0s done
#14 exporting manifest list sha256:6cdb80f0bd1e4db9373c0744e98c16beb1037b7245cef5f753386921633a6862
#14 exporting manifest list sha256:6cdb80f0bd1e4db9373c0744e98c16beb1037b7245cef5f753386921633a6862 0.0s done
#14 naming to docker.io/library/frontend-frontend:latest done
#14 unpacking to docker.io/library/frontend-frontend:latest
#14 unpacking to docker.io/library/frontend-frontend:latest 0.3s done
#14 DONE 1.0s

#15 resolving provenance for metadata file
#15 DONE 0.0s
 Image frontend-frontend Built
 Container frontend-frontend-1 Recreate
 Container frontend-frontend-1 Recreated
 Container frontend-frontend-1 Starting
 Container frontend-frontend-1 Started

```
