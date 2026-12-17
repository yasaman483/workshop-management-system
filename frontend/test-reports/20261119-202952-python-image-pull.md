# python-image-pull

Reproduce the reported Docker Hub Python image download problem; host HTTP token check returned 200 but Docker may use a different network path.

- Time (Asia/Tehran): 2026-11-19T20:29:52.421394+03:30
- Command: `docker pull python:3.12-slim`
- Result: PASS
- Exit code: 0

```text
3.12-slim: Pulling from library/python
05e0eee5572e: Pulling fs layer
2dc99d2d0a39: Pulling fs layer
68bced9e0afa: Pulling fs layer
37fb86c2a767: Pulling fs layer
e0a5f9afcd02: Download complete
f26199dfe4a6: Download complete
05e0eee5572e: Download complete
68bced9e0afa: Download complete
37fb86c2a767: Download complete
37fb86c2a767: Pull complete
68bced9e0afa: Pull complete
2dc99d2d0a39: Download complete
05e0eee5572e: Pull complete
2dc99d2d0a39: Pull complete
Digest: sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b
Status: Downloaded newer image for python:3.12-slim
docker.io/library/python:3.12-slim

```
