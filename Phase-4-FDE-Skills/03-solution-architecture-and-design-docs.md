# Module 4.3 — Solution Architecture and Design Docs

> Phase 4 · FDE Skills | Est. time: 8 hours

---

## Why this matters

An FDE is trusted to make architecture decisions inside a customer's environment. Those decisions affect security, cost and the customer team's ability to run the system for years. You must be able to:

- design a solution that fits real constraints (not the "ideal" architecture from a blog),
- explain the trade-offs clearly, and
- **write it down** so that a CISO, a platform engineer and a business owner can all review it.

At Amazon, important decisions are made through written narratives (the "6-pager"), not slide decks. Writing forces clear thinking. Many FDE teams use the same style with customers. A good design doc can save weeks of meetings and prevent expensive mistakes.

---

## Learning objectives

After this module you will be able to:

1. Follow a repeatable process to design a GenAI solution on AWS.
2. Perform trade-off analysis with a decision matrix.
3. Write an Amazon-style design doc (narrative, not bullet slides).
4. Write Architecture Decision Records (ADRs).
5. Draw clear architecture diagrams (context, container, data-flow levels).
6. Review a design doc critically, like a senior engineer.

---

## Part 1 — Basics: How to design a solution

### 1.1 The design process

```
 1. Requirements      2. Constraints       3. Options          4. Decide           5. Document
 ────────────────     ───────────────      ──────────────      ──────────────      ─────────────
 Functional:          Region, residency    2-3 realistic       Decision matrix     Design doc
  what it does        Security (SCPs,      architectures       Prototype risky     ADRs
 Non-functional:       VPC, KMS)           per key decision    parts (spikes)      Diagrams
  latency, scale,     Team skills          Use known patterns  Choose; note        Review with
  availability,       Budget               (Phase 3, 6.3)      reversibility       customer
  cost, security      Existing systems
```

### 1.2 Functional vs non-functional requirements

| Type | Example (claims assistant) |
|------|---------------------------|
| Functional | Adjuster uploads claim docs; system extracts 10 fields; summarises; answers questions with citations |
| Performance | Q&A p95 ≤ 8 s; summary ≤ 60 s for 30 pages |
| Scale | 2,000 claims/day, peak 400/hour; 300 concurrent users |
| Availability | 99.5% during business hours (09:00–21:00 IST) |
| Security | Data stays in ap-south-1; KMS CMK; no internet egress; SSO; audit logs 1 year |
| Cost | ≤ ₹15 per claim all-in |
| Operability | Customer platform team (Terraform/CDK skills) runs it; alarms to PagerDuty/Opsgenie |
| Compliance | IRDAI guidelines; DPDP Act — PII minimisation |

### 1.3 Non-functional requirements drive architecture

Most architecture choices are driven by non-functional requirements (NFRs), not features:

| NFR | Architecture impact |
|-----|---------------------|
| "No internet egress" | VPC endpoints (Bedrock, S3, DynamoDB, STS, Logs, ECR); no public SaaS vector DB |
| "p95 ≤ 2 s chat" | Smaller/faster model, streaming responses, prompt caching, keep retrieval fast |
| "Bursty 10× peaks" | Serverless (Lambda, SQS buffers), provisioned throughput or cross-region inference for Bedrock |
| "Per-user document permissions" | Metadata filtering in vector search; identity propagation |
| "Team knows only Terraform" | Write IaC in Terraform even if you prefer CDK |
| "Audit everything" | Model invocation logging to S3, CloudTrail, structured app logs |

---

## Part 2 — Intermediate: Trade-off analysis

### 2.1 Decision matrix

For each important decision, list options, criteria with weights, and score 1–5.

**Decision: vector store for the claims assistant**

| Criteria (weight) | Bedrock KB + OpenSearch Serverless | Bedrock KB + Aurora PostgreSQL pgvector | Custom pipeline + OpenSearch managed cluster |
|-------------------|-----------------------------------|-----------------------------------------|---------------------------------------------|
| Time to build (3) | 5 | 4 | 2 |
| Cost at our scale ~200k chunks (3) | 2 (minimum OCU cost) | 4 (customer already runs Aurora) | 3 |
| Metadata filtering / hybrid search (2) | 5 | 4 | 5 |
| Team familiarity (2) | 2 | 5 (DBAs know Postgres) | 2 |
| Control over chunking (1) | 3 (custom chunking via Lambda possible) | 3 | 5 |
| **Weighted total** | 3×5+3×2+2×5+2×2+1×3 = **38** | 3×4+3×4+2×4+2×5+1×3 = **45** | 3×2+3×3+2×5+2×2+1×5 = **34** |

Decision: **Bedrock KB + Aurora pgvector**. Record in an ADR.

> Scores are judgement. The value of the matrix is to make the reasoning visible and discussable, not to produce a "correct" number.

### 2.2 Common trade-off axes

| Axis | One side | Other side |
|------|----------|------------|
| Speed to build vs control | Managed (Bedrock KB, Agents) | Custom (your own pipeline) |
| Cost vs latency | Smaller model, batch | Larger model, real-time |
| Accuracy vs cost | Bigger model, re-ranking, more context | Small model, fewer chunks |
| Simplicity vs flexibility | One Lambda | Microservices on ECS |
| Consistency vs availability | Synchronous writes | Async with queues |
| Vendor-managed vs portable | Bedrock-native features | Framework abstractions |

### 2.3 Reversibility

Spend effort proportional to how hard it is to change later:

| Decision | Reversibility | Effort |
|----------|--------------|--------|
| Model choice | Easy (change model ID + rerun evals) | Low — pick, measure, iterate |
| Chunking strategy | Medium (re-index) | Medium |
| Vector store | Medium-hard (migration, re-index, ops change) | Medium-high |
| Data residency / account structure | Hard | High — involve security/legal |
| Identity & permission model | Hard | High |
| API contract with customer systems | Hard once consumers integrate | High — version it |

### 2.4 Spikes

When a decision depends on unknowns, run a **spike**: a 1–3 day time-boxed experiment with a question and a decision rule.

> **Spike:** "Can Textract + Claude extract the 10 fields from scanned surveyor reports at ≥ 95% accuracy?"
> **Method:** 50 real reports, manual ground truth, measure per field.
> **Decision rule:** ≥ 95% → proceed; 85–95% → add human review for low-confidence fields; < 85% → descope scanned reports.

---

## Part 3 — Intermediate: Architecture diagrams

### 3.1 Three levels (C4-inspired)

| Level | Audience | Shows |
|-------|----------|-------|
| Context | Execs, business | The system as one box, users, external systems |
| Container | Engineers, security | Services (Lambda, API GW, Bedrock, DBs), data flows |
| Data-flow / sequence | Security, debugging | Step-by-step request path, where data is stored/encrypted |

### 3.2 Context diagram (example)

```
   ┌───────────────┐        ┌─────────────────────────────┐        ┌────────────────────┐
   │ Claims        │  uses  │  Claims Assistant           │ reads  │ Core Claims System │
   │ Adjusters(300)│───────▶│  (AWS, ap-south-1)          │───────▶│ (on-prem, REST API)│
   └───────────────┘        └─────────────────────────────┘        └────────────────────┘
                                  │ reads               │ auth
                                  ▼                     ▼
                         ┌──────────────────┐   ┌──────────────────┐
                         │ Policy wordings  │   │ Entra ID (SSO)   │
                         │ (SharePoint→S3)  │   └──────────────────┘
                         └──────────────────┘
```

### 3.3 Diagram rules

1. Title + date + version on every diagram.
2. Show **trust boundaries** (customer VPC, AWS service, on-prem).
3. Number the arrows and describe each step in a table below.
4. Show where data is **stored** and **encrypted**.
5. Don't put 40 icons on one page. Split into levels.
6. Use the AWS Architecture Icons when making slides (draw.io / diagrams.net has them). In docs, ASCII or Mermaid is fine.

### 3.4 Mermaid alternative (renders in GitHub)

```mermaid
flowchart LR
  U[Adjuster] -->|HTTPS + SSO| ALB --> API[FastAPI on ECS]
  API -->|Retrieve| KB[Bedrock Knowledge Base]
  KB --> PG[(Aurora pgvector)]
  API -->|InvokeModel| BR[Bedrock Claude]
  API --> DDB[(DynamoDB sessions)]
```

---

## Part 4 — Advanced: Writing an Amazon-style design doc

### 4.1 Narrative principles

- **Prose, not bullets** for reasoning. Bullets hide weak logic; sentences expose it.
- **Data over adjectives.** Not "fast", but "p95 6.2 s measured on 200 queries".
- **Reader-first.** Assume a smart reader with no context. Define terms.
- **Explicit tenets** — principles that guide decisions when trade-offs appear.
- **Show alternatives you rejected** and why.
- **FAQ / appendix** for details.
- Length: 2–6 pages main body. In an Amazon meeting, people read silently for 20–30 minutes first, then discuss.

### 4.2 Design doc structure

```
1. Title, authors, status, reviewers, date
2. Summary (1 paragraph)
3. Background & problem
4. Goals and non-goals
5. Tenets
6. Requirements (functional + NFRs)
7. Proposed solution (architecture, components, data flow)
8. Alternatives considered
9. Security, privacy & compliance
10. Evaluation & quality plan
11. Operations: monitoring, alarms, runbooks
12. Cost estimate
13. Risks & open questions
14. Milestones
Appendix: FAQs, detailed diagrams, API contracts, ADR links
```

### 4.3 Writing tips for non-native English speakers

| Instead of | Write |
|-----------|-------|
| "We will be doing the implementation of..." | "We will implement..." |
| "It is very very fast" | "p95 latency is 1.8 s" |
| "Kindly do the needful" | "Please approve the IAM role by Friday" |
| "As discussed, revert back" | "As discussed on Tuesday, please reply with..." |
| Long sentences with 4 commas | Two short sentences |

Use a grammar tool, then read aloud. If you run out of breath, the sentence is too long.

---

## Part 5 — Advanced: ADRs (Architecture Decision Records)

An ADR is a short file (one decision per file) stored in the repo (`docs/adr/0003-use-pgvector.md`). It records **context, decision, consequences**. New team members (and the customer team after handover) learn *why*, not just *what*.

### ADR template

```markdown
# ADR-0003: Use Aurora PostgreSQL pgvector as vector store

**Status:** Accepted   **Date:** 2026-02-03   **Deciders:** R. Kumar (FDE), S. Iyer (Customer platform lead)

## Context
We need a vector store for ~200k chunks (policy wordings + claim docs), growing ~10k/month.
Customer already operates Aurora PostgreSQL with backups, monitoring and on-call.
Bedrock Knowledge Bases supports Aurora PostgreSQL as a vector store.
OpenSearch Serverless would be new to the team and has a minimum capacity cost.

## Decision
Use Bedrock Knowledge Base with Aurora PostgreSQL Serverless v2 + pgvector (HNSW index).

## Consequences
+ Reuses customer's DB operations skills and backup processes.
+ Lower baseline cost at our scale.
- Hybrid (keyword + vector) search needs extra work vs OpenSearch.
- If corpus grows > ~10M chunks, re-evaluate.

## Alternatives considered
OpenSearch Serverless (higher fixed cost, new skill), custom pipeline (more code to own).
```

---

## Part 6 — Full sample design doc: GenAI Claims Assistant

> This is a realistic, complete example. Read it fully; then use it as a model.

---

### Design Doc: Motor Claims Document Assistant

**Authors:** Ravi Kumar (FDE), Sneha Iyer (ABC Insurance Platform Team)
**Status:** In review · **Version:** 1.2 · **Date:** 2026-02-10
**Reviewers:** Head of Claims Ops, CISO office, Cloud Platform Team, AWS FDE lead

#### 1. Summary

ABC General Insurance processes about 2,000 motor claims per day. Adjusters spend a median of 45 minutes per claim reading surveyor reports, repair estimates, FIRs and policy documents. We propose a Claims Document Assistant that extracts key fields, writes a one-page claim summary, and answers adjuster questions about policy coverage with citations. The assistant is **advisory**: adjusters make all decisions. In a 6-week POC with 10 adjusters, median review time dropped to 22 minutes, extraction accuracy was 96.1% across 10 fields, and Q&A was correct and grounded for 91% of 150 evaluation questions. This document describes the production design for 300 adjusters.

#### 2. Background and problem

Each motor claim file contains 5–15 documents (median 32 pages). About 40% are scanned images from surveyors' phones. Adjusters manually copy fields (vehicle number, date of loss, garage estimate, surveyor-assessed amount, deductions) into the core claims system and check coverage against the policy wording, which varies across 14 product versions. Errors cause leakage (overpayment) estimated by internal audit at 1.8% of claim value, and slow processing hurts customer satisfaction (NPS for claims is +12 vs +35 target).

#### 3. Goals and non-goals

Goals:
1. Reduce median adjuster review time from 45 to ≤ 25 minutes.
2. Extract 10 key fields with ≥ 95% field-level accuracy.
3. Answer coverage questions with citations, ≥ 90% correct and grounded.
4. Run within the customer's AWS landing zone in ap-south-1 with no internet egress.

Non-goals:
1. Automated approval, rejection or payment decisions.
2. Health and property claims (future phase).
3. Writing data back into the core claims system in this phase (adjuster copies; phase 2 adds API write-back).
4. Fraud detection.

#### 4. Tenets

1. **Adjuster decides.** The assistant suggests and cites; it never decides.
2. **Every claim of fact is traceable** to a page in a source document.
3. **Data never leaves ap-south-1**, and never leaves the customer's account except to the Bedrock service via VPC endpoint.
4. **The platform team can run it without us.** Prefer services and patterns they already operate.

#### 5. Requirements

| ID | Requirement | Target |
|----|-------------|--------|
| F1 | Ingest claim documents from claims system upload | Within 2 min of upload |
| F2 | Extract 10 fields with confidence + source page | ≥ 95% accuracy |
| F3 | One-page summary | ≤ 60 s for 30 pages |
| F4 | Coverage Q&A with citations | ≥ 90% correct, p95 ≤ 8 s |
| N1 | Scale | 2,000 claims/day, peak 400/h, 300 users |
| N2 | Availability | 99.5% in 09:00–21:00 IST |
| N3 | Security | SSO (Entra ID), KMS CMK, VPC endpoints, audit 1 year |
| N4 | Cost | ≤ ₹15 per claim |

#### 6. Proposed solution

##### 6.1 Architecture

```
                                   Customer AWS account (ap-south-1) — private subnets, no IGW egress
 ┌────────────┐  (1) upload   ┌──────────────┐ (2) S3 event  ┌──────────────┐ (3)  ┌─────────────────────────────────┐
 │Claims Sys  │──────────────▶│ S3 raw-docs  │──────────────▶│ EventBridge  │─────▶│ Step Functions: ProcessClaim     │
 │(on-prem)   │ via DX + VPCE │ (KMS CMK)    │               └──────────────┘      │  a. Textract (async) per doc     │
 └────────────┘               └──────────────┘                                     │  b. Lambda: classify doc type    │
                                                                                   │  c. Lambda: extract fields       │
                                                                                   │     (Bedrock Claude, JSON schema) │
                                                                                   │  d. Lambda: summarise            │
                                                                                   │  e. Write results → DynamoDB     │
                                                                                   └───────────────┬─────────────────┘
                                                                                                   │
 ┌────────────┐ (5) HTTPS  ┌──────────┐   ┌────────────────────┐  (6) Retrieve   ┌───────────────▼─────────────┐
 │ Adjuster   │──────────▶ │ Internal │──▶│ FastAPI on ECS     │────────────────▶│ Bedrock Knowledge Base       │
 │ browser    │  SSO(OIDC) │ ALB      │   │ Fargate (2-6 tasks)│                 │  policy wordings → Aurora    │
 └────────────┘            └──────────┘   │                    │  (7) Converse   │  PostgreSQL pgvector         │
                                          │                    │────────────────▶│ Bedrock Claude (+Guardrail)  │
                                          │                    │  (8) read       └─────────────────────────────┘
                                          │                    │────────────────▶ DynamoDB: claim results, sessions
                                          └────────────────────┘
 Observability: CloudWatch logs/metrics/alarms, X-Ray, Bedrock invocation logging → S3 (KMS), CloudTrail
```

| Step | Description |
|------|-------------|
| 1 | Claims system uploads documents to `s3://abc-claims-raw/{claim_id}/` through S3 interface endpoint over Direct Connect |
| 2 | S3 "Object Created" event → EventBridge rule (debounced per claim via a 90-second wait in Step Functions) |
| 3 | Step Functions Standard workflow per claim; Map state processes documents in parallel (max concurrency 5) |
| 4 | Results (fields, confidence, page refs, summary) written to DynamoDB table `ClaimInsights` |
| 5 | Adjuster opens assistant panel (embedded iframe in claims UI), authenticated via Entra ID OIDC on ALB |
| 6 | Q&A: API retrieves top 8 chunks from KB with metadata filter `product_version = <claim's product>` |
| 7 | Converse API with Claude, guardrail attached, prompt requires citations `[doc:page]` |
| 8 | Claim context loaded from DynamoDB |

##### 6.2 Key components

**Extraction.** Textract `StartDocumentAnalysis` with FORMS and TABLES features. A Lambda converts Textract output to page-tagged text. Claude receives the text and a JSON schema; we use tool-use (structured output) to force valid JSON. Each field has `value`, `confidence` (model self-rated, calibrated against eval data), and `source_page`. Fields with confidence below threshold are highlighted yellow in the UI.

**Summarisation.** Map-reduce for files > 60 pages: summarise each document, then combine. Prompt template versioned in the repo (`prompts/summary_v4.txt`).

**Q&A.** Retrieval from Bedrock KB (hierarchical chunking, parent 1,500 tokens / child 300 tokens). Metadata filtering by product version ensures the right policy wording. Answers must cite; a post-check verifies each citation's chunk ID exists in the retrieved set, otherwise the answer is replaced by "I could not find this in the policy wording."

**Model choice.** Claude Sonnet-class model for extraction and Q&A (accuracy-critical); Haiku-class model for document classification (cheap, simple). Cross-region inference profile is **not** used because of the residency tenet; instead we request quota increases and use provisioned throughput if peaks exceed on-demand limits (see Risks).

##### 6.3 Data model (DynamoDB `ClaimInsights`)

| Attribute | Example |
|-----------|---------|
| PK `claim_id` | `MC-2026-0045123` |
| SK `item` | `FIELDS#v3`, `SUMMARY#v4`, `DOC#surveyor_report.pdf` |
| `payload` | JSON fields with value/confidence/page |
| `model_id`, `prompt_version` | for traceability |
| `created_at`, `ttl` | TTL 400 days |

#### 7. Alternatives considered

| Option | Why rejected |
|--------|--------------|
| Bedrock Data Automation for extraction | Strong candidate; POC spike showed similar accuracy. Deferred because custom field logic (deductions) needed prompt control; revisit in phase 2 (ADR-0005). |
| Fine-tuning a model on past claims | No labelled extraction data in usable form; RAG + prompting met targets; higher cost & ops. |
| OpenSearch Serverless | Higher fixed cost; new to team (ADR-0003). |
| Lambda for API instead of ECS | Streaming responses and long-lived connections simpler on ECS; team already runs ECS. Lambda remains for the pipeline. |
| Bedrock Agents for Q&A | Q&A is a single retrieve-generate step; agent orchestration adds latency and cost without benefit. |

#### 8. Security, privacy and compliance

- **Network:** All services in private subnets. VPC interface endpoints: `bedrock-runtime`, `bedrock-agent-runtime`, `textract`, `states`, `logs`, `sts`, `ecr.api`, `ecr.dkr`, `secretsmanager`; gateway endpoints: S3, DynamoDB. No NAT gateway.
- **Encryption:** KMS customer-managed key for S3, DynamoDB, Aurora, CloudWatch Logs, Bedrock invocation logs.
- **Identity:** Entra ID OIDC on ALB; app maps user group → allowed claims via claims system API (adjusters only see assigned claims).
- **IAM:** One role per Lambda; `bedrock:InvokeModel` restricted to specific model ARNs; permission boundary from platform team.
- **Guardrails:** Bedrock Guardrail with PII masking on outputs (Aadhaar, PAN, phone), denied topics (legal advice, medical advice), contextual grounding check.
- **Prompt injection:** Document text is placed inside delimited tags and the system prompt instructs to treat it as data; outputs validated against schema; no tools with side effects in this phase.
- **Logging:** Invocation logs retained 1 year (S3 + Object Lock governance mode); app logs exclude raw document text.
- **Data protection:** Bedrock does not use customer prompts/outputs to train models (per AWS documentation); confirm in security review.

#### 9. Evaluation and quality plan

| Eval | Dataset | Metric | Gate |
|------|---------|--------|------|
| Extraction | 300 claims labelled by 3 SMEs | Field accuracy | ≥ 95% overall, ≥ 90% each field |
| Q&A | 250 questions across 14 product versions | Correct + grounded (LLM-judge + 20% human sample) | ≥ 90% |
| Retrieval | Same 250 | Recall@8 | ≥ 0.92 |
| Safety | 60 adversarial prompts (injection, PII fishing) | Pass rate | 100% critical |

Evals run in CI on every prompt/model change; nightly on a sample of new production traffic (with SME review of 30 items/week).

#### 10. Operations

Dashboards: claims processed, pipeline failures, p95 latencies, Bedrock throttles, tokens and cost per claim, user feedback (👍/👎). Alarms: pipeline failure rate > 2% over 15 min, Bedrock `ThrottlingException` > 20/5 min, API 5xx > 1%, DLQ depth > 0. Runbooks for each alarm (see Module 4.4). Platform team on-call from go-live + 2 weeks (FDE shadow).

#### 11. Cost estimate (2,000 claims/day)

| Item | Assumption | Monthly (approx.) |
|------|------------|-------------------|
| Textract (forms+tables) | 32 pages × 2,000 × 30 = 1.92M pages | Largest line item; confirm with pricing page |
| Bedrock extraction + summary | ~40k input + 2k output tokens per claim | Second largest |
| Bedrock Q&A | 300 users × 25 Q/day × 6k tokens | Moderate |
| ECS, Aurora Sv2, DynamoDB, Step Functions, logs | | Small relative to above |

Target ≤ ₹15/claim. Levers: skip Textract on born-digital PDFs (save ~55% of Textract cost), prompt caching for the system prompt and schema, Haiku-class for classification. (Exact prices change; always recompute with the AWS Pricing Calculator.)

#### 12. Risks and open questions

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| Bedrock on-demand quota insufficient at month-end peaks | Medium | High | Quota increase request; SQS buffering for pipeline; evaluate provisioned throughput |
| Scanned photo quality worse in rural regions | High | Medium | Confidence flags; human review; feedback to surveyors |
| Policy wording versions mismatched in metadata | Medium | High | Validation job; product version from claims API, not filename |
| Adjusters over-trust suggestions | Medium | High | Training; UI shows citations and confidence; audit sample |

Open: Will claims system support iframe embedding with SSO? (Owner: Sneha, due 2026-02-20)

#### 13. Milestones

| Milestone | Date |
|-----------|------|
| Security review approved | 2026-03-06 |
| Pilot 50 adjusters | 2026-03-16 |
| Load test 2× peak passed | 2026-03-27 |
| GA 300 adjusters | 2026-04-13 |
| Handover complete | 2026-05-08 |

#### Appendix A — FAQ

**Why not let the model approve small claims automatically?** Out of scope by tenet 1; requires regulatory review and a fraud model. Revisit after 3 months of production data.

**What happens if Bedrock is unavailable?** UI shows "assistant unavailable"; adjusters continue manually — the core process does not depend on the assistant. Pipeline retries with exponential backoff; Step Functions keeps state for up to a year.

---

## Real-world scenario

An FDE wrote a 14-page design doc with 30 bullet lists and sent it to the customer CISO a day before go-live. The CISO found that invocation logs stored full prompts including Aadhaar numbers in a bucket without Object Lock and with a 7-year lifecycle, conflicting with the bank's data minimisation policy. Go-live slipped 5 weeks.

**What should have happened:** a 4-page doc in week 2 with a clear security section and data-flow diagram showing where PII is stored, reviewed early with security; an ADR on logging. The fix itself (guardrail PII masking before logging + 1-year retention) took 2 days — the delay was entirely about **late review**.

---

## Templates / checklists

### Design review checklist (use as reviewer or author)

- [ ] Problem and goals stated in business terms with numbers
- [ ] Non-goals explicit
- [ ] NFRs quantified (latency, scale, availability, cost)
- [ ] Diagram with trust boundaries and numbered flows
- [ ] At least 2 alternatives with reasons rejected
- [ ] Data classification, encryption, network path, identity covered
- [ ] Prompt injection & guardrails addressed for GenAI
- [ ] Eval plan with datasets, metrics, gates
- [ ] Monitoring, alarms, runbooks named
- [ ] Cost estimate with assumptions and levers
- [ ] Risks with owners
- [ ] Who operates it after handover

### One-page architecture summary (for execs)

```markdown
**What:** <one sentence>
**Why:** <business KPI + baseline + target>
**How (simple diagram):** User → App → AI (Bedrock) → Your data (stays in your AWS account)
**Safety:** Human decides; citations; data stays in <region>; encrypted
**Cost:** ~₹X per <unit>; ~₹Y per month at current volume
**Timeline:** Pilot <date>, Production <date>
**Decision needed:** <specific ask>
```

---

## Common mistakes

| Mistake | Impact | Fix |
|---------|--------|-----|
| Designing the "ideal" architecture, ignoring customer constraints | Unbuildable in their landing zone | Gather constraints first (SCPs, network, skills) |
| No alternatives section | Reviewers don't trust the decision | Always show 2–3 options |
| Adjectives instead of numbers | Can't verify | Measure; cite eval results |
| Security as last section, written last | Late surprises | Draft security section first; review early |
| One giant diagram | Nobody understands it | Context + container + data-flow levels |
| Decisions only in meetings | Re-debated; lost after handover | ADRs in repo |
| Over-engineering (Kubernetes, multi-agent) for simple tasks | Cost, complexity, ops burden | Simplest thing that meets NFRs |

---

## Best practices / strategies

1. **Write the doc early (week 2), update often.** A living doc beats a perfect late doc.
2. **Tenets resolve arguments.** When two options are close, the tenet decides.
3. **Pre-review with the toughest reviewer** (usually security) privately before a group review.
4. **Separate "decided" from "open".** Clear labels prevent confusion.
5. **Use customer vocabulary.** "Claim file", not "document corpus".
6. **Link evidence.** Eval reports, spike results, load test results.
7. **Version prompts and models in the design** — they are part of the architecture.

---

## Exercises

**Exercise 1.** List 6 NFRs for an HR policy chatbot for 20,000 employees and the architecture impact of each.

<details>
<summary>Sample answer</summary>

1. p95 ≤ 4 s → streaming, Haiku/Sonnet-class model, KB retrieval top-5. 2. SSO via Okta → ALB/Cognito OIDC federation. 3. 2,000 concurrent at 10 AM → autoscaling ECS or Lambda, Bedrock quota planning. 4. Region-specific policies (India vs US employees) → metadata filters by country. 5. Data stays in-region → region-local model access, no cross-region inference unless approved. 6. 99.9% availability in business hours → multi-AZ, graceful fallback to "contact HR" link.
</details>

**Exercise 2.** Write an ADR for "Use Step Functions instead of a single Lambda for document processing".

<details>
<summary>Sample answer</summary>

Context: processing takes 1–10 minutes (Textract async, multiple LLM calls), exceeds comfortable Lambda duration, needs retries per step and visibility. Decision: Step Functions Standard with Lambda tasks and `.sync`/callback patterns. Consequences: + built-in retries/backoff, per-step visibility, parallel Map; − state transition cost, more IaC. Alternatives: single Lambda (15-min limit, poor visibility), SQS + workers (more custom code for orchestration).
</details>

**Exercise 3.** Critique this sentence from a design doc: "The system will be highly scalable and secure, using best-in-class AI to deliver great accuracy."

<details>
<summary>Sample answer</summary>

No numbers, no mechanisms. Rewrite: "The pipeline scales to 400 claims/hour (2× current peak, load-tested) using Step Functions Map with concurrency 5 and SQS buffering. Data is encrypted with a customer-managed KMS key and never leaves ap-south-1. On a 250-question eval set, Q&A was correct and grounded for 91%."
</details>

**Exercise 4.** Build a decision matrix for "Lambda vs ECS Fargate" for a chat API with streaming responses and 300 concurrent users.

<details>
<summary>Sample answer</summary>

Criteria: streaming support (Lambda response streaming via function URLs works but adds constraints; ECS simple), cold start (Lambda higher), ops familiarity, cost at steady load (ECS cheaper at constant load), scaling burst (Lambda better). With weights favouring streaming and steady load, ECS Fargate typically wins; Lambda wins for spiky, low-volume APIs.
</details>

---

## Interview questions

**Q1. How do you approach designing a solution for a new customer?**

<details>
<summary>Model answer</summary>

"Start from goals and NFRs — latency, scale, security, cost, who will operate it — and the customer's real constraints like SCPs and network. Then for each major decision I list 2–3 options, compare them in a decision matrix, run spikes for unknowns, and pick the simplest option that meets the NFRs, preferring services the customer team already runs. I document it in a short design doc with diagrams, alternatives, security, evals, cost, and risks, and record key decisions as ADRs. I review security early."
</details>

**Q2. What is an ADR and why use it?**

<details>
<summary>Model answer</summary>

"An Architecture Decision Record is a short document for one decision: context, decision, consequences, alternatives. It lives in the repo. It stops repeated debates, helps new people understand why things are the way they are, and is very important at handover so the customer team doesn't undo decisions without understanding them."
</details>

**Q3. What sections must a GenAI design doc have that a normal design doc might not?**

<details>
<summary>Model answer</summary>

"Model selection and versioning; prompt management; evaluation plan with datasets and quality gates; guardrails and responsible-AI considerations; prompt injection handling; data used in prompts and logging of prompts/outputs; token-based cost model; quota/throttling plan; and a human-in-the-loop design explaining what happens when the model is wrong."
</details>

**Q4. Tell me about a trade-off you made between cost and accuracy.**

<details>
<summary>Model answer</summary>

STAR example: "For document classification we started with a Sonnet-class model. Evals showed a Haiku-class model achieved 98.7% vs 99.1% on 500 documents at roughly a fraction of the cost and half the latency. Misclassification was caught downstream by a validation step, so we chose the smaller model and kept the larger one for extraction where accuracy mattered more. Monthly model cost for classification dropped by about 80%."
</details>

**Q5. How would you present an architecture to a CISO vs a business head?**

<details>
<summary>Model answer</summary>

"CISO: data-flow diagram with trust boundaries, where data is stored and encrypted, identity, network path, logging/retention, threat model including prompt injection, and compliance mapping. Business head: one-page summary — problem, KPI impact, how humans stay in control, cost per unit, timeline, the decision I need."
</details>

---

## Further reading

- AWS Well-Architected Framework: https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
- Generative AI Lens: https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html
- AWS Architecture Icons: https://aws.amazon.com/architecture/icons/
- AWS Prescriptive Guidance — ADR process: https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/welcome.html
- Bedrock Knowledge Bases: https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html
