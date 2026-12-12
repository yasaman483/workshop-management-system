# visual-refinement-build

Rebuild after matching reference vertical spacing, compact cards and visible text on workshop completion button.

- Time (Asia/Tehran): 2026-11-19T19:55:30.942786+03:30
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
#5 transferring context: 14.60kB 0.0s done
#5 DONE 0.0s

#7 [2/8] WORKDIR /app
#7 CACHED

#8 [4/8] RUN npm ci
#8 CACHED

#9 [3/8] COPY package.json package-lock.json ./
#9 CACHED

#10 [5/8] COPY index.html vite.config.js ./
#10 CACHED

#11 [6/8] COPY public ./public
#11 CACHED

#12 [7/8] COPY src ./src
#12 DONE 0.0s

#13 [8/8] RUN npm run build
#13 0.494
#13 0.494 > makamen-frontend@1.0.0 build
#13 0.494 > vite build
#13 0.494
#13 0.813 vite v7.3.8 building client environment for production...
#13 0.945 transforming...
#13 2.289 ✓ 37 modules transformed.
#13 2.501 rendering chunks...
#13 2.523 computing gzip size...
#13 2.553 dist/index.html                   0.66 kB │ gzip:  0.42 kB
#13 2.553 dist/assets/index-DgG-zWI1.css   14.71 kB │ gzip:  3.94 kB
#13 2.553 dist/assets/index-B7R4BXpp.js   256.85 kB │ gzip: 78.47 kB
#13 2.553 ✓ built in 1.69s
#13 DONE 2.7s

#14 exporting to image
#14 exporting layers
#14 exporting layers 0.4s done
#14 exporting manifest sha256:647ec9ff874a85f65693cdfa6804ed264d77957f0af31031945dd92912fbd5dc 0.0s done
#14 exporting config sha256:721c1f761a3036951c92bb99d6bcb51b85aa33e84dd130ce390bca01d4fa05e7 0.0s done
#14 exporting attestation manifest sha256:ba503ae47f831d5de2efc7611e58ae68f10219493325003afc6f06e615dc04a1 0.0s done
#14 exporting manifest list sha256:c61d8ebfc76527e97091fd79faecd5abe55d62f0239d7a3838723b6a26e8b83e 0.0s done
#14 naming to docker.io/library/frontend-frontend:latest done
#14 unpacking to docker.io/library/frontend-frontend:latest
#14 unpacking to docker.io/library/frontend-frontend:latest 0.1s done
#14 DONE 0.6s

#15 resolving provenance for metadata file
#15 DONE 0.0s
 Image frontend-frontend Built
 Container frontend-frontend-1 Recreate
 Container frontend-frontend-1 Recreated
 Container frontend-frontend-1 Starting
 Container frontend-frontend-1 Started

```
