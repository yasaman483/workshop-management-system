# role-ui-final-build

Build the final role-free entry forms, generic dashboard greeting and cleaned sidebar styles.

- Time (Asia/Tehran): 2026-11-22T22:41:36.400417+03:30
- Command: `docker compose --env-file ../.env -f ../docker-compose.yml -p makamen-role-check build frontend`
- Result: PASS
- Exit code: 0

```text
 Image makamen-role-check-frontend Building
#1 [internal] load local bake definitions
#1 reading from stdin 1.17kB done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 428B 0.0s done
#2 DONE 0.0s

#3 [internal] load metadata for docker.io/library/node:24-alpine
#3 DONE 0.0s

#4 [internal] load .dockerignore
#4 transferring context: 97B done
#4 DONE 0.0s

#5 [1/7] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#5 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#5 DONE 0.0s

#6 [internal] load build context
#6 transferring context: 12.47kB 0.0s done
#6 DONE 0.0s

#7 [3/7] COPY package.json package-lock.json ./
#7 CACHED

#8 [2/7] WORKDIR /app
#8 CACHED

#9 [4/7] RUN npm ci
#9 CACHED

#10 [5/7] COPY index.html vite.config.js ./
#10 CACHED

#11 [6/7] COPY public ./public
#11 CACHED

#12 [7/7] COPY src ./src
#12 DONE 0.0s

#13 exporting to image
#13 exporting layers 0.1s done
#13 exporting manifest sha256:711e72bd4e3869cd5db314f7bfd57c36bfc2ced9e16990ff3953c449fc933206 0.0s done
#13 exporting config sha256:49d20c0c9e4f4ee7474d123290877853d2b330ea8916cd7df4fa6796fc31ad84 0.0s done
#13 exporting attestation manifest sha256:898d453b0ee4b77b596cd908d7c8b603497887d7b3f524c69ed484c4d29e3370 0.0s done
#13 exporting manifest list sha256:0db7f6880c0a348f8fb038efc6def9bda61fc249c30959e5a69ac84fba5167c0 0.0s done
#13 naming to docker.io/library/makamen-role-check-frontend:latest
#13 naming to docker.io/library/makamen-role-check-frontend:latest done
#13 unpacking to docker.io/library/makamen-role-check-frontend:latest 0.1s done
#13 DONE 0.4s

#14 resolving provenance for metadata file
#14 DONE 0.0s
 Image makamen-role-check-frontend Built

```
