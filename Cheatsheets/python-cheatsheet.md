# Python Cheatsheet (for FDE work and interviews)

> Python 3.11+ idioms you'll use in coding interviews, Lambda functions, FastAPI services, evals and data scripts.

---

## 1. Core syntax refresher

```python
# Variables & types
name: str = "Ravi"; count: int = 3; ratio: float = 0.75; ok: bool = True; nothing = None

# f-strings
print(f"{name} has {count} items ({ratio:.1%})")       # Ravi has 3 items (75.0%)
print(f"{1234567.891:,.2f}")                           # 1,234,567.89

# Conditional expression, walrus
label = "big" if count > 2 else "small"
if (n := len(name)) > 3: print(n)

# match (3.10+)
match event.get("type"):
    case "created": handle_create(event)
    case "deleted" | "removed": handle_delete(event)
    case _: pass
```

## 2. Collections

```python
# list
xs = [3, 1, 2]; xs.append(4); xs.sort(); xs.sort(key=lambda x: -x); ys = sorted(xs, reverse=True)
xs[-1]; xs[1:3]; xs[::-1]
squares = [x * x for x in range(5) if x % 2 == 0]

# dict
d = {"a": 1}; d.get("b", 0); d.setdefault("c", []).append(1)
for k, v in d.items(): ...
merged = d | {"z": 9}                                   # 3.9+
inv = {v: k for k, v in d.items() if isinstance(v, int)}

# set
s = {1, 2}; s.add(3); s & {2, 3}; s | {4}; s - {1}

# tuple unpacking
a, b = b, a
first, *rest = [1, 2, 3]
```

### `collections` and `heapq`, `bisect`, `itertools`

```python
from collections import Counter, defaultdict, deque, OrderedDict
Counter("banana").most_common(2)            # [('a', 3), ('n', 2)]
g = defaultdict(list); g["k"].append(1)
q = deque([1, 2]); q.appendleft(0); q.popleft(); q.pop()
od = OrderedDict(); od["a"] = 1; od.move_to_end("a"); od.popitem(last=False)

import heapq
h = []; heapq.heappush(h, (2, "b")); heapq.heappush(h, (1, "a")); heapq.heappop(h)  # (1,'a')
heapq.nlargest(3, nums); heapq.nsmallest(3, pts, key=lambda p: p[0]**2 + p[1]**2)
# max-heap: push -value

import bisect
i = bisect.bisect_left(sorted_list, x)       # insertion index

import itertools
itertools.combinations([1, 2, 3], 2); itertools.permutations("abc")
itertools.product([0, 1], repeat=3); itertools.accumulate([1, 2, 3])   # 1,3,6
for k, grp in itertools.groupby(sorted(words, key=len), key=len): ...
itertools.batched(range(10), 3)              # 3.12+: (0,1,2),(3,4,5),...
```

## 3. Functions, typing, dataclasses

```python
from typing import Any, Iterable, Iterator, Callable, Literal, TypedDict

def chunk(items: list[Any], size: int = 10) -> Iterator[list[Any]]:
    """Yield fixed-size chunks."""
    for i in range(0, len(items), size):
        yield items[i:i + size]

def f(*args, **kwargs): ...                 # variable args
def g(a, /, b, *, c): ...                   # positional-only a, keyword-only c

from dataclasses import dataclass, field, asdict
@dataclass(frozen=True)
class Chunk:
    doc_id: str
    text: str
    page: int = 1
    tags: list[str] = field(default_factory=list)   # never use mutable default directly!
asdict(Chunk("d1", "hello"))

class Event(TypedDict):
    id: str
    status: Literal["OK", "FAILED"]
```

### Pydantic (validation for APIs & LLM outputs)

```python
from pydantic import BaseModel, Field, ValidationError

class Claim(BaseModel):
    claim_id: str
    amount: float = Field(ge=0)
    approved: bool | None = None

try:
    c = Claim.model_validate_json('{"claim_id":"C1","amount":"120.5"}')   # coerces "120.5"
    c.model_dump()
except ValidationError as e:
    print(e.errors())
```

## 4. Errors, context managers, logging

```python
class RetryableError(Exception): ...

try:
    risky()
except (TimeoutError, RetryableError) as e:
    log.warning("retrying: %s", e)
except Exception:
    log.exception("unexpected")             # logs stack trace
    raise
else:
    ...                                      # no exception
finally:
    cleanup()

raise RuntimeError("failed") from e          # keep cause

from contextlib import contextmanager
import time
@contextmanager
def timer(name):
    t0 = time.perf_counter()
    yield
    print(f"{name}: {(time.perf_counter() - t0) * 1000:.0f} ms")

import logging, json
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("app")
log.info(json.dumps({"event": "model.done", "tokens": 512}))       # structured log line
```

## 5. Files, JSON, CSV, paths

```python
from pathlib import Path
import json, csv

p = Path("data") / "docs"; p.mkdir(parents=True, exist_ok=True)
for f in p.rglob("*.pdf"): print(f.name, f.stat().st_size)
text = Path("prompt.txt").read_text(encoding="utf-8")

data = json.loads('{"a": 1}'); s = json.dumps(data, indent=2, default=str)  # default=str for Decimal/datetime

with open("evals.jsonl", encoding="utf-8") as fh:            # JSON Lines
    rows = [json.loads(line) for line in fh if line.strip()]

with open("out.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["id", "score"]); w.writeheader(); w.writerows(results)
```

## 6. Dates & times

```python
from datetime import datetime, timedelta, timezone, date
from zoneinfo import ZoneInfo
now_utc = datetime.now(timezone.utc)
ist = now_utc.astimezone(ZoneInfo("Asia/Kolkata"))
datetime.fromisoformat("2026-03-01T10:00:00+05:30")
(date.today() - date(2026, 1, 1)).days
now_utc.isoformat(timespec="seconds"); int(now_utc.timestamp())
```

Always store UTC; convert for display.

## 7. Regex

```python
import re
LINE = re.compile(r"^(?P<ip>\d{1,3}(?:\.\d{1,3}){3}) (?P<status>\d{3})$")
m = LINE.match("10.0.0.1 200"); m and m.group("ip")
re.findall(r"\b[A-Z]{5}\d{4}[A-Z]\b", text)           # PAN-like pattern
re.sub(r"\s+", " ", text).strip()                      # normalise whitespace
```

## 8. HTTP & APIs

```python
import requests
r = requests.get(url, params={"q": "x"}, headers={"Authorization": f"Bearer {tok}"}, timeout=(3, 10))
r.raise_for_status(); r.json()

import httpx, asyncio
async def main():
    async with httpx.AsyncClient(timeout=10) as client:
        rs = await asyncio.gather(*(client.get(u) for u in urls), return_exceptions=True)
```

### FastAPI minimal

```python
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
app = FastAPI()

class Ask(BaseModel):
    question: str

@app.post("/ask")
def ask(req: Ask):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="empty question")
    return {"answer": "..."}

# run: uvicorn main:app --reload
```

Streaming (SSE): return `StreamingResponse(generator(), media_type="text/event-stream")`, yield `f"data: {json.dumps(x)}\n\n"`.

## 9. Concurrency

```python
# I/O-bound with threads
from concurrent.futures import ThreadPoolExecutor, as_completed
with ThreadPoolExecutor(max_workers=8) as ex:
    futures = {ex.submit(process, d): d for d in docs}
    for fut in as_completed(futures):
        try: fut.result()
        except Exception as e: print(futures[fut], e)

# asyncio with bounded concurrency
import asyncio
sem = asyncio.Semaphore(5)
async def one(x):
    async with sem:
        return await work(x)
results = await asyncio.gather(*(one(x) for x in xs))

# CPU-bound → ProcessPoolExecutor / multiprocessing
```

boto3 clients are thread-safe (create once, share); sessions/resources are not — create per thread.

## 10. Lambda handler template

```python
import json, os, logging
import boto3

log = logging.getLogger(); log.setLevel(os.environ.get("LOG_LEVEL", "INFO"))
ddb = boto3.resource("dynamodb").Table(os.environ["TABLE"])       # init outside handler (reused)

def handler(event, context):
    log.info(json.dumps({"event": "start", "request_id": context.aws_request_id}))
    for record in event.get("Records", []):                       # SQS batch
        body = json.loads(record["body"])
        ...
    return {"statusCode": 200, "body": json.dumps({"ok": True})}
```

For SQS partial batch failures return `{"batchItemFailures": [{"itemIdentifier": msg_id}]}` (enable `ReportBatchItemFailures`).

## 11. Testing (pytest)

```python
import pytest

@pytest.fixture
def sample():
    return {"claim_id": "C1"}

@pytest.mark.parametrize("inp,expected", [("a", 1), ("bb", 2)])
def test_len(inp, expected):
    assert len(inp) == expected

def test_raises():
    with pytest.raises(ValueError):
        int("x")

def test_env(monkeypatch):
    monkeypatch.setenv("MODEL_ID", "test")
    monkeypatch.setattr("time.sleep", lambda s: None)
```

Run: `pytest -q`, `pytest -k retry -x`, `pytest --cov=src`.

## 12. Data with pandas (quick)

```python
import pandas as pd
df = pd.read_csv("tickets.csv", parse_dates=["created_at"])
df.head(); df.info(); df.describe()
df[df["status"] == "OPEN"].groupby("category")["id"].count().sort_values(ascending=False)
df["month"] = df["created_at"].dt.to_period("M")
df.to_parquet("out/", partition_cols=["month"])
```

## 13. Performance & complexity quick facts

| Operation | Complexity |
|-----------|-----------|
| list append / pop end | O(1) |
| list insert/pop front | O(n) → use deque |
| `x in list` | O(n) |
| `x in set/dict` | O(1) average |
| sort | O(n log n) |
| heap push/pop | O(log n) |
| string concat in loop | O(n²) → use `"".join(parts)` |

## 14. Gotchas

| Gotcha | Fix |
|--------|-----|
| Mutable default args `def f(x=[])` | `x=None` then `x = x or []` |
| `bool` is subclass of `int` | Check `isinstance(v, bool)` first |
| Float money | Use `Decimal` or integer paise/cents |
| Late binding in lambdas in loops | `lambda x=x: ...` |
| `json.dumps(Decimal)` fails | `default=str` |
| Modifying a list while iterating | Iterate over a copy or build a new list |
| Naive datetimes | Always timezone-aware UTC |
| `except:` bare | Catch specific exceptions |

## 15. Project tooling

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install ruff mypy pytest
ruff check . --fix && ruff format .
mypy src/
uv venv && uv pip install -r requirements.txt         # fast alternative (uv)
```

---

## Further reading

- Python docs: https://docs.python.org/3/
- Pydantic: https://docs.pydantic.dev/
- FastAPI: https://fastapi.tiangolo.com/
- pytest: https://docs.pytest.org/
