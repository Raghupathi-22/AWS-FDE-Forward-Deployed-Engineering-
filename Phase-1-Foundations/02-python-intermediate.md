# Module 1.2 — Python Intermediate

> Phase 1 · Foundations | Level: Beginner → Advanced | Est. time: 14 hours

## Why this matters for an FDE

Basic Python gets a script working once. Intermediate Python makes code that a customer's team can **read, extend and operate** after you leave. When you build a Bedrock-powered ticket classifier for a retailer, you will model data with dataclasses, wrap the LLM client in a class, add retries with decorators, stream large S3 files with generators, log in JSON for CloudWatch, and read configuration from environment variables so the same code runs in dev and prod. These are the daily tools of an FDE.

## Learning objectives

- [ ] Design classes with clear responsibilities, using inheritance and composition correctly
- [ ] Use `@dataclass` for data containers, including frozen and slotted variants
- [ ] Add type hints (`list[str]`, `X | None`, `TypedDict`, `Protocol`, generics)
- [ ] Write decorators, including decorators with arguments
- [ ] Use generators and `yield` to process large data lazily
- [ ] Write context managers with classes and with `contextlib`
- [ ] Configure the `logging` module properly (levels, handlers, JSON logs)
- [ ] Work with paths using `pathlib`
- [ ] Read and write JSON and CSV correctly
- [ ] Call HTTP APIs with `requests` and `httpx` with timeouts and error handling
- [ ] Manage configuration with environment variables and `.env` files

---

## Part 1 — Basics

### 1.1 Classes and objects (OOP)

A **class** is a blueprint; an **object** is a house built from that blueprint. The class says "every ticket has an id, text and priority"; each object is one real ticket.

```python
class Ticket:
    # class attribute: shared by all tickets
    VALID_PRIORITIES = ("low", "medium", "high", "critical")

    def __init__(self, ticket_id: str, text: str, priority: str = "medium") -> None:
        if priority not in self.VALID_PRIORITIES:
            raise ValueError(f"invalid priority: {priority}")
        # instance attributes: different for each ticket
        self.ticket_id = ticket_id
        self.text = text
        self.priority = priority

    def is_urgent(self) -> bool:
        return self.priority in ("high", "critical")

    def __repr__(self) -> str:      # developer-friendly text, used in logs/REPL
        return f"Ticket({self.ticket_id!r}, priority={self.priority!r})"

t = Ticket("T-1", "Card charged twice", "high")
print(t, t.is_urgent())
```

Output:

```
Ticket('T-1', priority='high') True
```

`self` is the object itself. Python passes it automatically when you call `t.is_urgent()`.

### 1.2 Properties, class methods and static methods

```python
class TokenBudget:
    def __init__(self, limit: int) -> None:
        self._limit = limit          # leading underscore = "internal, please don't touch"
        self._used = 0

    @property
    def remaining(self) -> int:      # access like an attribute: budget.remaining
        return self._limit - self._used

    def spend(self, n: int) -> None:
        if n > self.remaining:
            raise RuntimeError("budget exceeded")
        self._used += n

    @classmethod
    def from_dollars(cls, dollars: float, price_per_1k: float) -> "TokenBudget":
        # alternative constructor
        return cls(int(dollars / price_per_1k * 1000))

    @staticmethod
    def estimate_tokens(text: str) -> int:
        # rough rule: ~4 characters per token for English
        return max(1, len(text) // 4)

b = TokenBudget.from_dollars(1.0, 0.003)
b.spend(TokenBudget.estimate_tokens("hello world, how are you?"))
print(b.remaining)   # 333327
```

### 1.3 Inheritance vs composition

**Inheritance** = "is a". A `BedrockClient` **is an** `LLMClient`.
**Composition** = "has a". A `TicketClassifier` **has an** `LLMClient`.

Prefer composition. It is easier to test (you can pass a fake client) and avoids deep class trees.

```python
from abc import ABC, abstractmethod

class LLMClient(ABC):
    @abstractmethod
    def complete(self, prompt: str) -> str: ...

class FakeLLM(LLMClient):
    def complete(self, prompt: str) -> str:
        return "billing" if "charge" in prompt.lower() else "technical"

class TicketClassifier:
    def __init__(self, llm: LLMClient) -> None:   # composition: inject the client
        self.llm = llm

    def classify(self, text: str) -> str:
        return self.llm.complete(f"Classify: {text}").strip().lower()

clf = TicketClassifier(FakeLLM())
print(clf.classify("I was charged twice"))   # billing
```

`ABC` with `@abstractmethod` forbids creating an `LLMClient` directly and forces subclasses to implement `complete`.

### 1.4 Dunder (magic) methods

| Method | Called by | Example use |
|--------|-----------|-------------|
| `__init__` | `Ticket(...)` | Set up the object |
| `__repr__` | `repr(obj)`, REPL, logs | Debug text |
| `__str__` | `str(obj)`, `print` | User-friendly text |
| `__eq__` | `a == b` | Compare value |
| `__hash__` | `set`, dict keys | Must match `__eq__` |
| `__len__` | `len(obj)` | Size of a container |
| `__iter__` | `for x in obj` | Make it iterable |
| `__enter__/__exit__` | `with obj:` | Context manager |
| `__call__` | `obj()` | Callable objects |

### 1.5 Dataclasses

Writing `__init__`, `__repr__` and `__eq__` by hand is boring. `@dataclass` generates them for you.

```python
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

@dataclass
class Message:
    role: str
    content: str

@dataclass
class Conversation:
    session_id: str
    messages: list[Message] = field(default_factory=list)  # NOT = []
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def add(self, role: str, content: str) -> None:
        self.messages.append(Message(role, content))

c = Conversation("s-1")
c.add("user", "What is my balance?")
c.add("assistant", "Your balance is ₹12,400.")
print(len(c.messages), c.messages[0])
print(asdict(c)["messages"][1])
```

Output:

```
2 Message(role='user', content='What is my balance?')
{'role': 'assistant', 'content': 'Your balance is ₹12,400.'}
```

**Frozen and slotted dataclasses**

```python
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class ModelConfig:
    model_id: str
    temperature: float = 0.0
    max_tokens: int = 1024

    def __post_init__(self) -> None:
        if not 0 <= self.temperature <= 1:
            raise ValueError("temperature must be between 0 and 1")

cfg = ModelConfig("anthropic.claude-3-haiku-20240307-v1:0")
# cfg.temperature = 0.5  -> dataclasses.FrozenInstanceError
print(cfg)
```

- `frozen=True` makes it immutable and hashable — safe to share and use as a dict key.
- `slots=True` uses less memory and is a bit faster; also prevents typos like `cfg.temprature = 1`.
- `__post_init__` runs after the generated `__init__`; use it for validation.

For heavy validation of external input (API bodies, LLM JSON output), use **pydantic** (Module 1.3).

---

## Part 2 — Intermediate

### 2.1 Type hints

Type hints are **labels for humans and tools**. Python does not enforce them at runtime, but editors and `mypy` use them to catch bugs before you run the code.

```python
from typing import TypedDict, Literal, Protocol, Iterable, Callable, Any

Priority = Literal["low", "medium", "high"]       # only these strings allowed

class TicketDict(TypedDict):                       # shape of a dict (e.g. from JSON)
    id: str
    text: str
    priority: Priority

def count_urgent(tickets: Iterable[TicketDict]) -> int:
    return sum(1 for t in tickets if t["priority"] == "high")

def find_owner(team: dict[str, list[str]], user: str) -> str | None:  # may return None
    for name, members in team.items():
        if user in members:
            return name
    return None

Handler = Callable[[dict[str, Any]], str]           # type of a function

class SupportsComplete(Protocol):                   # "duck typing" with type checking
    def complete(self, prompt: str) -> str: ...

def run(llm: SupportsComplete, prompt: str) -> str:
    return llm.complete(prompt)                     # any object with .complete works
```

**Generics (Python 3.12 syntax, with a 3.11-compatible version):**

```python
# Python 3.11 compatible
from typing import TypeVar
T = TypeVar("T")

def first_or_default(items: list[T], default: T) -> T:
    return items[0] if items else default

# Python 3.12+ only:
# def first_or_default[T](items: list[T], default: T) -> T: ...
```

| Old style (avoid) | Modern style (3.10+) |
|-------------------|----------------------|
| `List[str]` | `list[str]` |
| `Dict[str, int]` | `dict[str, int]` |
| `Optional[str]` | `str \| None` |
| `Union[int, str]` | `int \| str` |

### 2.2 Decorators

A decorator is a **wrapper** around a function. Like putting a gift in a box: the gift (function) is the same, but the box adds something (timing, logging, retries, auth checks).

```python
import functools
import time

def timed(func):
    @functools.wraps(func)          # keeps the original name and docstring
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = (time.perf_counter() - start) * 1000
            print(f"{func.__name__} took {elapsed:.1f} ms")
    return wrapper

@timed
def summarize(text: str) -> str:
    time.sleep(0.1)                 # pretend to call an LLM
    return text[:20]

summarize("A very long ticket text about a failed payment")
# summarize took 100.2 ms
```

`@timed` above `def summarize` is the same as `summarize = timed(summarize)`.

**Decorator with arguments — a simple retry:**

```python
import functools
import random
import time

class ThrottlingError(Exception):
    pass

def retry(times: int = 3, delay: float = 0.1, exceptions: tuple[type[Exception], ...] = (Exception,)):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == times:
                        raise
                    print(f"attempt {attempt} failed: {e}; retrying")
                    time.sleep(delay * 2 ** (attempt - 1))   # exponential backoff
        return wrapper
    return decorator

@retry(times=4, exceptions=(ThrottlingError,))
def invoke_model(prompt: str) -> str:
    if random.random() < 0.6:
        raise ThrottlingError("Rate exceeded")
    return "ok"

random.seed(1)
print(invoke_model("hi"))
```

Built-in decorators you will use: `@property`, `@classmethod`, `@staticmethod`, `@functools.lru_cache`, `@functools.cache`, `@dataclass`.

```python
from functools import lru_cache

@lru_cache(maxsize=1024)
def embed(text: str) -> tuple[float, ...]:
    print("computing", text)
    return (len(text) / 10, 0.5)    # pretend embedding

embed("hello"); embed("hello")      # "computing" printed only once
print(embed.cache_info())
```

### 2.3 Iterators and generators

An **iterator** gives you one item at a time. A **generator** is the easy way to write one: a function that uses `yield`. It is like a **tap**: water (data) comes only when you open it, instead of filling a whole tank first.

```python
def read_chunks(text: str, size: int):
    """Split text into chunks for embedding. Yields lazily."""
    for start in range(0, len(text), size):
        yield text[start:start + size]

doc = "AWS Bedrock gives access to foundation models via API. " * 3
for i, chunk in enumerate(read_chunks(doc, 50)):
    print(i, repr(chunk))
```

**Generator pipelines** process huge data with tiny memory:

```python
import json
from typing import Iterator

def read_lines(path: str) -> Iterator[str]:
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield line

def parse(lines: Iterator[str]) -> Iterator[dict]:
    for line in lines:
        if line.strip():
            yield json.loads(line)

def only_high(records: Iterator[dict]) -> Iterator[dict]:
    return (r for r in records if r.get("priority") == "high")

def batched(items, n: int):
    batch = []
    for item in items:
        batch.append(item)
        if len(batch) == n:
            yield batch
            batch = []
    if batch:
        yield batch

with open("t.jsonl", "w", encoding="utf-8") as f:
    for i in range(7):
        f.write(json.dumps({"id": i, "priority": "high" if i % 2 else "low"}) + "\n")

for b in batched(only_high(parse(read_lines("t.jsonl"))), 2):
    print([r["id"] for r in b])
```

Output:

```
[1, 3]
[5]
```

Note: Python 3.12 adds `itertools.batched`. The hand-written version above works on 3.11.

Other useful `itertools`: `islice` (take first N), `chain` (join iterables), `groupby` (group sorted data), `count`.

### 2.4 Context managers

A context manager runs **setup code before** and **cleanup code after** a block, even if an error happens. `with open(...)` is the classic one.

```python
import time
from contextlib import contextmanager

@contextmanager
def timer(label: str):
    start = time.perf_counter()
    try:
        yield                      # the body of the with-block runs here
    finally:
        print(f"{label}: {(time.perf_counter() - start)*1000:.1f} ms")

with timer("embed batch"):
    sum(i * i for i in range(1_000_000))
```

**Class-based version** (gives you control over exceptions):

```python
class Transaction:
    def __init__(self, name: str) -> None:
        self.name = name

    def __enter__(self):
        print(f"BEGIN {self.name}")
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc_type is None:
            print("COMMIT")
        else:
            print(f"ROLLBACK because {exc!r}")
        return False                # False = do not suppress the exception

try:
    with Transaction("update-ticket"):
        raise ValueError("bad status")
except ValueError:
    pass
```

Output:

```
BEGIN update-ticket
ROLLBACK because ValueError('bad status')
```

Useful helpers from `contextlib`: `suppress(FileNotFoundError)`, `ExitStack` (many resources), `closing`.

### 2.5 Logging

`print` is for scripts you watch. `logging` is for programs that run without you — Lambda, ECS, batch jobs. Logs go to CloudWatch, where you search them at 2 a.m. during an incident.

| Level | Use for |
|-------|---------|
| `DEBUG` | Detailed internals (prompts, raw responses) — off in prod |
| `INFO` | Normal milestones: "processed 500 tickets" |
| `WARNING` | Something odd but handled: retry, fallback model |
| `ERROR` | An operation failed |
| `CRITICAL` | The whole service is unusable |

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)   # one logger per module

def process(ticket_id: str) -> None:
    logger.info("processing ticket %s", ticket_id)   # lazy formatting
    try:
        1 / 0
    except ZeroDivisionError:
        logger.exception("failed ticket %s", ticket_id)  # logs stack trace too

process("T-9")
```

**Structured (JSON) logging** — makes CloudWatch Logs Insights queries easy:

```python
import json
import logging
import sys

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        # extra fields passed via logger.info(..., extra={"ctx": {...}})
        if hasattr(record, "ctx"):
            payload.update(record.ctx)
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log = logging.getLogger("classifier")
log.handlers = [handler]
log.setLevel(logging.INFO)
log.propagate = False

log.info("llm call done", extra={"ctx": {"model": "haiku", "latency_ms": 412, "tokens": 233}})
```

Output:

```
{"ts": "2024-05-01T10:00:00", "level": "INFO", "logger": "classifier", "msg": "llm call done", "model": "haiku", "latency_ms": 412, "tokens": 233}
```

Rules: never log secrets, API keys or full customer PII. Use `%s` style arguments (lazy) rather than f-strings inside log calls in hot paths.

### 2.6 pathlib

`pathlib.Path` treats paths as objects. It works the same on Windows and Linux.

```python
from pathlib import Path

base = Path("data")
raw = base / "raw"                     # "/" joins paths
raw.mkdir(parents=True, exist_ok=True)

(raw / "a.txt").write_text("hello", encoding="utf-8")
(raw / "b.json").write_text('{"x": 1}', encoding="utf-8")

for p in sorted(raw.glob("*.json")):   # also rglob for recursive
    print(p.name, p.stem, p.suffix, p.stat().st_size)

p = raw / "a.txt"
print(p.exists(), p.is_file(), p.parent, p.resolve().is_absolute())
print(p.read_text(encoding="utf-8"))
print(p.with_suffix(".md").name)       # a.md
```

### 2.7 JSON and CSV

```python
import csv
import json
from pathlib import Path

tickets = [
    {"id": "T1", "customer": "Ravi", "text": "Refund, please", "amount": 499.0},
    {"id": "T2", "customer": "ಅನಿತಾ", "text": "App crash", "amount": 0},
]

# JSON: pretty file with Unicode kept readable
Path("tickets.json").write_text(json.dumps(tickets, indent=2, ensure_ascii=False), encoding="utf-8")
loaded = json.loads(Path("tickets.json").read_text(encoding="utf-8"))
print(loaded[1]["customer"])

# CSV: newline="" is required by the csv module to avoid blank lines on Windows
with open("tickets.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["id", "customer", "text", "amount"])
    writer.writeheader()
    writer.writerows(tickets)          # "Refund, please" gets quoted correctly

with open("tickets.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        print(row["id"], row["text"], float(row["amount"]))   # CSV values are strings!
```

**Serialising non-standard types** (datetime, Decimal, dataclass):

```python
import json
from dataclasses import dataclass, asdict, is_dataclass
from datetime import datetime, timezone
from decimal import Decimal

def default(o):
    if isinstance(o, datetime):
        return o.isoformat()
    if isinstance(o, Decimal):
        return str(o)
    if is_dataclass(o):
        return asdict(o)
    raise TypeError(f"not serializable: {type(o)}")

@dataclass
class Invoice:
    amount: Decimal
    at: datetime

print(json.dumps(Invoice(Decimal("10.50"), datetime(2024, 1, 1, tzinfo=timezone.utc)), default=default))
# {"amount": "10.50", "at": "2024-01-01T00:00:00+00:00"}
```

Note: DynamoDB via boto3 returns numbers as `Decimal`, so this pattern is common in Lambda.

---

## Part 3 — Advanced / Production

### 3.1 HTTP clients: requests and httpx

Install: `pip install requests httpx`.

| Feature | `requests` | `httpx` |
|---------|-----------|---------|
| Sync API | Yes | Yes |
| Async API | No | Yes (`AsyncClient`) |
| HTTP/2 | No | Yes (optional) |
| Default timeout | **None (waits forever!)** | 5 seconds |
| Ecosystem | Huge, mature | Modern, very compatible API |

**Always set a timeout.** A missing timeout is one of the most common production bugs: one slow server freezes your whole worker.

```python
import requests

session = requests.Session()            # reuses TCP connections (faster)
session.headers.update({"User-Agent": "fde-demo/1.0"})

try:
    r = session.get(
        "https://httpbin.org/get",
        params={"q": "bedrock"},
        timeout=(3.05, 10),             # (connect timeout, read timeout)
    )
    r.raise_for_status()                # raises for 4xx/5xx
    data = r.json()
    print(r.status_code, data["args"])
except requests.Timeout:
    print("timed out")
except requests.HTTPError as e:
    print("HTTP error", e.response.status_code, e.response.text[:200])
except requests.RequestException as e:
    print("network problem", e)
```

**Retries with urllib3 Retry** (requests):

```python
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

retry = Retry(
    total=5,
    backoff_factor=0.5,                         # 0.5, 1, 2, 4 ... seconds
    status_forcelist=(429, 500, 502, 503, 504),
    allowed_methods=frozenset({"GET", "PUT", "DELETE"}),  # not POST unless idempotent
    respect_retry_after_header=True,
)
s = requests.Session()
s.mount("https://", HTTPAdapter(max_retries=retry))
```

**httpx sync and async:**

```python
import asyncio
import httpx

def sync_call() -> None:
    with httpx.Client(timeout=10.0, base_url="https://httpbin.org") as client:
        r = client.post("/post", json={"prompt": "hello"})
        r.raise_for_status()
        print(r.json()["json"])

async def async_calls() -> None:
    async with httpx.AsyncClient(timeout=10.0) as client:
        urls = [f"https://httpbin.org/get?i={i}" for i in range(3)]
        responses = await asyncio.gather(*(client.get(u) for u in urls))
        print([r.status_code for r in responses])

if __name__ == "__main__":
    sync_call()
    asyncio.run(async_calls())
```

(asyncio is covered in detail in Module 1.3.)

### 3.2 Environment variables and configuration

The **Twelve-Factor App** rule: config that changes between environments (dev/stage/prod) lives in **environment variables**, not in code. Secrets live in AWS Secrets Manager or SSM Parameter Store, and are injected at runtime.

```python
import os

region = os.environ.get("AWS_REGION", "us-east-1")       # optional with default
model_id = os.environ["MODEL_ID"]                         # required: KeyError if missing
debug = os.getenv("DEBUG", "false").lower() in {"1", "true", "yes"}
max_tokens = int(os.getenv("MAX_TOKENS", "1024"))         # env vars are always strings
```

Set them:

```bash
# Linux/macOS
export MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0
# PowerShell
$env:MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"
```

**A typed, validated config object** (fail fast at startup, not at the first request):

```python
import os
from dataclasses import dataclass

class ConfigError(Exception):
    pass

def _bool(v: str) -> bool:
    return v.strip().lower() in {"1", "true", "yes", "on"}

@dataclass(frozen=True)
class Settings:
    model_id: str
    aws_region: str = "us-east-1"
    max_tokens: int = 1024
    debug: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        missing = [k for k in ("MODEL_ID",) if not os.getenv(k)]
        if missing:
            raise ConfigError(f"missing env vars: {', '.join(missing)}")
        try:
            return cls(
                model_id=os.environ["MODEL_ID"],
                aws_region=os.getenv("AWS_REGION", "us-east-1"),
                max_tokens=int(os.getenv("MAX_TOKENS", "1024")),
                debug=_bool(os.getenv("DEBUG", "false")),
            )
        except ValueError as e:
            raise ConfigError(f"bad config value: {e}") from e

os.environ.setdefault("MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
settings = Settings.from_env()
print(settings)
```

**.env files for local development** (`pip install python-dotenv`):

```python
# .env  (add to .gitignore!)
# MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0
# DEBUG=true

from dotenv import load_dotenv
load_dotenv()          # loads .env into os.environ; does NOT override existing vars
```

In Module 1.3 you will see `pydantic-settings`, which does all of this with validation in a few lines.

### 3.3 Putting it together: a production-style LLM client wrapper

This example combines dataclasses, a Protocol, a retry decorator, logging, config and httpx. It calls an OpenAI-compatible HTTP endpoint (many gateways in front of Bedrock expose this shape). For the demo it uses a fake transport, so it runs offline.

```python
# llm_client.py
from __future__ import annotations

import functools
import json
import logging
import time
from dataclasses import dataclass
from typing import Callable, TypeVar

import httpx

log = logging.getLogger("llm")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

T = TypeVar("T")

class RetryableError(Exception):
    pass

def retry(times: int = 3, base_delay: float = 0.2) -> Callable[[Callable[..., T]], Callable[..., T]]:
    def deco(fn: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(fn)
        def wrapper(*a, **kw) -> T:
            for attempt in range(1, times + 1):
                try:
                    return fn(*a, **kw)
                except RetryableError as e:
                    if attempt == times:
                        raise
                    wait = base_delay * 2 ** (attempt - 1)
                    log.warning("retryable error=%s attempt=%d wait=%.2fs", e, attempt, wait)
                    time.sleep(wait)
            raise AssertionError("unreachable")
        return wrapper
    return deco

@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: float

class LLMClient:
    def __init__(self, base_url: str, api_key: str, model: str,
                 transport: httpx.BaseTransport | None = None) -> None:
        self.model = model
        self._http = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=httpx.Timeout(30.0, connect=5.0),
            transport=transport,
        )

    def __enter__(self) -> "LLMClient":
        return self

    def __exit__(self, *exc) -> None:
        self._http.close()

    @retry(times=3)
    def complete(self, prompt: str, max_tokens: int = 256) -> Completion:
        start = time.perf_counter()
        r = self._http.post("/v1/chat/completions", json={
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        })
        if r.status_code in (429, 500, 502, 503, 504):
            raise RetryableError(f"status {r.status_code}")
        r.raise_for_status()
        body = r.json()
        result = Completion(
            text=body["choices"][0]["message"]["content"],
            input_tokens=body["usage"]["prompt_tokens"],
            output_tokens=body["usage"]["completion_tokens"],
            latency_ms=(time.perf_counter() - start) * 1000,
        )
        log.info("completion model=%s in=%d out=%d", self.model,
                 result.input_tokens, result.output_tokens)
        return result

# ---- offline demo using a fake transport ----
calls = {"n": 0}

def fake_handler(request: httpx.Request) -> httpx.Response:
    calls["n"] += 1
    if calls["n"] == 1:
        return httpx.Response(429, json={"error": "rate limited"})
    prompt = json.loads(request.content)["messages"][0]["content"]
    return httpx.Response(200, json={
        "choices": [{"message": {"content": f"echo: {prompt}"}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 3},
    })

if __name__ == "__main__":
    with LLMClient("https://gateway.example.com", "test-key", "claude-3-haiku",
                   transport=httpx.MockTransport(fake_handler)) as llm:
        print(llm.complete("hello").text)
```

Output:

```
WARNING llm retryable error=status 429 attempt=1 wait=0.20s
INFO llm completion model=claude-3-haiku in=5 out=3
echo: hello
```

Why this design is production-friendly:

- The HTTP client is created once and reused (connection pooling).
- Timeouts are explicit.
- Only **retryable** errors are retried, with exponential backoff.
- The result is a frozen dataclass — clear, typed, immutable.
- `transport` injection makes it testable without network.
- Logs include model and token counts (cost tracking) but not the prompt (may contain PII).

---

## Real-world FDE scenario

**Customer:** A national hospital chain wants to summarise discharge notes with an LLM so doctors can review them faster.

**Situation:** Their data scientist built a notebook: a global variable holds the API key, a `for` loop calls the API with `requests.post` (no timeout), results are `print`ed, and notes are loaded with `json.load` from a 6 GB file. It works on 50 notes. It fails on the full data: the process hangs for hours, memory explodes, and nobody can tell which notes failed.

**What the FDE changed:**

1. **Config:** moved the endpoint, model and key to environment variables, loaded via a frozen `Settings` dataclass. The key itself is pulled from AWS Secrets Manager at container start, never hard-coded.
2. **Generators:** replaced `json.load` with a generator pipeline: `read_lines → parse → filter_valid → batched(20)`. Memory fell from 9 GB to 120 MB.
3. **HTTP:** a single `httpx.Client` with `timeout=30s` and a retry decorator only for 429/5xx. Hangs disappeared.
4. **Dataclasses:** `Note` and `Summary` dataclasses replaced loose dicts, catching two field-name typos during review.
5. **Logging:** JSON logs with `note_id`, `latency_ms`, `tokens`, `status`. **No note text in logs** (patient data/PHI). The ops team built a CloudWatch dashboard from these fields in an hour.
6. **Context manager:** the output writer was a context manager that wrote to a temp file and renamed on success, so a crash never left a half-written file.

**Decision log:** The customer asked "why not just print?" — The FDE showed that with JSON logs they could answer "which notes failed and why" with one Logs Insights query. That convinced the hospital's platform team to adopt the same logging format for all their GenAI services.

---

## Common mistakes & how to avoid them

| Mistake | Effect | Fix |
|---------|--------|-----|
| `requests.get(url)` without `timeout` | Worker hangs forever | Always pass `timeout=` |
| Dataclass field `tags: list = []` | `ValueError` at class creation | `field(default_factory=list)` |
| Decorator without `functools.wraps` | Wrong `__name__`, broken docs/tracing | Always use `@functools.wraps(func)` |
| Re-using an exhausted generator | Second loop yields nothing | Recreate it, or convert to a list if small |
| `logging.basicConfig` inside a library | Hijacks the app's logging | Libraries only call `getLogger(__name__)` |
| Logging secrets / PII | Compliance breach | Redact; log IDs not content |
| CSV opened without `newline=""` | Blank lines on Windows, broken quoting | `open(..., newline="", encoding="utf-8")` |
| Treating CSV values as numbers | `"10" + "5" == "105"` | Convert explicitly |
| Reading env vars deep inside code | Failures appear at random times | Load and validate config once at startup |
| Deep inheritance trees | Hard to change, hard to test | Prefer composition + Protocols |
| Retrying every exception incl. 400 | Wastes money, hides bugs | Retry only transient errors |

## Best practices / strategies

- Model external data with dataclasses (internal) or pydantic (boundary/untrusted input).
- Inject dependencies (clients, config) through constructors; it makes testing trivial.
- Use `Protocol` for interfaces so test fakes do not need inheritance.
- Turn on type checking in your editor from day one; add `mypy` in CI (Module 1.3).
- Use generators for anything that might be large: S3 listings, DB rows, file lines, paginated APIs.
- Create one HTTP client per process and reuse it; close it on shutdown.
- Make log lines machine-readable (JSON) and include a correlation/request ID.
- Keep secrets out of code, `.env` files out of git, and use Secrets Manager/SSM in AWS.
- Write atomic file outputs: write to `file.tmp`, then `Path.replace()` to the final name.
- Prefer `pathlib` over `os.path` for new code.

---

## Hands-on labs

### Lab 1 (Easy) — Dataclass models

Create `Ticket` (id, customer, text, priority, created_at) and `TicketBatch` (batch_id, tickets list) dataclasses. `Ticket` must validate that `priority` is one of `low/medium/high` in `__post_init__`. `TicketBatch` must have a method `urgent()` returning only high-priority tickets.

**Acceptance criteria**
- `Ticket("1","c","t","urgent")` raises `ValueError`.
- `created_at` defaults to now in UTC.
- `asdict(batch)` works and can be passed to `json.dumps` with a `default` function.

<details><summary>Solution</summary>

```python
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
import json

@dataclass
class Ticket:
    id: str
    customer: str
    text: str
    priority: str = "medium"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if self.priority not in {"low", "medium", "high"}:
            raise ValueError(f"bad priority {self.priority}")

@dataclass
class TicketBatch:
    batch_id: str
    tickets: list[Ticket] = field(default_factory=list)

    def urgent(self) -> list[Ticket]:
        return [t for t in self.tickets if t.priority == "high"]

b = TicketBatch("b1", [Ticket("1", "acme", "down!", "high"), Ticket("2", "acme", "q")])
print(len(b.urgent()))
print(json.dumps(asdict(b), default=lambda o: o.isoformat()))
```
</details>

### Lab 2 (Medium) — Decorators: timing + call counting

Write a decorator `@instrument(name: str)` that logs (with `logging`) the function name, duration in ms, and whether it succeeded or raised. It must keep a per-function counter of calls and failures accessible as `func.stats` (a dict).

**Acceptance criteria**
- Uses `functools.wraps`.
- Exceptions are re-raised, not swallowed.
- After 3 successful calls and 1 failure, `func.stats == {"calls": 4, "failures": 1}`.

<details><summary>Solution</summary>

```python
import functools, logging, time
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("instrument")

def instrument(name: str):
    def deco(fn):
        stats = {"calls": 0, "failures": 0}
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            stats["calls"] += 1
            start = time.perf_counter()
            ok = True
            try:
                return fn(*a, **kw)
            except Exception:
                ok = False
                stats["failures"] += 1
                raise
            finally:
                log.info("%s.%s ok=%s ms=%.1f", name, fn.__name__, ok,
                         (time.perf_counter() - start) * 1000)
        wrapper.stats = stats
        return wrapper
    return deco

@instrument("svc")
def div(a, b): return a / b

for x in (1, 2, 3): div(x, 1)
try: div(1, 0)
except ZeroDivisionError: pass
assert div.stats == {"calls": 4, "failures": 1}
```
</details>

### Lab 3 (Medium) — Generator pipeline for S3-style files

You have a folder `exports/` with many `.jsonl` files (simulate S3 objects). Write generators: `list_files(folder)`, `read_records(paths)`, `dedupe(records, key="id")`, `batched(records, n)`. Then print the number of batches of 25 and total unique records.

**Acceptance criteria**
- Only one file is open at a time.
- `dedupe` uses a `set` and yields lazily.
- Works on 100,000 records with flat memory usage.

<details><summary>Solution hints</summary>

```python
import json
from pathlib import Path
from typing import Iterator, Iterable

def list_files(folder: str) -> Iterator[Path]:
    yield from sorted(Path(folder).glob("*.jsonl"))

def read_records(paths: Iterable[Path]) -> Iterator[dict]:
    for p in paths:
        with p.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)

def dedupe(records: Iterable[dict], key: str = "id") -> Iterator[dict]:
    seen: set = set()
    for r in records:
        if r[key] not in seen:
            seen.add(r[key])
            yield r

def batched(items: Iterable, n: int) -> Iterator[list]:
    batch = []
    for it in items:
        batch.append(it)
        if len(batch) == n:
            yield batch
            batch = []
    if batch:
        yield batch
```
Generate test files with a loop writing overlapping ids into 4 files, then count with `sum(1 for _ in ...)`.
</details>

### Lab 4 (Hard) — Config + HTTP client + JSON logs

Build `weather_cli.py` (or any public API, e.g. `https://httpbin.org`) that:

1. Loads `Settings` from env (`API_BASE_URL` required, `TIMEOUT_S` default 5, `LOG_LEVEL` default INFO) and fails fast with a clear message.
2. Uses one `httpx.Client` inside a context manager.
3. Retries only on 429/5xx with exponential backoff (max 3 attempts).
4. Logs JSON lines with `request_id` (uuid4), `status`, `latency_ms`.
5. Has a test using `httpx.MockTransport` that returns 503 twice then 200, and asserts 3 calls happened.

**Acceptance criteria**
- No `print` used except for the final result.
- Running without `API_BASE_URL` exits with code 2 and a one-line error.
- The test passes offline.

<details><summary>Solution hints</summary>

- Reuse `JsonFormatter` from Part 2.5 and `LLMClient` structure from Part 3.3.
- For exit code: `except ConfigError as e: print(e, file=sys.stderr); sys.exit(2)`.
- Mock transport counting calls:

```python
calls = []
def handler(req):
    calls.append(req)
    return httpx.Response(503 if len(calls) < 3 else 200, json={"ok": True})
client = httpx.Client(transport=httpx.MockTransport(handler), base_url="https://x")
```
- Assert `len(calls) == 3` after your retry-wrapped call.
</details>

---

## Interview questions

1. **When would you use a dataclass vs a regular class vs pydantic?**
<details><summary>Answer</summary>
Dataclass: simple internal data containers with little validation. Regular class: objects with significant behaviour and internal state (clients, services). Pydantic: data that crosses a trust boundary (API requests, LLM JSON output, config) where you need parsing, coercion and validation with clear errors.
</details>

2. **Explain how a decorator works.**
<details><summary>Answer</summary>
A decorator is a callable that takes a function and returns a new function (usually a wrapper that calls the original). `@d` above `def f` means `f = d(f)`. Decorators with arguments add one more level: `d(args)` returns the real decorator. Use `functools.wraps` to keep metadata.
</details>

3. **What is the difference between a generator and a list?**
<details><summary>Answer</summary>
A list stores all items in memory and can be iterated many times. A generator produces items lazily on demand, uses constant memory, and can be iterated once. Generators suit large or infinite streams like file lines or paginated API results.
</details>

4. **How do you guarantee cleanup even if an exception occurs?**
<details><summary>Answer</summary>
Use a context manager (`with`) or `try/finally`. Context managers wrap setup/teardown in `__enter__/__exit__` or a `@contextmanager` generator with `try/finally` around `yield`.
</details>

5. **Why prefer composition over inheritance?**
<details><summary>Answer</summary>
Composition keeps classes small and loosely coupled; you can swap parts (e.g. a fake LLM client in tests) without changing the class hierarchy. Inheritance creates tight coupling and fragile base-class problems when the parent changes.
</details>

6. **What is wrong with `requests.get(url)` in production?**
<details><summary>Answer</summary>
No timeout — it can block forever. Also no retry policy, no connection reuse (no Session), and no status check (`raise_for_status`). Fix: shared Session/Client, explicit connect/read timeout, retries for transient errors only, and error handling.
</details>

7. **How should a Python service handle configuration across dev/stage/prod?**
<details><summary>Answer</summary>
Read config from environment variables into a typed, validated settings object at startup (fail fast). Keep secrets in Secrets Manager/SSM and inject at runtime. Use `.env` only for local dev and never commit it. Same artifact, different config per environment.
</details>

8. **What are `logging` best practices for a Lambda or container?**
<details><summary>Answer</summary>
Log to stdout; use `getLogger(__name__)`; structured JSON with fields like request ID, latency, model, tokens; appropriate levels; `logger.exception` inside except blocks; no secrets/PII; configure logging once in the application entrypoint, not in libraries.
</details>

9. **What does `__hash__` have to do with `__eq__`?**
<details><summary>Answer</summary>
Objects that compare equal must have the same hash, so they behave correctly in sets and dict keys. If you define `__eq__` without `__hash__`, Python sets `__hash__` to `None` (unhashable). Frozen dataclasses generate both consistently.
</details>

---

## Self-check

1. What does `field(default_factory=list)` solve?
2. What does `yield` do differently from `return`?
3. Which logging level would you use for "retrying after throttling"?
4. How do you join two paths with `pathlib`?
5. Why does `os.environ["MAX_TOKENS"] + 1` fail?

<details><summary>Answers</summary>

1. It gives each instance its own new list (avoids the shared mutable default). 2. `yield` pauses the function and produces a value, resuming on the next request; `return` ends it. 3. `WARNING`. 4. `Path("a") / "b"`. 5. Environment variables are always strings; convert with `int(...)`.
</details>

## Further reading

- Classes tutorial — https://docs.python.org/3/tutorial/classes.html
- dataclasses — https://docs.python.org/3/library/dataclasses.html
- typing — https://docs.python.org/3/library/typing.html
- functools — https://docs.python.org/3/library/functools.html
- itertools — https://docs.python.org/3/library/itertools.html
- contextlib — https://docs.python.org/3/library/contextlib.html
- Logging HOWTO — https://docs.python.org/3/howto/logging.html
- pathlib — https://docs.python.org/3/library/pathlib.html
- json — https://docs.python.org/3/library/json.html
- csv — https://docs.python.org/3/library/csv.html
- Requests — https://requests.readthedocs.io/
- HTTPX — https://www.python-httpx.org/
