# vehicles-compose-build

Build and restart the standalone Docker Compose frontend at 8080 with the final vehicle feature.

- Time (Asia/Tehran): 2026-11-25T20:44:34.454706+03:30
- Command: `docker compose up --build -d frontend`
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
#4 transferring context: 98B 0.0s done
#4 DONE 0.0s

#5 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#5 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#5 DONE 0.0s

#6 [internal] load build context
#6 transferring context: 40.42kB 0.0s done
#6 DONE 0.1s

#7 [2/8] WORKDIR /app
#7 CACHED

#8 [3/8] COPY package.json package-lock.json ./
#8 CACHED

#9 [4/8] RUN npm ci
#9 CACHED

#10 [5/8] COPY index.html vite.config.js ./
#10 DONE 0.0s

#11 [6/8] COPY public ./public
#11 DONE 0.1s

#12 [7/8] COPY src ./src
#12 DONE 0.0s

#13 [8/8] RUN npm run build
#13 0.606
#13 0.606 > makamen-frontend@1.0.0 build
#13 0.606 > vite build
#13 0.606
#13 0.826 vite v7.3.8 building client environment for production...
#13 0.891 transforming...
#13 1.695 ✓ 45 modules transformed.
#13 1.829 rendering chunks...
#13 1.836 computing gzip size...
#13 1.844 dist/index.html                   0.66 kB │ gzip:  0.42 kB
#13 1.844 dist/assets/index-CQI7Xw1N.css   27.87 kB │ gzip:  6.52 kB
#13 1.844 dist/assets/index-D_YyhYiS.js   274.81 kB │ gzip: 83.80 kB
#13 1.845 ✓ built in 990ms
#13 DONE 1.9s

#14 exporting to image
#14 exporting layers
#14 exporting layers 0.3s done
#14 exporting manifest sha256:e7b9405e2b34dd233daa740a07475447bacbc9f1be6800b4568e53d42ba9c2fb 0.0s done
#14 exporting config sha256:4c1c5004f352041495211270b33bb0894e631037f3d7f9bf70535d14a6bd940d done
#14 exporting attestation manifest sha256:2d731985484dd8e0220365095c86549d8650e3ac139da1e116a645b42d393e64 0.0s done
#14 exporting manifest list sha256:07e3694ba5be411badbe66456b0b1b46b9cd650e6f0b07d5dd8761ab9f3151cf 0.0s done
#14 naming to docker.io/library/frontend-frontend:latest done
#14 unpacking to docker.io/library/frontend-frontend:latest 0.1s done
#14 DONE 0.5s

#15 resolving provenance for metadata file
#15 DONE 0.0s
 Image frontend-frontend Built
 Container frontend-frontend-1 Recreate
 Container frontend-frontend-1 Recreated
 Container frontend-frontend-1 Starting
 Container frontend-frontend-1 Started
```
