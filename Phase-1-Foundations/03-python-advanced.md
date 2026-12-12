# Module 1.3 — Python Advanced

> Phase 1 · Foundations | Level: Beginner → Advanced | Est. time: 18 hours

## Why this matters for an FDE

GenAI systems spend most of their time **waiting**: for the LLM, for S3, for a vector database. Asyncio and concurrency turn a 3-hour batch into a 6-minute one. Pydantic turns messy LLM JSON output into safe, typed objects. A clean project layout, tests with mocked AWS (moto), linting and type checks are what make a customer's platform team say "yes, we can own this code". Retries with backoff are how you survive Bedrock throttling on launch day. This module is the difference between a demo and a production handover.

## Learning objectives

- [ ] Explain the event loop and write correct `async`/`await` code
- [ ] Limit concurrency with semaphores and handle timeouts and cancellation
- [ ] Choose between threads, processes and asyncio for a workload
- [ ] Validate and parse data with pydantic v2, including LLM structured output
- [ ] Manage settings with `pydantic-settings`
- [ ] Lay out a Python project with `pyproject.toml` and manage it with `uv` (or poetry)
- [ ] Write pytest tests with fixtures, parametrization, mocking and moto for AWS
- [ ] Use `ruff` and `mypy` locally and in CI
- [ ] Profile code and fix common performance problems
- [ ] Implement retries with exponential backoff and jitter correctly

---

## Part 1 — Basics

### 1.1 Concurrency vs parallelism

**Analogy:** A chef (one CPU core) making tea and toast.
- **Concurrency:** the chef starts the kettle, and *while waiting* puts bread in the toaster. One person, many tasks in progress.
- **Parallelism:** two chefs, each doing a task at the same moment.

| Workload type | Example | Bottleneck | Best tool |
|---------------|---------|-----------|-----------|
| I/O-bound | Calling Bedrock, S3, HTTP APIs, DB | Waiting on network/disk | `asyncio` or threads |
| CPU-bound | Parsing PDFs, computing embeddings locally, image resize | CPU | `multiprocessing` / `ProcessPoolExecutor` |
| Mixed | Download files then parse them | Both | async/threads for I/O + process pool for CPU |

**The GIL:** in standard CPython only one thread runs Python bytecode at a time (the Global Interpreter Lock). Threads still help for I/O because the GIL is released while waiting. For CPU work, use processes. (Python 3.13 has an experimental free-threaded build, but do not assume it in production yet.)

### 1.2 asyncio fundamentals

- `async def` defines a **coroutine function**. Calling it returns a coroutine object; it does not run yet.
- `await` pauses the coroutine until the awaited thing finishes, and lets the **event loop** run other tasks meanwhile.
- `asyncio.run(main())` starts the event loop.

```python
import asyncio
import time

async def call_llm(prompt: str, delay: float) -> str:
    await asyncio.sleep(delay)          # simulates network wait; never use time.sleep here
    return f"answer to {prompt!r}"

async def main() -> None:
    start = time.perf_counter()
    # sequential: 1 + 1 + 1 = 3 seconds
    for p in ["a", "b", "c"]:
        await call_llm(p, 1)
    print(f"sequential: {time.perf_counter() - start:.1f}s")

    start = time.perf_counter()
    # concurrent: ~1 second
    results = await asyncio.gather(*(call_llm(p, 1) for p in ["a", "b", "c"]))
    print(f"concurrent: {time.perf_counter() - start:.1f}s", results)

asyncio.run(main())
```

Output:

```
sequential: 3.0s
concurrent: 1.0s ["answer to 'a'", "answer to 'b'", "answer to 'c'"]
```

**Golden rule:** never call blocking code (`time.sleep`, `requests.get`, normal `boto3` calls, heavy CPU loops) inside `async def`. It freezes the whole loop. Use async libraries (`httpx.AsyncClient`, `aioboto3`, `asyncpg`) or push the blocking call to a thread with `asyncio.to_thread`.

```python
import asyncio
import time

def blocking_sdk_call(x: int) -> int:     # e.g. a boto3 call
    time.sleep(0.5)
    return x * 2

async def main() -> None:
    results = await asyncio.gather(*(asyncio.to_thread(blocking_sdk_call, i) for i in range(5)))
    print(results)   # [0, 2, 4, 6, 8] in ~0.5s

asyncio.run(main())
```

### 1.3 Threads and processes with concurrent.futures

`concurrent.futures` gives one simple API for both.

```python
import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed

def io_task(n: int) -> int:
    time.sleep(0.5)          # waiting on network
    return n

def cpu_task(n: int) -> int:
    return sum(i * i for i in range(n))   # pure CPU

if __name__ == "__main__":   # REQUIRED for ProcessPool on Windows/macOS
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = [pool.submit(io_task, i) for i in range(10)]
        done = [f.result() for f in as_completed(futures)]
    print(f"threads io: {time.perf_counter() - start:.2f}s, {len(done)} results")

    start = time.perf_counter()
    with ProcessPoolExecutor() as pool:   # defaults to number of CPUs
        out = list(pool.map(cpu_task, [3_000_000] * 8))
    print(f"processes cpu: {time.perf_counter() - start:.2f}s")
```

Notes:

- `as_completed` yields futures as they finish (good for progress bars). `pool.map` keeps input order.
- Arguments and results sent to processes must be **picklable** (no open files, no clients, no lambdas).
- boto3 **clients** are thread-safe; boto3 **sessions and resources** are not. Create one client and share it across threads, or one session per thread.

### 1.4 Pydantic basics

Pydantic (v2) **parses and validates** data using type hints. Think of it as a strict security guard at the door of your program: data that does not match the shape is stopped with a clear error.

```bash
pip install "pydantic>=2" pydantic-settings
```

```python
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, ValidationError

class Customer(BaseModel):
    id: int
    name: str = Field(min_length=1, max_length=100)
    tier: Literal["free", "pro", "enterprise"] = "free"

class Ticket(BaseModel):
    ticket_id: str = Field(pattern=r"^T-\d+$")
    customer: Customer
    text: str
    created_at: datetime
    tags: list[str] = []          # pydantic copies defaults safely, unlike plain functions

raw = {
    "ticket_id": "T-77",
    "customer": {"id": "42", "name": "Acme"},   # "42" is coerced to int 42
    "text": "Login fails",
    "created_at": "2024-05-01T10:00:00Z",       # string parsed to datetime
}
t = Ticket.model_validate(raw)
print(t.customer.id, type(t.customer.id), t.created_at.year)
print(t.model_dump_json())

try:
    Ticket.model_validate({"ticket_id": "X1", "customer": {"id": 1, "name": ""},
                           "text": "x", "created_at": "yesterday"})
except ValidationError as e:
    print(e.error_count(), "errors")
    for err in e.errors():
        print(err["loc"], err["msg"])
```

Output (abridged):

```
42 <class 'int'> 2024
{"ticket_id":"T-77","customer":{"id":42,"name":"Acme","tier":"free"},...}
3 errors
('ticket_id',) String should match pattern '^T-\d+$'
('customer', 'name') String should have at least 1 character
('created_at',) Input should be a valid datetime or date, ...
```

Notice the difference from dataclasses: pydantic **converts** compatible input (`"42"` → `42`, ISO string → `datetime`) and **rejects** incompatible input with a precise location for each error. Use `model_config = ConfigDict(strict=True)` if you want no conversion at all.

---

## Part 2 — Intermediate

### 2.1 Async patterns you will use every week

**Limit concurrency with a Semaphore.** Bedrock and most APIs have rate limits. Firing 10,000 requests at once gets you throttled. A semaphore is a **bouncer** that lets only N tasks in at a time.

```python
import asyncio
import random

sem = asyncio.Semaphore(5)              # at most 5 in-flight calls

async def classify(ticket_id: int) -> tuple[int, str]:
    async with sem:
        await asyncio.sleep(random.uniform(0.1, 0.3))   # pretend LLM call
        return ticket_id, random.choice(["billing", "technical"])

async def main() -> None:
    results = await asyncio.gather(*(classify(i) for i in range(20)))
    print(len(results), results[:3])

asyncio.run(main())
```

**Timeouts.** Never wait forever.

```python
import asyncio

async def slow() -> str:
    await asyncio.sleep(10)
    return "done"

async def main() -> None:
    try:
        async with asyncio.timeout(1.0):      # Python 3.11+
            await slow()
    except TimeoutError:
        print("gave up after 1s")
    # older style: await asyncio.wait_for(slow(), timeout=1.0)

asyncio.run(main())
```

**Error handling in gather.** By default, the first exception is raised and other results are lost. Use `return_exceptions=True` to collect everything:

```python
import asyncio

async def job(i: int) -> int:
    if i == 2:
        raise ValueError("bad input 2")
    await asyncio.sleep(0.1)
    return i

async def main() -> None:
    results = await asyncio.gather(*(job(i) for i in range(4)), return_exceptions=True)
    ok = [r for r in results if not isinstance(r, Exception)]
    failed = [r for r in results if isinstance(r, Exception)]
    print(ok, failed)     # [0, 1, 3] [ValueError('bad input 2')]

asyncio.run(main())
```

**TaskGroup (3.11+)** — structured concurrency. If one task fails, the others are cancelled and you get an `ExceptionGroup`:

```python
import asyncio

async def fetch(name: str, delay: float) -> str:
    await asyncio.sleep(delay)
    if name == "bad":
        raise RuntimeError("fetch failed")
    return name

async def main() -> None:
    try:
        async with asyncio.TaskGroup() as tg:
            t1 = tg.create_task(fetch("s3", 0.2))
            t2 = tg.create_task(fetch("bad", 0.1))
    except* RuntimeError as eg:              # except* handles ExceptionGroup
        print("errors:", [str(e) for e in eg.exceptions])

asyncio.run(main())
```

Use `TaskGroup` when tasks belong together ("all or nothing"). Use `gather(return_exceptions=True)` for batch jobs where you want partial success.

**Producer/consumer with a Queue** — the standard pattern for pipelines (read from S3 → call LLM → write to DynamoDB):

```python
import asyncio

async def producer(q: asyncio.Queue[int | None], n: int, workers: int) -> None:
    for i in range(n):
        await q.put(i)
    for _ in range(workers):
        await q.put(None)               # one "stop" signal per worker

async def worker(name: str, q: asyncio.Queue[int | None], out: list[str]) -> None:
    while True:
        item = await q.get()
        try:
            if item is None:
                return
            await asyncio.sleep(0.05)       # process item
            out.append(f"{name}:{item}")
        finally:
            q.task_done()

async def main() -> None:
    q: asyncio.Queue[int | None] = asyncio.Queue(maxsize=100)  # bounded = backpressure
    out: list[str] = []
    workers = 4
    async with asyncio.TaskGroup() as tg:
        tg.create_task(producer(q, 20, workers))
        for w in range(workers):
            tg.create_task(worker(f"w{w}", q, out))
    print(len(out), "items processed")

asyncio.run(main())
```

### 2.2 Pydantic for LLM structured output

LLMs return text. You ask for JSON, but sometimes you get extra prose, missing fields or wrong types. Pydantic is your safety net.

```python
import json
import re
from typing import Literal
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

class Classification(BaseModel):
    category: Literal["billing", "technical", "account", "other"]
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str = Field(max_length=200)
    needs_human: bool = False

    @field_validator("category", mode="before")
    @classmethod
    def normalise_category(cls, v: object) -> object:
        return v.strip().lower() if isinstance(v, str) else v

    @model_validator(mode="after")
    def low_confidence_needs_human(self) -> "Classification":
        if self.confidence < 0.6:
            self.needs_human = True
        return self

def extract_json(text: str) -> str:
    """LLMs sometimes wrap JSON in prose or Markdown code fences. Take the first {...} block."""
    m = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not m:
        raise ValueError("no JSON object found")
    return m.group(0)

FENCE = "`" * 3   # three backticks, written this way so this Markdown page renders correctly
llm_output = f"""Sure! Here is the result:
{FENCE}json
{{"category": " Billing ", "confidence": 0.55, "summary": "Customer charged twice"}}
{FENCE}"""

try:
    result = Classification.model_validate_json(extract_json(llm_output))
    print(result)
except (ValueError, ValidationError) as e:
    print("invalid LLM output -> retry with error message in prompt", e)

# The JSON schema can be sent to the model (tool use / structured output)
print(json.dumps(Classification.model_json_schema())[:120], "...")
```

Output:

```
category='billing' confidence=0.55 summary='Customer charged twice' needs_human=True
{"properties": {"category": {"enum": ["billing", "technical", "account", "other"], ...
```

**Pattern:** validate → on failure, send the validation error back to the LLM and ask it to fix the JSON (max 1–2 repair attempts) → else route to a human or a fallback.

Useful pydantic v2 API:

| Task | Method |
|------|--------|
| Dict → model | `Model.model_validate(d)` |
| JSON string → model | `Model.model_validate_json(s)` |
| Model → dict | `m.model_dump(exclude_none=True)` |
| Model → JSON | `m.model_dump_json()` |
| JSON Schema | `Model.model_json_schema()` |
| Validate a list etc. | `TypeAdapter(list[Model]).validate_python(data)` |
| Forbid unknown fields | `model_config = ConfigDict(extra="forbid")` |
| Immutable model | `model_config = ConfigDict(frozen=True)` |

### 2.3 Settings with pydantic-settings

```python
# settings.py
from functools import lru_cache
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="APP_", extra="ignore")

    aws_region: str = "us-east-1"
    model_id: str = "anthropic.claude-3-haiku-20240307-v1:0"
    max_concurrency: int = Field(default=8, ge=1, le=100)
    api_key: SecretStr | None = None       # printing shows '**********'
    debug: bool = False

@lru_cache
def get_settings() -> Settings:
    return Settings()

if __name__ == "__main__":
    import os
    os.environ["APP_MAX_CONCURRENCY"] = "16"
    s = get_settings()
    print(s.max_concurrency, s.api_key)   # 16 None
```

Env vars `APP_MAX_CONCURRENCY=abc` → startup fails with a clear validation error. That is what you want.

### 2.4 Project layout and packaging

A clean, standard layout makes your code easy to hand over.

```
ticket-classifier/
├── pyproject.toml          # single source of truth: metadata, deps, tool config
├── uv.lock                 # exact pinned versions (commit this)
├── README.md
├── .gitignore
├── src/
│   └── ticket_classifier/
│       ├── __init__.py
│       ├── config.py
│       ├── models.py
│       ├── llm.py
│       ├── pipeline.py
│       └── cli.py
└── tests/
    ├── conftest.py
    ├── test_models.py
    └── test_pipeline.py
```

The **src layout** prevents a classic bug: tests importing your local folder instead of the installed package, hiding packaging mistakes.

**pyproject.toml:**

```toml
[project]
name = "ticket-classifier"
version = "0.1.0"
description = "Classify support tickets with Amazon Bedrock"
requires-python = ">=3.11"
dependencies = [
    "boto3>=1.34",
    "pydantic>=2.6",
    "pydantic-settings>=2.2",
    "httpx>=0.27",
]

[project.optional-dependencies]
dev = ["pytest>=8", "pytest-asyncio>=0.23", "moto[s3,dynamodb]>=5", "ruff>=0.5", "mypy>=1.10"]

[project.scripts]
classify-tickets = "ticket_classifier.cli:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "ASYNC"]

[tool.mypy]
python_version = "3.11"
strict = true
packages = ["ticket_classifier"]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
```

**uv** (fast, modern, from Astral) — recommended:

```bash
# install uv: see https://docs.astral.sh/uv/
uv init --package ticket-classifier     # creates src layout + pyproject
cd ticket-classifier
uv add boto3 pydantic pydantic-settings httpx
uv add --dev pytest pytest-asyncio "moto[s3,dynamodb]" ruff mypy
uv run pytest                            # runs in the project venv automatically
uv run classify-tickets --help
uv lock                                  # update uv.lock
uv sync --frozen                         # CI/Docker: install exactly the lock file
uv build                                 # builds wheel + sdist into dist/
```

**poetry** equivalent:

```bash
poetry new --src ticket-classifier
poetry add boto3 pydantic
poetry add --group dev pytest moto ruff mypy
poetry install
poetry run pytest
poetry build
```

| Tool | Strengths | Notes |
|------|-----------|-------|
| pip + venv + requirements.txt | Built in, universal | No real lock of transitive deps unless you use pip-tools |
| uv | Extremely fast, lock file, manages Python versions | Newer, rapidly adopted |
| poetry | Mature, lock file, publishing | Slower; its own config section style |

### 2.5 Testing with pytest

**Why test?** So you can change code on Friday and still sleep. Customers trust code that comes with tests.

```python
# src/ticket_classifier/models.py
from pydantic import BaseModel, Field

class Usage(BaseModel):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)

    def cost_usd(self, in_price: float, out_price: float) -> float:
        return round(self.input_tokens / 1000 * in_price + self.output_tokens / 1000 * out_price, 6)
```

```python
# tests/test_models.py
import pytest
from pydantic import ValidationError
from ticket_classifier.models import Usage

def test_cost_basic() -> None:
    assert Usage(input_tokens=1000, output_tokens=1000).cost_usd(0.003, 0.015) == 0.018

@pytest.mark.parametrize(
    ("inp", "out", "expected"),
    [(0, 0, 0.0), (2000, 0, 0.006), (0, 2000, 0.03)],
)
def test_cost_table(inp: int, out: int, expected: float) -> None:
    assert Usage(input_tokens=inp, output_tokens=out).cost_usd(0.003, 0.015) == pytest.approx(expected)

def test_negative_tokens_rejected() -> None:
    with pytest.raises(ValidationError):
        Usage(input_tokens=-1, output_tokens=0)
```

**Fixtures** provide reusable setup:

```python
# tests/conftest.py
import pytest

@pytest.fixture
def sample_tickets() -> list[dict]:
    return [
        {"id": "T-1", "text": "charged twice"},
        {"id": "T-2", "text": "app crashes on login"},
    ]

@pytest.fixture
def tmp_jsonl(tmp_path, sample_tickets):          # tmp_path is a built-in fixture
    import json
    p = tmp_path / "tickets.jsonl"
    p.write_text("\n".join(json.dumps(t) for t in sample_tickets), encoding="utf-8")
    return p
```

**Async tests** with `pytest-asyncio` (`asyncio_mode = "auto"` in config):

```python
import asyncio

async def double_later(x: int) -> int:
    await asyncio.sleep(0)
    return x * 2

async def test_double_later() -> None:
    assert await double_later(4) == 8
```

### 2.6 Mocking

Mocking replaces a real dependency (LLM, network, clock) with a controllable fake.

```python
# src/ticket_classifier/llm.py
import json
import boto3

class BedrockLLM:
    def __init__(self, model_id: str, client=None) -> None:
        self.model_id = model_id
        self.client = client or boto3.client("bedrock-runtime")

    def complete(self, prompt: str) -> str:
        resp = self.client.converse(
            modelId=self.model_id,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": 256, "temperature": 0},
        )
        return resp["output"]["message"]["content"][0]["text"]
```

```python
# tests/test_llm.py
from unittest.mock import MagicMock
from ticket_classifier.llm import BedrockLLM

def test_complete_parses_converse_response() -> None:
    fake_client = MagicMock()
    fake_client.converse.return_value = {
        "output": {"message": {"content": [{"text": "billing"}]}}
    }
    llm = BedrockLLM("test-model", client=fake_client)

    assert llm.complete("charged twice") == "billing"
    fake_client.converse.assert_called_once()
    kwargs = fake_client.converse.call_args.kwargs
    assert kwargs["modelId"] == "test-model"
    assert kwargs["inferenceConfig"]["temperature"] == 0
```

Other tools:

- `monkeypatch.setenv("APP_DEBUG", "true")` — change env vars for one test.
- `unittest.mock.patch("module.name")` — patch where the name is **used**, not where it is defined.
- `side_effect=[Exception("throttle"), {"ok": 1}]` — first call raises, second returns.
- `botocore.stub.Stubber` — strict stub for boto3 clients, validates request shapes.

### 2.7 moto: testing AWS code without AWS

`moto` fakes AWS services in memory. Your boto3 code runs unchanged.

```python
# src/ticket_classifier/storage.py
import json
import boto3

def save_result(bucket: str, ticket_id: str, result: dict, s3=None) -> str:
    s3 = s3 or boto3.client("s3")
    key = f"results/{ticket_id}.json"
    s3.put_object(Bucket=bucket, Key=key, Body=json.dumps(result).encode(),
                  ContentType="application/json")
    return key

def list_result_keys(bucket: str, s3=None) -> list[str]:
    s3 = s3 or boto3.client("s3")
    keys: list[str] = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix="results/"):
        keys += [o["Key"] for o in page.get("Contents", [])]
    return keys
```

```python
# tests/test_storage.py
import json
import boto3
import pytest
from moto import mock_aws
from ticket_classifier.storage import save_result, list_result_keys

@pytest.fixture
def aws_env(monkeypatch):
    # Fake creds so nothing can ever hit a real account
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")

@pytest.fixture
def s3(aws_env):
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket="results-bucket")
        yield client

def test_save_and_list(s3) -> None:
    for i in range(3):
        save_result("results-bucket", f"T-{i}", {"category": "billing"}, s3=s3)
    keys = list_result_keys("results-bucket", s3=s3)
    assert sorted(keys) == ["results/T-0.json", "results/T-1.json", "results/T-2.json"]
    body = s3.get_object(Bucket="results-bucket", Key="results/T-0.json")["Body"].read()
    assert json.loads(body) == {"category": "billing"}
```

Notes:

- moto 5 uses a single `mock_aws` decorator/context manager (older versions had `mock_s3`, etc.).
- moto supports S3, DynamoDB, SQS, SNS, Lambda, IAM, Secrets Manager and many more. It does **not** run real Bedrock models — mock the Bedrock client with `MagicMock`/`Stubber` instead.
- Create the boto3 client **inside** the mock context.

---

## Part 3 — Advanced / Production

### 3.1 Linting, formatting and type checking

| Tool | Job | Command |
|------|-----|---------|
| `ruff format` | Formatter (Black-compatible) | `ruff format .` |
| `ruff check` | Linter (replaces flake8, isort, pyupgrade...) | `ruff check . --fix` |
| `mypy` | Static type checker | `mypy src` |
| `pre-commit` | Runs tools before each commit | `pre-commit install` |

Example mypy catch:

```python
def get_owner(ticket: dict[str, str]) -> str:
    return ticket.get("owner")   # mypy: Incompatible return value type (got "str | None", expected "str")
```

Example ruff catches: unused imports (`F401`), mutable default args (`B006`), `except:` bare (`E722`), blocking `time.sleep` in async functions (`ASYNC251`).

`.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.5.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.10.0
    hooks:
      - id: mypy
        additional_dependencies: [pydantic>=2]
```

CI step (GitHub Actions, see Module 1.8):

```yaml
- run: uv sync --frozen
- run: uv run ruff format --check .
- run: uv run ruff check .
- run: uv run mypy src
- run: uv run pytest -q --maxfail=1
```

### 3.2 Retries, backoff and jitter

Transient failures (throttling, 5xx, timeouts) are normal in the cloud. The right response is: **retry, wait longer each time, add randomness, and stop eventually.**

- **Exponential backoff:** wait 0.5s, 1s, 2s, 4s ...
- **Jitter:** add randomness so 1,000 clients do not all retry at the same instant (the "thundering herd").
- **Cap:** max wait (e.g. 20s) and max attempts (e.g. 5) or a total deadline.
- **Only retry safe things:** transient errors on idempotent operations.

"Full jitter" (recommended by AWS Architecture Blog): `sleep = random.uniform(0, min(cap, base * 2**attempt))`.

```python
import asyncio
import random
from typing import Awaitable, Callable, TypeVar

T = TypeVar("T")

class TransientError(Exception):
    pass

async def retry_async(
    fn: Callable[[], Awaitable[T]],
    *,
    attempts: int = 5,
    base: float = 0.5,
    cap: float = 20.0,
    retry_on: tuple[type[BaseException], ...] = (TransientError, TimeoutError),
) -> T:
    for attempt in range(attempts):
        try:
            return await fn()
        except retry_on:
            if attempt == attempts - 1:
                raise
            delay = random.uniform(0, min(cap, base * 2 ** attempt))
            await asyncio.sleep(delay)
    raise AssertionError("unreachable")

# demo
state = {"n": 0}

async def flaky() -> str:
    state["n"] += 1
    if state["n"] < 3:
        raise TransientError("ThrottlingException")
    return "ok"

print(asyncio.run(retry_async(flaky, base=0.01)), "after", state["n"], "calls")
# ok after 3 calls
```

**Use libraries in real projects:**

```python
# pip install tenacity
from tenacity import retry, stop_after_attempt, wait_random_exponential, retry_if_exception_type

@retry(stop=stop_after_attempt(5),
       wait=wait_random_exponential(multiplier=0.5, max=20),
       retry=retry_if_exception_type(TimeoutError),
       reraise=True)
def call_service() -> str:
    ...
```

**boto3 built-in retries** — configure them instead of stacking your own on top:

```python
import boto3
from botocore.config import Config

cfg = Config(
    retries={"max_attempts": 8, "mode": "adaptive"},  # "standard" or "adaptive" (client-side rate limiting)
    connect_timeout=5,
    read_timeout=60,
    max_pool_connections=50,           # match your thread/concurrency level
)
bedrock = boto3.client("bedrock-runtime", region_name="us-east-1", config=cfg)
```

Warning: retries multiply. If your code retries 5 times, boto3 retries 8 times, and an upstream Lambda retries 3 times, one failure can become 120 calls. Retry at **one** layer.

### 3.3 Performance and profiling

**Measure first, then optimise.** Guessing is usually wrong.

```python
import cProfile
import pstats
import io

def slow_dedupe(items: list[int]) -> list[int]:
    out: list[int] = []
    for x in items:
        if x not in out:        # O(n) each -> O(n^2)
            out.append(x)
    return out

def fast_dedupe(items: list[int]) -> list[int]:
    return list(dict.fromkeys(items))   # O(n), keeps order

data = list(range(5000)) * 2

pr = cProfile.Profile()
pr.enable()
slow_dedupe(data)
fast_dedupe(data)
pr.disable()
s = io.StringIO()
pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(5)
print(s.getvalue())
```

```bash
python -m timeit -s "d=list(range(5000))*2" "list(dict.fromkeys(d))"
python -m cProfile -o out.prof myscript.py     # then view with snakeviz out.prof
py-spy top --pid 12345                          # sample a live process (pip install py-spy)
python -X importtime -c "import boto3"          # find slow imports (Lambda cold starts)
```

| Tool | Use |
|------|-----|
| `timeit` | Micro-benchmark a small snippet |
| `cProfile` + `pstats`/snakeviz | Find hot functions in a program |
| `py-spy` | Sample a running process without code changes |
| `tracemalloc` | Find memory allocations |
| `-X importtime` | Debug slow startup / Lambda cold starts |

**Common wins for FDE workloads:**

1. **Concurrency for I/O** — usually 10–50x for LLM batch jobs. Far bigger than any micro-optimisation.
2. **Right data structure** — `set`/`dict` lookups instead of list scans.
3. **Batch API calls** — `DynamoDB BatchWriteItem`, S3 multipart, embedding APIs that accept many texts.
4. **Reuse clients and connections** — create boto3/httpx clients once (outside the Lambda handler).
5. **Cache** — `functools.lru_cache` for pure functions; Redis for cross-process (Module 1.7).
6. **Stream** — generators instead of lists; avoid loading whole files.
7. **Lazy imports** in Lambda for rarely used heavy modules.

### 3.4 Full example: async batch classifier with all the pieces

```python
# batch_classify.py — run: python batch_classify.py
import asyncio
import json
import logging
import random
import time
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("batch")

class TransientError(Exception):
    pass

class Ticket(BaseModel):
    id: str
    text: str

class Result(BaseModel):
    id: str
    category: Literal["billing", "technical", "account", "other"]
    confidence: float = Field(ge=0, le=1)

async def fake_llm(prompt: str) -> str:
    """Simulates an LLM with latency, throttling and occasional bad JSON."""
    await asyncio.sleep(random.uniform(0.05, 0.2))
    r = random.random()
    if r < 0.15:
        raise TransientError("ThrottlingException")
    if r < 0.20:
        return "Sorry, I cannot answer that."
    cat = "billing" if "charge" in prompt else "technical"
    return json.dumps({"category": cat, "confidence": round(random.uniform(0.5, 1), 2)})

async def with_retry(prompt: str, attempts: int = 4) -> str:
    for a in range(attempts):
        try:
            async with asyncio.timeout(5):
                return await fake_llm(prompt)
        except (TransientError, TimeoutError) as e:
            if a == attempts - 1:
                raise
            await asyncio.sleep(random.uniform(0, min(2.0, 0.1 * 2 ** a)))
            log.debug("retry %d after %s", a + 1, e)
    raise AssertionError

async def classify(t: Ticket, sem: asyncio.Semaphore) -> Result | None:
    async with sem:
        try:
            raw = await with_retry(f"Classify ticket: {t.text}")
            data = json.loads(raw)
            return Result(id=t.id, **data)
        except (json.JSONDecodeError, ValidationError):
            log.warning("bad output for %s -> human review", t.id)
        except TransientError:
            log.error("gave up on %s", t.id)
        return None

async def main(n: int = 200, concurrency: int = 20) -> None:
    random.seed(7)
    tickets = [Ticket(id=f"T-{i}", text="charged twice" if i % 3 == 0 else "app crash")
               for i in range(n)]
    sem = asyncio.Semaphore(concurrency)
    start = time.perf_counter()
    results = await asyncio.gather(*(classify(t, sem) for t in tickets))
    ok = [r for r in results if r]
    log.info("done %d/%d in %.2fs", len(ok), n, time.perf_counter() - start)

if __name__ == "__main__":
    asyncio.run(main())
```

Expected output (numbers vary): a few warnings for bad outputs, then
`INFO done 190/200 in 1.6s` — versus ~25 seconds sequentially.

---

## Real-world FDE scenario

**Customer:** An e-commerce retailer with 2 million product descriptions in S3 wants Bedrock to generate SEO titles and extract attributes (colour, material, size) as JSON, before the festival sale in 10 days.

**First attempt (customer's):** a `for` loop with boto3 `invoke_model`, one product at a time. Estimated runtime: 23 days. About 4% of outputs broke their downstream loader because the JSON was invalid.

**FDE approach and decisions:**

1. **Concurrency model:** The work is I/O-bound. The FDE used a `ThreadPoolExecutor(max_workers=32)` with one shared boto3 client (thread-safe) and `max_pool_connections=32`, because the customer's team was not comfortable with asyncio. Decision: *simplest model the team can operate*.
2. **Rate limits:** The account's Bedrock quota (tokens/min) was the real ceiling. A token-bucket limiter kept throughput just under quota; boto3 `adaptive` retry mode handled the rest. Throttles dropped from 30% to under 1%.
3. **Pydantic:** a `ProductAttributes` model with `Literal` enums for colours and `extra="forbid"`. Invalid outputs got one repair attempt with the validation error in the prompt; the rest (0.3%) went to a human review queue in DynamoDB.
4. **Idempotency:** results written to S3 as `results/{product_id}.json`. On restart, the job skipped IDs already present, so crashes cost minutes, not days.
5. **Tests:** moto for the S3/DynamoDB parts, `MagicMock` for Bedrock, and a parametrised test suite of 40 tricky LLM outputs (fences, trailing commas, wrong case) collected from the pilot run.
6. **Result:** 2 million products in 31 hours using Bedrock batch inference for the bulk and the real-time pipeline for re-runs. The customer's team took over the repo because it had `pyproject.toml`, `uv.lock`, CI with ruff/mypy/pytest, and a README.

---

## Common mistakes & how to avoid them

| Mistake | Effect | Fix |
|---------|--------|-----|
| `time.sleep` / `requests` / sync boto3 inside `async def` | Event loop blocked; no concurrency | Async libraries or `asyncio.to_thread` |
| `asyncio.gather` on 50,000 coroutines with no limit | Throttling, memory spikes, socket exhaustion | `Semaphore` or bounded queue + workers |
| Forgetting `await` | Coroutine never runs; "coroutine was never awaited" warning | Turn on ruff `ASYNC` rules, read warnings |
| Threads for CPU-heavy parsing | No speed-up due to GIL | `ProcessPoolExecutor` |
| Sharing a boto3 `Session`/resource across threads | Rare, confusing errors | Share a client, or one session per thread |
| Trusting LLM JSON | Crashes downstream | Pydantic validation + repair + fallback |
| Retrying non-idempotent writes blindly | Duplicate records / double charges | Idempotency keys; retry only safe ops |
| Retrying at every layer | Retry storms | Retry at one layer, with jitter and cap |
| Tests hitting real AWS | Slow, flaky, costs money, dangerous | moto + fake credentials |
| `patch()` targeting the wrong module path | Mock not applied | Patch where the name is looked up |
| Unpinned dependencies | "Works on my machine" | Lock file (`uv.lock`) and `--frozen` in CI |
| Optimising before profiling | Wasted effort | Profile first, fix the top hotspot |

## Best practices / strategies

- Decide the concurrency model by workload: I/O → asyncio/threads; CPU → processes. Measure.
- Always bound concurrency and always set timeouts. Unbounded anything eventually fails.
- Put pydantic models at every trust boundary: HTTP input, LLM output, config, external files.
- Use `src/` layout, `pyproject.toml`, and a lock file from day one, even for a "quick POC" — POCs become production.
- Make the test suite runnable offline in under a minute; CI must block merges on failures.
- Design for re-runs: idempotent writes, checkpointing, "skip if already done".
- Use `boto3` retry config (`adaptive`/`standard`) and do not add another retry layer on top.
- Keep a small "golden set" of real tricky inputs as parametrised tests (LLM regression tests).
- Turn on `mypy --strict` for new code; it pays back quickly in refactors.
- Prefer clear code over clever code. The customer's team must maintain it after you leave.

---

## Hands-on labs

### Lab 1 (Easy) — Pydantic model for LLM output

Write a `SentimentResult` model: `label` in `positive/negative/neutral`, `score` between -1 and 1, `reasons` list of 1–3 strings. Parse these LLM outputs and report which pass:

```python
outputs = [
    '{"label": "positive", "score": 0.8, "reasons": ["fast delivery"]}',
    '{"label": "POSITIVE", "score": 0.8, "reasons": ["x"]}',
    '{"label": "negative", "score": -2, "reasons": []}',
    'Here you go: {"label": "neutral", "score": 0, "reasons": ["ok"]}',
]
```

**Acceptance criteria**
- Label is case-insensitive (output 2 passes).
- Output 3 fails with 2 errors.
- Output 4 passes after JSON extraction.

<details><summary>Solution</summary>

```python
import re
from typing import Literal
from pydantic import BaseModel, Field, ValidationError, field_validator

class SentimentResult(BaseModel):
    label: Literal["positive", "negative", "neutral"]
    score: float = Field(ge=-1, le=1)
    reasons: list[str] = Field(min_length=1, max_length=3)

    @field_validator("label", mode="before")
    @classmethod
    def lower(cls, v):
        return v.lower() if isinstance(v, str) else v

def parse(text: str) -> SentimentResult:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError("no json")
    return SentimentResult.model_validate_json(m.group(0))

for o in outputs:
    try:
        print("OK  ", parse(o))
    except ValidationError as e:
        print("FAIL", e.error_count(), "errors")
```
</details>

### Lab 2 (Medium) — Async fetch with limits

Use `httpx.AsyncClient` to fetch `https://httpbin.org/delay/1` 20 times with at most 5 concurrent requests and a 3-second timeout per request. Print total time and the count of successes.

**Acceptance criteria**
- Total time ≈ 4–5 s (20 / 5 × ~1 s), not 20 s and not 1 s.
- Exceptions do not stop other requests (`return_exceptions=True` or try/except inside).
- One `AsyncClient` shared by all requests.

<details><summary>Solution</summary>

```python
import asyncio, time, httpx

async def main() -> None:
    sem = asyncio.Semaphore(5)
    async with httpx.AsyncClient(timeout=3.0) as client:
        async def one(i: int) -> int:
            async with sem:
                r = await client.get("https://httpbin.org/delay/1", params={"i": i})
                return r.status_code
        start = time.perf_counter()
        res = await asyncio.gather(*(one(i) for i in range(20)), return_exceptions=True)
    ok = sum(1 for r in res if r == 200)
    print(f"{ok}/20 ok in {time.perf_counter() - start:.1f}s")

asyncio.run(main())
```
</details>

### Lab 3 (Medium) — Test AWS code with moto

Write `archive_tickets(table_name, bucket)` that scans a DynamoDB table for items with `status = "closed"`, writes each to S3 as `archive/{id}.json`, then deletes it from the table. Test it with moto.

**Acceptance criteria**
- Handles DynamoDB scan pagination (`LastEvaluatedKey`).
- Test creates table + bucket in `mock_aws`, inserts 3 open and 5 closed tickets, runs the function, and asserts 5 objects in S3 and 3 items left.
- No real AWS credentials used.

<details><summary>Solution hints</summary>

```python
import json, boto3
from boto3.dynamodb.conditions import Attr

def archive_tickets(table_name: str, bucket: str) -> int:
    table = boto3.resource("dynamodb").Table(table_name)
    s3 = boto3.client("s3")
    kwargs = {"FilterExpression": Attr("status").eq("closed")}
    moved = 0
    while True:
        page = table.scan(**kwargs)
        for item in page["Items"]:
            s3.put_object(Bucket=bucket, Key=f"archive/{item['id']}.json",
                          Body=json.dumps(item, default=str))
            table.delete_item(Key={"id": item["id"]})
            moved += 1
        if "LastEvaluatedKey" not in page:
            return moved
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
```
Test: `create_table(TableName="t", KeySchema=[{"AttributeName":"id","KeyType":"HASH"}], AttributeDefinitions=[{"AttributeName":"id","AttributeType":"S"}], BillingMode="PAY_PER_REQUEST")`. Write to S3 *before* deleting — that order makes the job safe to re-run.
</details>

### Lab 4 (Hard) — Package a CLI with uv, tests, ruff and mypy

Create a `ticket-classifier` project with `uv init --package`. It must provide a `classify-tickets` command that reads a JSONL file, classifies with a pluggable LLM (`FakeLLM` by default; `BedrockLLM` with `--provider bedrock`), validates with pydantic, runs async with `--concurrency N`, and writes `results.jsonl` + `failures.jsonl`.

**Acceptance criteria**
- `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy src` (strict) all pass.
- `uv run pytest` passes offline with ≥ 8 tests including one async test and one using `MagicMock` for the Bedrock client.
- Re-running the command skips tickets already in `results.jsonl`.
- `uv build` produces a wheel.

<details><summary>Solution hints</summary>

- Structure: `config.py` (pydantic-settings), `models.py`, `llm.py` (Protocol + FakeLLM + BedrockLLM using `asyncio.to_thread` around boto3 `converse`), `pipeline.py` (semaphore + retry), `cli.py` (argparse + `asyncio.run`).
- Resume: load completed IDs into a `set` at start; filter input generator.
- For mypy strict with boto3, add `boto3-stubs[bedrock-runtime]` to dev deps or type the client as `Any`.
- Async test: `async def test_pipeline_skips_done(tmp_path): ...` with `asyncio_mode = "auto"`.
</details>

### Lab 5 (Hard) — Profile and speed up

You are given this function that takes 40 s on 200k tickets:

```python
def enrich(tickets, customers):
    out = []
    for t in tickets:
        for c in customers:                       # customers: list of dicts
            if c["id"] == t["customer_id"]:
                t = {**t, "tier": c["tier"]}
        if t["id"] not in [x["id"] for x in out]:
            out.append(t)
    return out
```

**Acceptance criteria**
- Profile with `cProfile` and record the top 2 hotspots.
- Rewrite to O(n) and show the runtime with `timeit` (< 1 s for 200k tickets, 50k customers).
- Output must be identical (same order, same content) — prove with a test.

<details><summary>Solution</summary>

```python
def enrich_fast(tickets, customers):
    tier_by_id = {c["id"]: c["tier"] for c in customers}   # O(m) once
    seen: set = set()
    out = []
    for t in tickets:
        if t["customer_id"] in tier_by_id:
            t = {**t, "tier": tier_by_id[t["customer_id"]]}
        if t["id"] not in seen:
            seen.add(t["id"])
            out.append(t)
    return out
```
Hotspots: the inner customer loop (O(n·m)) and the list rebuild for de-duplication (O(n²)). Note: if `customers` has duplicate IDs, the original keeps the *last* match; the dict comprehension also keeps the last — same behaviour.
</details>

---

## Interview questions

1. **When do you use asyncio, threads, or processes?**
<details><summary>Answer</summary>
asyncio for high-concurrency I/O with async-capable libraries; threads for I/O with blocking libraries (e.g. boto3) or simple pools; processes for CPU-bound work because of the GIL. Measure, and always bound concurrency.
</details>

2. **What happens if you call `time.sleep(2)` in an async function?**
<details><summary>Answer</summary>
It blocks the event loop thread, so no other coroutine runs for 2 seconds — concurrency is lost. Use `await asyncio.sleep(2)`, or run blocking code with `asyncio.to_thread`.
</details>

3. **How would you call an LLM API 100,000 times without getting throttled?**
<details><summary>Answer</summary>
Bounded concurrency (semaphore/worker pool) sized to quota, client-side rate limiting (token bucket on requests and tokens), retries with exponential backoff and full jitter on throttling, idempotent checkpointed outputs for resume, and consider provider batch APIs (e.g. Bedrock batch inference) for non-real-time work. Monitor throttle rate and latency.
</details>

4. **Why use pydantic for LLM outputs?**
<details><summary>Answer</summary>
LLM output is untrusted text. Pydantic parses and validates against a schema, coerces types, gives precise errors you can feed back to the model for repair, and generates JSON Schema for tool use / structured output prompts.
</details>

5. **Explain exponential backoff with jitter. Why jitter?**
<details><summary>Answer</summary>
After each failure, wait exponentially longer (base·2^n, capped). Jitter randomises the wait so many clients that failed at the same time do not retry in sync and overload the service again (thundering herd). Also cap attempts or total time.
</details>

6. **How do you test code that uses S3 and DynamoDB?**
<details><summary>Answer</summary>
Unit tests with moto's `mock_aws` and fake credentials: create resources in the fixture, run the code, assert on state. For strict request validation, botocore `Stubber`. Separate integration tests run against a real sandbox account in CI with least-privilege roles.
</details>

7. **What goes into `pyproject.toml`, and why use a lock file?**
<details><summary>Answer</summary>
Project metadata, dependencies (with compatible ranges), optional/dev dependencies, entry points, build backend, and tool config (ruff, mypy, pytest). The lock file pins exact versions of all transitive deps so every machine, CI run and Docker build is reproducible.
</details>

8. **What is the GIL and how does it affect you?**
<details><summary>Answer</summary>
The Global Interpreter Lock lets only one thread execute Python bytecode at a time in CPython. I/O-bound threads still help because the GIL is released during I/O; CPU-bound work needs multiple processes or native extensions that release the GIL (NumPy etc.).
</details>

9. **`asyncio.gather` vs `TaskGroup`?**
<details><summary>Answer</summary>
`gather` runs awaitables concurrently and returns results in order; with `return_exceptions=True` it collects errors (good for batch partial success). `TaskGroup` (3.11+) gives structured concurrency: if one task fails, siblings are cancelled and errors are raised as an `ExceptionGroup` — good for "all or nothing" work.
</details>

10. **How would you find why a Python service is slow?**
<details><summary>Answer</summary>
Reproduce and measure (latency percentiles), then profile: cProfile for a run, py-spy for a live process, tracemalloc for memory. Check for I/O waits, N+1 calls, missing connection reuse, blocking calls in async code, O(n²) algorithms. Fix the top hotspot, re-measure.
</details>

---

## Self-check

1. What does `asyncio.Semaphore(10)` guarantee?
2. Which executor would you use to parse 10,000 PDFs locally?
3. Which pydantic method parses a JSON string directly into a model?
4. In moto 5, what is the decorator/context manager called?
5. What does `ruff check --fix` do that `ruff format` does not?

<details><summary>Answers</summary>

1. At most 10 coroutines are inside the `async with sem` block at once. 2. `ProcessPoolExecutor` (CPU-bound). 3. `Model.model_validate_json()`. 4. `mock_aws`. 5. It finds and auto-fixes lint issues (unused imports, bugs patterns); `ruff format` only changes code style/layout.
</details>

## Further reading

- asyncio — https://docs.python.org/3/library/asyncio.html
- concurrent.futures — https://docs.python.org/3/library/concurrent.futures.html
- Python profilers — https://docs.python.org/3/library/profile.html
- Pydantic — https://docs.pydantic.dev/latest/
- pydantic-settings — https://docs.pydantic.dev/latest/concepts/pydantic_settings/
- Python Packaging User Guide (pyproject.toml) — https://packaging.python.org/en/latest/guides/writing-pyproject-toml/
- uv — https://docs.astral.sh/uv/
- Poetry — https://python-poetry.org/docs/
- pytest — https://docs.pytest.org/
- unittest.mock — https://docs.python.org/3/library/unittest.mock.html
- moto — https://docs.getmoto.org/
- Ruff — https://docs.astral.sh/ruff/
- mypy — https://mypy.readthedocs.io/
- boto3 retries — https://boto3.amazonaws.com/v1/documentation/api/latest/guide/retries.html
- Tenacity — https://tenacity.readthedocs.io/
