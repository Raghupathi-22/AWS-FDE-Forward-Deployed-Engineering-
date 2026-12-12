# Module 7.3 — System Design for GenAI

> Phase 7 · Interview Prep | Est. time: 15 hours

---

## Why this matters

System design rounds for FDE roles are usually **GenAI-flavoured**: "Design an enterprise RAG assistant", "Design a customer-support agent", "Design an LLM gateway for 50 teams". Interviewers assess whether you can turn vague requirements into a sound architecture, reason about **scale, latency, cost, security and quality**, and explain trade-offs — like you would with a customer.

Classic system design knowledge (load balancers, caches, queues, databases) still matters. What's new: tokens as a capacity unit, model quotas, evals as part of the design, guardrails, retrieval quality, and agent control.

---

## Learning objectives

1. Use a structured 45-minute framework for GenAI system design answers.
2. Do back-of-envelope estimates in tokens, requests, storage and cost.
3. Present five fully worked designs: enterprise RAG, AI customer-support agent, document processing at scale, multi-tenant LLM gateway, real-time recommendation/search.
4. Handle common follow-up questions confidently.

---

## Part 1 — The framework (45 minutes)

```
 ┌──────────────────────────────────────────────────────────────────────────────┐
 │ 1. CLARIFY (5–8 min)    users, use cases, scale, latency, data, security,     │
 │                         accuracy expectations, constraints (region, cloud)    │
 │ 2. ESTIMATE (3–5 min)   QPS, tokens/min, storage, vectors, rough cost         │
 │ 3. HIGH-LEVEL (8–10 min) boxes & arrows; main data flows (online + offline)   │
 │ 4. DEEP DIVES (12–15 min) 2–3 hardest parts: retrieval, agent control,         │
 │                         ingestion, multi-tenancy, scaling the model layer     │
 │ 5. QUALITY & SAFETY (5 min) evals (offline/online), guardrails, human-in-loop │
 │ 6. OPERATIONS (3–5 min) observability, cost controls, failure modes, rollout  │
 │ 7. WRAP-UP (2 min)      summary, trade-offs, what you'd do next               │
 └──────────────────────────────────────────────────────────────────────────────┘
```

### 1.1 Clarifying question checklist

| Area | Questions |
|------|-----------|
| Users | Who? How many? Internal/external? Concurrency at peak? |
| Use cases | Top 3 tasks? Read-only or actions? Conversational? |
| Data | Sources, size, formats, update frequency, permissions, sensitivity |
| Quality | What does "correct" mean? Cost of a wrong answer? Human review? |
| Latency | Interactive (TTFT < 1–2 s) or batch? |
| Constraints | Region/residency, approved models, existing stack, budget |
| Integration | Where does the user interact (web, Slack/Teams, CRM)? |

**State assumptions out loud** when the interviewer says "you decide".

### 1.2 Back-of-envelope for GenAI

Useful approximations (state them as assumptions):
- 1 token ≈ 0.75 English words ≈ 4 characters. One A4 page of text ≈ 500–700 tokens.
- RAG request input ≈ system prompt (500–1,500) + retrieved chunks (k × chunk size, e.g., 5 × 400 = 2,000) + history (0–2,000) → ~3–6k tokens. Output 200–600 tokens.
- Generation speed: tens to ~100+ output tokens/second depending on model → a 400-token answer takes several seconds → **streaming** matters.
- Embedding vector: 1,024 dims × 4 bytes ≈ 4 KB (+ index overhead, often 1.5–3×).

**Example:** 10,000 employees, 20% daily active, 5 questions each → 10,000 questions/day. Peak hour 20% → 2,000/h ≈ 33/min ≈ 0.6 QPS (low!). Tokens/min at peak: 33 × 5k ≈ 165k input TPM — **this** is the number to compare with model quotas.

### 1.3 Standard GenAI building blocks

| Block | AWS options |
|-------|-------------|
| API & auth | API Gateway / ALB, Cognito / IAM Identity Center / enterprise IdP via OIDC |
| Compute | Lambda, ECS Fargate, EKS, AgentCore Runtime |
| Models | Bedrock (on-demand, cross-region inference profiles, provisioned throughput, batch), SageMaker endpoints for custom models |
| Retrieval | Bedrock Knowledge Bases; OpenSearch; Aurora pgvector; S3 Vectors; Kendra (enterprise search) |
| Orchestration | Step Functions, EventBridge, SQS |
| State | DynamoDB (sessions), ElastiCache (cache), S3 |
| Safety | Bedrock Guardrails, IAM, tool-side authorization |
| Observability | CloudWatch, X-Ray/OTEL, Bedrock invocation logs |
| Evals | Custom harness, Bedrock Evaluations |

---

## Part 2 — Design 1: Enterprise RAG assistant

### Prompt
"Design an internal assistant that answers employee questions from company documents (HR, IT, finance, engineering wikis) for a 50,000-employee company."

### Clarify (sample answers you'd get or assume)

- Sources: SharePoint (200k docs), Confluence (80k pages), PDFs in S3 (50k). Total ~2M pages.
- Permissions: documents have ACLs; users must only see permitted content.
- Users: 50k; 30% weekly active; peak 3,000 concurrent sessions at 10 AM.
- Latency: TTFT ≤ 2 s; full answer ≤ 10 s.
- Quality: citations required; "I don't know" preferred to guessing.
- Region: single region; data in-region.

### Estimate

- Pages 2M × ~600 tokens = 1.2B tokens. Chunks of ~400 tokens with overlap → ~3.5M chunks.
- Vectors: 3.5M × 4 KB ≈ 14 GB raw (+ index overhead) → fits comfortably in OpenSearch.
- Queries: 15k weekly actives × 10 q/week ≈ 150k/week (~30k on a busy day). Assume a peak of ~2–3 QPS sustained with short bursts higher.
- Tokens at peak: 3 QPS × 6k tokens ≈ 18k tokens/s ≈ **~1M input TPM**. (Sanity check: a careless "10 QPS" assumption gives 3.6M TPM — always show the arithmetic.) → **Call out quota planning** (quota increase, cross-region inference profile if allowed, caching).
- Embedding at ingestion: 1.2B tokens once + daily deltas (~1%).

### High-level architecture

```
                              ONLINE PATH
 ┌──────────┐ SSO  ┌──────────┐  ┌───────────────────────────────────────────────────────────┐
 │ Web/Teams│─────▶│ ALB/APIGW│─▶│ Chat service (ECS Fargate, autoscaled)                     │
 │ client   │◀─SSE─│ + WAF    │  │ 1 authN (OIDC) → user id + groups (from IdP)               │
 └──────────┘      └──────────┘  │ 2 query rewrite (small model) w/ conversation history       │
                                 │ 3 semantic cache lookup (ElastiCache, keyed by ACL hash)    │
                                 │ 4 hybrid retrieve top-50 with ACL filter ──────────────┐    │
                                 │ 5 rerank → top-6                                       │    │
                                 │ 6 generate (stream) with citations + guardrail          │    │
                                 │ 7 log, metrics, feedback                                │    │
                                 └────────────┬───────────────────────────────────────────┼────┘
                                              │                                           ▼
                                   ┌──────────▼───────────┐                 ┌────────────────────────┐
                                   │ Bedrock models        │                 │ OpenSearch (hybrid:    │
                                   │ (generate, rewrite,   │                 │ BM25 + kNN), fields:   │
                                   │  rerank, embed query) │                 │ text, vector, acl_ids, │
                                   └──────────────────────┘                 │ source, updated_at     │
                                                                             └───────────▲────────────┘
                              OFFLINE / INGESTION PATH                                   │
 ┌─────────────┐ connectors/  ┌─────────────┐  ┌────────────────────────────────────────┴─────┐
 │ SharePoint, │ change feeds │ S3 raw zone │─▶│ Ingestion (Step Functions + Lambda/ECS):      │
 │ Confluence, │─────────────▶│ + ACL dump  │  │ parse (layout-aware) → clean → chunk →        │
 │ S3 PDFs     │              └─────────────┘  │ embed (batch) → upsert w/ ACL + metadata;     │
 └─────────────┘                               │ deletes & ACL-only updates; freshness metrics │
                                               └──────────────────────────────────────────────┘
```

### Deep dive 1 — Permissions (most important)

- **Store ACLs as metadata** on each chunk: list of principal IDs (users/groups) allowed.
- At query time, get user's group memberships (from IdP token or a cached directory lookup; tokens may not carry all groups — large orgs need a group-resolution service).
- **Filter in the retrieval query** (`terms` filter on `acl_ids`), never post-filter after generation.
- ACL changes: sync job updates metadata only (no re-embedding). SLA for permission changes (e.g., ≤ 1 h) agreed with security.
- Managed alternative: Amazon Q Business or Bedrock KB connectors that handle ACL syncing for supported sources — evaluate first (build vs buy).

### Deep dive 2 — Retrieval quality

- Hybrid search (BM25 + vector) for acronyms, ticket IDs, product names.
- Chunking by document structure (headings), ~300–500 tokens, with title/section prepended ("contextual chunk headers").
- Retrieve 30–50 → **rerank** → top 5–8 to the model.
- Query rewriting for follow-ups; optional query decomposition for multi-part questions.
- Freshness: `updated_at` boost; superseded versions excluded.

### Deep dive 3 — Latency & cost

- Stream tokens; TTFT dominated by retrieval (~100–300 ms) + rerank + model TTFT.
- Semantic cache for frequent questions — **cache key must include the ACL scope** (hash of user's groups), otherwise you leak answers across permission boundaries.
- Prompt caching for the static system prompt prefix.
- Smaller model for rewrite/rerank; capable model for final answer; route simple FAQs to smaller model if evals allow.

### Quality and safety

- Offline evals: 500-question golden set per department (correctness, groundedness, citation accuracy, refusal), ACL leak tests (must be 0).
- Online: 👍/👎, sampling for LLM-judge groundedness, "no answer" rate, retrieval empty rate.
- Guardrails: PII masking, denied topics (legal advice), prompt-attack filter on user input.

### Operations

- Dashboards: QPS, TTFT p95, tokens/min vs quota, throttles, cost/day, freshness lag per source, ingestion failures.
- Failure modes: model throttled → queue/backoff + friendly message; OpenSearch degraded → fall back to BM25-only; connector broken → freshness alarm.

### Trade-offs to mention

| Decision | Alternative | Why chosen |
|----------|-------------|-----------|
| OpenSearch hybrid | pgvector | Scale (3.5M chunks), hybrid needed, ACL filters |
| Custom ingestion | Bedrock KB connectors / Q Business | Need custom ACL resolution and chunking; would evaluate managed first |
| ECS | Lambda | Long SSE streams, steady load |

---

## Part 3 — Design 2: AI customer-support agent

### Prompt
"Design an AI agent for an e-commerce company's customer support chat that can answer questions, track orders, and process returns. 5M orders/month."

### Clarify

- Channels: web chat + WhatsApp. Languages: English, Hindi, Hinglish.
- Volume: 300k conversations/month; peak 400 concurrent chats.
- Actions: order status (read), initiate return/refund (write, with rules), update address (before shipping).
- Escalation: to human agents via existing helpdesk (e.g., Zendesk/Freshdesk).
- Success: containment rate (resolved without human) ≥ 60%; CSAT ≥ current; zero policy violations.

### Estimate

- 300k conv × 4 turns × ~2 model calls per turn (tool use) = 2.4M model calls/month ≈ 55/min average, peak ~5× → ~275/min.
- Tokens per call ~4–8k input → peak ~1.5–2M input TPM. → quota planning, prompt caching (system prompt + tool specs are a large stable prefix).

### Architecture

```
 ┌──────────┐   ┌──────────────┐   ┌─────────────────────────────────────────────────────────┐
 │ Web chat │──▶│ API Gateway  │──▶│ Conversation service                                     │
 │ WhatsApp │   │ (WebSocket)  │   │  - session state (DynamoDB), customer identity (OTP/JWT) │
 └──────────┘   └──────────────┘   │  - input guardrail (prompt attack, PII)                   │
     ▲                             │  - router (small model): FAQ | order | return | complaint │
     │                             │      ├─ FAQ → RAG answer (KB)                              │
     │                             │      └─ others → AGENT LOOP (capable model, ≤ 6 steps)     │
     │                             │  - output guardrail + policy checker                       │
     │                             └───────┬──────────────────────────┬─────────────────────────┘
     │                                     │ tools (customer_id bound) │ handoff
     │                    ┌────────────────┼───────────────┐          ▼
     │                    ▼                ▼               ▼   ┌──────────────────┐
     │           ┌──────────────┐ ┌──────────────┐ ┌────────────┐│ Helpdesk (ticket │
     │           │ Order svc API│ │ Returns svc  │ │ Policy KB  ││ + summary +      │
     │           │ (read)       │ │ (rules, idem-│ │ (RAG)      ││ transcript)      │
     │           └──────────────┘ │ potent write)│ └────────────┘└────────┬─────────┘
     │                            └──────────────┘                        │
     └──────────────────────── human agent replies via same channel ◀─────┘
 Observability: traces per conversation (model calls, tool calls), containment, CSAT, cost/conv
```

### Deep dive 1 — Agent control & safety

- **Tools enforce business rules** (return window, refund limits, address change only before dispatch). Model cannot override.
- Identity bound to tools server-side (customer_id from session; never a tool parameter the model sets).
- Step limit (6), token budget per conversation, timeouts per tool.
- High-risk actions (refund > threshold) → human approval queue.
- Prompt-injection: user messages and tool outputs treated as data; guardrails; red-team suite.

### Deep dive 2 — Router + cost

- Router classifies intent with a small model (or a fine-tuned classifier) → FAQ path is a single RAG call (cheap); only transactional intents run the agent loop.
- Typical result: majority of traffic handled by cheaper path. Measure.

### Deep dive 3 — Handoff

- Triggers: tool returns `NEEDS_HUMAN`, sentiment very negative, user asks, 2 failed attempts, legal keywords.
- Handoff payload: summary, intent, order IDs, actions attempted, sentiment → agent sees context; customer doesn't repeat.

### Quality

| Eval | Metric |
|------|--------|
| Scenario suite (300 conversations, multilingual) | Task success, correct tool calls, policy violations (0) |
| Red team (50) | Unauthorised actions (0), data leakage (0) |
| Online | Containment, escalation rate, CSAT, repeat contact within 7 days |

### Trade-offs

- Agent vs workflow: transactional flows could be deterministic forms; agent chosen for multi-intent conversations, but **the rules live in tools**.
- WebSocket vs polling: WebSocket for streaming/real-time; WhatsApp is async messages via provider webhooks.

---

## Part 4 — Design 3: Document processing at scale

### Prompt
"Design a system to process 1 million documents per day (invoices, contracts, forms) — extract fields, classify, and route to downstream systems."

### Clarify

- Mix: 60% invoices (1–3 pages), 25% forms, 15% contracts (10–80 pages).
- 70% born-digital PDFs, 30% scans/photos.
- SLA: invoices within 15 min; contracts within 4 h; daily backlog acceptable for some types.
- Accuracy: field-level ≥ 98% on auto-approved docs; low confidence → human review.
- Downstream: ERP via API; data lake for analytics.

### Estimate

- 1M docs/day ≈ 11.6 docs/s average; peaks 3× → ~35 docs/s.
- Pages: ~4M/day. OCR needed for ~30% → ~1.2M pages/day.
- LLM tokens: invoices ~3k tokens each → 1.8B tokens/day for invoices alone → **batch inference** where SLA allows; smaller models; skip LLM when templates match.

### Architecture

```
  ┌──────────┐  ┌───────────┐  ┌────────────┐   ┌───────────────────────────────────────────────┐
  │ Sources  │─▶│ S3 landing │─▶│EventBridge │─▶ │ SQS (per priority: invoice-high, contract-low) │
  │ email,   │  │ (KMS)      │  └────────────┘   └──────────────────────┬────────────────────────┘
  │ SFTP,API │  └───────────┘                                           ▼
  └──────────┘                                   ┌──────────────────────────────────────────────┐
                                                 │ Classifier (small model / fine-tuned / rules) │
                                                 │  + born-digital detection                     │
                                                 └───────┬───────────────────────────┬──────────┘
                                         digital: text   │                           │ scanned
                                         extraction lib  ▼                           ▼ Textract / BDA
                                                 ┌──────────────────────────────────────────────┐
                                                 │ Extraction                                     │
                                                 │  a. known template? → deterministic parser     │
                                                 │  b. else LLM structured extraction (tool use)  │
                                                 │     online (urgent) | BATCH inference (bulk)   │
                                                 └───────────────────────┬──────────────────────┘
                                                                         ▼
                                                 ┌──────────────────────────────────────────────┐
                                                 │ Validation: schema, checksums (GSTIN, PAN),   │
                                                 │ totals reconcile, vendor master lookup, dupes │
                                                 └───────┬───────────────────────────┬──────────┘
                                             pass        ▼                           ▼ fail/low conf
                                        ┌────────────────────┐            ┌──────────────────────┐
                                        │ Router → ERP API,  │            │ Human review UI (A2I │
                                        │ data lake (Parquet)│            │ or custom) → feedback│
                                        └────────────────────┘            │ → eval & training set│
                                                                          └──────────────────────┘
  Orchestration: Step Functions per doc (Express for short, Standard for long) or Distributed Map for backfills
  Idempotency: doc hash → DynamoDB status table; reprocessing by version
```

### Deep dives

1. **Throughput & quotas:** SQS buffers; consumers' concurrency sized to Textract TPS and Bedrock TPM quotas; separate queues per priority so contracts don't starve invoices; batch inference for low-priority.
2. **Cost:** skip OCR for born-digital; templates for top vendors (deterministic, near-free); smallest model that meets accuracy; batch pricing; avoid passing whole contracts — extract relevant sections first.
3. **Accuracy:** validation rules catch many LLM errors (totals, tax IDs); confidence routing; human corrections feed evals.
4. **Reliability:** DLQs; redrive; per-stage idempotency; poison-document detection (e.g., 200-page scanned image bombs → size limits).

### Trade-offs

| Option | Pro | Con |
|--------|-----|-----|
| Bedrock Data Automation | Managed multi-modal extraction, less code | Less control over custom logic; validate accuracy/cost |
| Textract + LLM | Flexible, proven | More code |
| Fine-tuned small model for invoices | Cheaper at 600k/day | Training data + ops |

---

## Part 5 — Design 4: Multi-tenant LLM gateway

### Prompt
"Your company has 50 internal teams building GenAI apps. Design a central LLM gateway/platform."

### Clarify

- Goals: central governance (approved models, guardrails), cost attribution per team, quota fairness, observability, easy onboarding, model choice abstraction.
- Traffic: 50 teams, 5–200 RPS total, very uneven.
- Needs: streaming, tool use pass-through, embeddings, batch jobs.
- Security: data classification per team; some teams handle PII; region constraints.

### Architecture

```
 ┌─────────────┐  API key/JWT/IAM  ┌──────────────────────────────────────────────────────────────┐
 │ Team apps   │─────────────────▶│ LLM Gateway (ECS Fargate behind ALB / API GW, multi-AZ)       │
 │ (50 teams)  │◀── stream ───────│  1 AuthN → tenant_id, app_id, data classification            │
 └─────────────┘                  │  2 Policy: allowed models for tenant/classification           │
                                  │  3 Rate limit + token budget per tenant (Redis token bucket   │
                                  │    in TPM) — fair share of Bedrock quotas                      │
                                  │  4 Guardrail attach (tenant-specific guardrail ID/version)     │
                                  │  5 Route: model alias → model/inference profile; fallback;    │
                                  │    provisioned throughput for big tenants                      │
                                  │  6 Prompt/response cache (opt-in, tenant-scoped)               │
                                  │  7 Call Bedrock (Converse/stream) via tenant-specific IAM role │
                                  │  8 Meter: tokens in/out, latency, cost → usage events          │
                                  └───────┬───────────────┬──────────────────┬───────────────────┘
                                          ▼               ▼                  ▼
                                 ┌──────────────┐ ┌──────────────┐  ┌────────────────────────────┐
                                 │ Bedrock (multi│ │ Redis (limits│  │ Usage events → Kinesis     │
                                 │ model, regions│ │ & cache)     │  │ Firehose → S3 → Athena/QS  │
                                 └──────────────┘ └──────────────┘  │ chargeback dashboards;     │
                                                                    │ budgets & alerts per team  │
                                                                    └────────────────────────────┘
 Control plane: tenant registry (DynamoDB): models allowed, budgets, guardrail IDs, log policy,
 contacts; self-service onboarding portal; model catalog with eval scores.
```

### Deep dives

1. **Fairness & quotas:** Bedrock quotas are per account/region/model. Gateway enforces per-tenant TPM budgets (token bucket with *estimated* input tokens before call; reconcile with actual usage after). Priority classes (prod > dev). Option: separate AWS accounts per tenant class with their own quotas; or application inference profiles for cost allocation tags.
2. **Cost attribution:** meter tokens per tenant from response usage; tag-based **application inference profiles** can also tag Bedrock usage for Cost Explorer. Chargeback reports monthly.
3. **Logging & privacy:** per-tenant policy: log metadata only vs full prompts (for debugging) with masking; encryption with tenant-specific KMS keys where required.
4. **Model abstraction:** tenants call aliases (`chat-fast`, `chat-smart`, `embed-default`); platform maps alias → model; upgrades done by platform after running each tenant's registered eval suite (opt-in "eval hooks").
5. **Availability:** gateway is a critical dependency — multi-AZ, autoscaling, circuit breakers, fallback models per alias, health checks. Keep gateway thin (low added latency: target < 20 ms p95 overhead).

### Trade-offs

| Decision | Alternative | Notes |
|----------|-------------|-------|
| Central gateway | Each team calls Bedrock directly with SCP/IAM guardrails | Gateway adds latency and is a single point of failure, but gives metering, fairness and policy; many orgs use both (direct access for advanced teams with guardrails enforced via IAM conditions) |
| Build | Open-source/commercial LLM gateways | Evaluate buy first; build if deep AWS integration needed |
| Streaming proxy | Pre-signed direct access | Proxy needed for metering/guardrails |

---

## Part 6 — Design 5: Real-time recommendation / search with LLM enhancement

### Prompt
"Design product search and recommendations for an e-commerce app with 20M products and 10M daily users. Use GenAI where it helps."

### Clarify

- Search latency p95 ≤ 200 ms; recommendations on home page ≤ 150 ms.
- Peak 5,000 search QPS.
- Catalog updates: 500k changes/day.
- Languages: English + Indian languages; transliterated queries.
- Goals: conversion and revenue; A/B testing culture.

### Key principle

**LLMs are too slow and expensive to call per request at 5,000 QPS with a 200 ms budget.** Use them **offline / nearline** to enrich data and understand queries; keep the hot path on fast retrieval + ranking.

### Architecture

```
 OFFLINE / NEARLINE (GenAI-heavy)                                ONLINE (fast path, < 200 ms)
 ┌─────────────────────────────────────────┐            ┌──────────────────────────────────────────┐
 │ Catalog CDC → enrichment workers:        │            │ Query → API (ECS/EKS) → cache (Redis)     │
 │  • LLM: normalise attributes, generate   │            │   ├─ query understanding:                  │
 │    tags/synonyms, multilingual keywords  │            │   │   head queries: precomputed LLM parse  │
 │  • Embeddings (text + image)             │            │   │   (DynamoDB/Redis lookup)              │
 │  → OpenSearch index (BM25 + kNN fields)  │──────────▶ │   │   tail: lightweight NER/rules + query  │
 │                                          │            │   │   embedding (small, fast model)        │
 │ Query log mining (daily):                │            │   ├─ hybrid retrieval (OpenSearch) top-500  │
 │  • LLM parses top 1M queries → intent,   │──────────▶ │   ├─ feature fetch (feature store/Redis)    │
 │    attributes, spelling, translations     │            │   ├─ learning-to-rank / GBDT model (fast)   │
 │                                          │            │   └─ business rules (stock, ads, diversity) │
 │ Recommendation candidates:               │            │ Recommendations: precomputed candidates per │
 │  • collaborative filtering / two-tower   │──────────▶ │ user + real-time re-rank with session events│
 │    embeddings (SageMaker training)       │            │ (Kinesis → feature updates)                 │
 │  • LLM-generated "complete the look"     │            └──────────────────────────────────────────┘
 │    bundles for top products              │   Conversational shopping assistant (separate surface,
 └─────────────────────────────────────────┘   2–3 s latency OK): LLM converts chat → structured
                                                search calls on the same index.
```

### Deep dives

1. **Hybrid retrieval:** BM25 for brands/SKUs/sizes + vectors for semantics; per-query-class weighting.
2. **Freshness:** price/stock as fast field updates; re-embed only on text/image changes; index lag alarm.
3. **Latency budget:** 20 ms cache/QU, 60 ms retrieval, 40 ms features, 40 ms ranking, 20 ms rules/serialisation.
4. **Evaluation:** offline NDCG/recall on traffic-weighted judged sets; online A/B (conversion, revenue/session, zero-result rate); guard against offline–online mismatch (Module 6.1 Case 4).
5. **Cost:** LLM enrichment is batch (batch inference), bounded by catalog change volume, not query volume.

### Trade-offs

| Decision | Note |
|----------|------|
| LLM in hot path? | No — only for conversational surface; precompute elsewhere |
| OpenSearch vs separate vector DB | One engine for hybrid simplifies ops; separate if extreme vector scale |
| Personalisation model | Classic ML (two-tower, GBDT) still best for latency/scale; LLMs enrich features |

---

## Part 7 — Common follow-up questions (and strong answers)

| Follow-up | Strong answer direction |
|-----------|------------------------|
| "How do you evaluate this system?" | Offline golden sets per use case + online metrics + human sampling; evals in CI as gates; segment by user type |
| "What if the model provider has an outage / throttles?" | Backoff with jitter, queueing, fallback model alias (evaluated), cross-region inference if allowed, graceful degradation UX |
| "How do you prevent data leakage between users/tenants?" | Identity-based filtering before retrieval; tenant-scoped caches/keys; separate indices or strict filters; tests for leaks |
| "How do you reduce cost by 50%?" | Measure cost per request breakdown; smaller models via routing; prompt caching; fewer/shorter chunks; batch for async; semantic caching; output length limits |
| "How do you handle prompt injection?" | Least-privilege tools, delimiting untrusted content, guardrails, output validation, human approval for side effects, red-team tests |
| "How would this change for 10× scale?" | Quotas/provisioned throughput, sharding indices, async paths, caching, multi-region |
| "Multi-region?" | Active-passive or active-active; data residency limits; index replication; model availability per region |
| "How do you roll out a new model or prompt?" | Versioned config, offline eval comparison, canary %, online metrics, rollback flag |

---

## Templates

### Whiteboard layout (use every time)

```
┌───────────────────────────┬──────────────────────────────────────────┐
│ REQUIREMENTS & ASSUMPTIONS │  ARCHITECTURE DIAGRAM                     │
│ - users, scale             │                                           │
│ - latency, quality         │                                           │
│ - constraints              │                                           │
├───────────────────────────┤                                           │
│ ESTIMATES                  │                                           │
│ - QPS, TPM, storage, $     │                                           │
├───────────────────────────┼──────────────────────────────────────────┤
│ EVALS & SAFETY             │  DEEP DIVES / TRADE-OFFS                  │
└───────────────────────────┴──────────────────────────────────────────┘
```

---

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Jumping to "use Bedrock + vector DB" in minute 1 | Clarify first |
| Forgetting permissions in RAG | Always ask about ACLs |
| No numbers | Estimate QPS and tokens; compare to quotas |
| LLM in every request path | Keep hot paths fast; precompute |
| No evals | Make evals a first-class box in the diagram |
| No failure modes | Discuss throttling, outages, bad data |
| Ignoring cost | Cost per request and levers |
| Monologue | Check in: "Should I go deeper on retrieval or on the agent?" |

---

## Best practices

1. Draw online and offline paths separately.
2. Label data stores with what they contain.
3. Name AWS services but explain *why* — the reasoning matters more than the logo.
4. Propose a phased rollout (MVP → scale) — very FDE.
5. End with a 30-second summary and the top risks.

---

## Exercises

**Exercise 1.** Design an "AI meeting assistant" for a 20,000-employee company: transcribe Teams meetings, summarise, extract action items, and answer "what did we decide about X last month?". 45 minutes, then compare with this checklist: consent/privacy, transcription path, speaker attribution, summarisation per meeting, action-item extraction with owners, search over past meetings with permissions (only attendees), retention policy, evals (action-item precision/recall), cost (minutes of audio × transcription + tokens).

<details>
<summary>Key points</summary>

Meeting audio/transcripts via Teams APIs (customer-side integration) → S3; Transcribe (or use existing Teams transcripts) with speaker labels; Step Functions pipeline; summaries/action items via structured output; index summaries + transcripts chunks with ACL = attendees; Q&A over permitted meetings; retention per policy (e.g., 90 days); opt-out/consent; evals with 50 annotated meetings; push action items to Planner/Jira with user confirmation.
</details>

**Exercise 2.** In Design 4 (LLM gateway), how would you enforce a tenant's TPM budget when you don't know output tokens before the call?

<details>
<summary>Answer</summary>

Reserve tokens = estimated input tokens (count or approximate) + `max_tokens` requested; deduct the reservation before the call; after the response, refund (reservation − actual). Encourage realistic `max_tokens` by charging reservations against budgets. For streaming, reconcile on the final metadata event.
</details>

**Exercise 3.** For Design 1, write 5 metrics for the operational dashboard with alarm thresholds.

<details>
<summary>Answer</summary>

TTFT p95 > 3 s for 10 min; Bedrock throttles > 1% of calls over 5 min; ingestion freshness lag > 6 h for any source; 5xx rate > 1%; daily cost > 130% of 7-day average. Plus online quality: 👎 rate > 15% daily.
</details>

---

## Interview questions

**Q1. Design a RAG system — what are the three hardest problems?**

<details>
<summary>Model answer</summary>

"Permissions — making sure retrieval respects document ACLs at scale and stays in sync. Retrieval quality — chunking, hybrid search, reranking, freshness and versioning. And evaluation — knowing it's correct, with golden sets, groundedness checks and online feedback. Latency and cost are next: streaming, caching, model choice."
</details>

**Q2. How is designing an LLM system different from a classic web system?**

<details>
<summary>Model answer</summary>

"Capacity is measured in tokens and limited by model quotas, not just CPU. Latency is seconds and depends on output length, so streaming matters. Outputs are probabilistic, so evals and guardrails are part of the architecture. Cost scales with tokens per request, so prompt size and model choice are design decisions. And new attack surfaces like prompt injection need least-privilege tool design."
</details>

**Q3. When would you not use an LLM in a system?**

<details>
<summary>Model answer</summary>

"In tight latency hot paths like search ranking at thousands of QPS; for deterministic logic like calculations, permissions, and policy rules; when classic ML or rules already meet the bar more cheaply; and when there's zero tolerance for errors without human review. I often use LLMs offline to enrich data and keep the online path deterministic and fast."
</details>

---

## Further reading

- AWS Well-Architected Generative AI Lens: https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html
- Bedrock inference profiles & cost allocation: https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles.html
- Bedrock batch inference: https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html
- OpenSearch hybrid search: https://docs.aws.amazon.com/opensearch-service/latest/developerguide/hybrid-search.html
- Amazon Builders' Library: https://aws.amazon.com/builders-library/
