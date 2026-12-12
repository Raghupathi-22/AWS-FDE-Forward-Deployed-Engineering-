# Module 6.3 — Decision Frameworks and Trade-offs

> Phase 6 · Real-World Experience | Est. time: 7 hours

---

## Why this matters

Senior FDEs are valued for **judgement**: choosing the right approach quickly, explaining why, and knowing when to change. Customers ask "Should we fine-tune?", "Do we need an agent?", "OpenSearch or Postgres?" in every engagement. Interviewers ask the same questions to test whether you think in trade-offs or in buzzwords.

This module gives you **decision trees and rationale tables** for the most common decisions. They are starting points, not laws. Services and prices change — always validate with current docs and a quick spike — but the reasoning patterns stay stable.

---

## Learning objectives

1. Use structured decision trees for model choice, RAG vs fine-tuning, compute, vector store, managed vs custom RAG, build vs buy, and agent vs workflow.
2. Explain each decision with rationale tied to requirements (quality, latency, cost, ops, security).
3. Identify the evidence (spikes, evals) needed to confirm a decision.
4. Record decisions as ADRs (Module 4.3).

---

## General principles

1. **Start from requirements and constraints**, not technology preferences.
2. **Prefer the simplest option that meets the requirements.** Complexity has ongoing cost.
3. **Prefer what the customer can operate.** Their team's skills matter more than yours.
4. **Reversible decisions → decide fast; irreversible → spike and review.**
5. **Measure.** "Better" means better on an eval or a load test, not in a blog post.

---

## Decision 1 — Which model?

### Decision tree

```
START: What is the task?
│
├─ Simple classification / routing / extraction of a few fields / short summaries?
│     └─▶ Try SMALL & FAST model first (Haiku-class, Nova Micro/Lite, small Llama/Mistral)
│          └─ Evals meet target? ── yes ─▶ DONE (cheapest, fastest)
│                                  └ no ──▶ try MID model
│
├─ Complex reasoning, long documents, multi-step tool use, code/SQL generation, nuanced writing?
│     └─▶ Start with CAPABLE model (Sonnet-class or similar frontier model on Bedrock)
│          └─ Then try smaller model on the same eval → use smaller where it passes
│
├─ Images / scanned docs / charts as input?
│     └─▶ Multimodal model (check image input support) or OCR (Textract) + text model
│
├─ Embeddings?
│     └─▶ Titan Text Embeddings V2 / Cohere Embed (multilingual needs → check language support)
│
└─ Constraints filter (apply to ALL branches):
      • Region availability & data residency (in-region model? cross-region inference allowed?)
      • Customer's approved-model list (AI governance)
      • Context window ≥ needed input
      • Latency budget (TTFT, tokens/sec)
      • Cost per request at expected volume
      • Features needed: tool use, structured output, prompt caching, batch inference, guardrails
```

### Rationale table

| Factor | Small/fast model | Capable/large model |
|--------|------------------|---------------------|
| Cost per token | Low | Higher (often several× to 10×+) |
| Latency | Low | Higher |
| Reasoning, instruction following on complex prompts | Adequate for simple | Strong |
| Tool-use reliability (many tools, multi-step) | Weaker | Stronger |
| Best use | Routing, classification, simple extraction, rewrite, high volume | Orchestration, complex extraction, SQL, synthesis |

### Patterns

- **Cascade:** small model first; if low confidence or validation fails → large model.
- **Router:** classify intent with small model → choose model/flow per intent.
- **Split by task:** different models for different steps of a pipeline (common in production).
- **Pin versions** and plan for model lifecycle/EOL (Incident 9 in Module 6.2).

**Evidence needed:** same eval set run on 2–3 candidate models; table of quality, p95 latency, cost per 1,000 requests.

---

## Decision 2 — RAG vs fine-tuning vs prompting

### Decision tree

```
What is missing from the model's output?
│
├─ KNOWLEDGE (facts it doesn't know: company docs, recent data, private info)
│     └─▶ RAG (or tools/APIs for structured, fast-changing facts)
│          Why: updatable instantly, citations, access control, no training
│
├─ BEHAVIOUR / FORMAT / STYLE (tone, output structure, domain jargon usage, task skill)
│     ├─ Can prompting + few-shot examples + structured output fix it?  ── yes ─▶ PROMPT
│     └─ no (after real effort, measured) and you have ≥ hundreds-thousands of high-quality
│        labelled examples, and the task is stable
│          └─▶ FINE-TUNE (or model distillation to make a smaller model good at the task)
│
├─ COST / LATENCY at very high volume for a narrow task?
│     └─▶ Distillation / fine-tune a smaller model to match large-model quality on that task
│
└─ BOTH knowledge and behaviour?
      └─▶ RAG + prompting first; fine-tune later only if evals show a behaviour gap
```

### Comparison table

| Dimension | Prompting | RAG | Fine-tuning |
|-----------|-----------|-----|-------------|
| Adds new knowledge | No | **Yes** | Poorly (and goes stale) |
| Changes behaviour/style | Somewhat | No | **Yes** |
| Time to first result | Hours | Days | Weeks |
| Data needed | A few examples | Documents | Hundreds–thousands of labelled pairs |
| Update when facts change | N/A | Re-ingest docs (minutes–hours) | Retrain |
| Citations / traceability | No | **Yes** | No |
| Access control per user | No | **Yes** (metadata filters) | No (knowledge baked in) |
| Ongoing cost | Tokens | Tokens + vector store | Training + often provisioned/custom model hosting costs |
| Risk | Low | Medium (retrieval quality) | Higher (data quality, overfitting, ops) |

### Common customer misconception

> Customer: "We want to fine-tune the model on our 10,000 policy documents so it knows our policies."
>
> FDE: "Fine-tuning teaches *how* to respond more than *what* is true, and the knowledge goes stale when policies change. You also lose citations and per-user access control. RAG fits this goal better. If after RAG we see the model's *style or format* doesn't fit, we can consider fine-tuning on examples of ideal answers."

---

## Decision 3 — Lambda vs ECS Fargate (vs EKS, vs AgentCore Runtime)

### Decision tree

```
Is it a long-running process (> 15 min) or needs persistent connections (WebSockets server,
streaming for long sessions), large memory/GPU, or custom runtime constraints?
│
├─ yes ─▶ Container: ECS Fargate (default) / EKS (if customer standardised on Kubernetes)
│          / AgentCore Runtime (for agent workloads needing session isolation, long sessions)
│
└─ no ─▶ Traffic pattern?
          ├─ Spiky, event-driven, low-to-medium volume, short tasks ─▶ LAMBDA
          ├─ Steady high throughput (always busy) ─▶ ECS Fargate (often cheaper at steady load)
          └─ Streaming HTTP responses for chat?
                ├─ Lambda response streaming (function URL) works for many cases
                └─ ECS/ALB is simpler for long SSE streams + many concurrent sessions
Also check: team skills, existing platform (customer runs EKS?), cold start tolerance,
VPC requirements, package size (Lambda zip 250 MB unzipped; container images up to 10 GB).
```

### Rationale table

| Factor | Lambda | ECS Fargate | EKS | AgentCore Runtime |
|--------|--------|-------------|-----|-------------------|
| Ops effort | Lowest | Low–medium | High | Low (managed for agents) |
| Max duration | 15 min | Unlimited | Unlimited | Long sessions (check current limits) |
| Scale to zero | Yes | No (min tasks) unless you scale to 0 manually | No | Yes (consumption-based) |
| Cold start | Yes (ms–s) | No (warm tasks) | No | Session start |
| Cost at steady high load | Higher | Lower | Lowest at scale with good utilisation | Consumption-based |
| Best for | Event handlers, APIs with spiky traffic, glue | APIs, streaming chat, workers, MCP servers | Orgs standardised on K8s | Hosting agents (any framework) with identity/memory/observability integration |

**FDE rule of thumb:** Pipelines & glue → Lambda + Step Functions. User-facing chat API with streaming → ECS Fargate (or Lambda streaming if traffic is spiky/small). Agents → evaluate AgentCore Runtime vs ECS based on needs and customer approval of the service.

---

## Decision 4 — Vector store: OpenSearch vs pgvector vs others

### Decision tree

```
Does the customer already operate Aurora/RDS PostgreSQL well and corpus < ~ few million vectors?
│   └─ yes ─▶ pgvector (Aurora PostgreSQL) — reuse skills, SQL joins with metadata, lower fixed cost
│
Need strong hybrid search (BM25 + vector), complex filters, aggregations, large scale, search features?
│   └─ yes ─▶ Amazon OpenSearch (Serverless for low ops; managed domains for tuning/cost control)
│
Very large corpus, low query rate, cost-sensitive storage?
│   └─ consider Amazon S3 Vectors (check feature support / integration with Bedrock KB)
│
Existing search platform / vendor (e.g., MongoDB Atlas, Pinecone, Redis) mandated?
│   └─ use it if Bedrock KB / your framework supports it and security approves
│
Tiny corpus (< ~10k chunks), prototype?
    └─ in-memory (FAISS) or whatever is simplest — but plan the production store early
```

### Rationale table

| Factor | OpenSearch Serverless | OpenSearch managed domain | Aurora PostgreSQL pgvector | S3 Vectors |
|--------|----------------------|---------------------------|----------------------------|------------|
| Hybrid lexical + vector | **Strong** | **Strong** | Possible (tsvector + vector, more manual) | Vector only |
| Metadata filtering | Strong | Strong | Strong (SQL) | Basic (check docs) |
| Ops | Low | Medium (sizing, upgrades) | Low–medium (customer DBAs) | Lowest |
| Fixed/idle cost | Minimum OCUs (not zero) | Instance hours | ACU/instance hours (Sv2 can scale low) | Pay per storage/query |
| Scale | High | High | Medium–high | Very high storage |
| Team familiarity in enterprises | Medium | Medium | **High** (SQL) | New |
| Bedrock KB support | Yes | Yes | Yes | Yes (check current) |

**Typical FDE choice:** Prototype/learning → pgvector or S3 Vectors for cost. Product/e-commerce search, legal search with exact terms → OpenSearch hybrid. Enterprise with strong Postgres skills and moderate corpus → pgvector.

---

## Decision 5 — Bedrock Knowledge Bases vs custom RAG pipeline

### Decision tree

```
Do default/managed options cover your needs?
 • Sources supported (S3, web crawler, Confluence, SharePoint, Salesforce...)?
 • Chunking options sufficient (fixed, hierarchical, semantic, custom via Lambda)?
 • Parsing sufficient (default, foundation-model/advanced parsing, BDA)?
 • Metadata filtering sufficient for access control?
 • Retrieval features (hybrid where supported, reranking) sufficient?
│
├─ yes ─▶ BEDROCK KB — faster to build, less code to own, managed sync
│
└─ no, because of:
     • Exotic sources / complex ACL sync / real-time CDC updates
     • Need custom retrieval logic (multi-index fusion, graph traversal, query planning)
     • Need full control of embeddings pipeline (custom models, multi-vector)
     • Need retrieval latency/cost tuning beyond KB options
   └─▶ CUSTOM pipeline (Step Functions/Glue ingestion + your vector store + your retrieval API)
       Hybrid option: KB for ingestion + custom retrieval/reranking on top of Retrieve results
```

| Factor | Bedrock KB | Custom |
|--------|-----------|--------|
| Time to value | **Days** | Weeks |
| Code to maintain | Little | Much |
| Flexibility | Medium (growing) | **Full** |
| Customer ops burden | Low | Medium–high |
| Lock-in | Bedrock-native APIs | Your code (portable) |
| Debuggability | Retrieve API, ingestion job stats | Full visibility |

**FDE rule:** Start with KB unless a known requirement rules it out. Prove the gap with evals before going custom.

---

## Decision 6 — Build vs buy

### Decision tree

```
Is there a managed AWS or SaaS product that solves ≥ 80% of the need?
(e.g., Amazon Q Business for internal enterprise Q&A, Amazon Q in QuickSight for BI Q&A,
 Amazon Connect contact-centre AI features, Bedrock Data Automation for document extraction,
 vendor products already licensed by the customer)
│
├─ yes ─▶ Are the missing 20% critical (deep integration, custom UX, custom governance,
│          special accuracy needs, cost at scale)?
│           ├─ no ─▶ BUY / CONFIGURE (fastest value; FDE helps integrate & measure)
│           └─ yes ─▶ Can the product be extended (APIs, plugins, custom connectors)?
│                       ├─ yes ─▶ BUY + EXTEND
│                       └─ no ─▶ BUILD (on Bedrock), justify with requirements
│
└─ no ─▶ Is this a differentiating capability for the customer's business?
           ├─ yes ─▶ BUILD (they need control)
           └─ no ─▶ Wait/buy later, or minimal build
```

| Factor | Buy/configure | Build |
|--------|--------------|-------|
| Time to value | Fast | Slower |
| Fit to unique needs | Partial | Full |
| Ownership burden | Vendor | Customer team |
| Cost model | Per-user/subscription | Usage + engineering time |
| Differentiation | Low | High |

**FDE integrity point:** Recommending "buy" when it's right builds long-term trust — even if it means less building for you.

---

## Decision 7 — Agent vs workflow

### Definitions

- **Workflow:** the developer defines the steps and order (code, Step Functions, LangGraph fixed graph). LLMs may be used inside steps.
- **Agent:** the LLM decides which steps/tools to use and in what order, in a loop, until done.

### Decision tree

```
Can you write down the steps in advance for ≥ 90% of cases?
│
├─ yes ─▶ WORKFLOW (deterministic orchestration + LLM in specific steps)
│          Benefits: predictable, testable, cheaper, easier compliance
│
└─ no — inputs vary widely, the path depends on intermediate results, many possible tools,
        conversational multi-intent interaction?
     └─▶ AGENT, with guardrails:
          • limited tool set per agent; least-privilege tools; side effects need checks/approval
          • max steps/tokens/time budgets
          • evals of trajectories (tool calls), not just final answers
          └─ Multiple distinct domains/expertise? ─▶ consider MULTI-AGENT (orchestrator +
             specialists) — only if single agent with good tools is measurably worse
```

| Factor | Workflow | Single agent | Multi-agent |
|--------|----------|--------------|-------------|
| Predictability | **High** | Medium | Lower |
| Flexibility | Low | High | Highest |
| Cost/latency | Lowest | Medium | Highest |
| Debugging | Easy | Medium (traces needed) | Hard |
| Compliance/audit | Easiest | Needs logging | Needs strong tracing |
| Good for | Document pipelines, ETL+LLM, approval flows | Support chat, research assistants, ops copilots | Complex domain tasks with separable expertise |

**Hybrid is common:** a workflow (Step Functions) whose one step runs an agent; or an agent whose tool is a workflow (e.g., "start refund process").

---

## Decision 8 (bonus) — Synchronous vs asynchronous

| Use synchronous (request/response) when | Use asynchronous (queue/workflow + notify) when |
|-----------------------------------------|-----------------------------------------------|
| User waits and result in < ~10–30 s | Processing > 30 s (documents, reports, batch) |
| Simple chain | Many steps, retries, human approval |
| Low volume spikes | Bursty volume needing smoothing to quotas |

Pattern: API returns `202 Accepted` + job ID → Step Functions → notify via WebSocket/email/poll.

---

## Decision 9 (bonus) — Guardrails: where to enforce what

| Risk | Best enforcement point |
|------|------------------------|
| Unauthorised data access | **Before retrieval / in tools** (identity-based filters, IAM) |
| Harmful/off-topic content | Bedrock Guardrails (input + output) |
| PII leakage | Guardrails sensitive-info filters + don't retrieve what isn't needed + log masking |
| Wrong actions (refunds, emails) | **Tool code** (limits, allow-lists) + human approval |
| Hallucination | Grounding (RAG with citations), contextual grounding check, validation code, "I don't know" path |
| Prompt injection | Least-privilege tools, content delimiting, prompt-attack filters, output validation |

---

## Real-world scenario: one engagement, many decisions

**Customer:** Logistics company wants "AI for shipment exception handling" — when a shipment is delayed/damaged, ops agents read carrier messages, check contracts (SLA penalties), and email customers.

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Agent vs workflow | **Workflow** with LLM steps | Steps known: classify exception → fetch shipment → find SLA clause → draft email → human approves |
| Model | Small model for classification; capable model for drafting with contract reasoning | Evals: small model 97% on classification; drafting needed nuance |
| RAG vs fine-tune | RAG over contracts (per-customer metadata filter) | Knowledge, changes, needs citations |
| KB vs custom | Bedrock KB with metadata `customer_id` | Standard sources, filters sufficient |
| Vector store | Aurora pgvector | Customer runs Aurora; 300k chunks |
| Compute | Step Functions + Lambda | Event-driven, spiky |
| Build vs buy | Build | No product integrated their TMS + contracts + email approval |
| Sync vs async | Async with approval inbox | Human approval step |

---

## Templates

### Decision record (short form)

```markdown
## Decision: <title>
- Options: A, B, C
- Requirements that matter: <latency, cost, ops, security...>
- Evidence: <eval results, spike results, pricing calc>
- Choice: B
- Why not A/C: ...
- Revisit when: <trigger, e.g., corpus > 5M chunks, cost > $X/month>
```

---

## Common mistakes

| Mistake | Better |
|---------|--------|
| "Fine-tune so it knows our documents" | RAG for knowledge |
| Biggest model everywhere | Smallest model that passes evals per task |
| Agent for a fixed process | Workflow; agent only where flexibility is needed |
| Multi-agent because it's trendy | Prove single agent is insufficient first |
| Choosing vector DB by benchmark blog | Choose by ops fit, filters, hybrid needs, cost at your scale |
| Custom RAG on day 1 | Start managed; go custom on evidence |
| Never revisiting decisions | "Revisit when" triggers in ADRs |

---

## Exercises

**Exercise 1.** A pharma company wants a system that answers questions over 200,000 research PDFs, with exact chemical names and IDs (e.g., "CMP-44821"). Choose vector store and retrieval approach.

<details>
<summary>Answer</summary>

OpenSearch (Serverless or managed) with **hybrid search** — exact identifiers need lexical matching; semantic for descriptive questions. Metadata filters for project/access. Consider custom chunking for chemistry tables. Bedrock KB with OpenSearch is a good start; evaluate hybrid vs vector-only on an eval set containing ID-based questions.
</details>

**Exercise 2.** A bank wants the assistant to "write like our brand voice". They have 3,000 approved past customer letters. RAG, prompt, or fine-tune?

<details>
<summary>Answer</summary>

Start with prompting: brand voice guidelines + 5–10 retrieved similar approved letters as few-shot examples (RAG for examples). Measure with a rubric judged by the brand team. If quality is still short and volume is high, fine-tune/distil on the 3,000 letters (behaviour/style is what fine-tuning is good at), keeping facts from tools/RAG.
</details>

**Exercise 3.** Classify as workflow or agent: (a) invoice extraction pipeline, (b) IT helpdesk chat that can reset passwords, check device status, search KB, open tickets, (c) monthly report generation from 5 fixed data sources, (d) research assistant for analysts exploring market questions.

<details>
<summary>Answer</summary>

(a) Workflow. (b) Agent (multi-intent conversation, variable paths) with tool limits and approvals for password resets. (c) Workflow. (d) Agent (open-ended exploration), possibly multi-step research agent with budgets.
</details>

**Exercise 4.** Customer: "We already pay for Amazon Q Business. Should we build our own RAG on Bedrock?" What do you ask and recommend?

<details>
<summary>Answer</summary>

Ask: which use cases, which data sources and permissions, required UX/integration (inside their app vs standalone), customisation needs, scale and cost. Recommend: use Q Business for general internal Q&A where its connectors and ACL handling fit; build on Bedrock for use cases needing deep app integration, custom workflows/tools, or specific control over retrieval/prompting. Pilot both on the same eval set if unclear.
</details>

---

## Interview questions

**Q1. When would you fine-tune instead of using RAG?**

<details>
<summary>Model answer</summary>

"When the gap is behaviour, not knowledge — a consistent format, style, or task skill that prompting with examples can't reach — and I have enough high-quality labelled examples and a stable task. Or for cost/latency: distilling a large model's behaviour into a smaller one for a high-volume narrow task. For knowledge that changes or needs citations and access control, RAG. Often both: RAG for facts, fine-tuned model for format."
</details>

**Q2. How do you pick a model for a new use case?**

<details>
<summary>Model answer</summary>

"Filter by constraints — region and residency, customer's approved list, context size, features like tool use. Build a small eval set, run 2–3 candidates from small to capable, and compare quality, p95 latency and cost per request at expected volume. Pick the smallest that meets the bar, often different models for different steps, and pin the version."
</details>

**Q3. Agent or workflow — how do you decide?**

<details>
<summary>Model answer</summary>

"If I can write down the steps for most cases, a workflow — it's cheaper, predictable, and easier to audit. I use agents when paths depend on intermediate results or user intent varies a lot, and then I constrain them: few tools, least privilege, budgets, approvals for side effects, and trajectory evals. Multi-agent only if a single agent with good tools measurably underperforms."
</details>

**Q4. OpenSearch or pgvector?**

<details>
<summary>Model answer</summary>

"Depends on hybrid search needs, scale, and who operates it. If exact terms matter — product codes, legal citations — OpenSearch's hybrid search is strong. If the corpus is moderate and the customer runs Postgres well, pgvector reuses skills and SQL filtering with lower fixed cost. I'd validate with an eval on their queries and a cost estimate."
</details>

---

## Further reading

- Bedrock model selection & evaluation: https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation.html
- Bedrock custom models (fine-tuning, distillation): https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html
- Bedrock KB supported vector stores: https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-setup.html
- OpenSearch vector search: https://docs.aws.amazon.com/opensearch-service/latest/developerguide/knn.html
- Aurora PostgreSQL pgvector: https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/AuroraPostgreSQL.VectorDB.html
- Amazon Q Business: https://docs.aws.amazon.com/amazonq/latest/qbusiness-ug/what-is.html
