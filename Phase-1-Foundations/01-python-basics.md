# Module 1.1 — Python Basics

> Phase 1 · Foundations | Level: Beginner → Advanced | Est. time: 12 hours

## Why this matters for an FDE

Python is the main language of GenAI work on AWS. Boto3 (the AWS SDK), Lambda functions, Bedrock clients, data pipelines, evaluation scripts and quick prototypes for customers are almost always written in Python. As an FDE you will often sit with a customer engineer and write a script in 30 minutes that reads their ticket data, calls an LLM, and writes results to S3. If your Python basics are slow or shaky, the customer notices. If they are strong, you look calm and fast, and you earn trust.

## Learning objectives

- [ ] Use variables and the core types (`int`, `float`, `str`, `bool`, `None`) correctly
- [ ] Manipulate strings with slicing, methods and f-strings
- [ ] Choose the right collection: `list`, `tuple`, `dict`, `set`
- [ ] Write control flow with `if`, `for`, `while`, `match`
- [ ] Write functions with default, keyword-only and variable arguments
- [ ] Use list, dict and set comprehensions
- [ ] Read and write text files safely
- [ ] Handle exceptions and raise your own
- [ ] Organise code into modules and packages
- [ ] Create a virtual environment and install packages with `pip`

---

## Part 1 — Basics

### 1.1 Running Python

Install Python 3.11 or newer from python.org. Check it:

```bash
python --version        # Windows
python3 --version       # macOS / Linux
```

Expected output (version may differ):

```
Python 3.12.4
```

You can run code in two ways:

| Way | Command | When to use |
|-----|---------|-------------|
| REPL (interactive) | `python` | Quick experiments, checking a method |
| Script | `python app.py` | Real programs, anything you want to keep |

### 1.2 Variables and types

A variable is a **name tag** that you stick on a value. The value lives in memory; the name only points to it. Python is **dynamically typed**: you do not declare the type, the value has the type.

```python
# variables.py
customer_name = "Acme Bank"     # str
ticket_count = 42               # int
avg_latency_ms = 183.7          # float
is_production = True            # bool
owner = None                    # NoneType -> "no value yet"

print(type(customer_name), type(ticket_count), type(avg_latency_ms))
print(type(is_production), type(owner))
```

Output:

```
<class 'str'> <class 'int'> <class 'float'>
<class 'bool'> <class 'NoneType'>
```

**Key facts**

- `int` has no size limit. `2 ** 100` works.
- `float` is a 64-bit binary number. `0.1 + 0.2` gives `0.30000000000000004`. For money, use `decimal.Decimal`.
- `bool` is a subclass of `int`. `True + True == 2`. Do not rely on this; it just explains odd bugs.
- Use `is None`, not `== None`.

**Truthy and falsy.** In an `if`, these values count as `False`: `0`, `0.0`, `""`, `[]`, `{}`, `set()`, `None`, `False`. Everything else is `True`.

```python
tickets = []
if not tickets:
    print("No tickets to process")
```

### 1.3 Numbers and operators

```python
print(7 / 2)    # 3.5   true division always returns float
print(7 // 2)   # 3     floor division
print(7 % 2)    # 1     remainder
print(2 ** 10)  # 1024  power
print(round(2.675, 2))  # 2.67 (binary float surprise!)

from decimal import Decimal
print(Decimal("0.1") + Decimal("0.2"))  # 0.3 exactly
```

### 1.4 Strings

A string is an **immutable** sequence of characters. Immutable means you cannot change it in place; every "change" creates a new string.

```python
s = "  Bedrock Claude Model  "

print(s.strip())             # "Bedrock Claude Model"
print(s.lower())             # "  bedrock claude model  "
print(s.strip().split(" "))  # ['Bedrock', 'Claude', 'Model']
print("-".join(["a", "b", "c"]))  # a-b-c
print("claude" in s.lower()) # True
print(s.strip().replace("Model", "v3"))  # Bedrock Claude v3

word = "anthropic"
print(word[0], word[-1])   # a c
print(word[0:4])           # anth   (start inclusive, end exclusive)
print(word[::-1])          # ciporhtna (reverse)
```

**f-strings** are the modern way to format text:

```python
model = "claude-3-sonnet"
tokens = 1534
cost = tokens / 1000 * 0.003
print(f"Model={model} tokens={tokens:,} cost=${cost:.4f}")
print(f"{tokens=}")   # debug form, prints: tokens=1534
```

Output:

```
Model=claude-3-sonnet tokens=1,534 cost=$0.0046
tokens=1534
```

Multi-line strings use triple quotes. Very useful for LLM prompts:

```python
ticket = "My card was charged twice."
prompt = f"""You are a support assistant.
Classify the ticket into one of: billing, technical, account.

Ticket: {ticket}
Answer with one word."""
print(prompt)
```

### 1.5 Collections overview

| Type | Syntax | Ordered | Mutable | Duplicates | Typical use |
|------|--------|---------|---------|------------|-------------|
| `list` | `[1, 2, 3]` | Yes | Yes | Yes | Sequence of items you add/remove |
| `tuple` | `(1, 2, 3)` | Yes | No | Yes | Fixed record, dict key, return many values |
| `dict` | `{"a": 1}` | Yes (insertion) | Yes | Keys unique | Lookup by key, JSON-like data |
| `set` | `{1, 2, 3}` | No | Yes | No | Unique items, fast membership test |

#### Lists

```python
models = ["titan", "claude", "llama"]
models.append("mistral")        # add at end
models.insert(0, "nova")        # add at index
models.remove("titan")          # remove by value
last = models.pop()             # remove and return last
print(models, last)             # ['nova', 'claude', 'llama'] mistral
print(len(models), models[1])   # 3 claude
models.sort()                   # in place
print(models)                   # ['claude', 'llama', 'nova']
print(sorted(models, reverse=True))  # new list
```

#### Tuples

```python
point = (10, 20)
x, y = point          # unpacking
print(x, y)           # 10 20

def min_max(nums):
    return min(nums), max(nums)   # returns a tuple

lo, hi = min_max([4, 9, 1])
print(lo, hi)         # 1 9
```

#### Dicts

A dict is like a **phone book**: you look up by name (key), you get the number (value). Lookup is O(1) on average.

```python
ticket = {"id": "T-101", "priority": "high", "tags": ["billing"]}

print(ticket["id"])                  # T-101
print(ticket.get("owner"))           # None (no KeyError)
print(ticket.get("owner", "unassigned"))  # unassigned
ticket["owner"] = "ravi"             # add / update
for key, value in ticket.items():
    print(key, "->", value)
del ticket["tags"]
print("tags" in ticket)              # False
```

#### Sets

```python
seen_ids = {"T-1", "T-2"}
seen_ids.add("T-3")
seen_ids.add("T-1")                  # ignored, already present
print(len(seen_ids))                 # 3

a = {"s3", "lambda", "bedrock"}
b = {"lambda", "ecs"}
print(a & b)   # {'lambda'}            intersection
print(a | b)   # union
print(a - b)   # {'s3', 'bedrock'}     difference
```

### 1.6 Control flow

```python
priority = "high"

if priority == "critical":
    sla_hours = 1
elif priority == "high":
    sla_hours = 4
else:
    sla_hours = 24
print(sla_hours)  # 4

for i, model in enumerate(["claude", "llama"], start=1):
    print(i, model)

for name, score in zip(["a", "b"], [0.9, 0.7]):
    print(name, score)

retries = 0
while retries < 3:
    retries += 1
    if retries == 2:
        continue      # skip rest of this loop iteration
    print("attempt", retries)
```

`for ... else` runs the `else` only if the loop did **not** `break`:

```python
for t in ["ok", "ok", "error"]:
    if t == "error":
        print("found error")
        break
else:
    print("all good")
```

**Structural pattern matching** (`match`, Python 3.10+) is great for parsing events:

```python
def handle(event: dict) -> str:
    match event:
        case {"type": "s3_put", "key": key}:
            return f"new file {key}"
        case {"type": "ticket", "priority": "critical" | "high"}:
            return "page on-call"
        case {"type": "ticket"}:
            return "queue"
        case _:
            return "unknown"

print(handle({"type": "s3_put", "key": "data/a.csv"}))  # new file data/a.csv
print(handle({"type": "ticket", "priority": "high"}))   # page on-call
```

---

## Part 2 — Intermediate

### 2.1 Functions

A function is a **reusable recipe**: inputs go in, output comes out.

```python
def estimate_cost(input_tokens: int, output_tokens: int,
                  in_price: float = 0.003, out_price: float = 0.015) -> float:
    """Return USD cost. Prices are per 1,000 tokens."""
    return input_tokens / 1000 * in_price + output_tokens / 1000 * out_price

print(estimate_cost(2000, 500))                       # 0.0135
print(estimate_cost(2000, 500, out_price=0.01))       # keyword argument
```

**Argument kinds**

```python
def call_llm(prompt, /, *, model="claude", temperature=0.0, **extra):
    # prompt is positional-only (before /)
    # model and temperature are keyword-only (after *)
    # **extra collects any other keyword args into a dict
    return {"prompt": prompt, "model": model, "temperature": temperature, **extra}

print(call_llm("hi", temperature=0.5, max_tokens=100))

def total(*nums):          # *args collects positional args into a tuple
    return sum(nums)

print(total(1, 2, 3))      # 6
```

**The mutable default trap** (very common bug):

```python
# WRONG: the same list is shared across calls
def add_tag_bad(tag, tags=[]):
    tags.append(tag)
    return tags

print(add_tag_bad("a"))  # ['a']
print(add_tag_bad("b"))  # ['a', 'b']  <- surprise!

# RIGHT
def add_tag(tag, tags=None):
    if tags is None:
        tags = []
    tags.append(tag)
    return tags
```

**Scope (LEGB rule):** Python looks up names in Local → Enclosing → Global → Built-in order. Avoid `global`; pass values as arguments and return results.

**Functions are objects.** You can pass them around:

```python
tickets = [{"id": 1, "age_h": 5}, {"id": 2, "age_h": 30}, {"id": 3, "age_h": 12}]
oldest_first = sorted(tickets, key=lambda t: t["age_h"], reverse=True)
print([t["id"] for t in oldest_first])  # [2, 3, 1]
```

### 2.2 Comprehensions

A comprehension builds a collection in one readable line. Think: "**give me** X **for each** item **in** list **if** condition".

```python
prices = [0.003, 0.015, 0.0008, 0.024]

cheap = [p for p in prices if p < 0.01]                  # list
print(cheap)                                             # [0.003, 0.0008]

squares = {n: n * n for n in range(5)}                   # dict
print(squares)                                           # {0: 0, 1: 1, 2: 4, 3: 9, 4: 16}

domains = {e.split("@")[1] for e in ["a@x.com", "b@y.com", "c@x.com"]}  # set
print(domains)                                           # {'x.com', 'y.com'}

total_tokens = sum(len(t.split()) for t in ["hi there", "ok"])  # generator expression
print(total_tokens)                                      # 3
```

Rule: if a comprehension needs more than one `if` or two `for`, use a normal loop. Readability wins.

### 2.3 Useful built-ins

```python
nums = [3, 1, 4, 1, 5]
print(min(nums), max(nums), sum(nums), len(nums))   # 1 5 14 5
print(any(n > 4 for n in nums), all(n > 0 for n in nums))  # True True
print(list(reversed(nums)))
print(list(map(str, nums)))
print(list(filter(lambda n: n > 2, nums)))

from collections import Counter, defaultdict
tags = ["billing", "tech", "billing", "account", "billing"]
print(Counter(tags).most_common(2))   # [('billing', 3), ('tech', 1)]

by_team = defaultdict(list)
for t, team in [("T1", "ops"), ("T2", "dev"), ("T3", "ops")]:
    by_team[team].append(t)
print(dict(by_team))                  # {'ops': ['T1', 'T3'], 'dev': ['T2']}
```

### 2.4 File I/O

Always open files with `with`. The `with` block **closes the file for you**, even when an error happens. Always pass `encoding="utf-8"` — on Windows the default may be different, and customer data often has Hindi, Tamil or emoji characters.

```python
# write then read a file
lines = ["ticket-1,billing\n", "ticket-2,technical\n"]

with open("tickets.txt", "w", encoding="utf-8") as f:
    f.writelines(lines)

with open("tickets.txt", "r", encoding="utf-8") as f:
    for line in f:                 # streams line by line: low memory
        ticket_id, category = line.strip().split(",")
        print(ticket_id, category)

with open("tickets.txt", "a", encoding="utf-8") as f:   # append
    f.write("ticket-3,account\n")
```

| Mode | Meaning |
|------|---------|
| `r` | read (default) |
| `w` | write, **truncates** existing file |
| `a` | append |
| `x` | create, fail if exists |
| `rb` / `wb` | binary (images, PDFs, zip) |

For big files (GBs of logs), iterate line by line. Never call `f.read()` on a file that may not fit in memory.

### 2.5 Exceptions

An exception is Python saying "**I cannot continue here**". You catch it with `try/except` when you know how to handle it.

```python
def parse_tokens(value: str) -> int:
    try:
        n = int(value)
    except ValueError:
        print(f"bad value: {value!r}")
        return 0
    else:
        return n           # runs only if no exception
    finally:
        pass               # always runs (cleanup)

print(parse_tokens("120"))   # 120
print(parse_tokens("abc"))   # bad value: 'abc' then 0
```

**Custom exceptions** make error handling clear:

```python
class ThrottledError(Exception):
    """LLM provider returned HTTP 429."""

class ModelNotFoundError(Exception):
    pass

def invoke(model: str) -> str:
    if model not in {"claude", "llama"}:
        raise ModelNotFoundError(f"model {model!r} not enabled in this account")
    return "ok"

try:
    invoke("gpt-x")
except ModelNotFoundError as e:
    print("Error:", e)
```

**Chain exceptions** so you keep the original cause:

```python
import json

def load_config(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError("config is not valid JSON") from e
```

Rules:

- Catch **specific** exceptions. Never write bare `except:`.
- Do not swallow errors silently (`except Exception: pass`). At minimum, log them.
- Raise early with a clear message.

### 2.6 Modules and packages

A **module** is one `.py` file. A **package** is a folder of modules (usually with `__init__.py`).

```
ticket_tool/
├── main.py
└── ticket_tool_lib/
    ├── __init__.py
    ├── parsing.py
    └── pricing.py
```

```python
# ticket_tool_lib/pricing.py
PRICE_PER_1K = 0.003

def cost(tokens: int) -> float:
    return tokens / 1000 * PRICE_PER_1K
```

```python
# main.py
from ticket_tool_lib.pricing import cost
import ticket_tool_lib.parsing as parsing   # alias

def main() -> None:
    print(cost(5000))

if __name__ == "__main__":   # run only when executed directly, not when imported
    main()
```

`if __name__ == "__main__":` is important. Without it, importing the module would run your script logic.

### 2.7 Virtual environments and pip

A **virtual environment (venv)** is a private box of packages for one project. Project A can use `boto3==1.34` and project B can use `boto3==1.35` without fighting.

```bash
# create
python -m venv .venv

# activate
.venv\Scripts\activate          # Windows PowerShell / cmd
source .venv/bin/activate       # macOS / Linux

# install
python -m pip install --upgrade pip
pip install boto3 requests

# freeze exact versions
pip freeze > requirements.txt

# reproduce on another machine
pip install -r requirements.txt

# leave
deactivate
```

Tips:

- Always use `python -m pip`, so you are sure which Python's pip runs.
- Add `.venv/` to `.gitignore`. Never commit it.
- In Module 1.3 you will learn `uv` and `pyproject.toml`, the modern way.

---

## Part 3 — Advanced / Production

### 3.1 Mutability, references and copies

Variables are name tags. Two tags can point to the **same** list.

```python
a = [1, 2, 3]
b = a          # same object
b.append(4)
print(a)       # [1, 2, 3, 4]
print(a is b)  # True

import copy
config = {"model": "claude", "params": {"temperature": 0.2}}
shallow = config.copy()
deep = copy.deepcopy(config)
shallow["params"]["temperature"] = 0.9
print(config["params"]["temperature"])  # 0.9  (shallow shares inner dict)
print(deep["params"]["temperature"])    # 0.2
```

### 3.2 Unpacking and the walrus operator

```python
first, *middle, last = [1, 2, 3, 4, 5]
print(first, middle, last)      # 1 [2, 3, 4] 5

defaults = {"temperature": 0.0, "max_tokens": 512}
override = {"max_tokens": 1024}
params = {**defaults, **override}   # or: defaults | override
print(params)                       # {'temperature': 0.0, 'max_tokens': 1024}

import re
log = "ERROR request_id=abc123 latency=900ms"
if (m := re.search(r"request_id=(\w+)", log)):
    print(m.group(1))               # abc123
```

### 3.3 Sorting complex data

```python
tickets = [
    {"id": "T1", "priority": 2, "created": "2024-05-01"},
    {"id": "T2", "priority": 1, "created": "2024-05-03"},
    {"id": "T3", "priority": 1, "created": "2024-05-02"},
]
# priority ascending, then created ascending
tickets.sort(key=lambda t: (t["priority"], t["created"]))
print([t["id"] for t in tickets])   # ['T3', 'T2', 'T1']
```

Python's sort is **stable**: equal items keep their original order. You can sort twice (secondary key first, then primary key).

### 3.4 Big-O of common operations

| Operation | list | dict / set |
|-----------|------|-----------|
| index `x[i]` | O(1) | — |
| `x in c` | **O(n)** | **O(1)** avg |
| append / add | O(1) amortized | O(1) avg |
| insert at front | O(n) | — |
| pop from end | O(1) | — |
| pop from front | O(n) → use `collections.deque` | — |

Real bug: checking `if id in processed_ids_list` inside a loop over 1 million records is O(n²) — minutes. Make `processed_ids` a `set` and it is seconds.

### 3.5 Processing a large file safely (production pattern)

This script reads a JSON-Lines file of tickets (one JSON object per line, a common S3 export format), skips bad rows, and writes a summary. It keeps memory low and never crashes on one bad line.

```python
# summarize_tickets.py
import json
import sys
from collections import Counter

def summarize(path: str) -> dict:
    counts: Counter[str] = Counter()
    bad_lines = 0
    total = 0
    with open(path, encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            total += 1
            try:
                record = json.loads(line)
                counts[record.get("category", "unknown")] += 1
            except json.JSONDecodeError:
                bad_lines += 1
                print(f"warn: line {line_no} is not valid JSON", file=sys.stderr)
    return {"total": total, "bad_lines": bad_lines, "by_category": dict(counts)}

if __name__ == "__main__":
    sample = [
        '{"id": 1, "category": "billing"}',
        '{"id": 2, "category": "technical"}',
        'not json',
        '{"id": 3, "category": "billing"}',
    ]
    with open("tickets.jsonl", "w", encoding="utf-8") as f:
        f.write("\n".join(sample))
    print(summarize("tickets.jsonl"))
```

Output:

```
warn: line 3 is not valid JSON
{'total': 4, 'bad_lines': 1, 'by_category': {'billing': 2, 'technical': 1}}
```

### 3.6 Command-line arguments with argparse

Customer scripts should accept arguments, not hard-coded paths.

```python
# cli.py
import argparse

def main() -> None:
    parser = argparse.ArgumentParser(description="Classify tickets with an LLM")
    parser.add_argument("input", help="path to tickets.jsonl")
    parser.add_argument("--model", default="claude-3-haiku")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    print(args.input, args.model, args.limit, args.dry_run)

if __name__ == "__main__":
    main()
```

```bash
python cli.py tickets.jsonl --limit 10 --dry-run
# tickets.jsonl claude-3-haiku 10 True
```

### 3.7 Strings: encoding and Unicode

- `str` is Unicode text. `bytes` is raw data. Convert with `.encode("utf-8")` and `.decode("utf-8")`.
- S3 object bodies, HTTP bodies and sockets give you **bytes**. Decode them.
- `len("नमस्ते")` is 6 characters but 18 bytes in UTF-8. LLM token counts are different again.

```python
text = "नमस्ते"
data = text.encode("utf-8")
print(len(text), len(data))   # 6 18
print(data.decode("utf-8") == text)  # True
```

---

## Real-world FDE scenario

**Customer:** A large Indian private bank. Their support team receives 40,000 customer emails per day. They want to know which categories drive the most volume before they invest in a GenAI triage assistant.

**Situation:** The bank's data team exports one day of emails to S3 as a 2 GB JSON-Lines file. Their analyst tried to load it with `json.load()` into a laptop notebook and it crashed (memory error). Some lines are broken because of bad escaping from the source system.

**What the FDE did:**

1. Wrote a streaming reader (`for line in f`) instead of loading the whole file. Memory stayed under 50 MB.
2. Wrapped `json.loads` in `try/except json.JSONDecodeError`, counted bad lines, and logged their line numbers so the bank could fix the export job.
3. Used a `Counter` for categories and a `set` for de-duplication of `message_id` (duplicates came from retries in the email system — 3% of rows).
4. Used `encoding="utf-8"` because emails contained Hindi and Marathi text; the first version without it crashed on Windows with `UnicodeDecodeError`.
5. Added `argparse` with `--limit` so the analyst could test on 1,000 lines before running the full file.

**Decision:** The output showed 38% of emails were "card blocked / card replacement". The bank decided to start the GenAI pilot with that single intent, which gave a quick, measurable win. Simple Python, used carefully, shaped the whole project scope.

---

## Common mistakes & how to avoid them

| Mistake | Why it hurts | Fix |
|---------|--------------|-----|
| Mutable default argument `def f(x=[])` | State leaks between calls | Use `None` and create inside |
| `open()` without `encoding` | Crashes or garbled text on Windows | Always `encoding="utf-8"` |
| Bare `except:` or `except Exception: pass` | Hides real bugs, even Ctrl+C | Catch specific errors, log the rest |
| Membership test on a big list | O(n²) slowness | Use a `set` or `dict` |
| `f.read()` on huge files | Out-of-memory | Iterate line by line |
| Using `float` for money | Rounding errors | `decimal.Decimal` |
| `==` to compare with `None` | Works but is wrong style; can be overridden | `is None` |
| Installing packages globally | Version conflicts between projects | Use a venv per project |
| Modifying a list while iterating over it | Skips items | Build a new list with a comprehension |
| Shadowing built-ins: `list = [...]`, `id = 5` | Breaks later code mysteriously | Use names like `items`, `ticket_id` |

## Best practices / strategies

- Follow PEP 8 naming: `snake_case` for functions and variables, `PascalCase` for classes, `UPPER_CASE` for constants.
- Keep functions small (one job). If you need the word "and" to describe it, split it.
- Put a `main()` function and an `if __name__ == "__main__":` guard in every script.
- Prefer returning values over printing inside functions; it makes code testable.
- Use `pathlib` for paths (Module 1.2) instead of string concatenation.
- Always build a "dry-run" and "limit" option into data scripts you run against customer data.
- Choose data structures first; the algorithm usually follows.
- Fail loudly at the start (validate inputs) instead of failing silently in the middle.
- Pin dependencies (`requirements.txt` or lock file) before handing a script to a customer.
- Read tracebacks from the **bottom up**: the last line is the error, the lines above show where.

---

## Hands-on labs

### Lab 1 (Easy) — Token cost calculator

Write a function `cost(model: str, input_tokens: int, output_tokens: int) -> float` using a dict of prices:

```python
PRICES = {
    "haiku":  {"in": 0.00025, "out": 0.00125},
    "sonnet": {"in": 0.003,   "out": 0.015},
}
```

**Acceptance criteria**
- Prices are per 1,000 tokens.
- Unknown model raises `ValueError` with the model name in the message.
- Negative token counts raise `ValueError`.
- `cost("sonnet", 1000, 1000)` returns `0.018`.

<details><summary>Solution</summary>

```python
PRICES = {
    "haiku":  {"in": 0.00025, "out": 0.00125},
    "sonnet": {"in": 0.003,   "out": 0.015},
}

def cost(model: str, input_tokens: int, output_tokens: int) -> float:
    if model not in PRICES:
        raise ValueError(f"unknown model: {model}")
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("token counts must be >= 0")
    p = PRICES[model]
    return round(input_tokens / 1000 * p["in"] + output_tokens / 1000 * p["out"], 6)

assert cost("sonnet", 1000, 1000) == 0.018
```
</details>

### Lab 2 (Easy-Medium) — Ticket text cleaner

Given a list of raw ticket strings, return a list of cleaned strings: strip whitespace, collapse multiple spaces into one, lower-case, and remove empty tickets. Also return a `Counter` of the 5 most common words (ignore words shorter than 3 letters).

**Acceptance criteria**
- Uses at least one comprehension.
- `"  Card   BLOCKED  "` becomes `"card blocked"`.
- Empty or whitespace-only tickets are dropped.

<details><summary>Solution</summary>

```python
from collections import Counter

def clean(tickets: list[str]) -> tuple[list[str], list[tuple[str, int]]]:
    cleaned = [" ".join(t.split()).lower() for t in tickets if t.strip()]
    words = Counter(w for t in cleaned for w in t.split() if len(w) >= 3)
    return cleaned, words.most_common(5)

print(clean(["  Card   BLOCKED  ", "   ", "card lost", "Refund for card"]))
```
`str.split()` with no argument splits on any run of whitespace, so `" ".join(t.split())` collapses spaces.
</details>

### Lab 3 (Medium) — CSV to JSON-Lines converter without libraries

Read a CSV file `tickets.csv` (header: `id,customer,category,text`) using only `open()` and string methods, and write `tickets.jsonl`. Skip rows with the wrong number of columns and print a warning with the line number.

**Acceptance criteria**
- Uses `with` and `encoding="utf-8"`.
- Output has one JSON object per line.
- Script prints `converted=N skipped=M` at the end.
- (Note: in real work you would use the `csv` module; text with commas breaks this simple version. Explain why in a comment.)

<details><summary>Solution</summary>

```python
import json

def convert(src: str, dst: str) -> None:
    converted = skipped = 0
    with open(src, encoding="utf-8") as fin, open(dst, "w", encoding="utf-8") as fout:
        header = fin.readline().strip().split(",")
        for line_no, line in enumerate(fin, start=2):
            # Naive split: breaks if a field contains a comma inside quotes.
            # The csv module handles quoting correctly.
            parts = line.rstrip("\n").split(",")
            if len(parts) != len(header):
                print(f"warn: line {line_no} has {len(parts)} columns")
                skipped += 1
                continue
            fout.write(json.dumps(dict(zip(header, parts)), ensure_ascii=False) + "\n")
            converted += 1
    print(f"converted={converted} skipped={skipped}")

if __name__ == "__main__":
    with open("tickets.csv", "w", encoding="utf-8") as f:
        f.write("id,customer,category,text\n1,acme,billing,double charge\n2,bad row\n")
    convert("tickets.csv", "tickets.jsonl")
```
</details>

### Lab 4 (Hard) — Mini log analyzer CLI

Build `loganalyzer.py` that takes a log file path and options `--level` (default `ERROR`) and `--top` (default 5). Log line format:

```
2024-05-01T10:00:00Z ERROR service=bedrock-proxy latency_ms=1200 msg="ThrottlingException"
```

It must print: total lines, lines matching the level, the top N `msg` values, and p50/p95 latency for matching lines.

**Acceptance criteria**
- Uses `argparse`, `re`, `Counter`, a `main()` function and the `__main__` guard.
- Streams the file (does not load it all).
- Malformed lines are counted and skipped, not fatal.
- Percentile function written by you (sort + index), tested on `[1..100]` → p50=50, p95=95.

<details><summary>Solution</summary>

```python
import argparse
import re
from collections import Counter

LINE_RE = re.compile(
    r'^(?P<ts>\S+) (?P<level>[A-Z]+) service=(?P<svc>\S+) '
    r'latency_ms=(?P<lat>\d+) msg="(?P<msg>[^"]*)"$'
)

def percentile(values: list[int], p: float) -> int:
    if not values:
        return 0
    s = sorted(values)
    idx = max(0, int(round(p / 100 * len(s))) - 1)
    return s[idx]

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--level", default="ERROR")
    ap.add_argument("--top", type=int, default=5)
    a = ap.parse_args()

    total = malformed = 0
    msgs: Counter[str] = Counter()
    lats: list[int] = []
    with open(a.path, encoding="utf-8") as f:
        for line in f:
            total += 1
            m = LINE_RE.match(line.strip())
            if not m:
                malformed += 1
                continue
            if m["level"] == a.level:
                msgs[m["msg"]] += 1
                lats.append(int(m["lat"]))
    print(f"total={total} malformed={malformed} matching={len(lats)}")
    for msg, n in msgs.most_common(a.top):
        print(f"{n:6d}  {msg}")
    print(f"p50={percentile(lats, 50)}ms p95={percentile(lats, 95)}ms")

if __name__ == "__main__":
    assert percentile(list(range(1, 101)), 50) == 50
    assert percentile(list(range(1, 101)), 95) == 95
    main()
```
</details>

---

## Interview questions

1. **What is the difference between a list and a tuple?**
<details><summary>Answer</summary>
A list is mutable (you can add, remove, change items); a tuple is immutable. Tuples are hashable if their items are hashable, so they can be dict keys or set members. Use tuples for fixed records (like coordinates or a return of two values) and lists for collections that change.
</details>

2. **Why is `def f(items=[])` dangerous?**
<details><summary>Answer</summary>
Default values are evaluated once, when the function is defined. The same list object is reused across calls, so changes leak from one call to the next. Use `items=None` and create a new list inside the function.
</details>

3. **How does a dict lookup work and what is its complexity?**
<details><summary>Answer</summary>
A dict is a hash table. Python hashes the key, finds a slot, and compares keys for equality. Average lookup, insert and delete are O(1); worst case O(n) with many collisions. Keys must be hashable (immutable types like str, int, tuple of immutables).
</details>

4. **What is the difference between `is` and `==`?**
<details><summary>Answer</summary>
`==` compares values (calls `__eq__`). `is` compares identity — whether both names point to the same object in memory. Use `is` for singletons like `None`, `True`, `False`.
</details>

5. **How would you process a 10 GB text file in Python?**
<details><summary>Answer</summary>
Stream it: `with open(path, encoding="utf-8") as f: for line in f:`. Process line by line, keep only aggregates in memory, handle bad lines with try/except, and optionally use generators or chunked reads for binary data. For more speed, split into chunks and use multiprocessing.
</details>

6. **What does `if __name__ == "__main__":` do?**
<details><summary>Answer</summary>
`__name__` is `"__main__"` only when the file is run directly. When imported, it is the module name. The guard lets a file be both a reusable module and a runnable script without running the script logic on import.
</details>

7. **Explain `*args` and `**kwargs`.**
<details><summary>Answer</summary>
`*args` collects extra positional arguments into a tuple; `**kwargs` collects extra keyword arguments into a dict. They are used for flexible wrappers (for example, a function that forwards parameters to `boto3` client calls). The same `*` and `**` syntax also unpack iterables and dicts at call sites.
</details>

8. **Why use a virtual environment?**
<details><summary>Answer</summary>
It isolates dependencies per project so different projects can use different versions, avoids polluting the system Python, and makes the environment reproducible with a requirements or lock file.
</details>

9. **What happens in `try / except / else / finally`?**
<details><summary>Answer</summary>
`try` runs code; `except` runs if a matching exception occurs; `else` runs only if no exception occurred; `finally` always runs (even on return or unhandled exception) and is used for cleanup.
</details>

---

## Self-check

1. What does `"abcdef"[1:4]` return?
2. Which collection would you use to store 1 million unique request IDs for fast lookup?
3. What is printed by `print(bool([]), bool([0]))`?
4. Why must you pass `encoding="utf-8"` to `open()`?
5. What command creates a virtual environment in `.venv`?

<details><summary>Answers</summary>

1. `"bcd"` 2. A `set` 3. `False True` 4. The default encoding depends on the OS; UTF-8 makes behaviour consistent and supports all languages. 5. `python -m venv .venv`
</details>

## Further reading

- Python Tutorial — https://docs.python.org/3/tutorial/
- Built-in Types — https://docs.python.org/3/library/stdtypes.html
- Built-in Functions — https://docs.python.org/3/library/functions.html
- Errors and Exceptions — https://docs.python.org/3/tutorial/errors.html
- Modules — https://docs.python.org/3/tutorial/modules.html
- venv — https://docs.python.org/3/library/venv.html
- Installing packages (pip) — https://packaging.python.org/en/latest/tutorials/installing-packages/
- PEP 8 Style Guide — https://peps.python.org/pep-0008/
- argparse — https://docs.python.org/3/library/argparse.html
