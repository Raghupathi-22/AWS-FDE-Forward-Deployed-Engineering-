# Module 1.5 — FastAPI Backend (Build a Full Service)

> Phase 1 · Foundations | Level: Beginner → Advanced | Est. time: 16 hours

## Why this matters for an FDE

Most GenAI projects need a small, reliable backend between the user interface and the model: it checks who the user is, loads data from a database, builds the prompt, calls Amazon Bedrock, streams the answer back, and stores the result. FastAPI is the most common Python framework for this job. It is fast, async-native, uses pydantic for validation, and generates OpenAPI docs automatically — which customer front-end teams love. In this module you build a **Tickets API** end to end: CRUD with an async database, JWT auth with tenant isolation, background LLM classification, a streaming chat endpoint, consistent errors, tests, and a production Dockerfile. You will reuse this skeleton in many customer engagements.

## Learning objectives

- [ ] Create FastAPI apps with path, query and body parameters
- [ ] Use pydantic models for requests and responses (and hide internal fields)
- [ ] Structure a project with routers, config, schemas, ORM models and dependencies
- [ ] Use dependency injection for sessions, settings, auth and clients
- [ ] Connect to a database asynchronously with SQLAlchemy 2.0
- [ ] Protect endpoints with JWT bearer auth, scopes and tenant isolation
- [ ] Run background tasks and know when to use a real queue instead
- [ ] Stream LLM responses with Server-Sent Events (SSE)
- [ ] Return consistent Problem Details errors with request IDs
- [ ] Test the API with pytest and dependency overrides
- [ ] Package it in a secure, small Docker image and run it in production mode

---

## Part 1 — Basics

### 1.1 Install and hello world

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS/Linux
pip install "fastapi[standard]"    # includes uvicorn, httpx, etc.
```

```python
# hello.py
from fastapi import FastAPI

app = FastAPI(title="Hello API", version="0.1.0")

@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "hello"}
```

```bash
fastapi dev hello.py              # auto-reload dev server on http://127.0.0.1:8000
# or: uvicorn hello:app --reload
```

Open:

- `http://127.0.0.1:8000/` → `{"message":"hello"}`
- `http://127.0.0.1:8000/docs` → interactive Swagger UI
- `http://127.0.0.1:8000/openapi.json` → the OpenAPI spec (Module 1.4)

**How it works:** Uvicorn is the **server** (listens on a port, speaks HTTP). FastAPI is the **framework** (routes requests to your functions). They talk using a standard called **ASGI**. Analogy: Uvicorn is the restaurant's front door and waiter; FastAPI is the kitchen manager who sends each order to the right cook (function).

### 1.2 Path, query and body parameters

FastAPI reads your function signature and decides where each value comes from:

| Parameter looks like | FastAPI reads it from |
|----------------------|------------------------|
| Name appears in the path `{ticket_id}` | Path |
| Simple type (`int`, `str`, `bool`) not in path | Query string |
| Pydantic model | JSON body |
| `Header()`, `Cookie()`, `Form()`, `File()` | Those places |

```python
# params.py
from typing import Annotated, Literal
from fastapi import FastAPI, Header, Path, Query
from pydantic import BaseModel, Field

app = FastAPI()

class TicketIn(BaseModel):
    customer_id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=5000)
    priority: Literal["low", "medium", "high"] = "medium"

@app.get("/tickets/{ticket_id}")
async def get_ticket(
    ticket_id: Annotated[int, Path(ge=1)],
    include_history: bool = False,                          # ?include_history=true
    user_agent: Annotated[str | None, Header()] = None,     # reads User-Agent header
) -> dict:
    return {"id": ticket_id, "history": include_history, "ua": user_agent}

@app.get("/tickets")
async def list_tickets(
    status: Literal["open", "closed"] | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict:
    return {"status": status, "limit": limit}

@app.post("/tickets", status_code=201)
async def create_ticket(body: TicketIn) -> dict:
    return {"id": 1, **body.model_dump()}
```

Try invalid input: `GET /tickets?limit=500` returns **422** with a clear message. You wrote zero validation code.

```bash
curl -s -X POST localhost:8000/tickets -H "Content-Type: application/json" \
  -d '{"customer_id":"C-1","text":"charged twice","priority":"urgent"}'
```

Response (422, abridged):

```json
{"detail":[{"type":"literal_error","loc":["body","priority"],
  "msg":"Input should be 'low', 'medium' or 'high'","input":"urgent"}]}
```

### 1.3 Response models: control what goes out

Never return your database object directly without a response model — you may leak internal fields (tenant IDs, hashed keys, cost data).

```python
from datetime import datetime
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class TicketOut(BaseModel):
    id: int
    text: str
    status: str
    created_at: datetime

@app.get("/tickets/{ticket_id}", response_model=TicketOut)
async def get_ticket(ticket_id: int) -> dict:
    internal = {"id": ticket_id, "text": "hello", "status": "open",
                "created_at": datetime(2024, 5, 1), "tenant_id": "acme", "llm_cost": 0.004}
    return internal          # tenant_id and llm_cost are filtered out
```

### 1.4 `async def` vs `def` endpoints

| You write | FastAPI runs it | Use when |
|-----------|-----------------|----------|
| `async def` | On the event loop | You only call **async** libraries (`httpx.AsyncClient`, SQLAlchemy async, `asyncpg`) |
| `def` | In a thread pool | You call **blocking** libraries (`requests`, plain `boto3`, sync DB drivers) |

The worst mistake: blocking calls (e.g. `boto3.client(...).converse(...)`, `time.sleep`) inside `async def`. It freezes **all** requests on that worker. If you must call boto3 from async code, wrap it: `await asyncio.to_thread(client.converse, ...)`.

---

## Part 2 — Intermediate

### 2.1 Project layout for the Tickets API

```
tickets-api/
├── pyproject.toml
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── app/
│   ├── __init__.py
│   ├── main.py            # app factory, middleware, routers, lifespan
│   ├── config.py          # settings from env
│   ├── db.py              # engine, session dependency
│   ├── models.py          # SQLAlchemy ORM tables
│   ├── schemas.py         # pydantic request/response models
│   ├── auth.py            # JWT validation, scopes, principal
│   ├── llm.py             # LLM protocol, Fake + Bedrock implementations
│   ├── errors.py          # Problem Details handlers
│   └── routers/
│       ├── __init__.py
│       ├── tickets.py
│       └── chat.py
└── tests/
    ├── conftest.py
    └── test_api.py
```

`requirements.txt`:

```
fastapi>=0.111
uvicorn[standard]>=0.30
sqlalchemy[asyncio]>=2.0.30
aiosqlite>=0.20          # local dev / tests
asyncpg>=0.29            # PostgreSQL in production
pydantic>=2.7
pydantic-settings>=2.3
pyjwt>=2.8
boto3>=1.34
```

Dev extras: `pytest>=8`, `httpx>=0.27`.

### 2.2 Configuration

```python
# app/config.py
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./tickets.db"
    # production example: postgresql+asyncpg://user:pass@host:5432/tickets
    auto_create_tables: bool = True          # dev only; use Alembic migrations in prod
    jwt_secret: str = "dev-only-secret-change-me-at-least-32-bytes"  # prod: RS256 + JWKS from your IdP
    jwt_issuer: str = "https://auth.example.com"
    jwt_audience: str = "tickets-api"
    llm_provider: str = "fake"               # "fake" or "bedrock"
    bedrock_model_id: str = "anthropic.claude-3-haiku-20240307-v1:0"
    aws_region: str = "us-east-1"
    log_level: str = "INFO"

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

### 2.3 Database: async SQLAlchemy 2.0

**Analogy:** the **engine** is the building's water main (connection pool). A **session** is one tap you open for a unit of work, then close.

```python
# app/db.py
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import get_settings

class Base(DeclarativeBase):
    pass

engine = create_async_engine(
    get_settings().database_url,
    pool_pre_ping=True,        # detect dead connections (DB failover, idle timeouts)
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

def get_session_factory() -> async_sessionmaker[AsyncSession]:
    return SessionLocal

async def get_session(
    factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> AsyncIterator[AsyncSession]:
    async with factory() as session:     # closed automatically after the request
        yield session

SessionDep = Annotated[AsyncSession, Depends(get_session)]
```

For PostgreSQL in production also set `pool_size`, `max_overflow` and `pool_recycle`, and remember: **total connections = pool size × workers × containers**. Use RDS Proxy if many Lambdas/containers connect (Module 1.6).

```python
# app/models.py
from datetime import datetime, timezone

from sqlalchemy import DateTime, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base

def utcnow() -> datetime:
    return datetime.now(timezone.utc)

class TicketORM(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64))
    customer_id: Mapped[str] = mapped_column(String(64))
    text: Mapped[str] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String(16), default="medium")
    status: Mapped[str] = mapped_column(String(16), default="open")
    category: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_tickets_tenant_id_id", "tenant_id", "id"),)
```

The composite index `(tenant_id, id)` matches our most common query: "this tenant's tickets, ordered by id, after cursor X".

### 2.4 Schemas (API models)

Keep **API models** (pydantic) separate from **DB models** (SQLAlchemy). They change for different reasons.

```python
# app/schemas.py
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Priority = Literal["low", "medium", "high"]
Status = Literal["open", "closed"]

class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    customer_id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=5000)
    priority: Priority = "medium"

class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Status | None = None
    priority: Priority | None = None

class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)   # read from ORM objects
    id: int
    customer_id: str
    text: str
    priority: Priority
    status: Status
    category: str | None
    created_at: datetime

class TicketPage(BaseModel):
    data: list[TicketOut]
    next_cursor: int | None

class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
```

### 2.5 Dependency injection

A **dependency** is a function FastAPI calls *before* your endpoint and passes the result in. Like a hotel reception: before you reach your room (endpoint), reception checks your ID (auth), gives you a key (DB session) and a map (settings).

Benefits:
- Reuse: one `get_session` used by 30 endpoints.
- Cleanup: `yield` dependencies close resources after the response.
- Testing: `app.dependency_overrides[get_llm] = lambda: FakeLLM()` swaps real for fake.
- Composition: dependencies can depend on other dependencies.

Dependencies are cached **per request**: if three dependencies all need `get_session`, they share one session.

### 2.6 Authentication: JWT bearer, scopes and tenants

```python
# app/auth.py
import time
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import Settings, get_settings

bearer = HTTPBearer(auto_error=False)

@dataclass(frozen=True)
class Principal:
    sub: str
    tenant_id: str
    scopes: frozenset[str]

def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status_code=401, detail=detail,
                         headers={"WWW-Authenticate": "Bearer"})

def get_principal(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Principal:
    if creds is None:
        raise _unauthorized("missing bearer token")
    try:
        claims = jwt.decode(
            creds.credentials,
            settings.jwt_secret,
            algorithms=["HS256"],                      # prod: ["RS256"] + JWKS key
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "iss", "aud", "sub"]},
            leeway=30,
        )
    except jwt.PyJWTError as e:
        raise _unauthorized("invalid or expired token") from e
    tenant = claims.get("tenant_id")
    if not tenant:
        raise HTTPException(status_code=403, detail="token has no tenant")
    return Principal(sub=claims["sub"], tenant_id=tenant,
                     scopes=frozenset(claims.get("scope", "").split()))

def require_scope(scope: str):
    def checker(p: Annotated[Principal, Depends(get_principal)]) -> Principal:
        if scope not in p.scopes:
            raise HTTPException(status_code=403, detail=f"missing scope: {scope}")
        return p
    return checker

def create_dev_token(sub: str, tenant_id: str, scopes: str,
                     settings: Settings | None = None, ttl_s: int = 3600) -> str:
    """For local development and tests only. Real tokens come from Cognito/Okta/Entra ID."""
    s = settings or get_settings()
    now = int(time.time())
    return jwt.encode(
        {"sub": sub, "tenant_id": tenant_id, "scope": scopes, "iss": s.jwt_issuer,
         "aud": s.jwt_audience, "iat": now, "exp": now + ttl_s},
        s.jwt_secret, algorithm="HS256",
    )

if __name__ == "__main__":
    print(create_dev_token("dev-user", "acme", "tickets:read tickets:write chat"))
```

**Tenant isolation rule:** every query filters by `tenant_id` from the **token**, never from the request body or URL. This is the most important security rule in multi-tenant SaaS.

### 2.7 The LLM layer

```python
# app/llm.py
import asyncio
import logging
from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated, Protocol

from fastapi import Depends

from .config import Settings, get_settings

log = logging.getLogger(__name__)

class LLM(Protocol):
    def stream(self, prompt: str) -> AsyncIterator[str]: ...
    async def classify(self, text: str) -> str: ...

class FakeLLM:
    """Deterministic fake for local dev and tests. No network, no cost."""
    async def stream(self, prompt: str) -> AsyncIterator[str]:
        for word in f"Simulated answer to: {prompt}".split():
            await asyncio.sleep(0.01)
            yield word + " "

    async def classify(self, text: str) -> str:
        t = text.lower()
        return "billing" if any(w in t for w in ("charge", "refund", "invoice")) else "technical"

class BedrockLLM:
    def __init__(self, model_id: str, region: str) -> None:
        import boto3
        from botocore.config import Config
        self.model_id = model_id
        self.client = boto3.client(
            "bedrock-runtime", region_name=region,
            config=Config(retries={"max_attempts": 5, "mode": "adaptive"},
                          connect_timeout=5, read_timeout=120),
        )

    async def stream(self, prompt: str) -> AsyncIterator[str]:
        # boto3 is blocking: run it in a thread and pass chunks through an asyncio.Queue
        loop = asyncio.get_running_loop()
        q: asyncio.Queue[str | Exception | None] = asyncio.Queue()

        def worker() -> None:
            try:
                resp = self.client.converse_stream(
                    modelId=self.model_id,
                    messages=[{"role": "user", "content": [{"text": prompt}]}],
                    inferenceConfig={"maxTokens": 1024, "temperature": 0.2},
                )
                for event in resp["stream"]:
                    text = event.get("contentBlockDelta", {}).get("delta", {}).get("text")
                    if text:
                        loop.call_soon_threadsafe(q.put_nowait, text)
            except Exception as e:                       # forward errors to the async side
                loop.call_soon_threadsafe(q.put_nowait, e)
            finally:
                loop.call_soon_threadsafe(q.put_nowait, None)

        fut = loop.run_in_executor(None, worker)
        while (item := await q.get()) is not None:
            if isinstance(item, Exception):
                raise item
            yield item
        await fut

    async def classify(self, text: str) -> str:
        def call() -> str:
            resp = self.client.converse(
                modelId=self.model_id,
                system=[{"text": "Classify the ticket. Reply with exactly one word: "
                                 "billing, technical, account or other."}],
                messages=[{"role": "user", "content": [{"text": text}]}],
                inferenceConfig={"maxTokens": 5, "temperature": 0},
            )
            return resp["output"]["message"]["content"][0]["text"].strip().lower()
        label = await asyncio.to_thread(call)
        return label if label in {"billing", "technical", "account", "other"} else "other"

@lru_cache
def _build_llm(provider: str, model_id: str, region: str) -> LLM:
    if provider == "bedrock":
        return BedrockLLM(model_id, region)
    return FakeLLM()

def get_llm(settings: Annotated[Settings, Depends(get_settings)]) -> LLM:
    return _build_llm(settings.llm_provider, settings.bedrock_model_id, settings.aws_region)
```

Notes: the boto3 client is created **once** (cached) and reused; it is thread-safe. The `classify` output is validated against an allow-list — never trust raw LLM text.

---

## Part 3 — Advanced / Production

### 3.1 Errors: Problem Details + request IDs

```python
# app/errors.py
import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger(__name__)

def problem(request: Request, status: int, detail: str | None = None,
            headers: dict[str, str] | None = None, **extra: Any) -> JSONResponse:
    body = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "request_id": getattr(request.state, "request_id", None),
        **extra,
    }
    return JSONResponse(body, status_code=status, headers=headers,
                        media_type="application/problem+json")

def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return problem(request, exc.status_code, str(exc.detail), headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()]
        return problem(request, 422, "request validation failed", errors=errors)

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error request_id=%s", getattr(request.state, "request_id", None))
        return problem(request, 500, "unexpected error")    # never leak stack traces
```

### 3.2 Background tasks

FastAPI `BackgroundTasks` run **after the response is sent**, in the same process. Good for small, non-critical work.

| Need | Use |
|------|-----|
| Small follow-up work (< seconds), OK to lose on crash | `BackgroundTasks` |
| Must not be lost, retries, long jobs, scale separately | **SQS + worker** (Lambda/ECS), Step Functions |
| Scheduled jobs | EventBridge Scheduler |

Important: a background task must open its **own** DB session; the request's session is closed when the response finishes.

### 3.3 Routers

```python
# app/routers/tickets.py
import logging
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..auth import Principal, require_scope
from ..db import SessionDep, get_session_factory
from ..llm import LLM, get_llm
from ..models import TicketORM
from ..schemas import Status, TicketCreate, TicketOut, TicketPage, TicketUpdate

log = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/tickets", tags=["tickets"])

Reader = Annotated[Principal, Depends(require_scope("tickets:read"))]
Writer = Annotated[Principal, Depends(require_scope("tickets:write"))]
LLMDep = Annotated[LLM, Depends(get_llm)]
FactoryDep = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]

async def classify_ticket(ticket_id: int, llm: LLM,
                          factory: async_sessionmaker[AsyncSession]) -> None:
    async with factory() as session:
        ticket = await session.get(TicketORM, ticket_id)
        if ticket is None:
            return
        try:
            ticket.category = await llm.classify(ticket.text)
        except Exception:
            log.exception("classification failed ticket_id=%s", ticket_id)
            return
        await session.commit()
        log.info("classified ticket_id=%s category=%s", ticket_id, ticket.category)

async def _get_owned(session: AsyncSession, ticket_id: int, tenant_id: str) -> TicketORM:
    ticket = await session.get(TicketORM, ticket_id)
    if ticket is None or ticket.tenant_id != tenant_id:
        raise HTTPException(status_code=404, detail="ticket not found")   # 404, not 403: don't leak existence
    return ticket

@router.post("", response_model=TicketOut, status_code=201)
async def create_ticket(body: TicketCreate, background: BackgroundTasks, response: Response,
                        session: SessionDep, factory: FactoryDep, llm: LLMDep,
                        user: Writer) -> TicketORM:
    ticket = TicketORM(tenant_id=user.tenant_id, **body.model_dump())
    session.add(ticket)
    await session.commit()
    await session.refresh(ticket)
    response.headers["Location"] = f"/v1/tickets/{ticket.id}"
    background.add_task(classify_ticket, ticket.id, llm, factory)
    return ticket

@router.get("", response_model=TicketPage)
async def list_tickets(session: SessionDep, user: Reader,
                       status: Status | None = None,
                       limit: Annotated[int, Query(ge=1, le=100)] = 20,
                       cursor: Annotated[int | None, Query(ge=0)] = None) -> TicketPage:
    stmt = select(TicketORM).where(TicketORM.tenant_id == user.tenant_id)
    if status:
        stmt = stmt.where(TicketORM.status == status)
    if cursor is not None:
        stmt = stmt.where(TicketORM.id > cursor)            # keyset pagination
    rows = list((await session.scalars(stmt.order_by(TicketORM.id).limit(limit + 1))).all())
    has_more = len(rows) > limit
    rows = rows[:limit]
    return TicketPage(data=[TicketOut.model_validate(r) for r in rows],
                      next_cursor=rows[-1].id if has_more else None)

@router.get("/{ticket_id}", response_model=TicketOut)
async def get_ticket(ticket_id: int, session: SessionDep, user: Reader) -> TicketORM:
    return await _get_owned(session, ticket_id, user.tenant_id)

@router.patch("/{ticket_id}", response_model=TicketOut)
async def update_ticket(ticket_id: int, body: TicketUpdate, session: SessionDep,
                        user: Writer) -> TicketORM:
    ticket = await _get_owned(session, ticket_id, user.tenant_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(ticket, field, value)
    await session.commit()
    await session.refresh(ticket)
    return ticket

@router.delete("/{ticket_id}", status_code=204)
async def delete_ticket(ticket_id: int, session: SessionDep, user: Writer) -> Response:
    ticket = await _get_owned(session, ticket_id, user.tenant_id)
    await session.delete(ticket)
    await session.commit()
    return Response(status_code=204)
```

### 3.4 Streaming LLM responses (SSE)

```python
# app/routers/chat.py
import json
import logging
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from ..auth import Principal, require_scope
from ..llm import LLM, get_llm
from ..schemas import ChatRequest

log = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/chat", tags=["chat"])

def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

@router.post("/stream")
async def stream_chat(body: ChatRequest, request: Request,
                      llm: Annotated[LLM, Depends(get_llm)],
                      user: Annotated[Principal, Depends(require_scope("chat"))]) -> StreamingResponse:
    async def events() -> AsyncIterator[str]:
        chunks = 0
        try:
            async for text in llm.stream(body.prompt):
                if await request.is_disconnected():
                    log.info("client disconnected; stopping generation user=%s", user.sub)
                    return                      # stop paying for tokens nobody reads
                chunks += 1
                yield sse("token", {"text": text})
            yield sse("done", {"chunks": chunks})
        except Exception:
            log.exception("stream failed")
            yield sse("error", {"message": "generation failed"})   # headers already sent: report in-stream

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
```

Why errors go **inside** the stream: once the first byte is sent, the status code (200) cannot change. So the protocol needs an `error` event.

Test it:

```bash
TOKEN=$(python -m app.auth)
curl -N -X POST localhost:8000/v1/chat/stream \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"prompt":"What is Amazon Bedrock?"}'
```

Output (arrives word by word; `-N` disables curl buffering):

```
event: token
data: {"text": "Simulated "}

event: token
data: {"text": "answer "}
...
event: done
data: {"chunks": 8}
```

### 3.5 Main app: lifespan, middleware, health checks

```python
# app/main.py
import logging
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from sqlalchemy import text

from . import models  # noqa: F401  (registers tables on Base.metadata)
from .config import get_settings
from .db import Base, SessionDep, engine
from .errors import register_error_handlers
from .routers import chat, tickets

settings = get_settings()
logging.basicConfig(level=settings.log_level,
                    format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("app")

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # startup
    if settings.auto_create_tables:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    log.info("startup complete")
    yield
    # shutdown: close pooled connections cleanly
    await engine.dispose()

app = FastAPI(title="Tickets API", version="1.0.0", lifespan=lifespan)
register_error_handlers(app)
app.include_router(tickets.router)
app.include_router(chat.router)

@app.middleware("http")
async def request_context(request: Request, call_next) -> Response:
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    request.state.request_id = request_id
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-Id"] = request_id
    log.info("%s %s status=%s ms=%.1f request_id=%s", request.method, request.url.path,
             response.status_code, (time.perf_counter() - start) * 1000, request_id)
    return response

@app.get("/healthz", include_in_schema=False)
async def healthz() -> dict[str, str]:
    return {"status": "ok"}                   # liveness: process is up

@app.get("/readyz", include_in_schema=False)
async def readyz(session: SessionDep) -> dict[str, str]:
    await session.execute(text("SELECT 1"))  # readiness: dependencies reachable
    return {"status": "ready"}
```

`app/__init__.py` and `app/routers/__init__.py` are empty files.

Run it:

```bash
uvicorn app.main:app --reload
python -m app.auth          # prints a dev token
```

Walk-through with curl:

```bash
TOKEN=$(python -m app.auth)
curl -s -X POST localhost:8000/v1/tickets -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"customer_id":"C-1","text":"I was charged twice"}'
# {"id":1,"customer_id":"C-1","text":"I was charged twice","priority":"medium","status":"open","category":null,...}

curl -s localhost:8000/v1/tickets/1 -H "Authorization: Bearer $TOKEN"
# ... "category":"billing" ...   (set by the background task)

curl -s localhost:8000/v1/tickets/1
# {"type":"about:blank","title":"Unauthorized","status":401,"detail":"missing bearer token",...}
```

Note on middleware: `@app.middleware("http")` is simple and fine for most services. For very high-throughput streaming, a pure ASGI middleware has less overhead.

### 3.6 Tests

```python
# tests/conftest.py
import asyncio
import os

os.environ["APP_DATABASE_URL"] = "sqlite+aiosqlite:///./test_tickets.db"   # before importing app
os.environ["APP_LLM_PROVIDER"] = "fake"

import pytest
from fastapi.testclient import TestClient

from app.auth import create_dev_token
from app.db import Base, engine
from app.main import app

async def _reset_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()

@pytest.fixture
def client():
    asyncio.run(_reset_db())
    with TestClient(app) as c:      # "with" runs lifespan startup/shutdown
        yield c
    app.dependency_overrides.clear()

@pytest.fixture
def auth():
    """Returns a helper that builds Authorization headers for a tenant and scopes."""
    def _auth(tenant: str = "acme",
              scopes: str = "tickets:read tickets:write chat") -> dict[str, str]:
        return {"Authorization": f"Bearer {create_dev_token('u1', tenant, scopes)}"}
    return _auth

def pytest_sessionfinish(session, exitstatus):
    if os.path.exists("test_tickets.db"):
        os.remove("test_tickets.db")
```

```python
# tests/test_api.py
def test_requires_auth(client):
    r = client.get("/v1/tickets")
    assert r.status_code == 401
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["request_id"]

def test_requires_scope(client, auth):
    r = client.post("/v1/tickets", json={"customer_id": "C", "text": "x"},
                    headers=auth(scopes="tickets:read"))
    assert r.status_code == 403

def test_create_and_classify_in_background(client, auth):
    r = client.post("/v1/tickets", json={"customer_id": "C-1", "text": "I was charged twice"},
                    headers=auth())
    assert r.status_code == 201
    assert r.headers["location"] == f"/v1/tickets/{r.json()['id']}"
    # TestClient waits for background tasks to finish before returning
    got = client.get(f"/v1/tickets/{r.json()['id']}", headers=auth()).json()
    assert got["category"] == "billing"

def test_validation_problem_details(client, auth):
    r = client.post("/v1/tickets", json={"customer_id": "C", "text": "x", "priority": "urgent"},
                    headers=auth())
    assert r.status_code == 422
    assert r.json()["errors"][0]["loc"] == ["body", "priority"]

def test_tenant_isolation(client, auth):
    tid = client.post("/v1/tickets", json={"customer_id": "C", "text": "app crash"},
                      headers=auth("acme")).json()["id"]
    assert client.get(f"/v1/tickets/{tid}", headers=auth("globex")).status_code == 404
    assert client.get("/v1/tickets", headers=auth("globex")).json()["data"] == []

def test_cursor_pagination(client, auth):
    for i in range(5):
        client.post("/v1/tickets", json={"customer_id": "C", "text": f"t{i}"}, headers=auth())
    seen, cursor = [], None
    while True:
        params = {"limit": 2} | ({"cursor": cursor} if cursor else {})
        page = client.get("/v1/tickets", params=params, headers=auth()).json()
        seen += [t["id"] for t in page["data"]]
        cursor = page["next_cursor"]
        if cursor is None:
            break
    assert seen == sorted(seen) and len(seen) == 5

def test_patch_and_delete(client, auth):
    tid = client.post("/v1/tickets", json={"customer_id": "C", "text": "x"}, headers=auth()).json()["id"]
    r = client.patch(f"/v1/tickets/{tid}", json={"status": "closed"}, headers=auth())
    assert r.json()["status"] == "closed" and r.json()["priority"] == "medium"
    assert client.delete(f"/v1/tickets/{tid}", headers=auth()).status_code == 204
    assert client.get(f"/v1/tickets/{tid}", headers=auth()).status_code == 404

def test_streaming_chat(client, auth):
    with client.stream("POST", "/v1/chat/stream", json={"prompt": "hi"}, headers=auth()) as r:
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        body = "".join(r.iter_text())
    assert "event: token" in body and "event: done" in body

def test_llm_can_be_overridden(client, auth):
    from app.llm import get_llm

    class BrokenLLM:
        async def stream(self, prompt):
            raise RuntimeError("bedrock down")
            yield  # makes this an async generator

        async def classify(self, text):
            raise RuntimeError("bedrock down")

    client.app.dependency_overrides[get_llm] = lambda: BrokenLLM()
    with client.stream("POST", "/v1/chat/stream", json={"prompt": "hi"}, headers=auth()) as r:
        body = "".join(r.iter_text())
    assert "event: error" in body
```

Add this to `pyproject.toml` so `import app` works from the tests folder:

```toml
[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

Run: `pytest -q` → `9 passed`.

### 3.7 Dockerfile (production)

```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

# ---- build stage: install dependencies into a venv ----
FROM base AS builder
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install -r requirements.txt

# ---- runtime stage: small, non-root ----
FROM base AS runtime
RUN useradd --create-home --uid 10001 appuser
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    APP_AUTO_CREATE_TABLES=false
COPY app ./app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)" || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*", "--timeout-keep-alive", "75"]
```

`.dockerignore`:

```
.venv
__pycache__
*.pyc
.git
.env
tests
*.db
```

```bash
docker build -t tickets-api:1.0.0 .
docker run --rm -p 8000:8000 -e APP_AUTO_CREATE_TABLES=true tickets-api:1.0.0
```

Production notes:

- **One Uvicorn process per container** and scale with more ECS tasks / pods is the simplest model. Alternatively `uvicorn --workers N` or gunicorn with `uvicorn.workers.UvicornWorker` on a VM.
- `--timeout-keep-alive 75` is slightly above the ALB idle timeout (60 s) to avoid random 502s.
- `--proxy-headers` makes the app respect `X-Forwarded-For/Proto` from the load balancer.
- Database schema changes go through **Alembic** migrations run as a separate step in the deploy pipeline, not `create_all`.
- Secrets (DB password, IdP config) come from Secrets Manager / SSM via ECS task definitions, not baked into the image.
- Docker details are covered in Module 1.10.

### 3.8 Production checklist

| Area | Check |
|------|-------|
| Security | JWT RS256 + JWKS, scopes, tenant filter in every query, CORS allow-list, request size limits |
| Reliability | Timeouts on LLM and DB calls, retries only for transient errors, health/readiness probes |
| Performance | No blocking calls in `async def`, connection pool sized, LLM client reused |
| Observability | JSON logs with request_id, latency, model, tokens; metrics; tracing (OpenTelemetry/X-Ray) |
| Cost | Log token usage per tenant; stop generation on disconnect; cache repeated answers |
| Data | Alembic migrations, backups, PII redaction in logs |
| API | OpenAPI reviewed, versioned paths, Problem Details errors, pagination limits |

---

## Real-world FDE scenario

**Customer:** A logistics company with 3,000 call-centre agents wants an "agent assist" tool: while on a call, an agent asks questions about shipment policies and gets streaming answers grounded in internal documents (RAG). Their front-end team uses React; they have never built a Python backend.

**Decisions:**

1. **FastAPI over Lambda-per-endpoint.** Streaming answers for up to 60 s and connection reuse to Bedrock and PostgreSQL favoured a long-running container on **ECS Fargate behind an ALB**. Lambda was kept for the async document ingestion jobs.
2. **Auth.** The company uses Okta. The SPA uses Authorization Code + PKCE; FastAPI validates RS256 tokens via JWKS with a `get_principal` dependency. `tenant_id` = business unit, because two business units must not see each other's documents.
3. **Async all the way.** `asyncpg` for PostgreSQL + pgvector, `httpx.AsyncClient` for internal APIs, Bedrock calls via a thread-bridge like `BedrockLLM.stream`. A load test showed one 1-vCPU task handled ~150 concurrent streams.
4. **Background tasks vs queue.** Feedback ("thumbs up/down") writes used `BackgroundTasks` (cheap to lose one). Document re-indexing went to **SQS** because it must not be lost and can take minutes.
5. **Error design.** First version raised a 500 halfway through a stream; the browser showed a frozen answer. The FDE added an `error` SSE event and a UI message "answer interrupted — retry".
6. **Testing.** The customer's QA team got 60 pytest tests using `dependency_overrides` with a `FakeLLM`, running in 20 s in GitHub Actions. A nightly job ran 50 "golden questions" against real Bedrock.
7. **Handover.** OpenAPI at `/docs` became the contract with the React team; they generated a TypeScript client from it.

Outcome: average handle time dropped 18% in the pilot group; the platform team took over the repository in week 6.

---

## Common mistakes & how to avoid them

| Mistake | Effect | Fix |
|---------|--------|-----|
| Blocking calls (`requests`, sync boto3, `time.sleep`) in `async def` | All requests freeze under load | Use async libs, `asyncio.to_thread`, or `def` endpoints |
| Returning ORM objects without `response_model` | Leaks internal/tenant fields | Always declare response models |
| Taking `tenant_id` from the request body | Cross-tenant data leak | Take it from the verified token only |
| Re-using the request DB session in a background task | "Session is closed" errors | Open a new session in the task |
| Creating a boto3/httpx client per request | Slow, socket exhaustion | Create once, reuse (lifespan or cached dependency) |
| Raising HTTP errors mid-stream | Client hangs or sees broken output | Send an `error` SSE event |
| `create_all` in production | Schema drift, no rollback | Alembic migrations |
| Running as root in the container | Bigger blast radius | Non-root `USER` |
| No `/healthz` and `/readyz` | Load balancer kills healthy tasks or sends traffic to broken ones | Separate liveness and readiness |
| Catch-all `except` returning 200 | Hidden failures | Problem Details + correct status + logging |
| Keep-alive shorter than ALB idle timeout | Random 502s | App keep-alive > LB idle timeout |
| Tests calling real Bedrock | Slow, flaky, costly | `dependency_overrides` with a fake |

## Best practices / strategies

- Keep endpoints thin: validate → call a service function → return. Put business logic in plain functions you can test without HTTP.
- Use `Annotated[..., Depends(...)]` aliases (`SessionDep`, `Reader`) for readable signatures.
- Separate pydantic schemas (API contract) from ORM models (storage).
- Every request gets a request ID; log it and return it in errors and headers.
- Create expensive clients once at startup; close them at shutdown in `lifespan`.
- Stream LLM output by default; stop generating when the client disconnects.
- Use `BackgroundTasks` only for loss-tolerant work; use SQS for anything important.
- Use cursor pagination with a capped `limit`; index for your access pattern.
- Make tests fast and offline; add a small, separate suite against real services.
- Treat `/docs` as a product for the customer's developers — add descriptions, examples and tags.

---

## Hands-on labs

### Lab 1 (Easy) — First endpoints

Build `GET /v1/models` (returns a static list of model IDs with `provider` and `max_tokens`) and `GET /v1/models/{model_id}` (404 if unknown) with response models.

**Acceptance criteria**
- `/docs` shows both endpoints with schemas.
- Unknown model returns 404 with a JSON body.
- `?provider=anthropic` filters the list; invalid provider value returns 422.

<details><summary>Solution</summary>

```python
from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

Provider = Literal["anthropic", "amazon", "meta"]

class Model(BaseModel):
    id: str
    provider: Provider
    max_tokens: int

MODELS = {m.id: m for m in [
    Model(id="claude-3-haiku", provider="anthropic", max_tokens=4096),
    Model(id="titan-text", provider="amazon", max_tokens=8192),
    Model(id="llama3-70b", provider="meta", max_tokens=2048),
]}

app = FastAPI()

@app.get("/v1/models", response_model=list[Model])
async def list_models(provider: Provider | None = None) -> list[Model]:
    return [m for m in MODELS.values() if provider is None or m.provider == provider]

@app.get("/v1/models/{model_id}", response_model=Model)
async def get_model(model_id: str) -> Model:
    if model_id not in MODELS:
        raise HTTPException(404, f"model {model_id} not found")
    return MODELS[model_id]
```
</details>

### Lab 2 (Medium) — Run and extend the Tickets API

Assemble the Tickets API from Part 2–3, run the test suite, then add:
1. `GET /v1/tickets/stats` → counts by status and category for the caller's tenant (use `GROUP BY`).
2. A `?q=` search parameter on list that matches text case-insensitively.

**Acceptance criteria**
- All original tests still pass, plus new tests for both features (including tenant isolation for stats).
- `/v1/tickets/stats` is declared **before** `/v1/tickets/{ticket_id}` or uses a different path, so it is not captured as an ID (explain why in a comment).

<details><summary>Solution hints</summary>

```python
from sqlalchemy import func, select

@router.get("/stats")
async def stats(session: SessionDep, user: Reader) -> dict:
    stmt = (select(TicketORM.status, TicketORM.category, func.count())
            .where(TicketORM.tenant_id == user.tenant_id)
            .group_by(TicketORM.status, TicketORM.category))
    rows = (await session.execute(stmt)).all()
    return {"items": [{"status": s, "category": c, "count": n} for s, c, n in rows]}
```
Routes match in declaration order; `/{ticket_id}` with `ticket_id: int` would return 422 for "stats" if declared first. For search: `stmt.where(TicketORM.text.ilike(f"%{q}%"))` — fine for small data; in PostgreSQL use full-text search or trigram indexes for scale.
</details>

### Lab 3 (Medium) — Idempotent ticket creation

Add support for an `Idempotency-Key` header on `POST /v1/tickets`. Store keys in a new table `(tenant_id, key, request_hash, response_json, created_at)` with a unique constraint on `(tenant_id, key)`.

**Acceptance criteria**
- Same key + same body → same response, only one ticket created, background task runs once.
- Same key + different body → 409 Problem Details.
- Test covers both cases.

<details><summary>Solution hints</summary>

- Read header: `idempotency_key: Annotated[str | None, Header()] = None`.
- Hash: `hashlib.sha256(body.model_dump_json().encode()).hexdigest()`.
- Look up first; if missing, create ticket and key row **in the same transaction**; on `IntegrityError` (race), roll back and re-read the stored response.
- Return the stored JSON with `JSONResponse(stored, status_code=201)`.
</details>

### Lab 4 (Hard) — Real Bedrock streaming + cancellation

Switch `APP_LLM_PROVIDER=bedrock` (requires an AWS account with model access). Then:
1. Add a `max_tokens` and `system` field to `ChatRequest` with sensible limits.
2. Emit a final `done` event with `input_tokens`/`output_tokens` from the `metadata` event of `converse_stream`.
3. Prove that disconnecting the client stops reading from Bedrock (log line + no more tokens counted).
4. Add a 15-second heartbeat comment (`: ping\n\n`) when no token arrives.

**Acceptance criteria:** `curl -N` shows streaming tokens; Ctrl+C mid-answer produces the "client disconnected" log; usage numbers match the Bedrock response.

<details><summary>Solution hints</summary>

- In `worker()`, also forward `event["metadata"]["usage"]` (put a dict on the queue and handle it on the async side).
- To stop the boto3 thread on disconnect, set a `threading.Event` that the worker checks inside its `for event in resp["stream"]` loop, then `break` and call `resp["stream"].close()` if available.
- Heartbeat: `asyncio.wait_for(q.get(), timeout=15)`; on `TimeoutError` yield `": ping\n\n"` and continue.
</details>

### Lab 5 (Hard) — Production container on PostgreSQL

Run the API against PostgreSQL with Docker Compose (Module 1.10): `db` (postgres:16) and `api`. Add Alembic with an initial migration, run migrations as a one-off `migrate` service, and set `APP_AUTO_CREATE_TABLES=false`.

**Acceptance criteria**
- `docker compose up` brings everything up; `/readyz` returns 200 only after the DB is reachable.
- Image runs as non-root, is < 250 MB, and passes a vulnerability scan with no critical findings.
- A load test (`hey` or `locust`) of 200 concurrent `GET /v1/tickets` shows no errors and p95 < 200 ms locally.

<details><summary>Solution hints</summary>

- `alembic init -t async migrations`; set `target_metadata = Base.metadata` and the URL from settings in `env.py`; `alembic revision --autogenerate -m "init"`.
- Compose: `depends_on: db: condition: service_healthy` with a `pg_isready` healthcheck; `migrate` service runs `alembic upgrade head` and `api` depends on it with `condition: service_completed_successfully`.
- DB URL: `postgresql+asyncpg://tickets:secret@db:5432/tickets`.
- Size pool: `create_async_engine(url, pool_size=10, max_overflow=5)`.
</details>

---

## Interview questions

1. **How does FastAPI decide whether a parameter comes from the path, query or body?**
<details><summary>Answer</summary>
Names in the path template are path params; simple types not in the path are query params; pydantic models are the JSON body; explicit markers (`Header`, `Cookie`, `Form`, `File`, `Query`, `Path`, `Body`) override defaults.
</details>

2. **What is the difference between `async def` and `def` endpoints?**
<details><summary>Answer</summary>
`async def` runs on the event loop and must not block; `def` runs in a thread pool so blocking libraries are safe. Choosing `async def` and calling blocking code stalls every request on that worker.
</details>

3. **How does dependency injection help testing?**
<details><summary>Answer</summary>
Dependencies (DB session, LLM client, auth) are declared in signatures, so tests can replace them via `app.dependency_overrides` with fakes — no monkeypatching of internals, no network calls.
</details>

4. **How do you stream an LLM answer in FastAPI and what can go wrong?**
<details><summary>Answer</summary>
Return a `StreamingResponse` with `text/event-stream` from an async generator that yields SSE events per token. Problems: proxy buffering, load balancer/API Gateway timeouts, blocking SDK calls in the generator, errors after headers are sent (use an error event), and generation continuing after client disconnect (check `request.is_disconnected()`).
</details>

5. **When would you use BackgroundTasks vs SQS?**
<details><summary>Answer</summary>
BackgroundTasks for short, loss-tolerant work tied to a request (analytics, cache warm-up). SQS + workers for work that must not be lost, needs retries/DLQ, runs long, or must scale independently.
</details>

6. **How do you implement multi-tenant isolation in an API?**
<details><summary>Answer</summary>
Derive tenant from the authenticated token, never from client input; filter every query by tenant (or use DB row-level security); return 404 for other tenants' resources; index by tenant; test isolation explicitly.
</details>

7. **What do `/healthz` and `/readyz` do and why separate them?**
<details><summary>Answer</summary>
Liveness says the process is alive (restart if failing). Readiness says it can serve traffic (dependencies reachable). Separating them avoids restarting healthy containers during a DB blip while still taking them out of the load balancer.
</details>

8. **How do you handle database schema changes in production?**
<details><summary>Answer</summary>
Versioned migrations (Alembic) in source control, applied by the deploy pipeline before the new code, written to be backward-compatible (expand → migrate → contract) so old and new versions can run during rolling deploys.
</details>

9. **Your FastAPI service has high latency under load but low CPU. What do you check?**
<details><summary>Answer</summary>
Blocking calls in async endpoints, exhausted DB connection pool, thread-pool saturation for `def` endpoints, missing client reuse, downstream (LLM/DB) latency and throttling, N+1 queries. Use profiling (py-spy), pool metrics, and tracing to locate the wait.
</details>

---

## Self-check

1. Which URL shows the interactive API docs?
2. What does `response_model` protect you from?
3. Why must a background task open its own DB session?
4. What header disables nginx buffering for SSE?
5. How do you swap the real LLM for a fake in tests?

<details><summary>Answers</summary>

1. `/docs` (and `/redoc`). 2. Leaking fields you did not intend to return, and returning wrongly shaped data. 3. The request's session is closed after the response is sent. 4. `X-Accel-Buffering: no`. 5. `app.dependency_overrides[get_llm] = lambda: FakeLLM()`.
</details>

## Further reading

- FastAPI Tutorial — https://fastapi.tiangolo.com/tutorial/
- FastAPI Dependencies — https://fastapi.tiangolo.com/tutorial/dependencies/
- FastAPI Security — https://fastapi.tiangolo.com/tutorial/security/
- FastAPI Bigger Applications — https://fastapi.tiangolo.com/tutorial/bigger-applications/
- FastAPI Testing — https://fastapi.tiangolo.com/tutorial/testing/
- FastAPI in Containers — https://fastapi.tiangolo.com/deployment/docker/
- Starlette Responses (StreamingResponse) — https://www.starlette.io/responses/
- Uvicorn deployment — https://www.uvicorn.org/deployment/
- SQLAlchemy asyncio — https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- Alembic — https://alembic.sqlalchemy.org/
- Bedrock ConverseStream API — https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_ConverseStream.html
