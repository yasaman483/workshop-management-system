# react-compose-build

Build React with Vite and start the local preview using the existing Node image; Nginx download was denied by the registry in the previous attempt.

- Time (Asia/Tehran): 2026-11-19T19:43:12.948698+03:30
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
#4 transferring context:
#4 transferring context: 98B done
#4 DONE 0.0s

#5 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#5 resolve docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5 0.0s done
#5 DONE 0.2s

#6 [internal] load build context
#6 transferring context: 2.61MB 0.2s done
#6 DONE 0.3s

#5 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#5 extracting sha256:881fc932939efef04ca120ad44bbd2c0917851eb247aa4995428afb1e80ede17 0.1s done
#5 extracting sha256:86781d25d3989ead8f09c45716da0159c1dd0be2c753a51f15b6c60f4b9a97db
#5 extracting sha256:86781d25d3989ead8f09c45716da0159c1dd0be2c753a51f15b6c60f4b9a97db 1.6s done
#5 DONE 1.9s

#5 [1/8] FROM docker.io/library/node:24-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
#5 extracting sha256:7eb569707982863466c2b0bcfddda86fb4842fccfaec088d1354f6a29e2856bb 0.1s done
#5 extracting sha256:7bb632bc9bd793a348866a7dd7920cf89dfc87205c6d38cda182ea6d8065b8e5 0.0s done
#5 DONE 2.0s

#7 [2/8] WORKDIR /app
#7 DONE 0.2s

#8 [3/8] COPY package.json package-lock.json ./
#8 DONE 0.1s

#9 [4/8] RUN npm ci
#9 6.385
#9 6.385 added 16 packages, and audited 17 packages in 6s
#9 6.385
#9 6.385 5 packages are looking for funding
#9 6.385   run `npm fund` for details
#9 6.391
#9 6.391 found 0 vulnerabilities
#9 6.395 npm warn install-scripts 1 package has install scripts not yet covered by allowScripts:
#9 6.395 npm warn install-scripts   esbuild@0.28.2 (postinstall: node install.js)
#9 6.395 npm warn install-scripts
#9 6.395 npm warn install-scripts Run `npm install-scripts ls` to review, or `npm install-scripts approve <pkg>` to allow.
#9 6.398 npm notice
#9 6.398 npm notice New major version of npm available! 11.19.1 -> 12.2.3
#9 6.398 npm notice Changelog: https://github.com/npm/cli/releases/tag/v12.2.3
#9 6.398 npm notice To update run: npm install -g npm@12.2.3
#9 6.398 npm notice
#9 DONE 6.5s

#10 [5/8] COPY index.html vite.config.js ./
#10 DONE 0.1s

#11 [6/8] COPY public ./public
#11 DONE 0.1s

#12 [7/8] COPY src ./src
#12 DONE 0.1s

#13 [8/8] RUN npm run build
#13 0.556
#13 0.556 > makamen-frontend@1.0.0 build
#13 0.556 > vite build
#13 0.556
#13 0.928 vite v7.3.8 building client environment for production...
#13 1.033 transforming...
#13 2.374 ✓ 29 modules transformed.
#13 2.602 rendering chunks...
#13 2.619 computing gzip size...
#13 2.645 dist/index.html                   0.66 kB │ gzip:  0.42 kB
#13 2.645 dist/assets/index-2IjqZZuV.css    2.70 kB │ gzip:  1.12 kB
#13 2.645 dist/assets/index-BAKY7G7F.js   222.59 kB │ gzip: 69.34 kB
#13 2.646 ✓ built in 1.67s
#13 DONE 2.7s

#14 exporting to image
#14 exporting layers
#14 exporting layers 2.3s done
#14 exporting manifest sha256:17a3300ccb13b68c41b6bdac9d87d96715b62d52a61d9531fe02816a0e9146a6 0.0s done
#14 exporting config sha256:867d90a737d6286d4f3506871cc05f94fb9673055a81812f27ffd85a9ead2c59 0.0s done
#14 exporting attestation manifest sha256:66a1254a71df8e8c0319579f750737f5f8b21a23e05fe282774b3a138d159a04 0.0s done
#14 exporting manifest list sha256:e26e1663f1bdf2ed3f30ce7cfb808bea45ddd5094a3a9120f2a1439abddf60f6 0.0s done
#14 naming to docker.io/library/frontend-frontend:latest
#14 naming to docker.io/library/frontend-frontend:latest done
#14 unpacking to docker.io/library/frontend-frontend:latest
#14 unpacking to docker.io/library/frontend-frontend:latest 0.7s done
#14 DONE 3.2s

#15 resolving provenance for metadata file
#15 DONE 0.0s
 Image frontend-frontend Built
 Network frontend_default Creating
 Network frontend_default Creating
 Network frontend_default Created
 Network frontend_default Created
 Container frontend-frontend-1 Creating
 Container frontend-frontend-1 Created
 Container frontend-frontend-1 Starting
 Container frontend-frontend-1 Started

```
