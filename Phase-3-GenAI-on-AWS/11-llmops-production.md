# Module 3.11 — LLMOps: Running GenAI in Production

> Phase 3 · GenAI on AWS | Level: Beginner → Advanced | Est. time: 12 hours

---

## Why this matters for an FDE

A demo runs on your laptop for one user. Production runs for **thousands of users**, 24×7, with
real money and real SLAs. The questions change:

- "Why is it slow at 10 AM every Monday?"
- "Why did our Bedrock bill jump 3× last week, and which team caused it?"
- "We got `ThrottlingException` during the sales event — what's the plan?"
- "Someone changed the prompt and answers got worse. Who? When? Can we roll back?"

**LLMOps** = the practices and tools to build, deploy, monitor, and improve LLM apps reliably.
It is DevOps + MLOps, plus new problems: tokens, prompts, non-determinism, model quotas.

An FDE's design must survive **day 2** — after you leave the customer. This module gives you the
reference architecture, code patterns, and runbooks to make that happen.

---

## Learning objectives

- [ ] Draw a production GenAI architecture on AWS and explain each component.
- [ ] Implement streaming responses with `converse_stream`.
- [ ] Optimise latency (model choice, prompt size, prompt caching, streaming, parallelism).
- [ ] Handle throttling with retries, backoff, and fallback models; understand quotas, cross-Region inference and provisioned throughput.
- [ ] Build exact and semantic caching.
- [ ] Track tokens and cost per tenant/user/feature.
- [ ] Set up observability: CloudWatch metrics, Bedrock model invocation logging, OpenTelemetry/Langfuse traces.
- [ ] Design multi-tenancy (isolation, quotas, cost attribution).
- [ ] Version prompts and roll out changes safely (canary, A/B, feature flags).
- [ ] Write runbooks for common incidents.

---

## Part 1 — Basics

### 1.1 Reference architecture

```
                         +----------------------- AWS account (prod) -------------------------+
                         |                                                                    |
 Users --> CloudFront -->| WAF --> API Gateway (REST/WebSocket) or ALB                        |
 (web/mobile/Teams)      |              |  Cognito / OIDC auth, usage plans, throttling       |
                         |              v                                                     |
                         |     Compute: Lambda (simple, spiky)  or  ECS Fargate (streaming,   |
                         |              long requests, steady traffic)  or AgentCore Runtime  |
                         |              |                                                     |
                         |   +----------+-----------+-------------+------------------+        |
                         |   v          v           v             v                  v        |
                         | Cache     Sessions    Prompt        Bedrock            Bedrock     |
                         | (Elasti-  (DynamoDB,  registry      Knowledge Base     Runtime     |
                         |  Cache/   TTL)        (S3/AppConfig/ (vector store:    (Converse,  |
                         |  Valkey)              Bedrock Prompt  OpenSearch /     Guardrails) |
                         |                       Management)    Aurora/S3 Vectors)            |
                         |                                                                    |
                         |  Observability: CloudWatch (metrics, logs, alarms), X-Ray/OTEL,    |
                         |  Bedrock invocation logs -> S3 -> Athena;  Langfuse (optional)     |
                         |  Cost: CloudWatch token metrics, CUR + tags, per-tenant ledger     |
                         +--------------------------------------------------------------------+
```

| Component | Role | Typical choice |
|---|---|---|
| Edge | TLS, DDoS, WAF rules, caching static UI | CloudFront + AWS WAF |
| Entry | Auth, rate limiting, routing | API Gateway (REST for request/response; WebSocket or response streaming for chat) or ALB |
| Compute | Your orchestration code (RAG, agent loop) | Lambda (≤ 15 min, spiky), ECS Fargate (streaming, long-lived connections), AgentCore Runtime (agents) |
| Model | LLM inference | Amazon Bedrock (Converse API) |
| Retrieval | RAG | Bedrock Knowledge Bases + vector store |
| State | Conversation history, user prefs | DynamoDB with TTL |
| Cache | Repeated answers, embeddings | ElastiCache (Valkey/Redis), DynamoDB |
| Config | Prompts, model IDs, feature flags | AWS AppConfig, Parameter Store, Bedrock Prompt Management |
| Async | Long jobs, batch | SQS, Step Functions, Bedrock batch inference |

### 1.2 Lambda vs ECS vs AgentCore — quick choice

| Need | Lambda | ECS Fargate | AgentCore Runtime |
|---|---|---|---|
| Spiky, low traffic | ✅ best | ⚠️ pay for idle | ✅ |
| Long streaming responses | ✅ with response streaming (Function URL / API GW streaming) | ✅ | ✅ |
| Requests > 15 minutes | ❌ | ✅ | ✅ (long sessions) |
| WebSockets / persistent connections | Via API GW WebSocket | ✅ native | Check docs |
| Agent session isolation | Manual | Manual | ✅ built-in |
| Ops effort | Lowest | Medium | Low |

### 1.3 The four golden signals for GenAI

| Signal | Classic meaning | GenAI-specific |
|---|---|---|
| Latency | Request time | **Time to first token (TTFT)**, total time, tokens/second |
| Traffic | Requests/sec | Requests and **tokens per minute** (quotas are in tokens!) |
| Errors | 5xx | Throttling, validation errors, guardrail blocks, empty/invalid outputs |
| Saturation | CPU/memory | % of Bedrock **quota** used (RPM/TPM) |

Plus two more: **cost** (₹ per request/tenant) and **quality** (online eval scores, thumbs down).

---

## Part 2 — Intermediate

### 2.1 Streaming responses

Users feel speed by **time to first token**. Streaming shows words as soon as they are generated.

```python
# stream_chat.py
import time
import boto3

rt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "us.anthropic.claude-3-5-haiku-20241022-v1:0"

def stream_answer(question: str):
    t0 = time.perf_counter()
    ttft = None
    resp = rt.converse_stream(
        modelId=MODEL_ID,
        messages=[{"role": "user", "content": [{"text": question}]}],
        inferenceConfig={"maxTokens": 400, "temperature": 0.2},
    )
    usage = {}
    for event in resp["stream"]:
        if "contentBlockDelta" in event:
            if ttft is None:
                ttft = time.perf_counter() - t0
            yield event["contentBlockDelta"]["delta"].get("text", "")
        elif "metadata" in event:
            usage = event["metadata"]["usage"]            # inputTokens, outputTokens, totalTokens
            latency_ms = event["metadata"]["metrics"]["latencyMs"]
    print(f"\n[TTFT={ttft:.2f}s total={time.perf_counter()-t0:.2f}s usage={usage}]")

for chunk in stream_answer("Explain UPI in 3 short bullet points."):
    print(chunk, end="", flush=True)
```

Sample output:

```
- UPI (Unified Payments Interface) lets you send money instantly between bank accounts using a phone.
- You use a UPI ID like name@bank instead of account numbers.
- It works 24×7 and is run by NPCI.
[TTFT=0.41s total=1.62s usage={'inputTokens': 16, 'outputTokens': 61, 'totalTokens': 77}]
```

To stream to a browser: Lambda **response streaming** (Function URL or API Gateway REST with
streaming support — check current docs), API Gateway **WebSocket**, or **ECS** with Server-Sent
Events (SSE). Example FastAPI SSE endpoint on ECS:

```python
# app.py (FastAPI on ECS Fargate)
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from stream_chat import stream_answer

app = FastAPI()

@app.get("/chat")
def chat(q: str):
    def sse():
        for token in stream_answer(q):
            yield f"data: {token}\n\n"
        yield "data: [DONE]\n\n"
    return StreamingResponse(sse(), media_type="text/event-stream")
```

Note: if you stream, **output guardrails** need care — Bedrock supports guardrails with streaming
(synchronous or asynchronous processing modes); in async mode some unsafe text may reach the user
before being caught. Choose based on risk.

### 2.2 Latency optimisation checklist

| Technique | Effect | Notes |
|---|---|---|
| Stream | TTFT feels fast | Always for chat |
| Smaller/faster model for simple tasks | 2–5× faster | Use routing: small model first, big model when needed |
| Shorter prompts | Less input processing | Remove unused instructions, fewer/shorter retrieved chunks |
| Limit `maxTokens` and ask for concise output | Fewer output tokens (output is slowest part) | "Answer in ≤ 5 sentences" |
| **Prompt caching** | Cache long, repeated prompt prefixes (system prompt, documents) → lower latency and cost for cached tokens | Supported for some models; add `cachePoint` blocks in Converse; check model support & minimum token sizes |
| **Latency-optimized inference** | Faster inference for selected models/Regions | `performanceConfig={"latency": "optimized"}` in Converse where supported |
| Parallelise | Retrieval + other calls at the same time | `asyncio`, threads |
| Keep clients warm | Avoid cold start & TLS setup | Create boto3 client outside the Lambda handler |
| Region close to users | Lower network latency | Balance with model availability |
| Semantic cache | Skip the model entirely for repeated questions | See 2.4 |

Prompt caching example (Converse `cachePoint`):

```python
LONG_POLICY_TEXT = open("policy.txt", encoding="utf-8").read()   # e.g. 5,000 tokens, same for all users

resp = rt.converse(
    modelId="us.anthropic.claude-3-7-sonnet-20250219-v1:0",          # pick a model that supports prompt caching
    system=[
        {"text": "You are an HR assistant. Use the policy below.\n" + LONG_POLICY_TEXT},
        {"cachePoint": {"type": "default"}},                       # everything before this can be cached
    ],
    messages=[{"role": "user", "content": [{"text": "How many sick leaves do I get?"}]}],
)
print(resp["usage"])
# 1st call: {'inputTokens': 12, 'outputTokens': 40, 'cacheWriteInputTokens': 5030, ...}
# 2nd call: {'inputTokens': 12, 'outputTokens': 38, 'cacheReadInputTokens': 5030, ...}  <- cheaper & faster
```

### 2.3 Throttling, retries and fallback models

Bedrock has **quotas** per account, per Region, per model: requests per minute (RPM) and tokens per
minute (TPM). If you exceed them you get `ThrottlingException`. Other transient errors:
`ServiceUnavailableException`, `ModelNotReadyException`, timeouts.

Capacity options:

| Option | What | When |
|---|---|---|
| On-demand | Pay per token, shared capacity, quotas apply | Default; most apps |
| **Cross-Region inference profiles** (e.g. `us.`, `eu.`, `apac.`, `global.` prefixes) | Bedrock routes requests across Regions in a geography for more throughput | Higher throughput — confirm data-residency rules |
| Quota increase | Request via Service Quotas / support | Predictable growth |
| **Provisioned Throughput** | Reserved model units, fixed hourly price | Very high steady volume, custom models |
| Batch inference | Async jobs from S3, lower price | Offline processing (summarise 1M docs) |

Retry + fallback pattern:

```python
# resilient_client.py
import random, time, logging
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

log = logging.getLogger(__name__)

# 1) Let botocore do a few fast retries with adaptive backoff
rt = boto3.client("bedrock-runtime", region_name="us-east-1",
                  config=Config(retries={"max_attempts": 3, "mode": "adaptive"},
                                read_timeout=60, connect_timeout=5))

RETRYABLE = {"ThrottlingException", "ServiceUnavailableException", "ModelNotReadyException",
             "InternalServerException", "ModelTimeoutException"}

# 2) Ordered list: primary model first, then fallbacks
MODEL_CHAIN = [
    "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
    "us.anthropic.claude-3-5-haiku-20241022-v1:0",
    "us.amazon.nova-pro-v1:0",
]

def converse_with_fallback(messages, system=None, max_attempts_per_model=2, **kwargs):
    last_err = None
    for model_id in MODEL_CHAIN:
        for attempt in range(max_attempts_per_model):
            try:
                resp = rt.converse(modelId=model_id, messages=messages,
                                   system=system or [], **kwargs)
                resp["_model_used"] = model_id
                return resp
            except ClientError as e:
                code = e.response["Error"]["Code"]
                if code not in RETRYABLE:
                    raise                              # e.g. ValidationException: don't retry
                last_err = e
                sleep = min(8, (2 ** attempt)) + random.uniform(0, 0.5)   # exponential backoff + jitter
                log.warning(f"{model_id} {code}, attempt {attempt+1}, sleeping {sleep:.1f}s")
                time.sleep(sleep)
        log.error(f"Falling back from {model_id}")
    raise RuntimeError("All models failed") from last_err
```

Important points:

- **Test your prompt on every fallback model** — prompts don't transfer perfectly. Include fallbacks in evals.
- Log `_model_used` — otherwise you can't explain quality changes.
- Add a **circuit breaker**: if the primary fails repeatedly, skip it for 60 s instead of waiting every time.
- For user-facing apps keep total retry time low (e.g. < 10 s), then show a friendly message.
- Use **SQS + workers** for non-interactive work so spikes are queued, not dropped.

### 2.4 Caching: exact and semantic

```
 question --> normalise --> [exact cache hit?] --yes--> answer (≈5 ms, ₹0)
                                 | no
                                 v
                    embed --> [semantic cache: similar question with sim ≥ 0.95?] --yes--> answer
                                 | no
                                 v
                          RAG + LLM --> store in both caches (with TTL) --> answer
```

| Cache type | Key | Hit rate | Risk |
|---|---|---|---|
| Exact | hash(normalised question + prompt version + model + tenant) | Low–medium | Very low |
| Semantic | Embedding similarity | Higher | Wrong answer for "similar but different" questions |
| Prompt caching (provider-side) | Prompt prefix | n/a | None; reduces cost of long prefixes |
| Retrieval cache | Query → chunk IDs | Medium | Stale after KB updates |

Semantic cache with Titan embeddings and an in-memory index (use ElastiCache Valkey/Redis vector
search, OpenSearch, or similar in production):

```python
# semantic_cache.py
import json, hashlib, time
import numpy as np
import boto3

rt = boto3.client("bedrock-runtime", region_name="us-east-1")
EMBED_MODEL = "amazon.titan-embed-text-v2:0"

def embed(text: str) -> np.ndarray:
    body = json.dumps({"inputText": text, "dimensions": 512, "normalize": True})
    resp = rt.invoke_model(modelId=EMBED_MODEL, body=body)
    return np.array(json.loads(resp["body"].read())["embedding"], dtype=np.float32)

class SemanticCache:
    def __init__(self, threshold: float = 0.95, ttl_s: int = 3600):
        self.threshold, self.ttl_s = threshold, ttl_s
        self.entries = []          # list of (vector, answer, expires_at, scope)

    def get(self, question: str, scope: str):
        q = embed(question)
        now = time.time()
        best, best_sim = None, 0.0
        for vec, ans, exp, sc in self.entries:
            if sc != scope or exp < now:
                continue
            sim = float(np.dot(q, vec))          # vectors are normalised -> dot = cosine
            if sim > best_sim:
                best, best_sim = ans, sim
        return (best, best_sim) if best_sim >= self.threshold else (None, best_sim)

    def put(self, question: str, answer: str, scope: str):
        self.entries.append((embed(question), answer, time.time() + self.ttl_s, scope))

cache = SemanticCache()
scope = "tenant-acme|prompt-v7|haiku"                    # never share cache across tenants/prompt versions
cache.put("How many paid leaves do I get?", "24 per year.", scope)
print(cache.get("How many paid holidays do employees get per year?", scope))
print(cache.get("How many sick leaves do I get?", scope))
```

Sample output:

```
('24 per year.', 0.962)
(None, 0.912)      <- similar words, different meaning: correctly NOT served
```

Rules: **scope** the cache by tenant, user permissions, prompt version and model; **don't cache**
personalised answers (account balance) or time-sensitive data; set a **TTL**; and invalidate when
the knowledge base changes. Measure the **wrong-hit rate** with your eval set before enabling.

### 2.5 Token and cost tracking per tenant

Every Converse response includes `usage` (`inputTokens`, `outputTokens`, cache tokens). Record it
with the tenant, user, feature and model.

```python
# cost_tracker.py
import time, uuid
from decimal import Decimal
import boto3

ledger = boto3.resource("dynamodb").Table("llm-usage")     # PK: tenant_id, SK: ts#request_id
cw = boto3.client("cloudwatch")

# Example prices (USD per 1K tokens) — ALWAYS load real prices from config, they change by model/Region
PRICES = {
    "us.anthropic.claude-3-5-haiku-20241022-v1:0": {"in": 0.0008, "out": 0.004},
    "us.anthropic.claude-3-7-sonnet-20250219-v1:0": {"in": 0.003, "out": 0.015},
}

def record_usage(tenant_id: str, user_id: str, feature: str, model_id: str, usage: dict, latency_ms: int):
    p = PRICES.get(model_id, {"in": 0, "out": 0})
    cost = usage["inputTokens"] / 1000 * p["in"] + usage["outputTokens"] / 1000 * p["out"]
    ledger.put_item(Item={
        "tenant_id": tenant_id,
        "sk": f"{int(time.time()*1000)}#{uuid.uuid4().hex[:8]}",
        "user_id": user_id, "feature": feature, "model_id": model_id,
        "input_tokens": usage["inputTokens"], "output_tokens": usage["outputTokens"],
        "cost_usd": Decimal(str(round(cost, 6))), "latency_ms": latency_ms,
    })
    cw.put_metric_data(Namespace="GenAIApp", MetricData=[
        {"MetricName": "Tokens", "Value": usage["totalTokens"], "Unit": "Count",
         "Dimensions": [{"Name": "Tenant", "Value": tenant_id}, {"Name": "Feature", "Value": feature}]},
        {"MetricName": "CostUSD", "Value": cost, "Unit": "None",
         "Dimensions": [{"Name": "Tenant", "Value": tenant_id}]},
    ])
    return cost
```

Tip: CloudWatch custom metrics with high-cardinality dimensions (one per user) get expensive —
use tenant/feature as dimensions, and keep per-user detail in the ledger (or use **CloudWatch
Embedded Metric Format** in logs).

Other AWS cost tools:

- **Application inference profiles**: create an inference profile per tenant/app and **tag** it; Bedrock usage then shows up in Cost Explorer / CUR by tag. This is the cleanest AWS-native way to split Bedrock cost.
- **Bedrock CloudWatch metrics** (namespace `AWS/Bedrock`): `Invocations`, `InputTokenCount`, `OutputTokenCount`, `InvocationLatency`, `InvocationThrottles`, `InvocationClientErrors`, `InvocationServerErrors` per model.
- **AWS Budgets** alarms per tag; **Cost Anomaly Detection**.

### 2.6 Observability

Three levels:

| Level | Tool | Shows |
|---|---|---|
| Metrics | CloudWatch (`AWS/Bedrock` + your custom metrics) | Health trends, alarms |
| Logs | **Bedrock model invocation logging** (to S3 and/or CloudWatch Logs) + app logs | Exact prompts/responses (careful: PII!) |
| Traces | OpenTelemetry → X-Ray / CloudWatch Application Signals / Langfuse | Step-by-step: retrieval, model calls, tools, latency per span |

Enable model invocation logging (account-level, per Region):

```python
import boto3
bedrock = boto3.client("bedrock", region_name="us-east-1")
bedrock.put_model_invocation_logging_configuration(loggingConfig={
    "cloudWatchConfig": {
        "logGroupName": "/bedrock/invocations",
        "roleArn": "arn:aws:iam::123456789012:role/BedrockLoggingRole",
    },
    "s3Config": {"bucketName": "my-bedrock-logs", "keyPrefix": "invocations/"},
    "textDataDeliveryEnabled": True,
    "imageDataDeliveryEnabled": False,
    "embeddingDataDeliveryEnabled": False,
})
```

Then query S3 logs with Athena (e.g. "top 10 longest prompts by tenant"). **Privacy**: these logs
contain full prompts — encrypt with KMS, restrict access, set retention, and consider masking.

OpenTelemetry tracing with spans (works with X-Ray via ADOT, or Langfuse which accepts OTEL):

```python
# tracing.py — minimal manual spans (pip install opentelemetry-sdk opentelemetry-exporter-otlp)
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))   # endpoint via OTEL_EXPORTER_OTLP_ENDPOINT
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("hr-assistant")

def answer(question: str, tenant: str):
    with tracer.start_as_current_span("rag.request") as root:
        root.set_attribute("tenant.id", tenant)
        with tracer.start_as_current_span("rag.retrieve") as s:
            chunks = retrieve(question)                       # your KB call
            s.set_attribute("retrieve.k", len(chunks))
        with tracer.start_as_current_span("llm.converse") as s:
            resp = converse_with_fallback(build_messages(chunks, question))
            s.set_attribute("gen_ai.request.model", resp["_model_used"])
            s.set_attribute("gen_ai.usage.input_tokens", resp["usage"]["inputTokens"])
            s.set_attribute("gen_ai.usage.output_tokens", resp["usage"]["outputTokens"])
        return resp
```

Use the OpenTelemetry **GenAI semantic conventions** (`gen_ai.*` attributes) so tools understand
your traces. Many frameworks (Strands, LangChain via instrumentation libraries) emit these
automatically.

**Langfuse** (open source, self-host on ECS or use their cloud with data-residency approval) adds
LLM-specific views: prompt/response per trace, cost, user feedback scores, prompt management and
datasets for evals.

A trace in a UI looks like:

```
rag.request (2.9s)  tenant=acme
 ├─ guardrail.input (0.18s)
 ├─ rag.retrieve (0.42s)  k=5
 ├─ llm.converse (2.21s)  model=claude-3-7-sonnet  in=3120 out=280
 └─ guardrail.output (0.09s)
```

---

## Part 3 — Advanced / Production

### 3.1 Multi-tenancy

Many FDE customers are **SaaS companies** adding GenAI for *their* customers (tenants).

| Concern | Pattern |
|---|---|
| Data isolation in RAG | Per-tenant KB (strong, more cost) **or** shared KB with mandatory **metadata filter** `tenant_id` (cheaper; enforce in code, never from user input) |
| Session isolation | Partition key includes tenant (`tenant#session`); IAM conditions with `dynamodb:LeadingKeys` |
| Noisy neighbour | Per-tenant rate limits (API GW usage plans, token buckets in Redis); per-tenant token budgets |
| Cost attribution | Application inference profiles per tenant + tags; usage ledger |
| Customisation | Per-tenant prompt config, guardrail, model tier (basic → Haiku, premium → Sonnet) |
| Compliance | Some tenants need dedicated Region/account → silo model |

Tenant isolation models: **silo** (account per tenant), **bridge** (shared compute, separate data
stores), **pool** (all shared, logical isolation). Most start with pool + strong filters, and offer
silo for large regulated tenants.

Per-tenant token budget check (simple):

```python
def check_budget(tenant_id: str, estimated_tokens: int, monthly_limit: int) -> bool:
    # usage_this_month from DynamoDB counter (atomic ADD) or Redis INCRBY
    used = get_usage_this_month(tenant_id)
    return used + estimated_tokens <= monthly_limit
```

### 3.2 Prompt versioning and configuration

Prompts are **code + configuration**. Never hard-code a long prompt in five places.

| Option | Good for |
|---|---|
| Git repo (prompts as files) + CI evals | Engineering-owned prompts; review in PRs |
| **Amazon Bedrock Prompt Management** | Store prompts with variables, versions, model settings; reference by ARN/version from code; usable in Bedrock Flows |
| AWS AppConfig | Feature flags & dynamic config: switch prompt version/model without redeploy, with gradual deployment and automatic rollback on alarms |
| Langfuse prompt management | If Langfuse is already your observability tool |

Pattern: code reads `prompt_id + version` from AppConfig → loads prompt → logs `prompt_version` in
every trace and usage record.

```python
PROMPT_CONFIG = {   # loaded from AppConfig in real life
    "hr_answer": {"version": "v7", "model_id": "us.anthropic.claude-3-5-haiku-20241022-v1:0",
                  "template": "You are an HR assistant...\n<documents>{docs}</documents>"}
}
```

### 3.3 Rollout strategy

```
 1. Offline eval (golden set)  --> must pass CI gate (Module 3.9)
 2. Shadow (optional)          --> new version runs silently on real traffic, compare
 3. Canary 5%                  --> watch errors, latency, thumbs-down, guardrail blocks, cost
 4. 25% -> 50% -> 100%         --> AppConfig gradual deployment, auto-rollback on CloudWatch alarm
 5. Keep previous version ready for instant rollback (config flip, not redeploy)
```

What to watch during rollout:

| Metric | Rollback trigger example |
|---|---|
| Error rate (5xx + throttles) | > 2% for 5 min |
| p95 latency | > 1.5× baseline |
| Thumbs-down rate | > 1.3× baseline (needs volume) |
| Guardrail intervention rate | Sudden change ±50% |
| Cost per request | > 1.3× baseline |
| Online judge faithfulness | < target |

### 3.4 Scaling

- **Know your quotas**: check Service Quotas for each model's RPM/TPM in your Region early; request increases **weeks** before launch.
- **Estimate load**: `peak RPM × avg tokens per request = TPM needed`. Example: 600 RPM × 3,000 tokens = 1.8M TPM.
- Spread load: cross-Region inference profiles; different models for different features.
- **Queue non-urgent work** (SQS, batch inference at lower price).
- Lambda: watch **concurrency limits** and reserved concurrency; ECS: auto-scale on CPU/requests.
- Vector store scaling: OpenSearch Serverless OCUs, Aurora instance size, or S3 Vectors for large, cheaper, less latency-sensitive collections.
- **Load test** with realistic prompts (e.g. Locust) against a non-prod account with the same quotas.

### 3.5 Cost optimisation levers

| Lever | Typical saving |
|---|---|
| Right-size model (route simple queries to small model) | 50–90% on those queries |
| Prompt caching for long static prefixes | Large saving on cached input tokens |
| Shorter prompts / fewer chunks | 20–40% |
| Cap `maxTokens`, ask for concise answers | 10–30% |
| Exact/semantic caching | Depends on repeat rate (FAQ bots: 20–40% hits) |
| Batch inference for offline jobs | Lower price than on-demand (check pricing page) |
| Model distillation / fine-tuned small model (Module 3.12) | Big saving at high volume |
| Provisioned Throughput only when utilisation is high | Avoid paying for idle |

### 3.6 Runbooks

A runbook = step-by-step guide for on-call engineers. Write these **before** go-live.

**Runbook 1 — Spike in `ThrottlingException`**

1. Check CloudWatch `AWS/Bedrock InvocationThrottles` by model; check app TPM vs quota.
2. Is it one tenant? Check usage ledger → apply tenant rate limit.
3. Is fallback working? Check `_model_used` distribution in logs.
4. Short-term: enable/expand cross-Region profile (if approved), shift traffic to fallback model via AppConfig.
5. Long-term: quota increase request, caching, Provisioned Throughput review.

**Runbook 2 — Quality complaints ("bot gives wrong answers")**

1. Collect trace IDs of bad answers; open traces (retrieval chunks + prompt + output).
2. Classify: retrieval miss / hallucination / outdated doc / prompt change / model change.
3. Check recent changes: prompt version, model ID, KB sync, guardrail version (deployment log).
4. If a recent change → rollback via AppConfig. Add cases to the golden set.
5. If KB stale → trigger ingestion job, check sync status.

**Runbook 3 — Cost spike**

1. Cost Explorer by tag / inference profile → which app/tenant?
2. Usage ledger: avg input tokens per request up? (prompt bloat, history growth, retrieval k changed)
3. Agent loops? Check max steps hit counts.
4. Mitigate: cap tokens, fix loop, tenant budget enforcement; set AWS Budgets alerts.

**Runbook 4 — Latency degradation**

1. Traces: which span is slow (retrieval, model, guardrail, tool)?
2. Model latency up for everyone? Check AWS Health Dashboard; switch to fallback model.
3. Input tokens grew? Trim history/chunks. Cache hit rate dropped? Check cache cluster.

### 3.7 Dashboards to build on day 1

```
+---------------------------- GenAI App - Prod --------------------------------+
| Requests/min  | p50/p95 latency | TTFT p95 | Errors % | Throttles | Fallback % |
|-------------------------------------------------------------------------------|
| Tokens/min by model (stacked)   | % of TPM quota used  | Cost/hour by tenant  |
|-------------------------------------------------------------------------------|
| Guardrail interventions by type | Thumbs down %        | Cache hit rate       |
+-------------------------------------------------------------------------------+
```

---

## Real-world FDE scenario

**Customer:** An Indian B2B SaaS company (HR software, 1,200 client companies). They launched an
"Ask HR" assistant. After 3 weeks: Bedrock bill was 4× forecast, Monday mornings had throttling,
and two client companies complained about slow answers.

**Investigation (you, week 1)**

- Enabled per-tenant usage ledger and OTEL traces.
- Found: (1) one large tenant (40k employees) generated 35% of tokens; (2) conversation history was
  sent in full every turn — average input grew to 11k tokens by turn 10; (3) a 6k-token policy
  preamble was sent on every call; (4) all queries used the largest model.

**Changes and trade-offs**

| Change | Result | Trade-off |
|---|---|---|
| Summarise history after 6 turns | Avg input tokens −55% | Extra small-model call every 6 turns |
| Prompt caching on policy preamble | Input cost of preamble greatly reduced; TTFT −30% | Only on models supporting caching |
| Router: Haiku-class for FAQ, Sonnet-class for complex | Cost −48%, p95 latency −40% | Router misroutes 3% → added eval cases |
| Exact cache for top 200 FAQs per tenant | 22% cache hits | Invalidate on policy updates |
| Per-tenant application inference profiles + usage plans | Cost per tenant visible; billing upsell for heavy users | Setup per tenant (automated in onboarding) |
| Quota increase + cross-Region profile (approved) | No throttles on Mondays | Data residency review needed |

**Result:** Monthly cost down 63%, p95 latency from 9.1 s to 3.8 s, throttles near zero. The
customer turned the usage ledger into a **paid "AI usage" tier** for large clients.

---

## Common mistakes & how to avoid them

| Mistake | Impact | Fix |
|---|---|---|
| No streaming in chat UI | Feels slow | `converse_stream` + SSE/WebSocket |
| Retrying everything, including `ValidationException` | Wasted time, cost | Retry only transient errors |
| Retrying without jitter | Thundering herd | Exponential backoff + jitter |
| Fallback model never tested | Bad answers during outage | Include fallbacks in eval suite |
| Sending full conversation history forever | Cost & latency explode | Summarise/trim history |
| Semantic cache shared across tenants | Data leak | Scope cache by tenant + permissions |
| Invocation logs with PII, open access | Privacy breach | KMS, IAM, retention, masking |
| No per-tenant cost tracking | Can't explain bill | Ledger + tagged inference profiles |
| Hard-coded prompts | Can't roll back fast | Prompt registry + AppConfig |
| Discovering quotas on launch day | Outage | Check & request quotas weeks early |
| Creating boto3 client inside Lambda handler | Extra latency per call | Create at module level |
| High-cardinality CloudWatch dimensions | Large monitoring bill | Use EMF/logs for per-user data |

---

## Best practices / strategies

- **Design for day 2**: dashboards, alarms, runbooks and rollback before go-live.
- **Log the "5 IDs"** with every request: trace ID, tenant ID, user ID (hashed), prompt version, model ID.
- **Treat model IDs and prompts as config**, deployed gradually with automatic rollback.
- **Budget tokens like money** — because they are.
- **Use the smallest model that passes your evals**; route up only when needed.
- **Async where possible**: queues and batch inference for non-interactive work.
- **Multi-model by design**: abstraction layer (Converse API helps) + tested fallbacks.
- **Load-test with real prompts** and real quotas.
- **Review cost & quality weekly** with the customer — small trends become big bills.

---

## Hands-on labs

> Cost note: labs use small models and short prompts — a few US dollars total. ElastiCache and ECS
> resources cost per hour: delete them after the labs. Invocation logs in S3: set lifecycle expiry.

### Lab 1 — Streaming API with TTFT metrics (Easy)

Build a FastAPI (or Lambda Function URL streaming) endpoint that streams answers and logs TTFT,
total latency and tokens as a CloudWatch EMF log line.

**Acceptance criteria**
- `curl -N "http://localhost:8000/chat?q=hi"` shows tokens arriving progressively.
- CloudWatch metric `TTFT` visible in namespace `GenAIApp`.

<details><summary>Solution</summary>

Use `stream_answer()` from 2.1. Emit EMF:
```python
import json
print(json.dumps({"_aws": {"Timestamp": int(time.time()*1000), "CloudWatchMetrics": [{
    "Namespace": "GenAIApp", "Dimensions": [["Feature"]],
    "Metrics": [{"Name": "TTFT", "Unit": "Milliseconds"}]}]},
    "Feature": "chat", "TTFT": int(ttft*1000)}))
```
On ECS with the awslogs driver or in Lambda, CloudWatch converts EMF log lines into metrics automatically.
</details>

### Lab 2 — Resilient client with fallback (Medium)

Implement `converse_with_fallback` and simulate throttling.

**Acceptance criteria**
- Unit test that mocks `ThrottlingException` for the first model and verifies the second model is used.
- `ValidationException` is not retried.

<details><summary>Solution</summary>

```python
from unittest.mock import patch
from botocore.exceptions import ClientError
import resilient_client as rc

def err(code): return ClientError({"Error": {"Code": code, "Message": "x"}}, "Converse")

def test_fallback():
    calls = []
    def fake(modelId, **kw):
        calls.append(modelId)
        if modelId == rc.MODEL_CHAIN[0]: raise err("ThrottlingException")
        return {"output": {}, "usage": {}}
    with patch.object(rc.rt, "converse", side_effect=fake), patch("time.sleep"):
        r = rc.converse_with_fallback([])
    assert r["_model_used"] == rc.MODEL_CHAIN[1]

def test_validation_not_retried():
    with patch.object(rc.rt, "converse", side_effect=err("ValidationException")):
        try: rc.converse_with_fallback([]); assert False
        except ClientError: pass
```
</details>

### Lab 3 — Semantic cache with safety evaluation (Medium)

Build the semantic cache and test with 30 question pairs (15 same-meaning, 15 different-meaning).

**Acceptance criteria**
- Report hit rate and wrong-hit rate at thresholds 0.90, 0.93, 0.95, 0.97.
- Choose a threshold with wrong-hit rate 0%.

<details><summary>Solution</summary>

Loop thresholds; for each pair, `put(q1)` then `get(q2)`. Same-meaning pairs should hit; different-
meaning pairs must not. Usually 0.95+ is needed for zero wrong hits, which lowers hit rate — a good
lesson that semantic caching must be tuned per domain.
</details>

### Lab 4 — Per-tenant cost dashboard (Medium)

Create two application inference profiles (tenant-a, tenant-b) with tags, send traffic through both,
and record usage in the ledger.

**Acceptance criteria**
- CloudWatch dashboard with tokens and cost by tenant.
- Explain how the tag appears in Cost Explorer (after cost allocation tag activation and ~24h delay).

<details><summary>Solution</summary>

Use the `bedrock` client `create_inference_profile` with `modelSource={"copyFrom": <foundation model or system inference profile ARN>}` and `tags=[{"key": "tenant", "value": "tenant-a"}]` (verify parameters in the API reference). Invoke Converse with the application profile ARN as `modelId`. Activate the `tenant` cost allocation tag in Billing.
</details>

### Lab 5 — Write a runbook and game day (Hard)

Write a runbook for "Bedrock throttling during peak" and run a game day: lower your app's internal
rate limit to force throttling-like errors and have a teammate follow the runbook.

**Acceptance criteria**
- Runbook with detection, diagnosis, mitigation, communication, follow-up sections.
- Time-to-mitigate recorded; at least one improvement to the runbook after the game day.

<details><summary>Solution</summary>

Use runbook 1 from 3.6 as a template. Add: alarm names, dashboard links, exact AppConfig flag to
switch models, customer communication template, and escalation contacts. Common improvement after
game days: alarms were too slow (5-min period) → change to 1-min period with 3 datapoints.
</details>

---

## Interview questions

<details><summary>1. Draw a production architecture for a RAG chatbot on AWS.</summary>

CloudFront + WAF → API Gateway/ALB with Cognito → Lambda or ECS orchestration → Guardrail input check
→ Bedrock Knowledge Base retrieve (with tenant filter) → Bedrock Converse stream (with fallback) →
output guardrail → stream to client. DynamoDB for sessions, ElastiCache for caching, AppConfig/Prompt
Management for prompts and model IDs, CloudWatch + invocation logs + OTEL traces, usage ledger and
tagged inference profiles for cost.
</details>

<details><summary>2. How do you handle Bedrock throttling?</summary>

Retries with exponential backoff + jitter for transient errors only; fallback models (tested);
circuit breaker; cross-Region inference profiles if allowed; quota increases planned ahead;
Provisioned Throughput for steady high volume; queueing for async work; per-tenant rate limits;
caching and smaller prompts to reduce TPM.
</details>

<details><summary>3. How would you reduce latency of a GenAI app?</summary>

Stream; smaller model or routing; shorter prompts and fewer chunks; prompt caching; latency-optimized
inference where available; limit output tokens; parallelise retrieval/tool calls; warm clients;
caching; measure TTFT and spans to find the real bottleneck first.
</details>

<details><summary>4. How do you attribute Bedrock cost to tenants?</summary>

Application inference profiles per tenant with cost allocation tags; plus an application-level
usage ledger from the `usage` field of each response multiplied by current prices; dashboards and
budgets per tenant.
</details>

<details><summary>5. What are the risks of semantic caching and how do you mitigate them?</summary>

Serving a wrong answer for a similar-but-different question, cross-tenant leakage, stale or
personalised answers. Mitigate with high thresholds tuned on eval pairs, scoping by tenant/
permissions/prompt version/model, TTLs, invalidation on KB updates, and not caching personalised data.
</details>

<details><summary>6. How do you roll out a new prompt or model safely?</summary>

Offline evals in CI, optional shadow mode, canary with AppConfig gradual deployment, monitored
metrics (errors, latency, feedback, guardrail rates, cost), automatic rollback on alarms, and
versioned prompts logged in every trace.
</details>

<details><summary>7. What do you log for observability, and what are the privacy concerns?</summary>

Trace ID, tenant, hashed user ID, prompt version, model, tokens, latency, retrieval IDs, tool calls,
guardrail results, feedback. Full prompts/responses via invocation logging only with KMS encryption,
restricted access, retention limits and PII masking, as they may contain personal data.
</details>

<details><summary>8. Lambda or ECS for a GenAI backend?</summary>

Lambda for spiky, short requests with low ops (with response streaming for chat); ECS Fargate for
steady traffic, long-lived connections, very long requests or custom runtimes; AgentCore Runtime for
agents needing session isolation and long sessions. Consider cold starts, timeouts and cost at
expected load.
</details>

---

## Self-check

1. What is TTFT and why does it matter more than total latency for chat?
2. Which Bedrock errors should you retry, and which not?
3. Name two ways to split Bedrock cost by tenant.
4. Why must semantic cache keys include the prompt version and tenant?
5. What are the first three things you check in a cost spike runbook?

<details><summary>Answers</summary>

1. Time to first token; users perceive responsiveness by when text starts appearing.
2. Retry throttling, service unavailable, model not ready, internal/timeouts; don't retry validation or access denied errors.
3. Tagged application inference profiles; application usage ledger (also separate accounts in silo model).
4. Different prompt versions produce different answers; tenants must never see each other's data.
5. Which app/tenant (Cost Explorer/tags), tokens per request trend (prompt/history bloat), agent loops/max steps hits.
</details>

---

## Further reading

- Bedrock Converse streaming: https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference-call.html
- Bedrock prompt caching: https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html
- Bedrock latency-optimized inference: https://docs.aws.amazon.com/bedrock/latest/userguide/latency-optimized-inference.html
- Cross-Region inference: https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html
- Application inference profiles: https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles.html
- Bedrock quotas: https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html
- Provisioned Throughput: https://docs.aws.amazon.com/bedrock/latest/userguide/prov-throughput.html
- Batch inference: https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html
- Model invocation logging: https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html
- Monitoring Bedrock with CloudWatch: https://docs.aws.amazon.com/bedrock/latest/userguide/monitoring.html
- Bedrock Prompt Management: https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-management.html
- AWS AppConfig: https://docs.aws.amazon.com/appconfig/latest/userguide/what-is-appconfig.html
- Lambda response streaming: https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html
- SaaS Lens / tenant isolation (Well-Architected): https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/saas-lens.html
- Generative AI Lens (Well-Architected): https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html
