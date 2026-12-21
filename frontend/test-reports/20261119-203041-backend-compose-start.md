# backend-compose-start

Build and launch the original PostgreSQL database and API after successfully downloading the Python base image; preserve existing volumes and configuration.

- Time (Asia/Tehran): 2026-11-19T20:30:41.322976+03:30
- Command: `docker compose --env-file .local/workshop-management-system/.env -f .local/workshop-management-system/docker-compose.yml up --build -d db backend`
- Result: PASS
- Exit code: 0

```text
 Image workshop-management-system-backend Building
#1 [internal] load local bake definitions
#1 reading from stdin 663B done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 270B 0.0s done
#2 DONE 0.0s

#3 [internal] load metadata for docker.io/library/python:3.12-slim
#3 DONE 0.0s

#4 [internal] load .dockerignore
#4 transferring context: 92B 0.0s done
#4 DONE 0.1s

#5 [internal] load build context
#5 transferring context: 119.47kB 0.2s done
#5 DONE 0.3s

#6 [1/5] FROM docker.io/library/python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b
#6 resolve docker.io/library/python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b 0.1s done
#6 extracting sha256:37fb86c2a767b88d500c6872195f88078f64765fe0d2f9cc375cc2efbd4c0a41
#6 extracting sha256:37fb86c2a767b88d500c6872195f88078f64765fe0d2f9cc375cc2efbd4c0a41 1.0s done
#6 DONE 1.2s

#6 [1/5] FROM docker.io/library/python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b
#6 extracting sha256:68bced9e0afa4479df17c3646e27c7c7e9ce9ba70c0e6c73b6826487b89037d9
#6 extracting sha256:68bced9e0afa4479df17c3646e27c7c7e9ce9ba70c0e6c73b6826487b89037d9 0.2s done
#6 DONE 1.4s

#6 [1/5] FROM docker.io/library/python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b
#6 extracting sha256:2dc99d2d0a39fce31e37615eb4c932e16dcc4c2b0ce9993714280081b5dbe085
#6 extracting sha256:2dc99d2d0a39fce31e37615eb4c932e16dcc4c2b0ce9993714280081b5dbe085 0.6s done
#6 extracting sha256:05e0eee5572e9c9f50408a2132590133b830a668a1cf2ff2b150f19c57707e2b
#6 extracting sha256:05e0eee5572e9c9f50408a2132590133b830a668a1cf2ff2b150f19c57707e2b 0.0s done
#6 DONE 2.1s

#7 [2/5] WORKDIR /app
#7 DONE 0.4s

#8 [3/5] COPY requirements.txt .
#8 DONE 0.1s

#9 [4/5] RUN pip install --no-cache-dir -r requirements.txt
#9 3.727 Collecting fastapi (from -r requirements.txt (line 1))
#9 4.443   Downloading fastapi-0.165.0-py3-none-any.whl.metadata (27 kB)
#9 5.843 Collecting sqlalchemy (from -r requirements.txt (line 3))
#9 6.045   Downloading sqlalchemy-2.1.9-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl.metadata (9.7 kB)
#9 6.306 Collecting alembic (from -r requirements.txt (line 5))
#9 6.481   Downloading alembic-1.20.1-py3-none-any.whl.metadata (7.3 kB)
#9 6.685 Collecting pydantic-settings (from -r requirements.txt (line 6))
#9 6.904   Downloading pydantic_settings-2.16.3-py3-none-any.whl.metadata (4.0 kB)
#9 7.155 Collecting python-dotenv (from -r requirements.txt (line 7))
#9 7.356   Downloading python_dotenv-1.2.4-py3-none-any.whl.metadata (29 kB)
#9 7.661 Collecting pyjwt (from -r requirements.txt (line 8))
#9 7.847   Downloading pyjwt-2.15.1-py3-none-any.whl.metadata (3.5 kB)
#9 8.169 Collecting bcrypt (from -r requirements.txt (line 9))
#9 8.355   Downloading bcrypt-5.0.0-cp39-abi3-manylinux_2_34_x86_64.whl.metadata (10 kB)
#9 8.607 Collecting uvicorn[standard] (from -r requirements.txt (line 2))
#9 8.796   Downloading uvicorn-0.54.0-py3-none-any.whl.metadata (6.6 kB)
#9 9.045 Collecting psycopg[binary] (from -r requirements.txt (line 4))
#9 9.238   Downloading psycopg-3.3.9-py3-none-any.whl.metadata (4.4 kB)
#9 9.527 Collecting starlette>=1.6.0 (from fastapi->-r requirements.txt (line 1))
#9 9.725   Downloading starlette-1.10.0-py3-none-any.whl.metadata (6.6 kB)
#9 9.949 Collecting anyio>=4.1.0 (from fastapi->-r requirements.txt (line 1))
#9 10.16   Downloading anyio-4.16.0-py3-none-any.whl.metadata (4.7 kB)
#9 10.65 Collecting pydantic>=2.9.0 (from fastapi->-r requirements.txt (line 1))
#9 10.84   Downloading pydantic-2.14.4-py3-none-any.whl.metadata (143 kB)
#9 11.36 Collecting typing-extensions>=4.8.0 (from fastapi->-r requirements.txt (line 1))
#9 11.59   Downloading typing_extensions-4.16.0-py3-none-any.whl.metadata (3.3 kB)
#9 11.77 Collecting typing-inspection>=0.4.2 (from fastapi->-r requirements.txt (line 1))
#9 11.96   Downloading typing_inspection-0.4.5-py3-none-any.whl.metadata (2.6 kB)
#9 12.17 Collecting annotated-doc>=0.0.2 (from fastapi->-r requirements.txt (line 1))
#9 12.35   Downloading annotated_doc-0.0.7-py3-none-any.whl.metadata (6.4 kB)
#9 12.61 Collecting opentelemetry-api>=1.44.0 (from fastapi->-r requirements.txt (line 1))
#9 12.79   Downloading opentelemetry_api-1.45.2-py3-none-any.whl.metadata (1.4 kB)
#9 13.04 Collecting click>=7.0 (from uvicorn[standard]->-r requirements.txt (line 2))
#9 13.22   Downloading click-8.5.1-py3-none-any.whl.metadata (2.6 kB)
#9 13.40 Collecting h11>=0.8 (from uvicorn[standard]->-r requirements.txt (line 2))
#9 13.60   Downloading h11-0.16.0-py3-none-any.whl.metadata (8.3 kB)
#9 13.93 Collecting httptools>=0.8.0 (from uvicorn[standard]->-r requirements.txt (line 2))
#9 14.10   Downloading httptools-0.9.0-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl.metadata (3.5 kB)
#9 14.40 Collecting pyyaml>=5.1 (from uvicorn[standard]->-r requirements.txt (line 2))
#9 14.58   Downloading pyyaml-6.0.3-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl.metadata (2.4 kB)
#9 14.88 Collecting uvloop>=0.15.1 (from uvicorn[standard]->-r requirements.txt (line 2))
#9 15.04   Downloading uvloop-0.23.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl.metadata (5.1 kB)
#9 15.45 Collecting watchfiles>=0.20 (from uvicorn[standard]->-r requirements.txt (line 2))
#9 15.62   Downloading watchfiles-1.3.0-cp310-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl.metadata (4.9 kB)
#9 16.11 Collecting websockets>=13.0 (from uvicorn[standard]->-r requirements.txt (line 2))
#9 16.29   Downloading websockets-17.4-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl.metadata (6.3 kB)
#9 16.87 Collecting psycopg-binary==3.3.9 (from psycopg[binary]->-r requirements.txt (line 4))
#9 17.05   Downloading psycopg_binary-3.3.9-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl.metadata (2.7 kB)
#9 17.31 Collecting Mako (from alembic->-r requirements.txt (line 5))
#9 17.49   Downloading mako-1.4.3-py3-none-any.whl.metadata (2.9 kB)
#9 17.74 Collecting idna>=2.8 (from anyio>=4.1.0->fastapi->-r requirements.txt (line 1))
#9 17.92   Downloading idna-3.20-py3-none-any.whl.metadata (7.2 kB)
#9 18.17 Collecting annotated-types>=0.6.0 (from pydantic>=2.9.0->fastapi->-r requirements.txt (line 1))
#9 18.36   Downloading annotated_types-0.8.0-py3-none-any.whl.metadata (15 kB)
#9 20.25 Collecting pydantic-core==2.50.5 (from pydantic>=2.9.0->fastapi->-r requirements.txt (line 1))
#9 20.44   Downloading pydantic_core-2.50.5-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl.metadata (6.6 kB)
#9 20.85 Collecting MarkupSafe>=2.0 (from Mako->alembic->-r requirements.txt (line 5))
#9 21.06   Downloading markupsafe-3.0.4-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl.metadata (2.7 kB)
#9 21.28 Downloading fastapi-0.165.0-py3-none-any.whl (159 kB)
#9 21.60 Downloading sqlalchemy-2.1.9-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl (4.7 MB)
#9 23.75    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 4.7/4.7 MB 2.2 MB/s eta 0:00:00
#9 23.92 Downloading psycopg_binary-3.3.9-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl (3.9 MB)
#9 25.89    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 3.9/3.9 MB 2.1 MB/s eta 0:00:00
#9 26.07 Downloading alembic-1.20.1-py3-none-any.whl (270 kB)
#9 26.40 Downloading pydantic_settings-2.16.3-py3-none-any.whl (82 kB)
#9 26.66 Downloading python_dotenv-1.2.4-py3-none-any.whl (23 kB)
#9 26.84 Downloading pyjwt-2.15.1-py3-none-any.whl (33 kB)
#9 27.08 Downloading bcrypt-5.0.0-cp39-abi3-manylinux_2_34_x86_64.whl (278 kB)
#9 27.45 Downloading annotated_doc-0.0.7-py3-none-any.whl (5.3 kB)
#9 27.70 Downloading anyio-4.16.0-py3-none-any.whl (134 kB)
#9 27.96 Downloading click-8.5.1-py3-none-any.whl (126 kB)
#9 28.20 Downloading h11-0.16.0-py3-none-any.whl (37 kB)
#9 28.41 Downloading httptools-0.9.0-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl (552 kB)
#9 28.79    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 552.8/552.8 kB 2.3 MB/s eta 0:00:00
#9 28.98 Downloading opentelemetry_api-1.45.2-py3-none-any.whl (60 kB)
#9 29.25 Downloading pydantic-2.14.4-py3-none-any.whl (494 kB)
#9 29.76 Downloading pydantic_core-2.50.5-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl (2.3 MB)
#9 31.25    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 2.3/2.3 MB 1.6 MB/s eta 0:00:00
#9 31.44 Downloading pyyaml-6.0.3-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl (807 kB)
#9 32.04    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 807.9/807.9 kB 1.3 MB/s eta 0:00:00
#9 32.22 Downloading starlette-1.10.0-py3-none-any.whl (80 kB)
#9 32.45 Downloading typing_extensions-4.16.0-py3-none-any.whl (45 kB)
#9 32.68 Downloading typing_inspection-0.4.5-py3-none-any.whl (14 kB)
#9 32.86 Downloading uvloop-0.23.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl (4.5 MB)
#9 35.47    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 4.5/4.5 MB 1.8 MB/s eta 0:00:00
#9 35.65 Downloading watchfiles-1.3.0-cp310-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl (458 kB)
#9 36.13 Downloading websockets-17.4-cp312-cp312-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl (226 kB)
#9 36.44 Downloading mako-1.4.3-py3-none-any.whl (80 kB)
#9 36.70 Downloading psycopg-3.3.9-py3-none-any.whl (219 kB)
#9 37.05 Downloading uvicorn-0.54.0-py3-none-any.whl (87 kB)
#9 37.32 Downloading annotated_types-0.8.0-py3-none-any.whl (13 kB)
#9 37.55 Downloading idna-3.20-py3-none-any.whl (69 kB)
#9 37.78 Downloading markupsafe-3.0.4-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl (22 kB)
#9 37.95 Installing collected packages: websockets, uvloop, typing-extensions, pyyaml, python-dotenv, pyjwt, psycopg-binary, MarkupSafe, idna, httptools, h11, click, bcrypt, annotated-types, annotated-doc, uvicorn, typing-inspection, sqlalchemy, pydantic-core, psycopg, opentelemetry-api, Mako, anyio, watchfiles, starlette, pydantic, alembic, pydantic-settings, fastapi
#9 42.92 Successfully installed Mako-1.4.3 MarkupSafe-3.0.4 alembic-1.20.1 annotated-doc-0.0.7 annotated-types-0.8.0 anyio-4.16.0 bcrypt-5.0.0 click-8.5.1 fastapi-0.165.0 h11-0.16.0 httptools-0.9.0 idna-3.20 opentelemetry-api-1.45.2 psycopg-3.3.9 psycopg-binary-3.3.9 pydantic-2.14.4 pydantic-core-2.50.5 pydantic-settings-2.16.3 pyjwt-2.15.1 python-dotenv-1.2.4 pyyaml-6.0.3 sqlalchemy-2.1.9 starlette-1.10.0 typing-extensions-4.16.0 typing-inspection-0.4.5 uvicorn-0.54.0 uvloop-0.23.0 watchfiles-1.3.0 websockets-17.4
#9 42.92 WARNING: Running pip as the 'root' user can result in broken permissions and conflicting behaviour with the system package manager, possibly rendering your system unusable. It is recommended to use a virtual environment instead: https://pip.pypa.io/warnings/venv. Use the --root-user-action option if you know what you are doing and want to suppress this warning.
#9 43.70
#9 43.70 [notice] A new release of pip is available: 25.0.1 -> 26.3
#9 43.70 [notice] To update, run: pip install --upgrade pip
#9 DONE 44.2s

#10 [5/5] COPY . .
#10 DONE 0.1s

#11 exporting to image
#11 exporting layers
#11 exporting layers 6.2s done
#11 exporting manifest sha256:86631e085e14ce63b5c0a544a90aec2486f5631bde0fd28b0b59a4432e31d423 0.0s done
#11 exporting config sha256:14a57ed25ba9ed515e62630a3ec40fa9beb131898000f322c8cbcf371e1c3ac1 0.0s done
#11 exporting attestation manifest sha256:8035533ded60cbcf016772d753af89e813557844684cac3ba122c54e9da50064 0.0s done
#11 exporting manifest list sha256:4152e050c258d5e79d72e2da432447ccccf03579edcf8cb6a9129d4c0e3c42f3 0.0s done
#11 naming to docker.io/library/workshop-management-system-backend:latest
#11 naming to docker.io/library/workshop-management-system-backend:latest done
#11 unpacking to docker.io/library/workshop-management-system-backend:latest
#11 unpacking to docker.io/library/workshop-management-system-backend:latest 1.2s done
#11 DONE 7.6s

#12 resolving provenance for metadata file
#12 DONE 0.0s
 Image workshop-management-system-backend Built
 Network workshop-management-system_default Creating
 Volume workshop-management-system_postgres_data Creating
 Network workshop-management-system_default Creating
 Volume workshop-management-system_postgres_data Creating
 Volume workshop-management-system_postgres_data Created
 Volume workshop-management-system_postgres_data Created
 Network workshop-management-system_default Created
 Network workshop-management-system_default Created
 Container workshop_db Creating
 Container workshop_db Created
 Container workshop_backend Creating
 Container workshop_backend Created
 Container workshop_db Starting
 Container workshop_db Started
 Container workshop_db Waiting
 Container workshop_db Healthy
 Container workshop_backend Starting
 Container workshop_backend Started

```
