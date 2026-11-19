# four-hour-schedule-release

Build and run the verified four-hour schedule frontend on the normal application port, preserving the original API and database.

- Time (Asia/Tehran): 2026-11-19T20:43:29.177539+03:30
- Command: `docker compose up --build -d`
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
#4 transferring context: 32B
#4 transferring context: 98B 0.0s done
#4 DONE 0.1s

#5 [internal] load build context
#5 DONE 0.0s

#6 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#6 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.1s done
#6 DONE 0.1s

#5 [internal] load build context
#5 transferring context: 939B done
#5 DONE 0.0s

#7 [2/8] WORKDIR /app
#7 CACHED

#8 [3/8] COPY package.json package-lock.json ./
#8 CACHED

#9 [4/8] RUN npm ci
#9 CACHED

#10 [6/8] COPY public ./public
#10 CACHED

#11 [7/8] COPY src ./src
#11 CACHED

#12 [5/8] COPY index.html vite.config.js ./
#12 CACHED

#13 [8/8] RUN npm run build
#13 CACHED

#14 exporting to image
#14 exporting layers done
#14 exporting manifest sha256:6e38344b3b2f13a9a939b144042bdcd371c4d62f5c03d61ddfa24b7296b7dc42 0.1s done
#14 exporting config sha256:1da9292a19a611e52acaed38990f4c672a1e40200a93ea53c35c45b4f141f231
#14 exporting config sha256:1da9292a19a611e52acaed38990f4c672a1e40200a93ea53c35c45b4f141f231 0.1s done
#14 exporting attestation manifest sha256:43d6e576e3592713c9688e3a9c2f5c557cabb886549df8ac43ae7b42bc87f973
#14 exporting attestation manifest sha256:43d6e576e3592713c9688e3a9c2f5c557cabb886549df8ac43ae7b42bc87f973 0.1s done
#14 exporting manifest list sha256:72b074e74b8b3e41832f14ea819437a48558e0fa5f58012507957e4e7c347edc 0.1s done
#14 naming to docker.io/library/frontend-frontend:latest
#14 naming to docker.io/library/frontend-frontend:latest done
#14 unpacking to docker.io/library/frontend-frontend:latest 0.0s done
#14 DONE 0.5s

#15 resolving provenance for metadata file
#15 DONE 0.0s
 Image frontend-frontend Built
 Container frontend-frontend-1 Recreate
 Container frontend-frontend-1 Recreated
 Container frontend-frontend-1 Starting
 Container frontend-frontend-1 Started

```
