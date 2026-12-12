# Module 1.10 — Docker & Containers

> Phase 1 · Foundations | Level: Beginner → Advanced | Est. time: 14 hours

## Why this matters for an FDE

Containers are how modern AWS workloads are packaged and shipped: ECS and Fargate, EKS, App Runner, Lambda container images, SageMaker custom containers, and CodeBuild all run Docker-compatible images. When you build a GenAI service for a customer, the container image **is** the deliverable that moves from your laptop to their CI pipeline to production. A good image is small, secure, reproducible and starts fast; a bad one is 3 GB, runs as root, contains secrets, and fails the customer's security scan on the day of go-live. FDEs are also often the person who debugs "it works on my machine but not in ECS" — which is usually a container problem.

## Learning objectives

- [ ] Explain containers vs virtual machines, images vs containers, and the role of registries
- [ ] Use the Docker CLI to build, run, inspect, and clean up
- [ ] Understand image layers and the build cache, and order Dockerfile instructions for speed
- [ ] Write production Dockerfiles: slim bases, multi-stage builds, non-root users, health checks
- [ ] Use Docker Compose for local multi-service development (API + PostgreSQL + Redis)
- [ ] Use Docker networking and volumes correctly
- [ ] Debug failing containers systematically
- [ ] Scan images for vulnerabilities, generate SBOMs, and apply container security best practices
- [ ] Build multi-architecture images and push them to Amazon ECR

---

## Part 1 — Basics

### 1.1 What a container is

**Analogy:** shipping containers. Before them, every ship loaded goods differently. A standard box made it possible to move anything with the same cranes, trucks and ships. A software container is a standard box for your app **plus everything it needs** (Python version, libraries, system packages, config defaults). It runs the same on your laptop, in CI, and on ECS.

Technically, a container is a **normal Linux process** isolated with kernel features:

- **Namespaces** — what it can *see* (its own process list, network, filesystem, hostname).
- **cgroups** — what it can *use* (CPU, memory limits).
- **Union filesystem** — a layered, read-only image plus a thin writable layer.

| | Virtual machine | Container |
|---|-----------------|-----------|
| Isolation | Full guest OS with its own kernel (hypervisor) | Shares the host kernel |
| Size | GBs | MBs to hundreds of MBs |
| Start time | Minutes | Milliseconds to seconds |
| Density | Tens per host | Hundreds per host |
| Security boundary | Strong | Good, but weaker (shared kernel) — Fargate/Lambda add microVM isolation (Firecracker) |

### 1.2 Key terms

| Term | Meaning |
|------|---------|
| **Image** | Read-only template (layers + metadata). Like a class. |
| **Container** | A running (or stopped) instance of an image. Like an object. |
| **Dockerfile** | Recipe to build an image |
| **Registry** | Server that stores images (Docker Hub, Amazon ECR, GHCR) |
| **Tag** | Human label for an image version: `ticket-api:1.4.0` |
| **Digest** | Immutable content hash: `ticket-api@sha256:3f1c...` |
| **Docker Engine** | Daemon that builds and runs containers |
| **BuildKit** | Modern build engine (default in current Docker) |

Image name format: `[registry/][namespace/]repository[:tag|@digest]`, e.g. `123456789012.dkr.ecr.ap-south-1.amazonaws.com/ticket-api:1.4.0`.

### 1.3 Install and first run

Install Docker Desktop (Windows/macOS, uses WSL2 on Windows) or Docker Engine (Linux).

```bash
docker version
docker run --rm hello-world
docker run --rm -it python:3.12-slim python -c "import sys; print(sys.version)"
```

Output (version may differ):

```
3.12.4 (main, ...) [GCC 12.2.0]
```

### 1.4 Everyday CLI

```bash
# Run a container in the background, map host port 8080 -> container port 80
docker run -d --name web -p 8080:80 nginx:1.27-alpine
curl -s localhost:8080 | head -4

docker ps                         # running containers
docker ps -a                      # include stopped
docker logs -f web                # follow logs
docker exec -it web sh            # open a shell inside (alpine has sh, not bash)
docker stop web                   # SIGTERM, then SIGKILL after 10 s
docker start web
docker rm -f web                  # remove (force stops first)

docker images                     # local images
docker pull postgres:16
docker rmi nginx:1.27-alpine
docker system df                  # disk usage by images, containers, volumes, build cache
docker system prune               # remove stopped containers, dangling images, unused networks
```

Useful `docker run` flags:

| Flag | Purpose |
|------|---------|
| `--rm` | Delete container when it exits |
| `-d` | Detached (background) |
| `-it` | Interactive terminal |
| `-p 8000:8000` | Publish port `host:container` |
| `-e KEY=value` / `--env-file .env` | Environment variables |
| `-v name:/path` / `-v $(pwd):/app` | Volume / bind mount |
| `--name api` | Friendly name |
| `--memory 512m --cpus 1` | Resource limits |
| `--read-only` | Read-only root filesystem |
| `--user 10001` | Run as a specific UID |
| `--network mynet` | Attach to a network |
| `--restart unless-stopped` | Restart policy |

### 1.5 Your first Dockerfile

```python
# app.py
from fastapi import FastAPI

app = FastAPI()

@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
```

```text
# requirements.txt
fastapi==0.115.0
uvicorn[standard]==0.30.6
```

```dockerfile
# Dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
docker build -t hello-api:0.1 .
docker run --rm -p 8000:8000 hello-api:0.1
curl localhost:8000/healthz      # {"status":"ok"}
```

Why `--host 0.0.0.0`? Inside the container, `127.0.0.1` means "only this container". Port publishing forwards traffic to the container's network interface, so the app must listen on all interfaces.

### 1.6 Dockerfile instructions

| Instruction | Purpose | Note |
|-------------|---------|------|
| `FROM` | Base image | Pin a version; consider pinning the digest |
| `WORKDIR` | Set and create working directory | Prefer over `cd` in `RUN` |
| `COPY` | Copy files from build context | Prefer over `ADD` |
| `ADD` | Copy + auto-extract tar + URLs | Use only for tar extraction |
| `RUN` | Execute at build time, creates a layer | Combine related commands |
| `ENV` | Environment variable (build + runtime) | Never for secrets |
| `ARG` | Build-time variable | Not available at runtime (unless copied to ENV) |
| `EXPOSE` | Documentation of the port | Does not publish it |
| `USER` | Run as this user | Use a non-root user |
| `CMD` | Default command (overridable) | Use exec (JSON array) form |
| `ENTRYPOINT` | Fixed executable; `CMD` becomes its args | Good for CLI-style images |
| `HEALTHCHECK` | Docker-level health probe | ECS uses its own health check config |
| `LABEL` | Metadata (version, source repo) | OCI labels |

**Exec form vs shell form:**

```dockerfile
CMD ["uvicorn", "app:app", "--host", "0.0.0.0"]   # exec form: uvicorn is PID 1, receives SIGTERM
CMD uvicorn app:app --host 0.0.0.0                 # shell form: /bin/sh is PID 1; signals may not reach uvicorn
```

Always use exec form so graceful shutdown works when ECS stops a task.

---

## Part 2 — Intermediate

### 2.1 Layers and the build cache

Each `RUN`, `COPY` and `ADD` creates a **layer** — a filesystem diff stacked on the previous one. Layers are cached and shared between images.

**Analogy:** a stack of transparent sheets. Change sheet 3 and you must redraw sheets 3, 4, 5...; sheets 1 and 2 are reused.

Rule: the cache for a step is invalid if that step **or any step before it** changed. So put things that change **rarely first** and things that change **often last**.

```dockerfile
# BAD: any code change re-installs all dependencies (slow builds)
COPY . .
RUN pip install -r requirements.txt

# GOOD: dependencies cached until requirements.txt changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
```

Inspect layers:

```bash
docker history hello-api:0.1
docker image inspect hello-api:0.1 --format '{{.Size}}'
```

**Deleting a file in a later layer does not shrink the image** — it still exists in the earlier layer. Clean up in the **same** `RUN`:

```dockerfile
RUN apt-get update \
 && apt-get install -y --no-install-recommends libpq5 \
 && rm -rf /var/lib/apt/lists/*
```

### 2.2 .dockerignore

The **build context** (the folder you pass to `docker build`) is sent to the builder. Exclude junk and secrets:

```gitignore
.git
.venv
__pycache__
*.pyc
.pytest_cache
.mypy_cache
.env
*.pem
tests/
docs/
data/
*.ipynb
Dockerfile*
docker-compose*.yml
```

Without it, `COPY . .` can copy your `.env` with real keys into the image — anyone who pulls the image can read it.

### 2.3 Choosing a base image

| Base | Size (approx.) | Pros | Cons |
|------|----------------|------|------|
| `python:3.12` | ~1 GB | Everything included, easy compiling | Big, more CVEs |
| `python:3.12-slim` (Debian) | ~130 MB | Good default, glibc, wheels work | Needs build tools for some packages |
| `python:3.12-alpine` | ~50 MB | Tiny | musl libc: many wheels must compile, slower builds, subtle bugs — usually **avoid for Python** |
| Distroless (`gcr.io/distroless/python3`) | ~50–60 MB | No shell or package manager → small attack surface | Harder to debug; Python version tied to the image |
| `public.ecr.aws/lambda/python:3.12` | ~600 MB | Required runtime interface for Lambda | Lambda-specific |
| Amazon Linux 2023 (`public.ecr.aws/amazonlinux/amazonlinux:2023`) | ~150 MB | AWS-supported, matches EC2 | Install Python yourself |

FDE default for Python services: **`python:3.12-slim`** in a multi-stage build. Pin the exact version (`3.12.4-slim-bookworm`) or digest for reproducibility, and update regularly.

### 2.4 Multi-stage builds

A multi-stage build uses one stage with compilers and build tools to **build**, and a clean small stage to **run**. Only the needed files are copied across.

**Analogy:** a restaurant kitchen (build stage) is messy with tools; the plate served to the customer (runtime stage) has only the food.

Production Dockerfile for the FastAPI service from Module 1.5, using `uv`:

```dockerfile
# syntax=docker/dockerfile:1.7
ARG PYTHON_VERSION=3.12

############################
# Stage 1: build dependencies
############################
FROM python:${PYTHON_VERSION}-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

COPY --from=ghcr.io/astral-sh/uv:0.4 /uv /usr/local/bin/uv

WORKDIR /app
# 1) dependencies only (cached unless lock file changes)
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-dev --no-install-project

# 2) project source
COPY pyproject.toml uv.lock ./
COPY app ./app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

############################
# Stage 2: runtime
############################
FROM python:${PYTHON_VERSION}-slim AS runtime

LABEL org.opencontainers.image.title="ticket-api" \
      org.opencontainers.image.source="https://github.com/acme/ticket-api"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home app

WORKDIR /app
COPY --from=builder --chown=app:app /app /app

USER 10001
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2).status == 200 else 1)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
```

What each choice buys you:

| Choice | Benefit |
|--------|---------|
| Separate dependency step | Code edits rebuild in seconds |
| `--mount=type=cache` | Package downloads cached across builds (BuildKit) |
| `uv sync --frozen` | Exactly the locked versions — reproducible |
| `--no-dev` | No pytest/ruff in production image |
| Runtime stage without uv/compilers | Smaller, fewer CVEs |
| Numeric non-root `USER 10001` | Works with Kubernetes `runAsNonRoot`; limits damage |
| `PYTHONUNBUFFERED=1` | Logs appear immediately in CloudWatch |
| Exec-form `CMD` | Graceful SIGTERM handling |

If you use `pip` instead of `uv`, the same idea: build a venv (or wheels) in stage 1, copy `/opt/venv` to stage 2 (see Module 1.5).

**Packages needing system libraries** (e.g. `psycopg` needs `libpq`): install `-dev` packages and `build-essential` in the builder stage only; install the runtime library (`libpq5`) in the runtime stage.

### 2.5 Volumes and bind mounts

The container's writable layer **disappears when the container is removed**. For data that must survive, use storage outside the container.

| Type | Syntax | Managed by | Use for |
|------|--------|------------|---------|
| Named volume | `-v pgdata:/var/lib/postgresql/data` | Docker | Databases in local dev, persistent data |
| Bind mount | `-v "$(pwd)/app:/app/app"` | You (host path) | Live code reload in development |
| tmpfs | `--tmpfs /tmp:size=64m` | Memory | Scratch space with `--read-only` root FS |

```bash
docker volume create pgdata
docker run -d --name pg -e POSTGRES_PASSWORD=secret -v pgdata:/var/lib/postgresql/data -p 5432:5432 postgres:16
docker rm -f pg && docker run -d --name pg -e POSTGRES_PASSWORD=secret -v pgdata:/var/lib/postgresql/data postgres:16
# data is still there
docker volume ls
docker volume inspect pgdata
```

In ECS/Fargate, containers are ephemeral: use S3, EFS, RDS or DynamoDB for state — never the container filesystem.

### 2.6 Networking

| Network driver | Behaviour |
|----------------|-----------|
| `bridge` (default) | Private network on the host; publish ports with `-p` |
| User-defined bridge | Like bridge **plus DNS by container name** — use this |
| `host` | Shares the host's network stack (Linux only); no port mapping |
| `none` | No network |

```bash
docker network create appnet
docker run -d --name redis --network appnet redis:7-alpine
docker run --rm --network appnet redis:7-alpine redis-cli -h redis ping   # PONG — name resolves via Docker DNS
```

Common confusion:

- Inside a container, `localhost` is **the container itself**, not your laptop and not other containers. Use the service/container name (`redis`, `db`).
- To reach a service on your laptop from a container (Docker Desktop): `host.docker.internal`.
- `-p 8000:8000` publishes on all host interfaces. For local-only: `-p 127.0.0.1:8000:8000`.
- In ECS with `awsvpc` mode, each task gets its own ENI and IP; containers in the same task talk over `localhost`.

### 2.7 Docker Compose for local development

Compose describes multiple containers in one YAML file and starts them together.

```yaml
# compose.yaml
services:
  api:
    build:
      context: .
      target: runtime
    ports:
      - "8000:8000"
    environment:
      APP_DATABASE_URL: postgresql+asyncpg://tickets:secret@db:5432/tickets
      APP_REDIS_URL: redis://redis:6379/0
      APP_LLM_PROVIDER: fake
      APP_AUTO_CREATE_TABLES: "false"
    depends_on:
      migrate:
        condition: service_completed_successfully
      redis:
        condition: service_healthy
    develop:
      watch:                                  # `docker compose watch` live-syncs code
        - action: sync+restart
          path: ./app
          target: /app/app

  migrate:
    build:
      context: .
      target: runtime
    command: ["alembic", "upgrade", "head"]
    environment:
      APP_DATABASE_URL: postgresql+asyncpg://tickets:secret@db:5432/tickets
    depends_on:
      db:
        condition: service_healthy

  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: tickets
      POSTGRES_PASSWORD: secret
      POSTGRES_DB: tickets
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U tickets -d tickets"]
      interval: 5s
      timeout: 3s
      retries: 10
    ports:
      - "127.0.0.1:5432:5432"

  redis:
    image: redis:7-alpine
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 10

volumes:
  pgdata:
```

```bash
docker compose up -d --build         # build and start everything
docker compose ps                    # status and health
docker compose logs -f api           # logs of one service
docker compose exec db psql -U tickets -d tickets
docker compose watch                 # live reload while coding
docker compose down                  # stop and remove containers (keeps volumes)
docker compose down -v               # also delete volumes (fresh database)
```

Compose creates a network for the project automatically; services reach each other by name (`db`, `redis`). Compose is for **local development and CI tests**. In production on AWS, the equivalent is an ECS task definition/service (or Kubernetes manifests).

(The `migrate` service assumes Alembic is set up as in Module 1.5, Lab 5.)

---

## Part 3 — Advanced / Production

### 3.1 Debugging containers

**Systematic approach:**

```bash
# 1. Did it start? What exit code?
docker ps -a --filter name=api
docker inspect api --format '{{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}} err={{.State.Error}}'

# 2. What did it say?
docker logs --tail 100 api

# 3. What is its config? (env, command, mounts, network, health)
docker inspect api | jq '.[0] | {Cmd: .Config.Cmd, Env: .Config.Env, User: .Config.User, Mounts, Health: .State.Health}'

# 4. Get inside
docker exec -it api sh
#    no shell (distroless)? start a debug container sharing its namespaces:
docker run --rm -it --pid=container:api --network=container:api nicolaka/netshoot
#    or with newer Docker Desktop: docker debug api

# 5. Run the image interactively with a different command
docker run --rm -it --entrypoint sh ticket-api:1.4.0

# 6. Resource usage
docker stats --no-stream
```

**Exit codes you will see:**

| Exit code | Meaning | Typical cause |
|-----------|---------|---------------|
| 0 | Clean exit | Command finished (maybe your CMD is not a long-running server) |
| 1 | Application error | Exception at startup — read logs (missing env var, import error) |
| 125 | Docker could not run the container | Bad flag |
| 126 | Command not executable | Permissions, wrong file |
| 127 | Command not found | Typo, PATH, venv not on PATH |
| 137 | SIGKILL (128+9) | **OOM killed** or forced stop after timeout |
| 139 | SIGSEGV | Native library crash (often architecture mismatch) |
| 143 | SIGTERM (128+15) | Normal stop request |

**Classic "works locally, fails in ECS" causes:**

| Symptom | Cause | Fix |
|---------|-----------|-----|
| `exec format error` | Image built for `arm64` (Apple Silicon) running on `x86_64` (or the reverse) | `docker buildx build --platform linux/amd64` or multi-arch; or run on Graviton |
| Health check failing, task restarts | App listens on `127.0.0.1`, wrong port, or slow startup | `--host 0.0.0.0`, correct port, increase start period/grace period |
| `Permission denied` writing files | Non-root user, directory owned by root | `--chown` on COPY, write to `/tmp` or a volume |
| Missing credentials | Relied on `~/.aws` locally | ECS task role; never bake credentials |
| Exit 137 | Memory limit too low (pandas, PDFs, models) | Raise task memory, stream data, profile memory |
| Can't pull image | Private subnet without NAT/VPC endpoints, or missing ECR permissions | ECR VPC endpoints (`ecr.api`, `ecr.dkr`, S3 gateway) + execution role permissions |
| Timezone / locale issues | Slim images have minimal locales | Use UTC everywhere; set `LANG=C.UTF-8` |

### 3.2 Image size and startup time

Measure first:

```bash
docker images ticket-api
docker history --no-trunc ticket-api:1.4.0 | head -20
# deeper analysis of what each layer adds:
dive ticket-api:1.4.0        # https://github.com/wagoodman/dive
```

Techniques:

- Multi-stage builds; no build tools in runtime.
- `--no-install-recommends`, clean apt lists in the same layer.
- `pip --no-cache-dir` / uv without cache in the final image.
- Exclude tests, docs, notebooks via `.dockerignore`.
- Do not bake large ML models into the image unless needed — download from S3 at start (or use EFS / SageMaker). Large images slow every deploy and scale-out.
- For Lambda container images, smaller images and fewer imports reduce cold start.

Typical result: a naive `python:3.12` + `COPY . .` image at **1.4 GB** becomes **~180 MB** with slim + multi-stage.

### 3.3 Security best practices

| Practice | How |
|----------|-----|
| Minimal base | `-slim` or distroless; fewer packages = fewer CVEs |
| Pin versions | Base image tag + digest; locked dependencies |
| Non-root user | `USER 10001` |
| No secrets in images | No `ENV API_KEY=...`, no copied `.env`; use Secrets Manager/SSM injected by ECS at runtime |
| Build secrets | `RUN --mount=type=secret,id=pip_token ...` (not stored in layers) |
| Read-only root filesystem | `--read-only` + `tmpfs` for `/tmp`; ECS `readonlyRootFilesystem: true` |
| Drop capabilities | `--cap-drop ALL`; no `--privileged` |
| Resource limits | `--memory`, `--cpus` (task size in ECS) |
| Scan images | Trivy / Docker Scout / Amazon ECR enhanced scanning (Inspector) |
| SBOM and signing | Generate SBOM (`syft`, `docker buildx --sbom`), sign images (`cosign`, AWS Signer) |
| Rebuild regularly | Weekly rebuilds pick up base-image security patches |
| Immutable tags | ECR tag immutability; deploy by digest or SHA tag |

**Build-time secret example** (private package index):

```dockerfile
# syntax=docker/dockerfile:1.7
FROM python:3.12-slim
RUN --mount=type=secret,id=pip_index_url \
    pip install --no-cache-dir --index-url "$(cat /run/secrets/pip_index_url)" acme-internal-lib
```

```bash
docker build --secret id=pip_index_url,env=PIP_INDEX_URL -t app .
```

**Vulnerability scanning:**

```bash
# Trivy (open source)
trivy image --severity HIGH,CRITICAL --ignore-unfixed ticket-api:1.4.0
trivy image --exit-code 1 --severity CRITICAL ticket-api:1.4.0   # fail CI on critical

# Docker Scout
docker scout cves ticket-api:1.4.0
docker scout recommendations ticket-api:1.4.0   # suggests better base images

# SBOM
docker buildx build --sbom=true --provenance=true -t ticket-api:1.4.0 .
```

Example (abridged) Trivy output:

```
ticket-api:1.4.0 (debian 12.6)
Total: 2 (HIGH: 2, CRITICAL: 0)
┌──────────┬────────────────┬──────────┬───────────────────┬───────────────┐
│ Library  │ Vulnerability  │ Severity │ Installed Version │ Fixed Version │
├──────────┼────────────────┼──────────┼───────────────────┼───────────────┤
│ libssl3  │ CVE-2024-XXXXX │ HIGH     │ 3.0.13-1~deb12u1  │ 3.0.14-1~deb12u1 │
...
```

Triage: fix what has a fix (rebuild with an updated base, bump packages); document accepted risks for unfixed, non-exploitable findings; never ignore criticals in internet-facing services.

### 3.4 Multi-architecture builds and Amazon ECR

AWS Graviton (arm64) instances are often ~20% cheaper for similar performance. Apple Silicon laptops build arm64 by default. Build for the platform you deploy to — or both:

```bash
docker buildx create --use --name multi
docker buildx build --platform linux/amd64,linux/arm64 \
  -t 123456789012.dkr.ecr.ap-south-1.amazonaws.com/ticket-api:1.4.0 --push .
```

Push to ECR:

```bash
ACCOUNT=123456789012; REGION=ap-south-1; REPO=ticket-api
aws ecr create-repository --repository-name $REPO \
  --image-scanning-configuration scanOnPush=true --image-tag-mutability IMMUTABLE
aws ecr get-login-password --region $REGION \
  | docker login --username AWS --password-stdin $ACCOUNT.dkr.ecr.$REGION.amazonaws.com
TAG=$(git rev-parse --short=12 HEAD)
docker build -t $ACCOUNT.dkr.ecr.$REGION.amazonaws.com/$REPO:$TAG .
docker push $ACCOUNT.dkr.ecr.$REGION.amazonaws.com/$REPO:$TAG
```

Add an ECR **lifecycle policy** to delete untagged/old images and control storage cost.

### 3.5 Containers in production on AWS — what changes

| Concern | Local Docker | ECS / Fargate |
|---------|--------------|---------------|
| Config | `-e`, `.env` | Task definition `environment`, `secrets` (from Secrets Manager/SSM) |
| Credentials | `~/.aws` | **Task role** (app permissions) + **execution role** (pull image, read secrets, write logs) |
| Logs | `docker logs` | `awslogs` driver → CloudWatch Logs (or FireLens) |
| Health | `HEALTHCHECK` | Container health check + ALB target group health check |
| Scaling | Manual | Service auto scaling (CPU, memory, ALB request count, custom metrics) |
| Shutdown | `docker stop` (10 s) | `stopTimeout` (up to 120 s on Fargate); handle SIGTERM, drain connections |
| Networking | Bridge + ports | `awsvpc`: each task has an ENI, security groups per task |
| Storage | Volumes | Ephemeral storage (20–200 GB on Fargate), EFS, S3 |

Graceful shutdown in Python — finish in-flight work before exit:

```python
# worker.py — a queue worker that stops cleanly on SIGTERM
import signal
import time

running = True

def handle_sigterm(signum, frame) -> None:
    global running
    print("SIGTERM received: finishing current job, then exiting", flush=True)
    running = False

signal.signal(signal.SIGTERM, handle_sigterm)

while running:
    print("processing a job...", flush=True)
    time.sleep(2)          # pretend to call an LLM / process an SQS message
print("clean shutdown", flush=True)
```

```bash
docker run -d --name w python:3.12-slim python -c "$(cat worker.py)"
docker stop w && docker logs w
# processing a job...
# SIGTERM received: finishing current job, then exiting
# clean shutdown
```

(Uvicorn already handles SIGTERM gracefully for web servers.)

### 3.6 CI pipeline for images

A typical pipeline (GitHub Actions, see Module 1.8):

1. Lint + unit tests (outside Docker, fast).
2. `docker buildx build` with cache (`--cache-from type=gha --cache-to type=gha,mode=max`).
3. Run the image and smoke-test `/healthz` (`docker run -d ... && curl --retry 10 --retry-connrefused ...`).
4. Scan with Trivy; fail on CRITICAL.
5. Push to ECR with the commit SHA tag (immutable), via OIDC credentials.
6. Deploy: update the ECS service to the new image digest; watch the deployment circuit breaker.

---

## Real-world FDE scenario

**Customer:** A large retail chain built a GenAI product-description generator. Their data scientists handed over a Dockerfile. The platform team's security gate blocked it on go-live week.

**The handed-over image:**

```dockerfile
FROM python:3.11
COPY . .
RUN pip install -r requirements.txt
ENV OPENAI_API_KEY=sk-...          # yes, really
CMD python app.py
```

**Findings:** 2.9 GB image (included a 1.2 GB `data/` folder and the `.git` directory); 412 vulnerabilities (19 critical) mostly from the full Debian base and build tools; a hard-coded API key in an `ENV` layer; running as root; shell-form `CMD` so ECS's SIGTERM never reached Python — every deploy killed in-flight generation jobs after 30 s, leaving half-written S3 objects; and the image was built on a MacBook (arm64) but the ECS cluster was x86 → `exec format error` in the first attempt.

**What the FDE did (in two days):**

1. **Rotated the key** first (it was in an image pushed to a shared registry), moved it to Secrets Manager, and injected it via the ECS task definition `secrets` block. Switched the model calls to Amazon Bedrock with the task role — no API key needed at all.
2. Rewrote the Dockerfile as a **multi-stage, slim, non-root** build with `.dockerignore` and exec-form `CMD`. The 1.2 GB reference data moved to S3, loaded at startup with caching.
3. Added SIGTERM handling in the worker: stop taking new SQS messages, finish the current one, exit. Set ECS `stopTimeout` to 120 s.
4. Built **multi-arch** images and moved the service to **Graviton** Fargate tasks (cost −20%).
5. Added CI: Trivy gate on CRITICAL, SBOM generation, ECR immutable tags, weekly scheduled rebuilds for base-image patches.

**Result:** image 2.9 GB → 168 MB; vulnerabilities 412 → 6 (0 critical, all without fixes and documented); task start time 95 s → 14 s; zero half-written outputs on deploy. The security team adopted the Dockerfile as their Python template.

---

## Common mistakes & how to avoid them

| Mistake | Effect | Fix |
|---------|--------|-----|
| `COPY . .` before installing dependencies | Every code change reinstalls everything | Copy lock/requirements first |
| No `.dockerignore` | Huge context, secrets and `.git` in image | Add one on day one |
| Secrets in `ENV`/`ARG`/files | Anyone with the image can read them | Runtime injection; BuildKit secret mounts |
| Running as root | Container escape impact is higher | `USER` non-root numeric UID |
| `latest` tag in production | Unknown version, no rollback | Immutable SHA/semver tags; deploy by digest |
| Shell-form `CMD` | SIGTERM not delivered → killed after timeout | Exec form; `tini` if you need an init |
| App binds `127.0.0.1` | Unreachable from outside the container | Bind `0.0.0.0` |
| Building on arm64, running on amd64 | `exec format error` | `--platform` or multi-arch buildx |
| Storing state in the container | Data lost on restart/scale | S3, EFS, RDS, DynamoDB, volumes |
| Alpine for Python with native deps | Slow builds, musl bugs | `python:*-slim` |
| Cleaning files in a separate `RUN` | Image does not shrink | Clean in the same layer |
| One giant image with dev tools | Big, slow, insecure | Multi-stage; separate dev target |
| Never rebuilding | Accumulating CVEs | Scheduled rebuilds + scanning |

## Best practices / strategies

- One process (concern) per container; use multiple containers in a task for sidecars.
- Order Dockerfile steps from least to most frequently changing; use BuildKit cache mounts.
- Multi-stage builds with a slim runtime; pin base images and dependencies.
- Run as non-root, read-only root filesystem, drop capabilities, set resource limits.
- Configure via environment variables; inject secrets at runtime; use IAM task roles.
- Log to stdout/stderr unbuffered; let the platform ship logs.
- Handle SIGTERM and make startup fast; expose `/healthz` and `/readyz`.
- Tag images with the git SHA, enable ECR immutability and scan-on-push, keep lifecycle policies.
- Scan in CI and fail on critical vulnerabilities; generate SBOMs for regulated customers.
- Use Compose for local parity with production dependencies (PostgreSQL, Redis), not for production itself.

---

## Hands-on labs

### Lab 1 (Easy) — Containerize a script

Containerize a Python script that reads `tickets.jsonl` from a mounted folder and prints a category count (reuse Module 1.1 code).

**Acceptance criteria:** `docker run --rm -v "$(pwd)/data:/data:ro" ticket-counter /data/tickets.jsonl` prints counts; image < 200 MB; runs as non-root (`docker run --rm ticket-counter id` shows a non-zero UID).

<details><summary>Solution</summary>

```dockerfile
FROM python:3.12-slim
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY summarize_tickets.py .
USER 10001
ENTRYPOINT ["python", "summarize_tickets.py"]
```
Adapt the script to take the path from `sys.argv[1]`. Using `ENTRYPOINT` makes the image behave like a CLI: arguments after the image name are passed to the script. To run `id`, override: `docker run --rm --entrypoint id ticket-counter`.
</details>

### Lab 2 (Medium) — Optimize an image

Start with the "bad" Dockerfile from the Real-world scenario (without the secret) for the Module 1.5 FastAPI app. Measure image size, build time after a one-line code change, and Trivy findings. Then rewrite it as a multi-stage build.

**Acceptance criteria:** record before/after in a table; final image < 250 MB; rebuild after a code change < 10 s (dependencies cached); zero CRITICAL vulnerabilities; exec-form CMD; non-root.

<details><summary>Solution hints</summary>

Use the Dockerfile in Part 2.4 (or the pip variant in Module 1.5). Measure with `time docker build -t x .` after editing a `.py` file. `trivy image --severity CRITICAL x`. Typical numbers: 1.4 GB → ~170 MB; rebuild 90 s → 3 s.
</details>

### Lab 3 (Medium) — Compose stack

Write `compose.yaml` for the Tickets API + PostgreSQL + Redis (Part 2.7). Add health checks and a one-off migration service.

**Acceptance criteria:** `docker compose up -d` from a clean machine starts everything in the right order; `curl localhost:8000/readyz` returns 200; data survives `docker compose down && docker compose up -d`; `docker compose down -v` resets it.

<details><summary>Solution hints</summary>

`depends_on` with `condition: service_healthy` for the DB and `service_completed_successfully` for the migration job. Use `docker compose config` to validate the YAML. Check order with `docker compose logs --timestamps`.
</details>

### Lab 4 (Hard) — Debugging challenge

Build these broken images and fix each. Write down the symptom, the command that revealed the cause, and the fix.

1. CMD `["uvicorn", "app:app"]` (no host) — container runs but `curl localhost:8000` from the host fails.
2. `USER 10001` then the app writes to `/app/cache` (owned by root).
3. `docker run --memory 64m` with an app that loads a 200 MB JSON file.
4. An image built with `--platform linux/arm64` run with `--platform linux/amd64` on an x86 machine without emulation.
5. Shell-form `CMD python worker.py` with the SIGTERM handler from Part 3.5 — `docker stop` takes 10 s and no "clean shutdown" log.

**Acceptance criteria:** all 5 diagnosed with `docker logs`, `docker inspect` (exit code / OOMKilled), `docker exec`, or `ss` inside the container; each fixed and verified.

<details><summary>Solution hints</summary>

1. `docker exec <c> python -c "..."` succeeds inside but not outside → uvicorn defaults to 127.0.0.1 → add `--host 0.0.0.0`. 2. `PermissionError` in logs → `COPY --chown=app:app` or `mkdir /app/cache && chown` before `USER`, or write to `/tmp`. 3. `docker inspect --format '{{.State.OOMKilled}}'` → `true`, exit 137 → stream the file or raise memory. 4. `exec format error` → build for the right platform. 5. `docker inspect` shows `/bin/sh -c` as the command; PID 1 is sh, which does not forward SIGTERM → exec form.
</details>

### Lab 5 (Hard) — Secure supply chain to ECR

Create a GitHub Actions workflow that builds a multi-arch image with BuildKit caching, runs a smoke test, scans with Trivy (fail on CRITICAL), generates an SBOM, and pushes to an ECR repository (immutable tags, scan on push) using OIDC.

**Acceptance criteria:** a deliberately vulnerable base image (e.g. an old `python:3.8` tag) fails the pipeline; the fixed version passes and the image appears in ECR tagged with the commit SHA; the SBOM is uploaded as a build artifact; no AWS keys stored in GitHub.

<details><summary>Solution hints</summary>

Steps: `actions/checkout` → `aws-actions/configure-aws-credentials` (OIDC) → `aws-actions/amazon-ecr-login` → `docker/setup-qemu-action` + `docker/setup-buildx-action` → build `--load` for amd64 → smoke test with `curl --retry 10 --retry-connrefused` → `aquasecurity/trivy-action` with `exit-code: 1`, `severity: CRITICAL` → `anchore/sbom-action` → `docker/build-push-action` with `platforms: linux/amd64,linux/arm64`, `push: true`, `cache-from: type=gha`, `cache-to: type=gha,mode=max`. Pin actions to commit SHAs.
</details>

---

## Interview questions

1. **What is the difference between an image and a container?**
<details><summary>Answer</summary>
An image is an immutable, layered template (filesystem + metadata). A container is a running or stopped instance of an image with its own writable layer, process, network and resource limits.
</details>

2. **How does the Docker build cache work and how do you use it well?**
<details><summary>Answer</summary>
Each instruction produces a layer cached by its inputs; if an instruction or any earlier one changes, all later layers rebuild. Put rarely changing steps (base, system packages, dependency install from lock files) first and source code last; use BuildKit cache mounts for package managers.
</details>

3. **Why use multi-stage builds?**
<details><summary>Answer</summary>
To build with compilers and tools in one stage and copy only the runtime artifacts into a minimal final image — smaller size, faster pulls/startup, fewer vulnerabilities, no build secrets or tools in production.
</details>

4. **A container exits with code 137. What happened?**
<details><summary>Answer</summary>
It received SIGKILL (128+9). Usually the OOM killer because it exceeded its memory limit (`docker inspect` shows `OOMKilled: true`), or it was force-killed after not stopping within the grace period.
</details>

5. **How do you handle secrets with containers?**
<details><summary>Answer</summary>
Never bake them into images (ENV, files, ARG). Inject at runtime from Secrets Manager/SSM via the orchestrator (ECS `secrets`), prefer IAM roles over static keys, and use BuildKit secret mounts for build-time credentials.
</details>

6. **Why should a container not run as root?**
<details><summary>Answer</summary>
If the app is compromised, root inside the container makes container escape and host damage more likely and allows modifying the image filesystem. Non-root users, dropped capabilities and read-only filesystems limit the blast radius; some platforms enforce non-root.
</details>

7. **Explain `localhost` inside a container.**
<details><summary>Answer</summary>
It refers to the container's own network namespace, not the host or other containers. Use service names on a user-defined network (Compose), `host.docker.internal` for the host on Docker Desktop, and in ECS awsvpc tasks, containers in the same task share localhost.
</details>

8. **What is `exec format error` and how do you fix it?**
<details><summary>Answer</summary>
The image's binaries are for a different CPU architecture than the host (arm64 vs amd64). Build for the target with `--platform` or publish a multi-arch image with buildx.
</details>

9. **How do you make container shutdown graceful on ECS?**
<details><summary>Answer</summary>
Use exec-form CMD (or an init like tini) so the app is PID 1 and receives SIGTERM; handle SIGTERM by stopping new work and finishing in-flight requests; set `stopTimeout` and ALB deregistration delay appropriately.
</details>

10. **How would you reduce a 2 GB Python image?**
<details><summary>Answer</summary>
Slim base, multi-stage build, `.dockerignore` (exclude data, .git, tests), no build tools in runtime, no pip cache, clean apt lists in the same layer, move large models/data to S3/EFS, remove unused dependencies, and inspect layers with `docker history`/dive.
</details>

---

## Self-check

1. What does `EXPOSE` do?
2. Which `CMD` form should you use and why?
3. What is the difference between a named volume and a bind mount?
4. Which command shows if a container was OOM-killed?
5. How do containers in the same Compose project find each other?

<details><summary>Answers</summary>

1. Documents the port only; publishing needs `-p` (or the orchestrator's port mapping). 2. Exec (JSON array) form, so the app is PID 1 and receives signals. 3. Docker manages named volumes' storage location; bind mounts map a specific host path. 4. `docker inspect <c> --format '{{.State.OOMKilled}}'`. 5. By service name via Docker's built-in DNS on the project network.
</details>

## Further reading

- Docker overview — https://docs.docker.com/get-started/docker-overview/
- Dockerfile reference — https://docs.docker.com/reference/dockerfile/
- Building best practices — https://docs.docker.com/build/building/best-practices/
- Multi-stage builds — https://docs.docker.com/build/building/multi-stage/
- Build cache — https://docs.docker.com/build/cache/
- Build secrets — https://docs.docker.com/build/building/secrets/
- Multi-platform builds — https://docs.docker.com/build/building/multi-platform/
- Docker Compose — https://docs.docker.com/compose/
- Networking — https://docs.docker.com/engine/network/
- Volumes — https://docs.docker.com/engine/storage/volumes/
- Docker Scout — https://docs.docker.com/scout/
- uv in Docker — https://docs.astral.sh/uv/guides/integration/docker/
- Amazon ECR User Guide — https://docs.aws.amazon.com/AmazonECR/latest/userguide/what-is-ecr.html
- Amazon ECS task definitions — https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definitions.html
- Trivy — https://trivy.dev/
