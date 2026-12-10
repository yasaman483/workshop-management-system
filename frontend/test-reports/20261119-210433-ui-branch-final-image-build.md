# ui-branch-final-image-build

Rebuild the handoff with tracked application assets only; unrelated new images in the source workspace are left outside this transfer.

- Time (Asia/Tehran): 2026-11-19T21:04:33.833728+03:30
- Command: `docker compose --env-file ../.env -f ../docker-compose.yml -p makamen-ui-check build frontend`
- Result: PASS
- Exit code: 0

```text
 Image makamen-ui-check-frontend Building
#1 [internal] load local bake definitions
#1 reading from stdin 1.16kB done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 428B done
#2 DONE 0.0s

#3 [internal] load metadata for docker.io/library/node:24-alpine
#3 DONE 0.1s

#4 [internal] load .dockerignore
#4 transferring context: 97B 0.0s done
#4 DONE 0.0s

#5 [1/7] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#5 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#5 DONE 0.0s

#6 [internal] load build context
#6 transferring context: 5.34kB 0.0s done
#6 DONE 0.0s

#7 [2/7] WORKDIR /app
#7 CACHED

#8 [3/7] COPY package.json package-lock.json ./
#8 CACHED

#9 [4/7] RUN npm ci
#9 CACHED

#10 [5/7] COPY index.html vite.config.js ./
#10 CACHED

#11 [6/7] COPY public ./public
#11 DONE 0.0s

#12 [7/7] COPY src ./src
#12 DONE 0.0s

#13 exporting to image
#13 exporting layers 0.1s done
#13 exporting manifest sha256:f42bcb535c5731f0ffece34e5bcd744ab456bad2fbbf4a81eb6c69ab89213636 0.0s done
#13 exporting config sha256:1043a76702a383e23bbacb35f934d49caedb4db9fd782d75429b9a212af601e6 0.0s done
#13 exporting attestation manifest sha256:7be43d114ae3368aea81944664f68710f8191b6f89047db0fe958d7fccd0cd3a 0.0s done
#13 exporting manifest list sha256:b62b94b18c5e81ced74d46f645f1f6ba4c34de26e0018af0aba97614353b207c done
#13 naming to docker.io/library/makamen-ui-check-frontend:latest done
#13 unpacking to docker.io/library/makamen-ui-check-frontend:latest 0.0s done
#13 DONE 0.3s

#14 resolving provenance for metadata file
#14 DONE 0.0s
 Image makamen-ui-check-frontend Built

```
