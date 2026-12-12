# Module 7.2 — Coding Interview

> Phase 7 · Interview Prep | Est. time: 20+ hours (practice-heavy)

---

## Why this matters

FDEs write production code in customer environments, so every FDE loop has coding. Expect two styles:

1. **DSA-style** problems (arrays, graphs, heaps, DP) — usually medium difficulty.
2. **Practical coding** — "build a rate limiter", "parse these logs", "call this flaky API with retries", "chunk documents for RAG". These are increasingly common for FDE and applied AI roles because they look like real work.

You don't need to be a competitive programmer. You need to: recognise common patterns, write clean correct Python, test your code, and **talk while you think**.

---

## Learning objectives

1. Use a repeatable method for any coding question.
2. Recognise and implement the 8 most common DSA patterns in Python.
3. Solve practical coding tasks with production-quality habits (errors, tests, edge cases).
4. Communicate clearly during coding rounds.

---

## Part 1 — The method (use every time)

```
1. CLARIFY (2–4 min)    Restate the problem. Ask: input size? types? empty input? duplicates?
                        negative numbers? sorted? return format? Write 1–2 examples.
2. APPROACH (3–5 min)   Say the brute force + its complexity. Then improve: which pattern?
                        Agree on approach with interviewer BEFORE coding.
3. CODE (15–20 min)     Clean names, small helper functions, narrate as you go.
4. TEST (5 min)         Walk through your example by hand. Then edge cases: empty, one element,
                        all same, large values. Fix bugs calmly.
5. ANALYSE (1–2 min)    Time and space complexity. Possible improvements.
```

### Talking templates

- "Let me make sure I understand: …"
- "A brute-force approach is … which is O(n²). We can do better using a hash map because …"
- "I'll assume the input fits in memory; is that OK?"
- "Let me trace through with the example [2, 7, 11, 15] and target 9…"
- "One edge case is an empty list — my code returns [] here."

### Complexity cheat table

| Notation | Name | Example | n = 10⁶ feasible? |
|----------|------|---------|-------------------|
| O(1) | constant | dict lookup | ✅ |
| O(log n) | logarithmic | binary search | ✅ |
| O(n) | linear | one pass | ✅ |
| O(n log n) | linearithmic | sorting | ✅ |
| O(n²) | quadratic | nested loops | ❌ (10¹² ops) |
| O(2ⁿ) | exponential | all subsets | ❌ unless n ≤ ~20 |

---

## Part 2 — DSA patterns with Python solutions

### Pattern 1 — Arrays & hashing

**When:** "find pair/duplicate/frequency/grouping" → use `dict`, `set`, `Counter`.

**1a. Two Sum** — return indices of two numbers adding to target.

```python
def two_sum(nums: list[int], target: int) -> list[int]:
    seen = {}                        # value -> index
    for i, x in enumerate(nums):
        need = target - x
        if need in seen:
            return [seen[need], i]
        seen[x] = i
    return []
# O(n) time, O(n) space
```

**1b. Group Anagrams**

```python
from collections import defaultdict

def group_anagrams(words: list[str]) -> list[list[str]]:
    groups = defaultdict(list)
    for w in words:
        groups["".join(sorted(w))].append(w)   # or a 26-count tuple key for O(k)
    return list(groups.values())
# O(n * k log k), k = max word length
```

**1c. Top K Frequent Elements**

```python
from collections import Counter
import heapq

def top_k_frequent(nums: list[int], k: int) -> list[int]:
    counts = Counter(nums)
    return [x for x, _ in heapq.nlargest(k, counts.items(), key=lambda kv: kv[1])]
# O(n log k)
```

**1d. Longest Consecutive Sequence** (O(n))

```python
def longest_consecutive(nums: list[int]) -> int:
    s, best = set(nums), 0
    for x in s:
        if x - 1 not in s:                 # start of a run
            y = x
            while y + 1 in s:
                y += 1
            best = max(best, y - x + 1)
    return best
```

### Pattern 2 — Two pointers

**When:** sorted arrays, palindromes, pairs from both ends, in-place partitioning.

**2a. Valid Palindrome** (ignore non-alphanumerics, case-insensitive)

```python
def is_palindrome(s: str) -> bool:
    i, j = 0, len(s) - 1
    while i < j:
        while i < j and not s[i].isalnum():
            i += 1
        while i < j and not s[j].isalnum():
            j -= 1
        if s[i].lower() != s[j].lower():
            return False
        i, j = i + 1, j - 1
    return True
```

**2b. Container With Most Water**

```python
def max_area(h: list[int]) -> int:
    i, j, best = 0, len(h) - 1, 0
    while i < j:
        best = max(best, (j - i) * min(h[i], h[j]))
        if h[i] < h[j]:
            i += 1              # moving the shorter side is the only way to improve
        else:
            j -= 1
    return best
```

**2c. 3Sum** (unique triplets summing to 0)

```python
def three_sum(nums: list[int]) -> list[list[int]]:
    nums.sort()
    res = []
    for k in range(len(nums) - 2):
        if k > 0 and nums[k] == nums[k - 1]:
            continue
        i, j = k + 1, len(nums) - 1
        while i < j:
            s = nums[k] + nums[i] + nums[j]
            if s < 0:
                i += 1
            elif s > 0:
                j -= 1
            else:
                res.append([nums[k], nums[i], nums[j]])
                i += 1
                while i < j and nums[i] == nums[i - 1]:
                    i += 1
                j -= 1
    return res
# O(n²)
```

### Pattern 3 — Sliding window

**When:** "longest/shortest subarray/substring with condition", streams, rate windows.

**3a. Longest Substring Without Repeating Characters**

```python
def length_of_longest_substring(s: str) -> int:
    last = {}               # char -> last index
    left = best = 0
    for right, ch in enumerate(s):
        if ch in last and last[ch] >= left:
            left = last[ch] + 1
        last[ch] = right
        best = max(best, right - left + 1)
    return best
```

**3b. Minimum Size Subarray Sum** (positive ints, sum ≥ target)

```python
def min_subarray_len(target: int, nums: list[int]) -> int:
    left = total = 0
    best = float("inf")
    for right, x in enumerate(nums):
        total += x
        while total >= target:
            best = min(best, right - left + 1)
            total -= nums[left]
            left += 1
    return 0 if best == float("inf") else best
```

**3c. Minimum Window Substring** (hard but classic)

```python
from collections import Counter

def min_window(s: str, t: str) -> str:
    if not t or not s:
        return ""
    need = Counter(t)
    missing = len(t)
    left = start = 0
    best_len = float("inf")
    for right, ch in enumerate(s):
        if need[ch] > 0:
            missing -= 1
        need[ch] -= 1
        while missing == 0:
            if right - left + 1 < best_len:
                best_len, start = right - left + 1, left
            need[s[left]] += 1
            if need[s[left]] > 0:
                missing += 1
            left += 1
    return "" if best_len == float("inf") else s[start:start + best_len]
```

### Pattern 4 — Stacks

**When:** matching brackets, "next greater element", undo, expression evaluation.

**4a. Valid Parentheses**

```python
def is_valid(s: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
        else:
            stack.append(ch)
    return not stack
```

**4b. Daily Temperatures** (monotonic stack)

```python
def daily_temperatures(t: list[int]) -> list[int]:
    res = [0] * len(t)
    stack = []                       # indices with decreasing temperatures
    for i, temp in enumerate(t):
        while stack and t[stack[-1]] < temp:
            j = stack.pop()
            res[j] = i - j
        stack.append(i)
    return res
```

**4c. Evaluate Reverse Polish Notation**

```python
def eval_rpn(tokens: list[str]) -> int:
    st = []
    for tok in tokens:
        if tok in {"+", "-", "*", "/"}:
            b, a = st.pop(), st.pop()
            if tok == "+": st.append(a + b)
            elif tok == "-": st.append(a - b)
            elif tok == "*": st.append(a * b)
            else: st.append(int(a / b))       # truncate toward zero
        else:
            st.append(int(tok))
    return st[0]
```

### Pattern 5 — BFS / DFS (graphs & grids)

**When:** connected components, shortest path (unweighted → BFS), dependencies (topological sort).

**5a. Number of Islands** (BFS, avoids recursion limit)

```python
from collections import deque

def num_islands(grid: list[list[str]]) -> int:
    if not grid:
        return 0
    rows, cols = len(grid), len(grid[0])
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "1":
                count += 1
                grid[r][c] = "0"
                q = deque([(r, c)])
                while q:
                    x, y = q.popleft()
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < rows and 0 <= ny < cols and grid[nx][ny] == "1":
                            grid[nx][ny] = "0"
                            q.append((nx, ny))
    return count
```

**5b. Shortest Path in Binary Grid** (8 directions, BFS)

```python
from collections import deque

def shortest_path_binary_matrix(g: list[list[int]]) -> int:
    n = len(g)
    if g[0][0] or g[n - 1][n - 1]:
        return -1
    q = deque([(0, 0, 1)])
    g[0][0] = 1
    while q:
        r, c, d = q.popleft()
        if (r, c) == (n - 1, n - 1):
            return d
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr, nc = r + dr, c + dc
                if 0 <= nr < n and 0 <= nc < n and g[nr][nc] == 0:
                    g[nr][nc] = 1
                    q.append((nr, nc, d + 1))
    return -1
```

**5c. Course Schedule / Topological Sort** (Kahn's algorithm — also how you'd order pipeline steps or CDK stack dependencies)

```python
from collections import defaultdict, deque

def find_order(n: int, prereqs: list[list[int]]) -> list[int]:
    graph = defaultdict(list)
    indeg = [0] * n
    for course, pre in prereqs:
        graph[pre].append(course)
        indeg[course] += 1
    q = deque(i for i in range(n) if indeg[i] == 0)
    order = []
    while q:
        node = q.popleft()
        order.append(node)
        for nxt in graph[node]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                q.append(nxt)
    return order if len(order) == n else []     # [] means a cycle exists
```

### Pattern 6 — Heaps

**When:** top-k, k-th largest, merging sorted streams, scheduling by priority.

**6a. K-th Largest Element**

```python
import heapq

def find_kth_largest(nums: list[int], k: int) -> int:
    heap = []
    for x in nums:
        heapq.heappush(heap, x)
        if len(heap) > k:
            heapq.heappop(heap)        # keep k largest; smallest of them at top
    return heap[0]
# O(n log k)
```

**6b. Merge K Sorted Lists** (as Python lists)

```python
import heapq

def merge_k_sorted(lists: list[list[int]]) -> list[int]:
    heap = [(lst[0], i, 0) for i, lst in enumerate(lists) if lst]
    heapq.heapify(heap)
    out = []
    while heap:
        val, i, j = heapq.heappop(heap)
        out.append(val)
        if j + 1 < len(lists[i]):
            heapq.heappush(heap, (lists[i][j + 1], i, j + 1))
    return out
```

**6c. K Closest Points to Origin**

```python
import heapq

def k_closest(points: list[list[int]], k: int) -> list[list[int]]:
    return heapq.nsmallest(k, points, key=lambda p: p[0] ** 2 + p[1] ** 2)
```

### Pattern 7 — Intervals

**When:** scheduling, merging time ranges, overlapping sessions, capacity.

**7a. Merge Intervals**

```python
def merge(intervals: list[list[int]]) -> list[list[int]]:
    intervals.sort(key=lambda x: x[0])
    out = []
    for s, e in intervals:
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
```

**7b. Meeting Rooms II** (min rooms = max concurrent meetings)

```python
import heapq

def min_meeting_rooms(intervals: list[list[int]]) -> int:
    intervals.sort(key=lambda x: x[0])
    ends = []                          # min-heap of end times
    for s, e in intervals:
        if ends and ends[0] <= s:
            heapq.heapreplace(ends, e)  # reuse room
        else:
            heapq.heappush(ends, e)
    return len(ends)
```

FDE twist: "Given request start/end timestamps, what was peak concurrency?" — same algorithm. Useful for sizing Bedrock concurrency.

**7c. Insert Interval**

```python
def insert(intervals: list[list[int]], new: list[int]) -> list[list[int]]:
    out, i, n = [], 0, len(intervals)
    while i < n and intervals[i][1] < new[0]:
        out.append(intervals[i]); i += 1
    while i < n and intervals[i][0] <= new[1]:
        new = [min(new[0], intervals[i][0]), max(new[1], intervals[i][1])]; i += 1
    out.append(new)
    out.extend(intervals[i:])
    return out
```

### Pattern 8 — Dynamic programming basics

**When:** "number of ways", "min/max cost", choices that build on smaller subproblems.

**Recipe:** define state → recurrence → base case → order of computation → optimise space.

**8a. Climbing Stairs**

```python
def climb_stairs(n: int) -> int:
    a, b = 1, 1                  # ways(0), ways(1)
    for _ in range(n - 1):
        a, b = b, a + b
    return b
```

**8b. Coin Change** (min coins)

```python
def coin_change(coins: list[int], amount: int) -> int:
    INF = amount + 1
    dp = [0] + [INF] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a:
                dp[a] = min(dp[a], dp[a - c] + 1)
    return -1 if dp[amount] == INF else dp[amount]
# O(amount * len(coins))
```

**8c. House Robber**

```python
def rob(nums: list[int]) -> int:
    prev, cur = 0, 0
    for x in nums:
        prev, cur = cur, max(cur, prev + x)
    return cur
```

**8d. Longest Common Subsequence** (basis of diff tools — and edit-distance metrics in evals)

```python
def lcs(a: str, b: str) -> int:
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    return dp[-1][-1]
```

**8e. Edit Distance** (Levenshtein — used in name matching, Module 6.1 Case 1)

```python
def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[-1]
```

### Bonus — Binary search

```python
def search_insert(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo
```

Pattern: "find minimum X such that condition(X) is true" (e.g., minimum Lambda concurrency to finish N jobs in T minutes) → binary search on the answer.

---

## Part 3 — Practical coding rounds

These test production habits: clear interfaces, error handling, tests, thread-safety, and explaining trade-offs.

### 3.1 Build a rate limiter

**Prompt:** "Implement a rate limiter allowing N requests per second per user. `allow(user_id) -> bool`."

Clarify: per-user or global? Burst allowed? Single process or distributed? Thread-safe?

**Token bucket** (allows bursts up to capacity; smooth refill):

```python
import threading
import time
from dataclasses import dataclass, field


@dataclass
class _Bucket:
    tokens: float
    last: float


@dataclass
class TokenBucketLimiter:
    rate: float            # tokens added per second
    capacity: float        # max burst
    _buckets: dict = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def allow(self, key: str, cost: float = 1.0, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            b = self._buckets.get(key)
            if b is None:
                b = self._buckets[key] = _Bucket(tokens=self.capacity, last=now)
            b.tokens = min(self.capacity, b.tokens + (now - b.last) * self.rate)
            b.last = now
            if b.tokens >= cost:
                b.tokens -= cost
                return True
            return False


# Tests (deterministic using injected time)
def test_token_bucket():
    rl = TokenBucketLimiter(rate=2, capacity=2)
    assert rl.allow("u", now=0.0)
    assert rl.allow("u", now=0.0)
    assert not rl.allow("u", now=0.0)       # burst exhausted
    assert rl.allow("u", now=0.5)           # 1 token refilled
    assert rl.allow("other", now=0.5)       # independent key
```

FDE twist: `cost` = **tokens of an LLM request** → a TPM limiter that protects your Bedrock quota.

**Sliding window log** (exact, more memory):

```python
from collections import defaultdict, deque
import time

class SlidingWindowLimiter:
    def __init__(self, limit: int, window_s: float):
        self.limit, self.window = limit, window_s
        self.events = defaultdict(deque)

    def allow(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        q = self.events[key]
        while q and q[0] <= now - self.window:
            q.popleft()
        if len(q) < self.limit:
            q.append(now)
            return True
        return False
```

**Discussion points:** distributed version → Redis (`INCR` + `EXPIRE` for fixed window, or Lua script for token bucket) or DynamoDB conditional updates; API Gateway usage plans/throttling; memory cleanup of idle keys; clock choice (`monotonic`).

### 3.2 Parse logs and compute metrics

**Prompt:** "Given access log lines, return the top 3 IPs by request count, error rate per endpoint, and p95 latency."

```text
2026-03-01T10:00:01Z 10.0.0.5 GET /api/ask 200 812ms
2026-03-01T10:00:02Z 10.0.0.7 POST /api/ingest 500 1503ms
```

```python
import math
import re
from collections import Counter, defaultdict

LINE = re.compile(
    r"^(?P<ts>\S+)\s+(?P<ip>\d{1,3}(?:\.\d{1,3}){3})\s+(?P<method>[A-Z]+)\s+"
    r"(?P<path>\S+)\s+(?P<status>\d{3})\s+(?P<ms>\d+)ms$"
)


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile."""
    if not values:
        return float("nan")
    s = sorted(values)
    k = max(0, math.ceil(p / 100 * len(s)) - 1)
    return s[k]


def analyse(lines) -> dict:
    ip_counts = Counter()
    per_path = defaultdict(lambda: {"total": 0, "errors": 0})
    latencies = []
    bad = 0
    for line in lines:
        m = LINE.match(line.strip())
        if not m:
            bad += 1                  # never crash on one bad line; count it
            continue
        d = m.groupdict()
        ip_counts[d["ip"]] += 1
        stats = per_path[d["path"]]
        stats["total"] += 1
        if int(d["status"]) >= 500:
            stats["errors"] += 1
        latencies.append(int(d["ms"]))
    return {
        "top_ips": ip_counts.most_common(3),
        "error_rate": {p: s["errors"] / s["total"] for p, s in per_path.items()},
        "p95_ms": percentile(latencies, 95),
        "malformed_lines": bad,
    }


def test_analyse():
    logs = [
        "2026-03-01T10:00:01Z 10.0.0.5 GET /api/ask 200 812ms",
        "2026-03-01T10:00:02Z 10.0.0.7 POST /api/ingest 500 1503ms",
        "garbage line",
        "2026-03-01T10:00:03Z 10.0.0.5 GET /api/ask 200 300ms",
    ]
    r = analyse(logs)
    assert r["top_ips"][0] == ("10.0.0.5", 2)
    assert r["error_rate"]["/api/ingest"] == 1.0
    assert r["malformed_lines"] == 1
```

**Discussion points:** streaming large files (iterate lines, don't `read()` all); memory for p95 at scale (t-digest / histograms); 4xx vs 5xx; time-window bucketing; this is what CloudWatch Logs Insights does — mention it.

### 3.3 Call an unreliable API with retries

**Prompt:** "Write a client that calls an HTTP API that sometimes fails or is slow. Make it robust."

```python
import random
import time

import requests


class RetryableError(Exception):
    pass


RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def call_with_retries(url: str, payload: dict, *, max_attempts: int = 5,
                      base_delay: float = 0.5, max_delay: float = 8.0,
                      timeout: tuple[float, float] = (3.0, 10.0),
                      idempotency_key: str | None = None,
                      session: requests.Session | None = None) -> dict:
    """POST with timeouts, exponential backoff + full jitter, Retry-After support,
    and an idempotency key so retries don't duplicate side effects."""
    s = session or requests.Session()
    headers = {"Idempotency-Key": idempotency_key} if idempotency_key else {}
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            resp = s.post(url, json=payload, headers=headers, timeout=timeout)
            if resp.status_code in RETRYABLE_STATUS:
                retry_after = resp.headers.get("Retry-After")
                raise RetryableError(f"status {resp.status_code}", retry_after)
            resp.raise_for_status()          # 4xx (non-429): don't retry — caller's bug
            return resp.json()
        except (requests.ConnectionError, requests.Timeout, RetryableError) as exc:
            last_exc = exc
            if attempt == max_attempts:
                break
            delay = random.uniform(0, min(max_delay, base_delay * 2 ** (attempt - 1)))
            if isinstance(exc, RetryableError) and exc.args[1:] and exc.args[1]:
                try:
                    delay = max(delay, float(exc.args[1]))
                except ValueError:
                    pass                      # Retry-After can also be an HTTP date
            time.sleep(delay)
    raise RuntimeError(f"failed after {max_attempts} attempts") from last_exc
```

Test with a fake session:

```python
class FakeResp:
    def __init__(self, code, body=None, headers=None):
        self.status_code, self._body, self.headers = code, body or {}, headers or {}
    def json(self): return self._body
    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(self.status_code)

class FakeSession:
    def __init__(self, responses): self.responses = list(responses); self.calls = 0
    def post(self, *a, **k):
        self.calls += 1
        r = self.responses.pop(0)
        if isinstance(r, Exception): raise r
        return r

def test_retries_then_succeeds(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda s: None)
    sess = FakeSession([requests.Timeout(), FakeResp(503), FakeResp(200, {"ok": True})])
    assert call_with_retries("http://x", {}, session=sess) == {"ok": True}
    assert sess.calls == 3

def test_no_retry_on_400(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda s: None)
    sess = FakeSession([FakeResp(400)])
    import pytest
    with pytest.raises(requests.HTTPError):
        call_with_retries("http://x", {}, session=sess)
    assert sess.calls == 1
```

**Discussion points:** why jitter (avoid synchronized retry waves — Module 6.2 Incident 1); retry only idempotent operations or use idempotency keys; total time budget; circuit breaker; don't stack retries across layers; boto3 has built-in retry modes (`standard`, `adaptive`).

### 3.4 Other practical prompts to practise

| Prompt | Key points |
|--------|-----------|
| LRU cache | `OrderedDict` with `move_to_end`/`popitem(last=False)`; or dict + doubly linked list; O(1) ops |
| Chunk text for RAG with overlap | Split by paragraphs/sentences, pack to max tokens, overlap N tokens, keep metadata (page, heading) |
| Concurrent fetch with limit | `asyncio.Semaphore(n)` + `asyncio.gather`; handle partial failures |
| Paginated API → all results | Loop on `next_token`; handle rate limits; generator to stream |
| Deduplicate documents | Hash normalised text (exact); MinHash/SimHash (near-duplicate) |
| Validate LLM JSON output | pydantic model; on failure, retry with error message; or tool-use structured output |
| Simple in-memory vector search | Normalise vectors, cosine similarity with numpy, `argpartition` for top-k |
| Event deduplication by key within time window | dict of key → last_seen; sliding window cleanup |

**LRU cache (often asked):**

```python
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity: int):
        self.cap = capacity
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return -1
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value) -> None:
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.cap:
            self.data.popitem(last=False)
```

**Chunking with overlap (word-based approximation of tokens):**

```python
def chunk_words(text: str, max_words: int = 200, overlap: int = 40) -> list[str]:
    if overlap >= max_words:
        raise ValueError("overlap must be smaller than max_words")
    words = text.split()
    chunks, start = [], 0
    while start < len(words):
        end = min(start + max_words, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap
    return chunks
```

**Bounded concurrency with asyncio:**

```python
import asyncio

async def fetch_all(urls, fetch, limit: int = 10):
    sem = asyncio.Semaphore(limit)

    async def one(u):
        async with sem:
            try:
                return u, await fetch(u), None
            except Exception as e:          # collect errors; don't fail everything
                return u, None, e

    return await asyncio.gather(*(one(u) for u in urls))
```

**Cosine top-k with numpy:**

```python
import numpy as np

def top_k_cosine(query: np.ndarray, matrix: np.ndarray, k: int = 5) -> list[int]:
    q = query / np.linalg.norm(query)
    m = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
    scores = m @ q
    k = min(k, len(scores))
    idx = np.argpartition(-scores, k - 1)[:k]
    return idx[np.argsort(-scores[idx])].tolist()
```

---

## Part 4 — Practice plan

| Week | Problems | Practical |
|------|----------|-----------|
| 1 | Two Sum, Group Anagrams, Top K Frequent, Valid Palindrome, Container, 3Sum | LRU cache |
| 2 | Longest Substring, Min Subarray Len, Valid Parentheses, Daily Temperatures, RPN | Log parser |
| 3 | Islands, Shortest Path Grid, Course Schedule, Clone Graph, Rotting Oranges | Retry client |
| 4 | Kth Largest, Merge K, K Closest, Merge Intervals, Meeting Rooms II, Insert Interval | Rate limiter |
| 5 | Climbing Stairs, Coin Change, House Robber, LCS, Edit Distance, Word Break | Chunker + async fetch |
| 6 | Mixed timed (45 min each, out loud) | Mock practical (60 min) |

Practise on any platform you like; for each problem, after solving, write: pattern name, key insight (one line), complexity.

---

## Real-world scenario

**Practical round at an AI company:** "Here's a CSV of 50,000 support tickets (id, created_at, text, category). Write a script that finds near-duplicate tickets created within 24 hours of each other."

**Strong candidate approach (narrated):**
1. Clarified: what's "near-duplicate"? Agreed: same category, normalised text similarity ≥ 0.9.
2. Brute force O(n²) = 2.5 billion comparisons → too slow.
3. Grouped by category, sorted by time, **sliding window** of 24 h per category; compared only within window — far fewer comparisons.
4. Used normalised text (lowercase, strip numbers like order IDs) and `difflib.SequenceMatcher` quick ratio first, then exact ratio.
5. Mentioned production alternatives: MinHash LSH or embeddings + vector search for scale.
6. Wrote 3 tests including tickets 23h59m vs 24h01m apart (boundary).

**Interviewer feedback:** combined DSA pattern (sliding window) with practical judgement and testing — exactly the FDE profile.

---

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Coding before agreeing on approach | Explain approach + complexity first |
| Silent for minutes | Narrate thinking, even when stuck: "I'm considering…" |
| No tests | Trace an example; list edge cases |
| Over-engineering practical tasks | Start simple, then discuss production extensions |
| Ignoring errors in practical rounds | Handle bad input, timeouts, retries explicitly |
| Fancy one-liners | Readable code wins |
| Panicking on bugs | Debug calmly: print/trace, check assumptions |

---

## Best practices

1. Write a function signature with types first.
2. Use helper functions for clarity.
3. Prefer standard library (`collections`, `heapq`, `itertools`, `bisect`).
4. After solving, ask: "Would you like me to optimise or discuss scaling?"
5. In practical rounds, mention observability (logs/metrics) briefly — it signals production experience.

---

## Exercises

**Exercise 1.** Implement `merge_overlapping_sessions(events)` where each event is (user_id, start, end); merge per user.

<details>
<summary>Answer</summary>

```python
from collections import defaultdict

def merge_sessions(events):
    by_user = defaultdict(list)
    for u, s, e in events:
        by_user[u].append([s, e])
    out = {}
    for u, iv in by_user.items():
        iv.sort()
        merged = []
        for s, e in iv:
            if merged and s <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        out[u] = merged
    return out
```
</details>

**Exercise 2.** Given a list of (timestamp, tokens) for LLM calls, find the maximum tokens used in any 60-second window.

<details>
<summary>Answer</summary>

```python
from collections import deque

def max_tokens_per_minute(calls):        # calls sorted by timestamp (seconds)
    window, total, best = deque(), 0, 0
    for ts, tok in calls:
        window.append((ts, tok)); total += tok
        while window[0][0] <= ts - 60:
            total -= window.popleft()[1]
        best = max(best, total)
    return best
```
Sliding window; O(n). Useful for checking peak TPM vs Bedrock quota.
</details>

**Exercise 3.** Write a function that validates an LLM's JSON output against required keys and types, returning a list of errors.

<details>
<summary>Answer</summary>

```python
import json

SCHEMA = {"claim_id": str, "amount": (int, float), "approved": bool}

def validate(raw: str) -> list[str]:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        return [f"invalid JSON: {e}"]
    if not isinstance(data, dict):
        return ["top-level value must be an object"]
    errs = []
    for k, t in SCHEMA.items():
        if k not in data:
            errs.append(f"missing {k}")
        elif not isinstance(data[k], t) or (t is not bool and isinstance(data[k], bool)):
            errs.append(f"{k} has wrong type {type(data[k]).__name__}")
    return errs
```
(Note `bool` is a subclass of `int` in Python — a classic edge case.) In production, prefer pydantic.
</details>

---

## Interview questions

**Q1. How would you make your rate limiter work across 20 API servers?**

<details>
<summary>Model answer</summary>

"Move state to a shared store. Redis with an atomic Lua script implementing token bucket per key is common; or DynamoDB with conditional updates for lower QPS. Alternatively enforce at the edge — API Gateway usage plans or WAF rate-based rules. Trade-offs: extra latency per request, store availability (fail open or closed?), and hot keys."
</details>

**Q2. Your log parser must process 200 GB of logs daily. What changes?**

<details>
<summary>Model answer</summary>

"Don't do it on one machine in Python loops. Store logs in S3 (compressed, partitioned by date), query with Athena or process with Glue/Spark, or use CloudWatch Logs Insights for operational queries. For percentiles at scale use approximate algorithms (e.g., `approx_percentile` in Athena). Keep the Python parser for local analysis and tests."
</details>

**Q3. Why add jitter to exponential backoff?**

<details>
<summary>Model answer</summary>

"Without jitter, all clients that failed at the same moment retry at the same moments — 1 s, 2 s, 4 s — creating synchronized waves that keep overloading the service. Random jitter spreads retries out, so the service recovers faster and overall success rate improves."
</details>

---

## Further reading

- Python `collections`: https://docs.python.org/3/library/collections.html
- Python `heapq`: https://docs.python.org/3/library/heapq.html
- Python `asyncio`: https://docs.python.org/3/library/asyncio.html
- AWS Builders' Library — Timeouts, retries and backoff with jitter: https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/
- Boto3 retries: https://boto3.amazonaws.com/v1/documentation/api/latest/guide/retries.html
