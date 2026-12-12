# ui-branch-image-build

Build the transferred React frontend with the monorepo development Dockerfile and port 5173.

- Time (Asia/Tehran): 2026-11-19T20:59:27.442723+03:30
- Command: `docker compose --env-file ../.env -f ../docker-compose.yml -p makamen-ui-check build frontend`
- Result: PASS
- Exit code: 0

```text
 Image makamen-ui-check-frontend Building
#1 [internal] load local bake definitions
#1 reading from stdin 1.16kB done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 428B 0.0s done
#2 DONE 0.1s

#3 [internal] load metadata for docker.io/library/node:24-alpine
#3 DONE 0.4s

#4 [internal] load .dockerignore
#4 transferring context: 98B 0.0s done
#4 DONE 0.1s

#5 [internal] load build context
#5 ...

#6 [1/7] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#6 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#6 DONE 0.1s

#5 [internal] load build context
#5 transferring context: 4.46MB 0.3s done
#5 DONE 0.4s

#7 [2/7] WORKDIR /app
#7 CACHED

#8 [3/7] COPY package.json package-lock.json ./
#8 CACHED

#9 [4/7] RUN npm ci
#9 CACHED

#10 [5/7] COPY index.html vite.config.js ./
#10 CACHED

#11 [6/7] COPY public ./public
#11 DONE 0.1s

#12 [7/7] COPY src ./src
#12 DONE 0.1s

#13 exporting to image
#13 exporting layers
#13 exporting layers 0.4s done
#13 exporting manifest sha256:8b3739b36f3dc3f15a3b260d2d787f45668e8553fea6557d3e28c8bfb3d8079b 0.0s done
#13 exporting config sha256:cab7da745bace24259b1b01e4277f8e80dd01a5899c6bf250b954e4348ad8d1f 0.0s done
#13 exporting attestation manifest sha256:e2c1fcc7abc59c7f59596ccad6c5b0fe4597ecca1362ba18d3082ea5ae8a32b2 0.0s done
#13 exporting manifest list sha256:89da81a291d13ae0ed20da987f83b81c22bf44db2313e0b6097cd015b84c95f0 0.0s done
#13 naming to docker.io/library/makamen-ui-check-frontend:latest done
#13 unpacking to docker.io/library/makamen-ui-check-frontend:latest 0.1s done
#13 DONE 0.6s

#14 resolving provenance for metadata file
#14 DONE 0.0s
 Image makamen-ui-check-frontend Built

```
