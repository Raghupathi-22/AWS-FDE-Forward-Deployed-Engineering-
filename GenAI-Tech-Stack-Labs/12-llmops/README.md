# 12 — LLMOps (Running LLM Apps in Production)

Tracing, cost tracking, caching, resilience, prompt versioning with A/B tests, and a production-style API — the day-2 skills that turn a demo into a service.

## What is it?

**LLMOps** is DevOps/MLOps for LLM applications: everything you need to run an LLM app reliably, cheaply and safely after the demo works — observability, cost control, caching, retries and fallbacks, prompt versioning, experiments and deployment.

Analogy: building a car (the prototype) vs running a taxi company (LLMOps). The taxi company needs GPS tracking (tracing), fuel accounting (cost), spare cars (fallbacks), and standard routes that it can improve over time (prompt registry + A/B tests).

## Why use it? / What problem does it solve?

- "Why is this answer wrong / slow?" → you need **traces** with prompt version, model, tokens and latency.
- "Why is the bill 5× higher this month?" → **per-tenant/per-feature cost tracking** and budget alerts.
- Same questions again and again → **caching** saves money and latency.
- Throttling and outages happen → **retries, timeouts, fallback models, circuit breakers**.
- Prompts change weekly → **versioned registry**, rollback by label, **A/B tests** with data.

## When to use / when NOT to use

| Use these patterns when... | Skip / keep it light when... |
|---|---|
| Real users or customers depend on the app | A one-off notebook experiment |
| Multiple teams/tenants share one LLM platform | Single user, tiny volume (but still log tokens!) |
| You pay per token and volume is growing | Answers are always user-specific (semantic cache is risky) |
| You change prompts/models often | You cannot get enough traffic for A/B significance (use offline evals instead) |

## Key concepts

| Concept | Meaning | AWS mapping |
|---|---|---|
| Trace / span | Tree of timed steps for one request | AWS X-Ray, ADOT (OpenTelemetry), CloudWatch Application Signals; Langfuse / LangSmith |
| Invocation logging | Store every model request/response | Bedrock model invocation logging → CloudWatch Logs / S3 |
| Token & cost metrics | InputTokenCount, OutputTokenCount, latency, throttles | CloudWatch Bedrock metrics, application inference profiles + cost allocation tags, AWS Budgets, Cost Explorer |
| Exact / semantic cache | Reuse previous answers | ElastiCache (Valkey/Redis) incl. vector search, MemoryDB, OpenSearch; Bedrock prompt caching for long prefixes |
| Retry + backoff + jitter | Wait longer after each transient failure, randomised | boto3 `Config(retries={"mode": "adaptive"})` |
| Fallback / circuit breaker | Use another model/region; stop calling a sick one | Bedrock cross-region inference profiles, multiple model IDs |
| Prompt registry | Versioned prompts with labels | Bedrock Prompt Management, AppConfig, SSM Parameter Store |
| A/B test | Split traffic, compare metrics | AppConfig feature flags, CloudWatch Evidently-style experiments, your own hashing |
| Serving | HTTP API in front of the LLM logic | API Gateway / ALB → Lambda or ECS Fargate; WAF; Cognito |

## How it works

```
 Client ─► Route 53 ─► WAF ─► API Gateway / ALB ─► Lambda or ECS Fargate (this lab's /chat service)
                                                     │  1. validate + auth + rate limit
                                                     │  2. prompt registry (Bedrock Prompt Mgmt) + A/B bucket
                                                     │  3. cache (ElastiCache) ── hit ──► return
                                                     │  4. guardrails (module 11)
                                                     │  5. Bedrock Converse  ◄── retry/backoff, breaker, fallback model/region
                                                     │  6. record tokens/cost per tenant
                                                     ▼
          traces ─► X-Ray / OpenTelemetry / Langfuse / LangSmith
          logs   ─► CloudWatch Logs (+ Bedrock invocation logging → S3)  ─► Logs Insights / Athena
          metrics─► CloudWatch metrics + alarms ─► SNS / PagerDuty ;  AWS Budgets ─► cost alerts
```

## Files in this lab

| Script | What it teaches |
|---|---|
| `01_tracing_and_logging.py` | `Tracer` context manager + `@traced_llm` decorator; spans → `output\traces.jsonl`; trace tree; errors in traces |
| `02_cost_and_token_tracking.py` | Usage events, per-tenant/feature/model reports, monthly projection, budget alerts, model-switch what-if |
| `03_caching_exact_and_semantic.py` | Exact cache (hash key with model + prompt version), semantic cache with threshold, wrong-hit danger, savings |
| `04_retries_fallback_circuit_breaker.py` | Flaky provider, exponential backoff + full jitter, timeout, fallback chain, CLOSED/OPEN/HALF_OPEN breaker |
| `05_prompt_registry_and_ab_test.py` | `data\prompts.json` registry (versions + labels), sticky hash bucketing, metrics per variant, z-test decision |
| `06_production_api_fastapi_note.py` | FastAPI not installed → stdlib `ThreadingHTTPServer` with `/chat` + `/health` using all patterns above, started in a thread, called with urllib, shut down cleanly |

## How to run

```powershell
# from the repo root
python 12-llmops\01_tracing_and_logging.py
python 12-llmops\02_cost_and_token_tracking.py
python 12-llmops\03_caching_exact_and_semantic.py
python 12-llmops\04_retries_fallback_circuit_breaker.py
python 12-llmops\05_prompt_registry_and_ab_test.py
python 12-llmops\06_production_api_fastapi_note.py

# switch to real Bedrock
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
```

## Sample output

Real output in mock mode (trimmed):

```
[Step 3] Trace trees (what Langfuse / LangSmith / X-Ray show as a waterfall)          (01)
  trace 5dadc41064dc403f
  +- handle_request      22.40 ms  [ERROR] error=TimeoutError: order API timed out after 2s
     +- retrieve_docs       20.18 ms  [OK] docs=['refund', 'shipping']
     +- llm.chat             0.17 ms  [OK] prompt_version=v2, model=mock-llm, input_tokens=46, output_tokens=11, cost_usd=0.0
     +- call_order_api       0.03 ms  [ERROR] error=TimeoutError: order API timed out after 2s

[Step 5] Budget alerts (projected month vs budget)                                  (02)
  acme     projected $  64.86 / budget $100.00 =   65%  -> ok
  globex   projected $  36.00 / budget $ 40.00 =   90%  -> WARNING - notify owner
  initech  projected $   6.95 / budget $  5.00 =  139%  -> CRITICAL - throttle or switch to cheaper model
[Step 6] What-if: move 'summarize' from Claude 3.5 Haiku to Nova Lite
  $88.54/month -> $6.12/month (93% cheaper). Run your evals (10-evals) before switching!

  strategy                 LLM calls  exact  semantic  WRONG  hit rate  total ms        (03)
  no cache                        15      0         0      0        0%     13500
  exact only                      12      3         0      0       20%     10815
  exact+semantic 0.75              8      3         4      0       47%      7315
  exact+semantic 0.45              6      3         6      1       60%      5565

  request  3:                                                                         (04)
      [breaker primary(claude-sonnet)] CLOSED -> OPEN
  request  4:
      skip primary(claude-sonnet): circuit OPEN
      -> served by secondary(nova-lite)
  request  9:
      [breaker primary(claude-sonnet)] OPEN -> HALF_OPEN
      [breaker primary(claude-sonnet)] HALF_OPEN -> CLOSED

  variant            users  has fact  thumbs up  avg out tok                            (05)
  v1 (production)      109      100%        81%         23.0
  v2 (candidate)        91      100%        80%         19.2
[Step 4] Decision: thumbs-up z-score (candidate vs production) = -0.09
  No significant difference yet -> collect more traffic, or decide on cost (v2 uses fewer tokens).

> POST /chat {"user_id": "user-4", "tenant": "acme", "message": "How long does standard shipping take?"}   (06)
< 200 {"answer": "Standard shipping takes 3 to 5 business days. Orders above Rs 499 get free standard", "prompt_version": "2", "variant": "candidate", "cached": false, ...}
> POST /chat (same again)
< 200 {..., "cached": true, "request_id": "2c3cd117", "latency_ms": 0.9}
> POST /chat this is not json
< 400 {"error": "body must be JSON"}
Server stopped cleanly.
```

Notice in 06 that v2's `max_tokens: 20` cuts the answer mid-sentence ("…get free standard") — a real side effect of over-aggressive token limits that an eval should catch.

## Real-world use cases

- **Multi-tenant SaaS on Bedrock**: an ISV bills customers per usage — per-tenant token tracking with application inference profiles and cost allocation tags.
- **Contact-centre assistant**: 40% of questions repeat (refund status, delivery time) → exact + semantic cache cuts latency from ~1 s to ~10 ms for those.
- **Peak sale (Big Billion Days / Diwali)**: throttling spikes → adaptive retries, cross-region inference, fallback to a smaller model, circuit breaker.
- **Prompt iteration with product teams**: prompts in Bedrock Prompt Management; product managers ship v2 to 10% of users and compare CSAT.
- **Debugging a bad answer for an enterprise customer**: request id → trace → retrieved docs, prompt version, model, guardrail decision.

## Best practices & common mistakes

- ✅ Give every request a **request/trace id** and return it in the response header.
- ✅ Log model id, prompt version, tokens, latency, cost, cache hit, guardrail action — as structured JSON.
- ✅ Put **model + prompt version + tenant** in cache keys; set TTLs; never cache personal answers.
- ✅ Retry only **transient** errors with backoff + jitter; set timeouts on every call.
- ✅ Use immutable prompt versions + movable labels → instant rollback.
- ✅ Decide A/B tests with enough traffic and a significance test — and also check quality/guardrail metrics.
- ❌ Logging raw prompts with PII "for debugging".
- ❌ Infinite retries (a retry storm makes the outage worse).
- ❌ Semantic cache threshold tuned by guessing (wrong answers served confidently).
- ❌ Changing a prompt in production without evals (module 10) and without a version.

## Exercises

1. Add a `tenant` attribute to every span in 01 and compute p50/p95 latency per tenant from `traces.jsonl`. Hint: sort durations, take index `int(0.95 * n)`.
2. In 03, make the semantic cache **per tenant** (namespace) and add a TTL. Hint: store `tenant` in each entry and filter in `get()`.
3. In 04, add a third provider ("other-region") and make the breaker open after 2 failures in a 10-second window instead of consecutive failures.
4. Add version `3` to `data\prompts.json` and run a 3-way split (34/33/33). Hint: change `variant_for` to use cumulative shares.
5. Add `GET /metrics` to the 06 server that returns per-tenant token totals and cache hit rate.

## Interview questions

1. **What do you log for each LLM call in production?** Request/trace id, tenant/user (pseudonymised), model id, prompt version, input/output tokens, latency, cost, cache hit, guardrail action, errors — not raw PII.
2. **Exact vs semantic cache — risks?** Exact is safe but low hit rate; semantic catches paraphrases but can return a wrong answer if the threshold is too low; both must be namespaced by tenant/model/prompt version.
3. **Why exponential backoff with jitter?** Spreads retries in time so many clients do not retry at the same moment (thundering herd), giving the service time to recover.
4. **Explain the circuit breaker states.** CLOSED: normal. OPEN: after N failures, fail fast/skip the provider. HALF_OPEN: after a cool-down, allow a test request; success → CLOSED, failure → OPEN.
5. **How would you track Bedrock cost per customer?** Application inference profiles with cost allocation tags per tenant, plus app-level token metrics in CloudWatch, Cost Explorer reports and AWS Budgets alerts.
6. **How do you safely roll out a new prompt?** Offline evals (gate) → registry version → small % A/B with sticky bucketing → monitor quality, cost, guardrails → promote label or roll back.
