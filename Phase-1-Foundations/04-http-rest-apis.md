# Module 1.4 — HTTP & REST APIs

> Phase 1 · Foundations | Level: Beginner → Advanced | Est. time: 10 hours

## Why this matters for an FDE

Almost everything you integrate with a customer speaks HTTP: Amazon Bedrock and every AWS service API, the customer's CRM, their ticketing system (ServiceNow, Zendesk, Jira), payment gateways, identity providers, and the API you build for their front end. When a GenAI pilot fails, the cause is often an HTTP detail: a missing timeout, a 429 that was not retried, a webhook that was processed twice, a JWT that expired, a proxy that buffered a streaming response. FDEs who understand HTTP deeply debug these in minutes, design APIs the customer's developers enjoy using, and pass security reviews the first time.

## Learning objectives

- [ ] Describe an HTTP request/response, including methods, headers, body and status codes
- [ ] Use `curl` and Python to call and debug APIs
- [ ] Design clean RESTful resources, URLs and error formats
- [ ] Explain and implement API keys, OAuth 2.0 flows and JWT validation
- [ ] Make write operations safe with idempotency keys
- [ ] Implement offset and cursor pagination
- [ ] Explain rate limiting algorithms and handle 429 correctly as a client
- [ ] Build and verify signed webhooks
- [ ] Stream responses with Server-Sent Events (SSE), the standard for LLM token streaming
- [ ] Write and use an OpenAPI specification

---

## Part 1 — Basics

### 1.1 What HTTP is

HTTP is a **conversation format** between a client (browser, Python script, mobile app) and a server. The client sends a **request**; the server sends back a **response**. Like ordering at a restaurant: you (client) give an order slip (request) to the waiter; the kitchen (server) returns a plate (response) with a note "OK" or "sorry, sold out".

A raw HTTP/1.1 request:

```http
POST /v1/tickets HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer eyJhbGciOi...
Content-Length: 52

{"customer_id": "C-9", "text": "Card charged twice"}
```

A raw response:

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: /v1/tickets/T-1001
X-Request-Id: 7f3c2a

{"id": "T-1001", "status": "open"}
```

Parts:

| Part | Example | Purpose |
|------|---------|---------|
| Method | `GET`, `POST` | What action |
| Path + query | `/v1/tickets?status=open` | Which resource, filters |
| Headers | `Content-Type`, `Authorization` | Metadata |
| Body | JSON | Data (not used with GET) |
| Status code | `201` | Result category |

**HTTPS** = HTTP inside TLS encryption. Always use HTTPS outside localhost. TLS gives confidentiality (no one can read), integrity (no one can change) and server authentication (the certificate proves who the server is).

**Versions:** HTTP/1.1 (text, one request at a time per connection), HTTP/2 (binary, many parallel streams on one connection; used by gRPC), HTTP/3 (over QUIC/UDP, faster on bad networks).

### 1.2 Methods

| Method | Meaning | Safe? | Idempotent? | Has body? |
|--------|---------|-------|-------------|-----------|
| `GET` | Read a resource | Yes | Yes | No |
| `HEAD` | Like GET, headers only | Yes | Yes | No |
| `POST` | Create / trigger an action | No | **No** | Yes |
| `PUT` | Replace a resource fully | No | Yes | Yes |
| `PATCH` | Partially update | No | Not guaranteed | Yes |
| `DELETE` | Remove | No | Yes | Usually no |
| `OPTIONS` | Ask what is allowed (CORS preflight) | Yes | Yes | No |

- **Safe** = does not change server state.
- **Idempotent** = doing it 1 time or 10 times has the same effect. `DELETE /tickets/5` twice → ticket still deleted. `POST /payments` twice → **two payments**. This is why retries on POST are dangerous (see Part 3).

### 1.3 Status codes

| Range | Meaning | Common codes |
|-------|---------|--------------|
| 1xx | Informational | `101 Switching Protocols` (WebSocket) |
| 2xx | Success | `200 OK`, `201 Created`, `202 Accepted`, `204 No Content` |
| 3xx | Redirect | `301 Moved Permanently`, `302 Found`, `304 Not Modified` |
| 4xx | **Client** error (your request is wrong) | `400`, `401`, `403`, `404`, `409`, `422`, `429` |
| 5xx | **Server** error | `500`, `502`, `503`, `504` |

The ones you must know by heart:

| Code | Name | When | Retry? |
|------|------|------|--------|
| 200 | OK | Successful GET/PUT/PATCH | — |
| 201 | Created | POST created a resource (add `Location` header) | — |
| 202 | Accepted | Work queued for async processing (e.g. long LLM job) | — |
| 204 | No Content | Success, no body (DELETE) | — |
| 400 | Bad Request | Malformed JSON, invalid parameters | No |
| 401 | Unauthorized | Not authenticated (missing/expired token) | After refreshing token |
| 403 | Forbidden | Authenticated but not allowed | No |
| 404 | Not Found | Resource does not exist | No |
| 409 | Conflict | Version conflict, duplicate, idempotency key reused with different body | No (resolve) |
| 413 | Payload Too Large | Upload too big | No |
| 422 | Unprocessable Entity | Syntax OK but validation failed (FastAPI uses this) | No |
| 429 | Too Many Requests | Rate limited — read `Retry-After` | **Yes, with backoff** |
| 500 | Internal Server Error | Bug on server | Maybe (if idempotent) |
| 502 | Bad Gateway | Proxy/load balancer got a bad response upstream | Yes |
| 503 | Service Unavailable | Overloaded / maintenance | Yes |
| 504 | Gateway Timeout | Upstream too slow (classic for long LLM calls behind API Gateway's 29s limit) | Yes, but fix the design |

### 1.4 Headers you will see daily

| Header | Example | Purpose |
|--------|---------|---------|
| `Content-Type` | `application/json` | Format of the body you send |
| `Accept` | `text/event-stream` | Format you want back |
| `Authorization` | `Bearer <token>` | Credentials |
| `User-Agent` | `acme-bot/1.2` | Who is calling |
| `Cache-Control` | `no-store` | Caching rules |
| `ETag` / `If-None-Match` | `"v42"` | Caching / conditional requests |
| `If-Match` | `"v42"` | Optimistic locking on update |
| `Retry-After` | `30` | Wait before retry (429/503) |
| `X-Request-Id` / `traceparent` | `7f3c2a` | Correlate logs across services |
| `Idempotency-Key` | `uuid` | Safe retries of POST |
| `Location` | `/v1/tickets/T-1` | URL of created resource |

### 1.5 Calling APIs with curl and Python

```bash
# GET with query and verbose output (-v shows request and response headers)
curl -v "https://httpbin.org/get?model=claude"

# POST JSON
curl -s -X POST https://httpbin.org/post \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer test-token" \
  -d '{"prompt": "hello"}'

# Only print status code and total time
curl -s -o /dev/null -w "%{http_code} %{time_total}s\n" https://httpbin.org/status/503

# Follow redirects, fail on HTTP errors (good in scripts)
curl -fsSL https://example.com -o page.html
```

(On Windows PowerShell, use `curl.exe` to avoid the `Invoke-WebRequest` alias, and use `NUL` instead of `/dev/null`.)

Python with `httpx`:

```python
import httpx

with httpx.Client(base_url="https://httpbin.org", timeout=10.0) as client:
    r = client.post("/post", json={"prompt": "hello"},
                    headers={"Authorization": "Bearer test-token"})
    print(r.status_code)                    # 200
    print(r.headers["content-type"])        # application/json
    print(r.json()["json"])                 # {'prompt': 'hello'}
    print(r.request.headers["content-type"])  # application/json (set by json=)
```

### 1.6 What happens when you call an API (end to end)

1. **DNS** resolves `api.example.com` → IP address.
2. **TCP** handshake to port 443.
3. **TLS** handshake: certificate check, keys agreed.
4. HTTP request sent; it may pass a CDN (CloudFront), a load balancer (ALB), API Gateway, a WAF.
5. Server handles it, maybe calls a database and an LLM.
6. Response flows back the same way.

Each step can fail with a different symptom: DNS error, connection refused, TLS certificate error, 502 from the load balancer, 504 timeout. Knowing the chain tells you where to look (Module 1.9 shows the Linux tools).

---

## Part 2 — Intermediate

### 2.1 REST design

**REST** = design style where everything is a **resource** (a noun) at a URL, and HTTP methods are the verbs.

| Action | Good | Bad |
|--------|------|-----|
| List tickets | `GET /v1/tickets` | `GET /v1/getTickets` |
| Get one | `GET /v1/tickets/T-1` | `GET /v1/ticket?id=T-1` |
| Create | `POST /v1/tickets` | `POST /v1/createTicket` |
| Update part | `PATCH /v1/tickets/T-1` | `POST /v1/updateTicket` |
| Delete | `DELETE /v1/tickets/T-1` | `GET /v1/deleteTicket?id=T-1` |
| Sub-resource | `GET /v1/tickets/T-1/comments` | `GET /v1/comments?ticketId=T-1` (OK too, but less clear) |
| Action that is not CRUD | `POST /v1/tickets/T-1:summarize` or `POST /v1/tickets/T-1/summaries` | `GET /v1/summarize?id=T-1` |

Rules of thumb:

- Plural nouns, lowercase, hyphens: `/v1/support-tickets`.
- Version in the path (`/v1/`) or header. Path is simpler and most common.
- Filtering, sorting, field selection via query: `?status=open&sort=-created_at&fields=id,status`.
- Return the created/updated resource in the response body.
- Use ISO 8601 UTC timestamps: `"2024-05-01T10:00:00Z"`.
- Use `snake_case` or `camelCase` consistently (pick one per API).
- Never break existing clients: add fields, do not remove or rename them inside a version.

**Consistent error format** — use RFC 9457 "Problem Details" (`application/problem+json`):

```json
{
  "type": "https://api.example.com/errors/validation",
  "title": "Validation failed",
  "status": 422,
  "detail": "field 'priority' must be one of low, medium, high",
  "instance": "/v1/tickets",
  "request_id": "7f3c2a",
  "errors": [{"field": "priority", "message": "must be one of low, medium, high"}]
}
```

Always include a `request_id` so the customer can quote it to support.

### 2.2 Authentication and authorization

- **Authentication (AuthN):** *who are you?*
- **Authorization (AuthZ):** *what are you allowed to do?*

| Method | How it works | Good for | Watch out |
|--------|--------------|----------|-----------|
| API key | Static secret in header `x-api-key` | Server-to-server, simple partners | Hard to rotate, no user identity; store hashed |
| Basic auth | `base64(user:pass)` in header | Legacy, internal tools | Only over HTTPS; not for public APIs |
| OAuth 2.0 + JWT | Short-lived signed access token from an identity provider | Users, apps, enterprise SSO | Validate properly, handle expiry |
| AWS SigV4 | Request signed with AWS credentials | Calling AWS APIs, IAM-auth API Gateway | Use SDKs; clock skew breaks it |
| mTLS | Client presents certificate | High-security B2B (banks) | Certificate lifecycle management |

#### API keys

```python
import hashlib
import hmac
import secrets

# issue: show the key ONCE to the customer, store only the hash
raw_key = "sk_live_" + secrets.token_urlsafe(32)
stored_hash = hashlib.sha256(raw_key.encode()).hexdigest()

def verify(presented: str) -> bool:
    candidate = hashlib.sha256(presented.encode()).hexdigest()
    return hmac.compare_digest(candidate, stored_hash)   # constant-time compare

print(verify(raw_key), verify("sk_live_wrong"))   # True False
```

#### OAuth 2.0 in simple words

OAuth 2.0 is a **valet key** system. Instead of giving an app your main password, an **authorization server** (Amazon Cognito, Okta, Entra ID, Auth0) gives the app a **limited, short-lived token**.

Roles: **Resource owner** (user), **Client** (the app), **Authorization server** (issues tokens), **Resource server** (your API).

| Flow (grant type) | Who uses it | Notes |
|-------------------|-------------|-------|
| Authorization Code + PKCE | Web apps, SPAs, mobile apps with a user | The standard for users. PKCE protects public clients |
| Client Credentials | Service-to-service, no user | Backend jobs, partner integrations |
| Refresh Token | Get new access token without login | Store securely; rotate |
| Device Code | TVs, CLIs | User logs in on another device |
| Implicit / Password | **Deprecated** | Do not use |

Client credentials example:

```python
import time
import httpx

class TokenProvider:
    """Caches an OAuth2 client-credentials token and refreshes before expiry."""
    def __init__(self, token_url: str, client_id: str, client_secret: str, scope: str) -> None:
        self.token_url, self.client_id, self.client_secret, self.scope = (
            token_url, client_id, client_secret, scope)
        self._token: str | None = None
        self._expires_at = 0.0

    def get(self, http: httpx.Client) -> str:
        if self._token and time.time() < self._expires_at - 60:   # 60s safety margin
            return self._token
        r = http.post(self.token_url,
                      data={"grant_type": "client_credentials", "scope": self.scope},
                      auth=(self.client_id, self.client_secret))
        r.raise_for_status()
        body = r.json()
        self._token = body["access_token"]
        self._expires_at = time.time() + body.get("expires_in", 3600)
        return self._token
```

#### JWT (JSON Web Token)

A JWT is a **signed ID card**: `header.payload.signature`, each part base64url-encoded. Anyone can **read** the payload; only the issuer can **sign** it. Your API checks the signature and the claims.

Payload example:

```json
{
  "iss": "https://cognito-idp.us-east-1.amazonaws.com/us-east-1_AbC",
  "sub": "8f1c-user-id",
  "aud": "my-api-client-id",
  "exp": 1714560000,
  "iat": 1714556400,
  "scope": "tickets:read tickets:write",
  "tenant_id": "acme-bank"
}
```

**Validation checklist** (all of these, every request):

1. Signature valid with the issuer's public key (from its **JWKS** URL; cache keys by `kid`).
2. Algorithm is the one you expect (e.g. `RS256`). **Never accept `alg: none`**, never let the token choose.
3. `exp` in the future (allow small clock skew), `nbf` if present.
4. `iss` equals your trusted issuer.
5. `aud` (or `client_id` for Cognito access tokens) equals your API.
6. Required scopes/roles for this endpoint (authorization).

```python
# pip install "pyjwt[crypto]"
import time
import jwt  # PyJWT

SECRET = "dev-only-secret-change-me-at-least-32-bytes"   # HS256 for demo only; use RS256 + JWKS in prod

token = jwt.encode(
    {"sub": "user-1", "aud": "tickets-api", "iss": "https://auth.example.com",
     "scope": "tickets:read", "exp": int(time.time()) + 300},
    SECRET, algorithm="HS256",
)

def require_scope(token: str, needed: str) -> dict:
    claims = jwt.decode(
        token, SECRET,
        algorithms=["HS256"],                     # allow-list
        audience="tickets-api",
        issuer="https://auth.example.com",
        options={"require": ["exp", "iss", "aud", "sub"]},
        leeway=30,
    )
    if needed not in claims.get("scope", "").split():
        raise PermissionError(f"missing scope {needed}")
    return claims

print(require_scope(token, "tickets:read")["sub"])   # user-1
try:
    require_scope(token, "tickets:write")
except PermissionError as e:
    print(e)                                         # missing scope tickets:write
```

Production with RS256 + JWKS:

```python
from jwt import PyJWKClient
jwks = PyJWKClient("https://cognito-idp.us-east-1.amazonaws.com/<pool-id>/.well-known/jwks.json")
signing_key = jwks.get_signing_key_from_jwt(token)    # cached by kid
claims = jwt.decode(token, signing_key.key, algorithms=["RS256"], audience="...", issuer="...")
```

Do not put secrets or sensitive PII in JWT payloads — they are only encoded, not encrypted.

### 2.3 Pagination

Never return 1 million rows in one response. Return **pages**.

| Style | Request | Pros | Cons |
|-------|---------|------|------|
| Offset/limit | `?limit=50&offset=100` | Simple, jump to page N | Slow on big offsets; items shift when data changes (duplicates/missed rows) |
| Page number | `?page=3&size=50` | Human-friendly | Same as offset |
| Cursor (keyset) | `?limit=50&cursor=eyJpZCI6...` | Fast and stable at any depth | Cannot jump to page N |

Cursor responses typically look like:

```json
{
  "data": [{"id": "T-101"}, {"id": "T-102"}],
  "next_cursor": "eyJjcmVhdGVkX2F0IjoiMjAyNC0wNS0wMVQxMDowMDowMFoiLCJpZCI6IlQtMTAyIn0",
  "has_more": true
}
```

The cursor is an **opaque** encoding of "the last item I gave you" (e.g. `created_at` + `id`). The server queries `WHERE (created_at, id) > (:c, :id) ORDER BY created_at, id LIMIT 50` — an index seek, fast at any depth (see Module 1.6). DynamoDB's `LastEvaluatedKey` and S3's `ContinuationToken` work the same way.

**Client side — consume all pages with a generator:**

```python
from typing import Iterator
import httpx

def iter_tickets(client: httpx.Client, status: str = "open") -> Iterator[dict]:
    cursor: str | None = None
    while True:
        params = {"status": status, "limit": 100}
        if cursor:
            params["cursor"] = cursor
        r = client.get("/v1/tickets", params=params)
        r.raise_for_status()
        body = r.json()
        yield from body["data"]
        cursor = body.get("next_cursor")
        if not body.get("has_more") or not cursor:
            return
```

### 2.4 Rate limiting

Rate limiting protects a service from overload and makes usage fair between tenants.

| Algorithm | Idea | Notes |
|-----------|------|-------|
| Fixed window | Max N requests per calendar minute | Simple; bursts at window edges |
| Sliding window | Count over the last 60 s | Smoother; more memory |
| **Token bucket** | Bucket refills at rate r, holds max b tokens; each request takes one | Allows short bursts; used by AWS API Gateway and many AWS services |
| Leaky bucket | Requests leave at a constant rate | Smooths output |

Server responses: `429 Too Many Requests` with `Retry-After`, and often `RateLimit-Limit`, `RateLimit-Remaining`, `RateLimit-Reset` headers.

**Token bucket in Python** (also useful client-side to stay under a Bedrock quota):

```python
import time

class TokenBucket:
    def __init__(self, rate_per_sec: float, capacity: int) -> None:
        self.rate = rate_per_sec
        self.capacity = capacity
        self.tokens = float(capacity)
        self.updated = time.monotonic()

    def allow(self, cost: float = 1.0) -> bool:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False

bucket = TokenBucket(rate_per_sec=5, capacity=10)
allowed = sum(bucket.allow() for _ in range(25))
print("allowed in burst:", allowed)   # 10
time.sleep(1)
print("after 1s:", sum(bucket.allow() for _ in range(25)))   # ~5
```

For LLMs, limits are usually on **requests per minute AND tokens per minute**. Use `cost=estimated_tokens` for a second bucket.

In a multi-instance service, the bucket state must be shared — usually in Redis (Module 1.7) or delegated to API Gateway usage plans.

---

## Part 3 — Advanced / Production

### 3.1 Idempotency

**Problem:** A client sends `POST /v1/payments`. The network drops the response. Did the payment happen? If the client retries, the customer may be charged twice.

**Solution: Idempotency-Key.** The client generates a unique key (UUID) per logical operation and sends it on every retry. The server stores `key → response`. A repeat with the same key returns the stored response instead of doing the work again.

Server logic:

1. Look up key (scoped per tenant/user).
2. Not found → insert record `{status: "in_progress", request_hash}` atomically (unique constraint / DynamoDB conditional put). Do the work. Save the response with `status: "done"`.
3. Found, `done`, same request hash → return the saved response.
4. Found, different request hash → `409 Conflict` or `422` (key reuse with different body).
5. Found, `in_progress` → `409` and ask the client to retry later.
6. Expire keys after 24h–7 days.

```python
import hashlib
import json
import threading
import uuid

class IdempotencyStore:
    """In-memory demo. In production use DynamoDB conditional writes or a DB unique index."""
    def __init__(self) -> None:
        self._data: dict[str, dict] = {}
        self._lock = threading.Lock()

    def begin(self, key: str, req_hash: str) -> dict | None:
        with self._lock:
            rec = self._data.get(key)
            if rec is None:
                self._data[key] = {"state": "in_progress", "hash": req_hash}
                return None                      # caller should do the work
            if rec["hash"] != req_hash:
                raise ValueError("409: idempotency key reused with a different request")
            if rec["state"] == "in_progress":
                raise RuntimeError("409: request still in progress")
            return rec["response"]               # replay

    def finish(self, key: str, response: dict) -> None:
        with self._lock:
            self._data[key].update(state="done", response=response)

store = IdempotencyStore()
charges: list[dict] = []

def create_payment(body: dict, idem_key: str) -> dict:
    req_hash = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    cached = store.begin(idem_key, req_hash)
    if cached is not None:
        return cached
    payment = {"id": str(uuid.uuid4()), "amount": body["amount"], "status": "succeeded"}
    charges.append(payment)                     # the side effect
    store.finish(idem_key, payment)
    return payment

key = str(uuid.uuid4())
a = create_payment({"amount": 499}, key)
b = create_payment({"amount": 499}, key)        # client retry
print(a == b, len(charges))                     # True 1
```

AWS link: Lambda Powertools has an `idempotent` decorator backed by DynamoDB; SQS/EventBridge deliver **at least once**, so consumers must be idempotent too.

### 3.2 Webhooks

A webhook is a **reverse API call**: instead of you polling "any new events?", the provider calls your URL when something happens. Like a courier ringing your bell instead of you checking the door every minute.

Webhook design rules (both when you **receive** and when you **send** them):

| Concern | Practice |
|---------|----------|
| Authenticity | HMAC signature header over timestamp + raw body with a shared secret |
| Replay attacks | Include timestamp; reject if older than 5 minutes |
| Duplicates | Deliveries are at-least-once; dedupe by `event_id` |
| Speed | Return `2xx` quickly (< few seconds); queue work (SQS) and process async |
| Ordering | Not guaranteed; use timestamps/versions, not arrival order |
| Retries (sender) | Exponential backoff for hours/days; dead-letter after max |
| Security | HTTPS only; consider IP allow-lists; never trust payload without verification |

**Verify a signed webhook:**

```python
import hashlib
import hmac
import json
import time

SECRET = b"whsec_demo"

def sign(body: bytes, ts: int) -> str:
    msg = f"{ts}.".encode() + body
    return hmac.new(SECRET, msg, hashlib.sha256).hexdigest()

def verify_webhook(body: bytes, ts_header: str, sig_header: str, tolerance_s: int = 300) -> dict:
    ts = int(ts_header)
    if abs(time.time() - ts) > tolerance_s:
        raise ValueError("timestamp outside tolerance (possible replay)")
    expected = sign(body, ts)
    if not hmac.compare_digest(expected, sig_header):
        raise ValueError("bad signature")
    return json.loads(body)        # parse ONLY after verifying the raw bytes

# simulate the provider
body = json.dumps({"event_id": "evt_1", "type": "ticket.created", "data": {"id": "T-5"}}).encode()
ts = int(time.time())
print(verify_webhook(body, str(ts), sign(body, ts))["type"])   # ticket.created
```

Important: compute the signature over the **raw request bytes**. If you parse JSON and re-serialise, whitespace/key order changes and the signature fails.

### 3.3 Streaming and Server-Sent Events (SSE)

LLMs generate tokens one by one. Waiting 20 seconds for a full answer feels broken; showing tokens as they arrive feels fast. **Time to first token** is the key UX metric.

Options:

| Technique | Direction | Notes |
|-----------|-----------|-------|
| Polling | Client asks repeatedly | Simple, wasteful |
| Long polling | Server holds request until data | Old-school |
| **SSE** | Server → client, over normal HTTP | Text events; auto-reconnect in browsers; used by most LLM APIs |
| WebSocket | Both directions | Chat apps with bi-directional needs; more infrastructure |
| Chunked HTTP / JSON Lines | Server → client | Simple streaming of NDJSON |

SSE wire format (`Content-Type: text/event-stream`):

```
event: token
data: {"text": "Hello"}

event: token
data: {"text": " world"}

event: done
data: {"input_tokens": 12, "output_tokens": 2}

```

Each event is lines of `field: value`, ended by a **blank line**. Fields: `data`, `event`, `id`, `retry`. Lines starting with `:` are comments (used as keep-alive pings).

**Consuming SSE in Python:**

```python
import json
from typing import Iterator
import httpx

def iter_sse(lines: Iterator[str]) -> Iterator[tuple[str, str]]:
    """Minimal SSE parser: yields (event, data)."""
    event, data = "message", []
    for line in lines:
        if line == "":
            if data:
                yield event, "\n".join(data)
            event, data = "message", []
        elif line.startswith(":"):
            continue                                    # comment / heartbeat
        else:
            field, _, value = line.partition(":")
            value = value.removeprefix(" ")
            if field == "event":
                event = value
            elif field == "data":
                data.append(value)

def stream_chat(url: str, prompt: str) -> None:
    with httpx.Client(timeout=httpx.Timeout(10.0, read=60.0)) as client:
        with client.stream("POST", url, json={"prompt": prompt},
                           headers={"Accept": "text/event-stream"}) as r:
            r.raise_for_status()
            for event, data in iter_sse(r.iter_lines()):
                if event == "token":
                    print(json.loads(data)["text"], end="", flush=True)
                elif event == "done":
                    print("\n[usage]", data)

# offline test of the parser
sample = ["event: token", 'data: {"text": "Hi"}', "", ": ping", "",
          "event: done", 'data: {"output_tokens": 1}', ""]
print(list(iter_sse(iter(sample))))
# [('token', '{"text": "Hi"}'), ('done', '{"output_tokens": 1}')]
```

Production gotchas for streaming:

- **Proxies buffer** responses (nginx, some load balancers). Disable buffering (`X-Accel-Buffering: no` for nginx) or the user sees nothing until the end.
- **API Gateway REST** has a 29-second integration timeout by default and historically did not stream; use Lambda Function URLs with response streaming, ALB → ECS/Fargate, or API Gateway WebSocket for long streams.
- Send heartbeat comments every ~15 s so idle connections are not closed.
- Handle client disconnects: stop generating (and paying for) tokens.

Module 1.5 builds an SSE endpoint in FastAPI.

### 3.4 Long-running operations: async request-reply

Some LLM jobs take minutes (summarising a 300-page contract). Do not hold an HTTP request open.

```
POST /v1/summaries            → 202 Accepted, Location: /v1/jobs/J-9
GET  /v1/jobs/J-9             → 200 {"status": "running", "progress": 0.4}
GET  /v1/jobs/J-9             → 200 {"status": "succeeded", "result_url": "/v1/summaries/S-3"}
```

Optionally notify completion with a webhook. On AWS: API → SQS → worker (Lambda/ECS) → DynamoDB job table → EventBridge/webhook.

### 3.5 Caching and conditional requests

- `Cache-Control: public, max-age=300` lets CDNs/browsers cache.
- `ETag: "v42"` + client sends `If-None-Match: "v42"` → server returns `304 Not Modified` (no body).
- **Optimistic locking:** `PATCH` with `If-Match: "v42"`; if the resource changed, server returns `412 Precondition Failed`. Prevents two agents overwriting each other's ticket edits.

### 3.6 OpenAPI

**OpenAPI** is a machine-readable contract (YAML/JSON) describing your API: paths, parameters, schemas, auth, errors. From it you can generate docs (Swagger UI/ReDoc), client SDKs, mock servers, tests, and import into API Gateway. It also defines **tools** for LLM agents (Bedrock Agents action groups use OpenAPI schemas).

```yaml
openapi: 3.1.0
info:
  title: Tickets API
  version: 1.0.0
servers:
  - url: https://api.example.com/v1
security:
  - bearerAuth: []
paths:
  /tickets:
    get:
      summary: List tickets
      operationId: listTickets
      parameters:
        - name: status
          in: query
          schema: { type: string, enum: [open, closed] }
        - name: limit
          in: query
          schema: { type: integer, minimum: 1, maximum: 100, default: 20 }
        - name: cursor
          in: query
          schema: { type: string }
      responses:
        "200":
          description: A page of tickets
          content:
            application/json:
              schema: { $ref: "#/components/schemas/TicketPage" }
        "401": { $ref: "#/components/responses/Problem" }
    post:
      summary: Create a ticket
      operationId: createTicket
      parameters:
        - name: Idempotency-Key
          in: header
          required: true
          schema: { type: string, format: uuid }
      requestBody:
        required: true
        content:
          application/json:
            schema: { $ref: "#/components/schemas/TicketCreate" }
      responses:
        "201":
          description: Created
          content:
            application/json:
              schema: { $ref: "#/components/schemas/Ticket" }
        "422": { $ref: "#/components/responses/Problem" }
components:
  securitySchemes:
    bearerAuth: { type: http, scheme: bearer, bearerFormat: JWT }
  schemas:
    TicketCreate:
      type: object
      required: [customer_id, text]
      properties:
        customer_id: { type: string }
        text: { type: string, maxLength: 5000 }
        priority: { type: string, enum: [low, medium, high], default: medium }
    Ticket:
      allOf:
        - $ref: "#/components/schemas/TicketCreate"
        - type: object
          required: [id, status, created_at]
          properties:
            id: { type: string }
            status: { type: string, enum: [open, closed] }
            created_at: { type: string, format: date-time }
    TicketPage:
      type: object
      properties:
        data: { type: array, items: { $ref: "#/components/schemas/Ticket" } }
        next_cursor: { type: [string, "null"] }
        has_more: { type: boolean }
  responses:
    Problem:
      description: Error
      content:
        application/problem+json:
          schema:
            type: object
            properties:
              type: { type: string }
              title: { type: string }
              status: { type: integer }
              detail: { type: string }
```

**Design-first vs code-first:** design-first (write the YAML, review with the customer, then implement) is better when many teams depend on the API. Code-first (FastAPI generates the spec from your code) is faster for small teams. Either way, the spec should be in git and checked in CI (e.g. linted, diffed for breaking changes).

---

## Real-world FDE scenario

**Customer:** A mid-size insurance company wants a GenAI "claims assistant": agents paste a claim, get a summary and a draft reply. The front end is built by the customer's web team; the back end and LLM integration by the FDE.

**Decisions and why:**

1. **Contract first.** The FDE wrote an OpenAPI spec on day 2 and reviewed it with the web team. They built against a mock server from the spec while the back end was built. Saved ~1 week.
2. **Auth.** The company uses Entra ID (Azure AD). Agents sign in with Authorization Code + PKCE; the API validates JWTs (issuer, audience, `exp`, RS256, JWKS cached) and checks a `claims.read` role. The batch re-processing job uses Client Credentials.
3. **Streaming.** First version returned the whole summary after 18 s; agents complained. Switched to SSE. Time to first token became 0.9 s. Discovered the corporate reverse proxy buffered the stream — fixed with `X-Accel-Buffering: no` and heartbeats.
4. **Timeout.** API Gateway REST's 29 s limit caused 504s on long claims. The FDE moved the streaming endpoint to an ALB in front of ECS Fargate, and made 100+ page claim summaries an async job (`202 Accepted` + polling).
5. **Idempotency.** "Send reply to customer" is a POST that triggers an email via the CRM. Double-clicks sent two emails. Added an `Idempotency-Key` generated by the UI per draft; duplicates dropped to zero.
6. **Webhooks.** The CRM notifies "claim updated" via webhook. The handler verifies the HMAC signature on raw bytes, rejects timestamps older than 5 minutes, writes the event to SQS, and returns 200 in < 100 ms. A worker dedupes by `event_id`.
7. **Rate limits.** Bedrock quota was the bottleneck at peak (Monday morning). A per-tenant token bucket in Redis returns `429` with `Retry-After`, and the UI shows "high demand, retrying...".

Outcome: passed the security review on the first attempt because every decision was documented against the OpenAPI spec.

---

## Common mistakes & how to avoid them

| Mistake | Effect | Fix |
|---------|--------|-----|
| Retrying POST without idempotency | Duplicate orders/emails/payments | Idempotency-Key + server-side store |
| Returning `200` with `{"error": ...}` | Clients and monitoring think it succeeded | Use proper 4xx/5xx codes |
| `401` vs `403` confused | Wrong client behaviour | 401 = who are you? 403 = not allowed |
| Ignoring `Retry-After` | Longer throttling, possible bans | Honour it; backoff with jitter |
| Decoding JWT without verifying | Anyone can forge identity | Verify signature, alg, iss, aud, exp |
| Long-lived API keys in frontend code | Key stolen in minutes | Keys only server-side; use OAuth for users |
| Offset pagination over huge tables | Slow queries, missed/duplicated items | Cursor/keyset pagination |
| Verifying webhook signature on re-serialised JSON | Signature mismatch | Use raw request bytes |
| Doing slow work inside webhook handler | Provider times out and retries → duplicates | Ack fast, queue, process async |
| Streaming behind a buffering proxy | Users see nothing until done | Disable buffering; heartbeats |
| Breaking changes without versioning | Customer integrations break | Additive changes only; new version for breaking ones |
| Logging Authorization headers | Token leakage | Redact sensitive headers in logs |

## Best practices / strategies

- Write the OpenAPI contract early and review it with consumers; generate docs and mocks from it.
- Use one consistent error format (Problem Details) with a `request_id` everywhere.
- Propagate a correlation ID (`X-Request-Id` or W3C `traceparent`) through every hop and log it.
- Set explicit client timeouts for connect and read; set server timeouts lower than upstream timeouts.
- Treat every network call as "may fail, may be slow, may be duplicated".
- Make writes idempotent; make consumers of queues and webhooks idempotent.
- Prefer cursor pagination for anything that can grow; cap `limit`.
- Use short-lived tokens (minutes to an hour) and refresh tokens; rotate secrets.
- Rate-limit per tenant/API key, return `429` + `Retry-After`, and expose limits in headers.
- For LLM endpoints: stream by default, use async jobs for long work, and stop generation on client disconnect.
- Use `curl -v` first when debugging — it removes your code from the equation.

---

## Hands-on labs

### Lab 1 (Easy) — curl detective

Using `curl` against `https://httpbin.org`:

1. Send a GET with query `?model=claude` and show request + response headers.
2. Send a POST with JSON body and an `Authorization: Bearer abc` header; confirm the server saw both.
3. Request `/status/429`, `/status/503`, `/status/201` and print only the status code and total time.
4. Request `/redirect/2` with and without `-L`. Explain the difference.

**Acceptance criteria:** You can explain every line of `curl -v` output (the `>` lines are request, `<` are response, `*` are connection/TLS info).

<details><summary>Solution</summary>

```bash
curl -v "https://httpbin.org/get?model=claude"
curl -s -X POST https://httpbin.org/post -H "Content-Type: application/json" \
     -H "Authorization: Bearer abc" -d '{"q":"hi"}'
for c in 429 503 201; do curl -s -o /dev/null -w "$c -> %{http_code} %{time_total}s\n" https://httpbin.org/status/$c; done
curl -s -o /dev/null -w "%{http_code}\n" https://httpbin.org/redirect/2     # 302
curl -sL -o /dev/null -w "%{http_code}\n" https://httpbin.org/redirect/2    # 200 (followed)
```
</details>

### Lab 2 (Medium) — Resilient API client

Write a Python client for `httpbin.org` with:
- connect timeout 3 s, read timeout 10 s;
- retries for 429/502/503/504 and timeouts, max 4 attempts, full-jitter backoff, honouring `Retry-After` if present;
- no retry on 4xx other than 429;
- an `X-Request-Id` (uuid4) header generated once per logical call and reused across retries.

**Acceptance criteria**
- Test with `httpx.MockTransport` returning 503, 503, 200 → succeeds after 3 calls with the same request ID.
- Returning 400 → raises immediately after 1 call.

<details><summary>Solution</summary>

```python
import random, time, uuid, httpx

RETRY_STATUS = {429, 502, 503, 504}

def call(client: httpx.Client, method: str, url: str, attempts: int = 4, **kw) -> httpx.Response:
    headers = {**kw.pop("headers", {}), "X-Request-Id": str(uuid.uuid4())}
    for i in range(attempts):
        try:
            r = client.request(method, url, headers=headers, **kw)
            if r.status_code not in RETRY_STATUS:
                r.raise_for_status()
                return r
            wait = float(r.headers.get("Retry-After", random.uniform(0, min(8, 0.5 * 2 ** i))))
        except httpx.TimeoutException:
            if i == attempts - 1:
                raise
            wait = random.uniform(0, min(8, 0.5 * 2 ** i))
        if i == attempts - 1:
            r.raise_for_status()
        time.sleep(wait)
    raise AssertionError

seen = []
def handler(req: httpx.Request) -> httpx.Response:
    seen.append(req.headers["X-Request-Id"])
    return httpx.Response(503 if len(seen) < 3 else 200, headers={"Retry-After": "0"})

c = httpx.Client(transport=httpx.MockTransport(handler), base_url="https://x",
                 timeout=httpx.Timeout(10, connect=3))
assert call(c, "GET", "/").status_code == 200 and len(set(seen)) == 1 and len(seen) == 3
```
</details>

### Lab 3 (Medium) — JWT validation

Using PyJWT, generate an RSA key pair (`cryptography` package), issue an RS256 token with `iss`, `aud`, `sub`, `exp`, `scope`. Write `validate(token)` that enforces all checks from Part 2.2.

**Acceptance criteria** — your function rejects: an expired token, a wrong audience, a token signed with a different key, a token with `alg=HS256` signed using the public key as the secret (classic algorithm confusion attack), and a token missing the required scope.

<details><summary>Solution hints</summary>

```python
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
priv_pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption())
pub_pem = key.public_key().public_bytes(serialization.Encoding.PEM,
                                        serialization.PublicFormat.SubjectPublicKeyInfo)
```
Decode with `algorithms=["RS256"]` only — that single allow-list defeats the algorithm confusion attack. Use `pytest.raises(jwt.ExpiredSignatureError)`, `jwt.InvalidAudienceError`, `jwt.InvalidSignatureError`, `jwt.InvalidAlgorithmError`.
</details>

### Lab 4 (Hard) — Webhook receiver with dedupe

Build a small HTTP server (FastAPI after Module 1.5, or `http.server` now) with `POST /webhooks/crm` that:
1. Verifies an HMAC-SHA256 signature `t=<ts>,v1=<hex>` in header `X-Signature` over `"{ts}." + raw_body`.
2. Rejects timestamps older than 300 s.
3. Dedupes by `event_id` (in memory or SQLite).
4. Returns 200 within 50 ms and processes the event in a background thread/queue.

Write a sender script that delivers 5 events, re-sends 2 of them, and sends 1 with a bad signature.

**Acceptance criteria:** exactly 5 events processed; bad signature gets `401`; duplicate returns `200` (not an error — the provider should stop retrying) but is not processed again.

<details><summary>Solution hints</summary>

- Parse header: `dict(p.split("=", 1) for p in header.split(","))`.
- Dedupe store: `INSERT INTO events(event_id) VALUES (?)` with a PRIMARY KEY; catch `sqlite3.IntegrityError` → duplicate.
- Background: `queue.Queue` + worker thread; handler only verifies, dedupes, enqueues.
- Why 200 for duplicates: the sender only knows "success or retry". Returning an error would cause endless retries.
</details>

### Lab 5 (Hard) — Design review

Write an OpenAPI 3.1 spec for a "Document Q&A" API: upload document (async processing), get processing status, ask a question (streaming SSE answer with citations), list documents (cursor pagination), delete document. Include auth, idempotency for upload, Problem Details errors, and rate-limit headers.

**Acceptance criteria:** validates in an OpenAPI linter (e.g. Swagger Editor); each endpoint has correct methods and status codes (202 for upload, 204 for delete, 200 `text/event-stream` for ask); a 1-page note explains your decisions.

<details><summary>Solution hints</summary>

- `POST /v1/documents` → `202` + `Location: /v1/documents/{id}`; body `multipart/form-data` or a pre-signed S3 upload flow (`POST /v1/uploads` returns a pre-signed URL — better for big files).
- `GET /v1/documents/{id}` → `{status: queued|processing|ready|failed}`.
- `POST /v1/documents/{id}/questions` → `200` with `content: text/event-stream`; document event types `token`, `citation`, `done`, `error`.
- `DELETE /v1/documents/{id}` → `204`; also deletes embeddings (data retention requirement).
- Add `429` responses with `Retry-After` header schema to every operation.
</details>

---

## Interview questions

1. **What is the difference between PUT, PATCH and POST?**
<details><summary>Answer</summary>
POST creates or triggers an action and is not idempotent. PUT replaces the whole resource at a known URL and is idempotent. PATCH applies a partial update; it can be idempotent depending on the patch semantics.
</details>

2. **A client gets a timeout on POST /orders. What should it do?**
<details><summary>Answer</summary>
It cannot know if the order was created. It should retry with the same Idempotency-Key so the server returns the original result if the first attempt succeeded. Without idempotency support, it must query for the order (e.g. by a client reference) before retrying.
</details>

3. **Explain 401 vs 403 vs 404 for a resource the user cannot access.**
<details><summary>Answer</summary>
401: no or invalid authentication. 403: authenticated but not permitted. Some APIs return 404 instead of 403 to avoid revealing that the resource exists (common in multi-tenant systems).
</details>

4. **How do you validate a JWT?**
<details><summary>Answer</summary>
Verify the signature with the issuer's public key (JWKS, by `kid`), enforce an allow-listed algorithm, check `exp`/`nbf` with small leeway, check `iss` and `aud`, then check scopes/roles for authorization. Never trust an unverified payload.
</details>

5. **Offset vs cursor pagination?**
<details><summary>Answer</summary>
Offset is simple and supports page jumping but gets slower as offset grows and can skip or duplicate items when data changes. Cursor (keyset) uses the last seen sort key, so queries use an index seek, stay fast, and are stable under inserts; it cannot jump to arbitrary pages.
</details>

6. **How would you stream LLM output to a browser?**
<details><summary>Answer</summary>
Server-Sent Events: `text/event-stream`, send token events as they arrive from the model, heartbeats, a final done event with usage, disable proxy buffering, handle client disconnects to stop generation. Use infrastructure that supports streaming and long connections (ALB/ECS, Lambda response streaming) rather than API Gateway REST with its 29 s timeout.
</details>

7. **How do you secure a webhook endpoint?**
<details><summary>Answer</summary>
HTTPS; HMAC signature verification over the raw body with a shared secret using constant-time comparison; timestamp in the signed content and a tolerance window to stop replays; dedupe by event ID; respond quickly and process asynchronously; optionally IP allow-listing and secret rotation.
</details>

8. **Explain the token bucket algorithm.**
<details><summary>Answer</summary>
A bucket holds up to `b` tokens and refills at rate `r` per second. Each request consumes a token; if none are available, the request is rejected or delayed. It allows bursts up to `b` while enforcing a long-term average rate `r`.
</details>

9. **What is OpenAPI used for beyond documentation?**
<details><summary>Answer</summary>
Client SDK generation, server stubs, mock servers, contract tests and breaking-change detection in CI, API Gateway import, and defining tools/actions for LLM agents (e.g. Bedrock Agents action groups).
</details>

10. **An endpoint behind API Gateway returns 504 after ~29 seconds. What do you do?**
<details><summary>Answer</summary>
The integration exceeds API Gateway's timeout. Options: make it asynchronous (202 + job status/webhook), stream the response via a service that supports it (ALB + ECS, Lambda response streaming via Function URL), speed up the backend (smaller model, fewer tokens, caching), or request a timeout increase where supported. Usually async jobs or streaming are the right design for long LLM calls.
</details>

---

## Self-check

1. Which HTTP methods are idempotent?
2. What header tells a client how long to wait after a 429?
3. What are the three parts of a JWT?
4. What ends one SSE event?
5. Why must webhook signatures be checked on raw bytes?

<details><summary>Answers</summary>

1. GET, HEAD, PUT, DELETE, OPTIONS (POST is not; PATCH not guaranteed). 2. `Retry-After`. 3. Header, payload, signature. 4. A blank line. 5. Re-serialising JSON can change bytes (spacing, key order), so the HMAC would not match.
</details>

## Further reading

- MDN HTTP overview — https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview
- HTTP Semantics, RFC 9110 — https://www.rfc-editor.org/rfc/rfc9110
- Problem Details, RFC 9457 — https://www.rfc-editor.org/rfc/rfc9457
- OAuth 2.0, RFC 6749 — https://www.rfc-editor.org/rfc/rfc6749
- PKCE, RFC 7636 — https://www.rfc-editor.org/rfc/rfc7636
- JWT, RFC 7519 — https://www.rfc-editor.org/rfc/rfc7519
- Server-Sent Events (HTML Standard) — https://html.spec.whatwg.org/multipage/server-sent-events.html
- OpenAPI Specification — https://spec.openapis.org/oas/latest.html
- HTTPX — https://www.python-httpx.org/
- PyJWT — https://pyjwt.readthedocs.io/
- Amazon API Gateway quotas — https://docs.aws.amazon.com/apigateway/latest/developerguide/limits.html
