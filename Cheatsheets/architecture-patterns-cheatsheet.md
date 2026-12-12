# Architecture Patterns Cheatsheet (GenAI on AWS)

> Reusable patterns for FDE engagements. Each pattern: when to use, shape, AWS services, pitfalls. Combine patterns; keep it as simple as the requirements allow.

---

## 1. Serverless event-driven pipeline

**When:** Process files/events asynchronously (documents, uploads, transcripts).

```
S3 (upload) → EventBridge rule → Step Functions → [Lambda tasks / service integrations] → DynamoDB/S3
                                         └─ Catch → DLQ / failure record → alarm
```

**Services:** S3, EventBridge, Step Functions, Lambda, DynamoDB, SQS (buffer), CloudWatch.
**Pitfalls:** 256 KB state payload (pass S3 pointers); idempotency on retries; uncapped concurrency vs model quotas.

## 2. Queue-based load levelling

**When:** Bursty producers, limited downstream capacity (Bedrock TPM, Textract TPS, legacy APIs).

```
Producers → SQS → Lambda (reserved concurrency = capacity) → model/API
                 └─ DLQ (maxReceiveCount) → alarm → redrive
```

**Rules:** visibility timeout ≥ 6× function timeout; single retry owner; partial batch failure reporting.

## 3. Async request–reply (job API)

**When:** Work takes > ~30 s (reports, multi-agent jobs, large docs).

```
Client → POST /jobs → 202 {job_id} → Step Functions
Client ← GET /jobs/{id} (poll) or WebSocket/email notification ← job complete (DynamoDB status)
```

## 4. Basic RAG

```
User → API → Retrieve (KB / vector store, with metadata filters) → Prompt with numbered sources →
LLM (stream) → Answer + citations
Offline: Sources → parse → chunk → embed → index (+ metadata: ACL, version, dates)
```

**Services:** Bedrock KB, OpenSearch / Aurora pgvector / S3 Vectors, Bedrock models, ECS/Lambda.
**Pitfalls:** missing ACL/version metadata; stale index; tables/scans parsed poorly; no evals.

## 5. Advanced RAG

| Add-on | Purpose |
|--------|---------|
| Query rewriting | Follow-ups → standalone queries |
| Hybrid search | Exact IDs/names + semantics |
| Reranking | Precision on top-k |
| Hierarchical / parent-child chunks | Precise retrieval, complete context |
| Contextual chunk headers | Title/section prepended to chunk text |
| Query decomposition | Multi-part questions |
| Metadata filtering by user context | Permissions, country, product, revision |
| Grounding check / citation validation | Reduce hallucinations |
| Semantic cache (scoped by ACL) | Cost & latency for repeated questions |

## 6. Structured-data grounding (tools over RAG)

**When:** Facts live in databases/APIs (order status, rates, balances, inventory).

```
LLM ─tool call─▶ API/SQL (authoritative, real-time) ─▶ result ─▶ LLM explains
```

**Rule:** Fast-changing or numeric facts → tools, not documents.

## 7. Text-to-SQL with guardrails

```
Question → schema/semantic-layer retrieval + few-shot examples → LLM (SQL via tool use) →
SQL AST validator (SELECT-only, allow-listed tables, no PII cols, LIMIT) → read-only role/workgroup →
execute → LLM summarises (no new numbers)
```

## 8. LLM extracts → code decides → LLM explains

**When:** Policy rules, arithmetic, eligibility, compliance decisions.

```
Unstructured input → LLM extraction (schema) → deterministic rules/maths in code → decision + rule IDs →
LLM writes human explanation from rule output
```

Prevents "the model decided" problems; testable; auditable.

## 9. Human-in-the-loop review

```
AI output + confidence/validation → auto-accept (high confidence, low risk)
                                  → review queue (low confidence / high value) → human decision →
                                     corrections stored → eval set & improvements
```

**Services:** Step Functions task tokens (wait for human), DynamoDB queue, custom UI or A2I.

## 10. Router / cascade

```
Request → small classifier/router → simple path (small model / template / FAQ cache)
                                 → complex path (capable model / agent)
Cascade: small model → validate → if fail/low confidence → larger model
```

**Benefit:** cost & latency. **Need:** evals per path; monitor routing accuracy.

## 11. Tool-using agent (single)

```
User ↔ Agent loop (LLM) ↔ Tools (least privilege, identity bound server-side, rules inside)
             │ budgets: max steps/tokens/time │ guardrails in/out │ traces per turn
             └─ handoff tool → human queue
```

**Services:** Strands/LangGraph/Bedrock Agents, Lambda tools, AgentCore Runtime/Gateway/Memory/Identity.

## 12. Multi-agent: orchestrator + specialists (agents-as-tools)

```
Orchestrator agent ──▶ specialist A (own tools/prompt)
                   ├─▶ specialist B
                   └─▶ specialist C
Outputs: structured findings with evidence → validator → writer → human review
```

**Use only when** distinct expertise/tools justify it; otherwise single agent or workflow.
**Pitfalls:** latency, cost, debugging; free-form agent chatter — prefer explicit orchestration.

## 13. MCP tool layer

```
Agents / IDE assistants / apps (MCP clients) ──MCP──▶ MCP servers (one per domain: CRM, docs, data)
                                                     │ own IAM role, own deploy, auth (OAuth/IAM)
```

**Benefits:** reuse, standard schemas, separation of concerns. **Watch:** auth, network exposure, tool output as untrusted data.

## 14. LLM gateway (platform)

```
Apps → Gateway (auth, policy, per-tenant TPM budgets, guardrail attach, model aliases, fallback,
       metering) → Bedrock → usage events → S3/Athena chargeback
```

**When:** Many teams; need governance, fairness, cost attribution.

## 15. Batch inference / offline enrichment

```
S3 (JSONL inputs) → Bedrock batch job → S3 outputs → post-process → index/DB
```

**When:** Not real-time: backfills, catalog enrichment, QA scoring, summaries overnight. Cheaper per token.

## 16. Precompute for hot paths

```
Offline: LLM enriches products/queries → cache (DynamoDB/Redis) / index fields
Online:  fast retrieval + ranking (no LLM) within ms budgets
```

**When:** High QPS + tight latency (search, recommendations).

## 17. Streaming responses

```
Client ⇄ (SSE/WebSocket) ⇄ ALB/API GW ⇄ ECS/Lambda streaming ⇄ ConverseStream
```

**Watch:** ALB/API GW idle timeouts; partial-output guardrail behaviour; client reconnects.

## 18. Private/no-egress deployment

```
Private subnets (no IGW/NAT) + interface endpoints (bedrock-runtime, bedrock-agent-runtime, sts,
logs, ecr.api, ecr.dkr, secretsmanager, kms, ssm, states, textract) + gateway endpoints (S3,
DynamoDB) + CodeArtifact/ECR pull-through for packages/images
```

**Watch:** endpoint policies; private DNS; per-AZ endpoint cost; proxies & CA bundles.

## 19. Multi-tenant isolation options

| Model | Isolation | Cost/ops |
|-------|-----------|---------|
| Silo (account per tenant) | Strongest | Highest |
| Bridge (shared infra, separate DB/index/KMS key per tenant) | Strong | Medium |
| Pool (shared everything, tenant_id filters) | Weakest (code-enforced) | Lowest |

Always scope caches, logs, and retrieval filters by tenant.

## 20. Evals in CI/CD

```
PR (code/prompt/model change) → unit tests → eval subset (gate vs baseline) → merge →
staging deploy → smoke evals → manual approval → prod canary → online metrics → full rollout
Nightly: full eval suite + drift report
```

## 21. Observability stack for GenAI

| Signal | Examples |
|--------|----------|
| Logs | request_id, user/tenant (pseudonymous), model_id, prompt_version, tokens, latency, tool calls |
| Metrics (EMF) | TTFT, total latency p95, tokens/min vs quota, throttles, cost/hour, errors, feedback rate |
| Traces | API → retrieval → rerank → model → tools (OTEL/X-Ray) |
| Quality | Groundedness sample, empty-retrieval rate, refusal rate, escalation rate |
| Freshness | Hours since last successful ingestion; canary doc |

## 22. Resilience patterns

| Pattern | Use |
|---------|-----|
| Timeouts (shrinking with depth) | Every external call |
| Retries + exponential backoff + jitter | Transient errors; one layer only |
| Circuit breaker | Failing dependency → fail fast for a period |
| Bulkhead (reserved concurrency, separate accounts/pools) | Limit blast radius |
| Idempotency keys / conditional writes | Safe retries |
| Graceful degradation | "Assistant unavailable", BM25-only, non-streaming fallback |
| Feature flags / kill switches | Model ID, tools, topics, ingestion pause |

## 23. Security patterns for GenAI

| Pattern | Where |
|---------|-------|
| Identity-aware retrieval | Filters from verified token |
| Least-privilege tools & allow-lists | Tool code + IAM |
| Untrusted content delimiting | Prompts |
| Guardrails in & out | Bedrock Guardrails |
| PII minimisation & masking in logs | Pipeline + logging config |
| Human approval for side effects | Workflow |
| Encryption & private networking | KMS, VPC endpoints |
| Audit trail per decision | S3 (Object Lock) + versions |

---

## Pattern selection quick table

| Requirement | Pattern(s) |
|-------------|-----------|
| Docs arrive, extract fields | 1, 2, 8, 9 |
| Q&A over documents | 4, 5, 17 |
| Q&A over databases | 6, 7 |
| Actions on behalf of users | 11, 9, 22, 23 |
| Complex multi-domain analysis | 12, 13, 3 |
| Many teams using LLMs | 14, 20, 21 |
| High QPS, tight latency | 16, 10 |
| Bank/government/no internet | 18, 23 |
| SaaS for many customers | 19 |
| Big backlog / nightly jobs | 15 |

---

## Further reading

- AWS Architecture Center: https://aws.amazon.com/architecture/
- Generative AI Lens: https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html
- AWS Prescriptive Guidance (cloud design patterns): https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/introduction.html
- SaaS tenant isolation strategies: https://docs.aws.amazon.com/whitepapers/latest/saas-tenant-isolation-strategies/saas-tenant-isolation-strategies.html
- Amazon Builders' Library: https://aws.amazon.com/builders-library/
