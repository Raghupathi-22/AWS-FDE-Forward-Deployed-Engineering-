# Quadrant Interview – 15/12/2026, 11 AM (4-member panel)

**Self-rating: 8/10.** Topics: healthcare Gen AI, LangGraph multi-agent, MCP, RAG, guardrails, evaluation, scaling, backend/payment design, coding.

> Tip: Answers are written the way you should *say* them: short headline, then reason, then a real example/number. Replace the numbers marked *(adjust)* with your real project figures. Never claim a metric you cannot defend.

---

## 1) Explain the end-to-end healthcare Gen AI architecture

**Say:** "It is a RAG + multi-agent system. The user asks a question through a UI/API. A FastAPI backend authenticates the user, applies input guardrails (PII masking, scope check), and passes the request to a LangGraph orchestrator. Specialised agents retrieve data from a vector DB of clinical/policy documents and from structured sources (patient/claims DB via tools), then a generation agent composes a grounded answer with citations. Output guardrails validate it, and everything is logged and monitored."

Layers:
1. **Ingestion:** documents (guidelines, policies, discharge summaries) → clean → chunk → embed → vector DB + metadata (doc type, date, access level).
2. **Serving API:** FastAPI, auth (JWT), rate limiting, session handling.
3. **Orchestration:** LangGraph state graph with agents/tools.
4. **Retrieval:** hybrid (vector + keyword) → rerank → top-k context.
5. **Generation:** LLM with a strict prompt "answer only from context, cite sources".
6. **Guardrails:** input (PII, prompt injection, off-topic) and output (hallucination check, no diagnosis, disclaimer).
7. **Observability/Eval:** tracing, latency, token cost, golden-set evaluation.

## 2) Earlier workflow, and why move to LangGraph?

**Earlier:** a linear chain (LangChain chain / plain script): query → retrieve → LLM → answer. One path, no branching, no retries, no shared state.

**Problems:** could not route by intent, could not loop (re-retrieve if context was weak), hard to add human-in-the-loop, hard to debug which step failed.

**LangGraph gives:** explicit **state**, **conditional edges** (routing), **loops/retries**, **parallel branches**, checkpointing (resume/persist), and per-node observability. "Chains are DAGs without memory of control flow; LangGraph is a stateful graph where the control flow is part of the design."

## 3) How many agents did you create?

**Six agents** *(adjust to your real list)*. Example split:
1. **Router/Intent agent** – classifies the query (clinical info, claims, appointment, general).
2. **Retrieval agent** – hybrid search over the vector DB.
3. **Patient/Claims data agent** – calls structured APIs/DB (via tools/MCP).
4. **Summarisation/Reasoning agent** – merges evidence.
5. **Compliance/Safety agent** – PII, medical-advice policy checks.
6. **Response agent** – formats final answer with citations.

## 4) Do all six execute sequentially?

**No.** Router runs first, then only the relevant agents run (conditional edges). Retrieval and the structured-data agent are **independent, so they run in parallel** (fan-out/fan-in in LangGraph). Summarisation → compliance → response are dependent, so they are sequential. "Sequential where there is data dependency, parallel where there is none."

## 5) Why is sequential latency high? What was it?

Each agent is typically an LLM call (1–4 s) plus tool/DB calls. Latencies **add up**: 6 sequential steps ≈ 12–20 s. *(Adjust: e.g., Phase 1 ≈ 15–18 s end to end.)*

Reduction done:
- Parallelise independent agents → ~8–10 s *(adjust)*.
- Replace LLM calls with rules/small models for routing and compliance.
- Smaller/faster model for simple steps; large model only for final answer.
- Cache embeddings and frequent answers; stream the final response (perceived latency).
- Limit top-k, trim context, reduce tokens.

## 6) Explain a user query through the multi-agent workflow

Example: *"What is the pre-authorisation requirement for an MRI under my plan, and is my claim approved?"*
1. API validates user + input guardrail (mask PII, check injection).
2. **Router** → intent = policy + claim status.
3. In parallel: **Retrieval agent** fetches policy chunks; **Claims agent** calls claim-status tool for that member.
4. **Reasoning agent** merges: policy says pre-auth needed above ₹X; claim #123 is "pending documents".
5. **Compliance agent** checks: no PHI leakage of others, no medical advice, citations present.
6. **Response agent** returns answer with sources, streamed to the UI.
7. Trace + latency + feedback logged.

## 7) Why extend Phase 2 with an MCP server?

Phase 1 had tools hard-coded inside the app. As tools grew (claims DB, EHR, scheduling, document store), that became tightly coupled and unreusable. **MCP (Model Context Protocol)** standardises how an LLM app discovers and calls tools/resources/prompts.
Benefits: one tool server reused by many agents/apps, tool teams deploy independently, central auth/audit/permissions, swap models/frameworks without rewriting tools, easier governance in healthcare.

## 8) What is function calling? How is it different from MCP?

- **Function calling:** a model capability. You pass function schemas; the model returns a structured call (name + JSON args); *your code* executes it. The tool definitions live inside your app.
- **MCP:** a **protocol/architecture** (client–server). A server exposes tools, resources, prompts; any MCP client discovers them dynamically and calls them over a standard transport.

"Function calling is *how the model asks* for a tool; MCP is *how tools are packaged, discovered and served*, and MCP clients typically use function calling underneath." Analogy: function calling = a phone call; MCP = the standard phone network/directory.

## 9) Are input and output guardrails implemented?

**Yes.**
- **Input:** PII/PHI detection & masking, prompt-injection/jailbreak detection, topic scope (healthcare only), length limits, authz checks.
- **Output:** grounding check (answer supported by retrieved context), no diagnosis/prescription, toxicity filter, PII leakage scan, mandatory disclaimer, schema validation, fallback "I don't know, please consult a clinician."
Tools: rules/regex + Presidio-type PII, Bedrock Guardrails / NeMo Guardrails / custom LLM-judge *(say what you actually used)*.

## 10) Vector database and embedding model?

State what you used *(adjust)*; sample: **FAISS/Chroma/Pinecone/OpenSearch/pgvector** + embeddings such as **OpenAI text-embedding-3 / Titan Embeddings / BGE**. Justify: cost, dimension (e.g., 1536), latency, metadata filtering, deployment constraints (data residency in healthcare). Mention same model for indexing and querying.

## 11) Chunking strategy

Recursive character/token splitting by structure (headings → paragraphs → sentences), **300–500 tokens with 10–20% overlap** *(adjust)*, metadata attached (source, section, page, date). Tables and clinical codes kept intact. Tuned by retrieval metrics, not guesswork.

## 12) Semantic chunking versus hybrid chunking

- **Semantic chunking:** split where embedding similarity between sentences drops → topically coherent chunks. Better context, costlier, variable size.
- **Hybrid chunking:** combine structural rules (headings, size limits) with semantic boundaries (and often keyword + vector retrieval). Predictable size + coherent meaning.
Use semantic for unstructured narrative notes; hybrid for structured policy/guideline docs.

## 13) Golden dataset? Evaluation metrics?

**Yes**: ~100–200 curated Q&A pairs with reference answers and source chunks, reviewed by domain experts, covering easy/hard/edge/adversarial cases. *(adjust size)*
- **Retrieval:** Recall@k, Precision@k, MRR, nDCG, hit rate.
- **Generation:** faithfulness/groundedness, answer relevance, context precision/recall (RAGAS), correctness vs reference, hallucination rate.
- **System:** latency P50/P95, cost per query, guardrail block rate, user feedback.
Run in CI on every prompt/model/chunking change (regression gate).

## 14) Retrieval or generation – which is more important?

**Retrieval first.** "Garbage context in → confident garbage out." A strong LLM cannot answer from missing evidence, but a decent LLM can answer well from excellent context. Evaluate retrieval separately; fix it first (chunking, hybrid search, reranking). Generation matters for faithfulness and tone, so both are needed, but retrieval is the bottleneck in most failures.

## 15) What if the LLM itself is weak?

- Better prompts, few-shot examples, structured output.
- Switch/upgrade model or use a router (big model for hard queries).
- Improve context quality; add reranker, shorter focused context.
- Break the task into smaller steps (agents).
- Fine-tune on domain data if prompting plateaus.
- Add verification (LLM-judge, rules), and fallback to human.

## 16) What is fine-tuning?

Continuing training of a pretrained model on a task/domain dataset to change its **behaviour/style/format** (not primarily to add fresh knowledge). Types: full fine-tuning, **PEFT/LoRA/QLoRA** (cheap), instruction tuning, RLHF/DPO. Order of preference: prompting → RAG → fine-tuning. Use when you need consistent format/terminology, smaller cheaper model, or lower latency. Knowledge that changes often belongs in RAG.

## 17) How do you debug hallucinations?

1. Reproduce with the trace (query, retrieved chunks, prompt, output).
2. **Was the answer in the retrieved context?** If no → retrieval problem (chunking, embeddings, top-k, filters, query rewriting).
3. If yes but ignored → generation problem (prompt, too much context, temperature, model).
4. Fixes: stricter "answer only from context" prompt, lower temperature, citations required, reranker, faithfulness check, "I don't know" fallback.
5. Add the case to the golden dataset to prevent regression.

## 18) Multithreading versus multiprocessing – real-world example

- **Multithreading:** many threads in one process; good for **I/O-bound** work (API calls, DB, LLM calls) – Python's GIL limits CPU parallelism. *Example:* calling retrieval API, claims API and LLM concurrently for one request.
- **Multiprocessing:** separate processes, own memory/GIL; good for **CPU-bound** work. *Example:* batch PDF parsing, chunking and embedding thousands of documents across cores.
- (For high-concurrency I/O, `asyncio` is lighter than threads.)

## 19) Concurrency without Redis?

- Async FastAPI (`async/await`) with multiple Uvicorn/Gunicorn workers behind a load balancer.
- DB-level control: transactions, row locks (`SELECT … FOR UPDATE`), optimistic locking (version column), unique constraints/idempotency keys.
- Connection pooling, bounded semaphores for LLM calls, queue (SQS/RabbitMQ/Celery with DB broker) for heavy jobs.
- In-process caches (`lru_cache`/TTL cache) for hot data; rate limiting at API gateway.

## 20) Sessions with low latency without Redis?

- **Stateless JWT** carrying minimal session info (no lookup).
- Session/conversation history in a fast DB (DynamoDB / Postgres indexed by session_id) with only the last N turns loaded.
- In-memory per-worker cache with TTL + sticky sessions at the load balancer (fallback to DB on a miss).
- Summarise old history to keep prompts small. Trade-off: Redis is simpler at scale, but these are fine for 100–200 users/day.

## 21) How many users per day?

Be honest: "Around **100–200 daily users** *(adjust)*, peak concurrency roughly 10–20 simultaneous requests, mostly business hours." Then pivot to how you'd scale (Q22).

## 22) Scaling from 100–200 to 10,000 users/day

10,000/day is still modest (~0.1–1 request/sec average, peaks maybe 20–50 rps), so:
- **Compute:** containerise; autoscale (ECS/EKS/Lambda) behind a load balancer; stateless services.
- **LLM:** manage rate limits/quotas, provisioned throughput, retries with backoff, model routing, streaming.
- **Latency/cost:** semantic and response caching, parallel agents, smaller models for simple steps.
- **Data:** managed vector DB (OpenSearch/Pinecone) with replicas; read replicas, indexes, connection pooling for SQL.
- **Async:** queues for ingestion and long tasks.
- **Introduce Redis** for sessions/cache/rate limiting at this point.
- **Observability:** dashboards, alarms, load testing (Locust/k6) to validate before launch.

## 23) Which cloud?

State your real one *(adjust)*: e.g., **AWS** – Bedrock/EC2/ECS/Lambda, S3, RDS/DynamoDB, OpenSearch, CloudWatch, IAM, VPC private endpoints, KMS encryption (HIPAA-style controls). If Azure: Azure OpenAI, AKS, AI Search, Key Vault.

## 24) Challenging production incident and recovery

Use STAR. Template example:
- **Situation:** after a release, response times jumped and some users got 500s.
- **Task:** restore service fast, find root cause.
- **Action:** checked dashboards/logs → saw LLM rate-limit (429) errors and DB connection pool exhaustion; **rolled back**, added retries with exponential backoff, concurrency limit, pool tuning, and an alert.
- **Result:** service stable in ~X minutes; added load test + runbook + post-mortem (blameless).
Lesson: monitoring, gradual rollout/canary, rollback plan.

## 25) How do you resolve HTTP 400 and 500 errors?

- **400 (client error):** bad payload/validation. Check request body, schema (Pydantic), headers, auth, content type. Fix: clearer validation messages, input sanitisation, API contract docs. (401/403/404/422/429 are related client-side codes.)
- **500 (server error):** unhandled exception. Use correlation ID → logs/stack trace → reproduce → fix root cause (null data, DB down, timeout, dependency failure). Add try/except with proper handling, retries/circuit breaker for downstreams, alerting on 5xx rate, return 502/503/504 where accurate.

## 26) API is slow – how to optimise, especially the database?

1. **Measure first:** tracing/APM, find the slow layer (network, app, DB, LLM).
2. **DB:** `EXPLAIN ANALYZE`; add proper indexes; avoid `SELECT *` and N+1 queries; pagination; fix joins; batch queries; connection pooling; read replicas; denormalise or materialised views for heavy reads; archive old data.
3. **App:** async I/O, caching, parallel calls, smaller payloads/compression.
4. **Infra:** scale out, CDN, closer region.
5. Re-measure against P95 target.

## 27) Which indexing type do you prefer?

"Depends on the query pattern."
- **B-Tree:** default; equality, range, sorting.
- **Hash:** equality only.
- **Composite:** multi-column filters (mind column order, leftmost prefix).
- **Covering index:** avoids table lookup.
- **Partial index:** index only a subset (e.g., `status='ACTIVE'`).
- **GIN/full-text:** JSON, arrays, text search.
- **Vector indexes (HNSW/IVF):** similarity search.
My default: **B-Tree composite index based on the WHERE + ORDER BY columns**, verified with EXPLAIN; avoid over-indexing since it slows writes.

## 28) Issuing vouchers and applying them to the next payment

Design:
- Tables: `vouchers(id, code, user_id, amount/percent, expiry, status[ISSUED/RESERVED/REDEEMED/EXPIRED], created_at)`, `voucher_redemptions(voucher_id, payment_id)`.
- **Issue:** on a trigger (refund, cancellation, promo), generate a unique code, store it, notify the user.
- **Apply:** at checkout, validate (owner, not expired, unused, min-amount), compute discounted amount, **reserve** the voucher inside the payment transaction, mark **REDEEMED** only when payment succeeds; release on failure.
- **Safety:** row lock / unique constraint on redemption, idempotency key, so one voucher cannot be used twice by concurrent requests. Audit log.

## 29) Payment succeeds but user loses internet – confirm or cancel the ticket?

**Confirm.** Money is the source of truth: if the payment succeeded, the ticket must be issued.
- Server side: the payment gateway **webhook** (server-to-server) confirms payment → the backend marks the booking CONFIRMED independent of the client.
- **Idempotency key** per booking so retries never double-charge or double-book.
- Booking has states: PENDING → PAID → CONFIRMED; seats held with a **TTL** during payment.
- User reopens the app → fetch booking status by order ID → sees the ticket; also send email/SMS confirmation.
- **Reconciliation job** periodically compares gateway records with bookings: if paid but not confirmed → confirm; if the seat is gone → **auto-refund**.
- Cancel/refund only if the gateway reports failure or the inventory cannot be honoured.

## 30) Python: chunk size 4, overlap 2

```python
def chunk_text(text, size=4, overlap=2):
    if not 0 <= overlap < size:
        raise ValueError("Invalid chunk settings")
    chunks = []
    step = size - overlap
    for i in range(0, len(text), step):
        chunks.append(text[i:i + size])
        if i + size >= len(text):   # last window reached the end
            break
    return chunks

print(chunk_text("ABCDEFGHIJ"))
# ['ABCD', 'CDEF', 'EFGH', 'GHIJ']
```

**Explain:** step = size − overlap = 2, so each window starts 2 characters after the previous one and shares 2 characters with it. The `break` prevents a trailing chunk that is only a duplicate of the tail. Validation ensures overlap < size (otherwise an infinite/zero step). Time O(n). Edge cases: empty string → `[]`; text shorter than size → one chunk. For RAG, the same idea is applied to tokens/sentences rather than characters.

---

## Quick revision checklist
- Always: headline → why → example → trade-off.
- Know your real numbers: users/day, latency before/after, #agents, vector DB, embedding model, cloud, golden-set size.
- Weak spots from the interview to improve: concurrency without Redis, scaling story, payment/idempotency design, incident STAR story.
