# Module 7.6 — Mock Interview Question Bank

> Phase 7 · Interview Prep | Est. time: ongoing (use for daily practice)

---

## How to use this bank

- **190 questions** across AWS, GenAI, coding, system design, FDE/customer, behavioural, security/responsible AI and project deep-dive topics, plus a rapid-fire round.
- Each has a **brief answer** or a **pointer** to the module where it's covered in depth.
- Practise **out loud**: 1–2 minutes for conceptual questions, 3–5 minutes for design/behavioural ones.
- Mark each question: ✅ confident · 🟡 partial · ❌ can't answer. Revisit 🟡/❌ weekly.
- For mock interviews, ask a friend to pick 2 from each section randomly.

Legend for pointers: **P1/P2/P3** = Phase 1/2/3 modules; **4.x, 5.x, 6.x, 7.x** = modules in Phases 4–7.

---

## Section A — AWS fundamentals and architecture (40)

| # | Question | Brief answer / pointer |
|---|----------|------------------------|
| A1 | Explain IAM policy evaluation order. | Explicit deny wins; then SCPs, resource policies, identity policies, boundaries, session policies must allow. 4.6 |
| A2 | Difference between an IAM role and an IAM user? | Role = assumable identity with temporary credentials; user = long-term identity. Prefer roles + SSO. P2 |
| A3 | What is an SCP and does it grant permissions? | Org-level guardrail; never grants, only limits max permissions. 4.6 |
| A4 | What is a permission boundary? | Max permissions an identity policy can grant to a role/user; used for delegated admin. 6.2 Incident 6 |
| A5 | How do you debug `AccessDenied`? | Read principal/action/resource/policy type in message; get-caller-identity; check SCP/boundary/resource/KMS; CloudTrail. 4.6 |
| A6 | Gateway vs interface VPC endpoints? | Gateway: S3/DynamoDB via route tables, no charge. Interface: ENIs + PrivateLink, hourly + per-GB. 6.2 Incident 7 |
| A7 | Why might a Lambda in a VPC time out calling an AWS API? | No NAT/endpoint, SG/NACL, DNS (private DNS off), endpoint policy. 4.6 |
| A8 | Security group vs NACL? | SG: stateful, instance/ENI level, allow-only. NACL: stateless, subnet level, allow/deny. P2 |
| A9 | What is a NAT gateway and why can it be expensive? | Outbound internet for private subnets; per-hour + per-GB processing. Use endpoints for AWS traffic. 6.2 |
| A10 | Lambda cold start — causes and mitigations? | New execution environment init; reduce package size, lazy imports, provisioned concurrency, SnapStart (supported runtimes). P2 |
| A11 | Lambda concurrency: reserved vs provisioned? | Reserved = cap & guarantee of a slice of account concurrency; provisioned = pre-initialised environments (latency). 6.2 Incident 3 |
| A12 | Max Lambda duration and what if you need longer? | 15 min; use Step Functions, ECS/Fargate, Batch. 6.3 |
| A13 | SQS visibility timeout and Lambda — what's the rule? | Visibility timeout should be ≥ 6× function timeout to avoid duplicate processing. 6.2 Incident 1 |
| A14 | Standard vs FIFO SQS? | Standard: at-least-once, best-effort order, high throughput. FIFO: ordered, exactly-once processing within dedupe window, lower throughput. P2 |
| A15 | What is a DLQ and when to use it? | Queue for messages that failed N times; alarm on depth; redrive after fix. P2 |
| A16 | Step Functions Standard vs Express? | Standard: long (up to 1 year), exactly-once, per-transition pricing, history. Express: short (5 min), high-volume, at-least-once, cheaper at scale. P2 |
| A17 | EventBridge vs SNS vs SQS? | EventBridge: event bus with rules/filtering/routing, schema, archive. SNS: pub/sub fan-out. SQS: queue/buffer. P2 |
| A18 | DynamoDB partition key design principles? | High cardinality, even access; model access patterns first; avoid hot keys; use composite keys/GSIs. P2 |
| A19 | DynamoDB conditional writes — why useful? | Idempotency, optimistic locking, prevent duplicates. 5.3 refund |
| A20 | When choose Aurora vs DynamoDB? | Relational queries/joins/transactions → Aurora; key-value at scale, predictable latency → DynamoDB. P2 |
| A21 | S3 storage classes — when to use which? | Standard (hot), Intelligent-Tiering (unknown patterns), IA (infrequent), Glacier tiers (archive). Lifecycle rules. P2 |
| A22 | How do you secure an S3 bucket? | Block public access, bucket policy least privilege, SSE-KMS, enforce TLS, access logs, Object Lock if needed. P2 |
| A23 | KMS: what's a key policy and why does it matter? | Resource policy on the key; must allow use, else AccessDenied even with IAM allow. 6.2 Incident 5 |
| A24 | Secrets Manager vs Parameter Store? | Secrets Manager: rotation, secrets-focused, cost per secret. Parameter Store: config + SecureString, cheaper. P2 |
| A25 | ECS Fargate vs EKS? | Fargate: simpler serverless containers; EKS: Kubernetes ecosystem, more control/ops. 6.3 |
| A26 | ALB vs NLB vs API Gateway? | ALB: L7 HTTP routing; NLB: L4 TCP/UDP high perf; API GW: managed APIs with auth, throttling, usage plans. P2 |
| A27 | What does CloudTrail record? | API calls (management events by default; data events if configured) — who did what, when. 4.6 |
| A28 | CloudWatch Logs Insights — give a useful query. | `filter level="ERROR" | stats count() by bin(5m)`. 4.6 |
| A29 | What is EMF in CloudWatch? | Embedded Metric Format: structured logs that create metrics automatically. 5.5 |
| A30 | How do you trace a request across services? | Correlation/request IDs; X-Ray/OpenTelemetry; propagate through queues. 4.6 |
| A31 | CDK vs CloudFormation vs Terraform? | CDK: code (Python/TS) synthesises CloudFormation; Terraform: multi-cloud HCL with state. Choose by team skills. P2 |
| A32 | CDK constructs L1/L2/L3? | L1 = raw CFN resources; L2 = higher-level with defaults; L3 = patterns combining resources. P2 |
| A33 | How do you deploy safely to prod? | CI/CD with tests, staged envs, approvals, canary/blue-green, automatic rollback on alarms. P2, 4.4 |
| A34 | GitHub Actions to AWS without long-lived keys? | OIDC federation to an IAM role with trust conditions on repo/branch. 5.5 |
| A35 | What is the Well-Architected Framework? | Six pillars: operational excellence, security, reliability, performance efficiency, cost optimisation, sustainability. 4.3 |
| A36 | How do you estimate AWS cost for a new design? | Usage assumptions → Pricing Calculator; identify big drivers (tokens, OCR pages, data transfer, always-on services). 4.3 |
| A37 | Cost Anomaly Detection vs Budgets? | Budgets: thresholds you set; Anomaly Detection: ML-based unusual spend alerts. 6.2 Incident 2 |
| A38 | Multi-account strategy — why? | Blast radius, security boundaries, billing separation, quotas per account. 4.6 |
| A39 | RTO vs RPO? | RTO = time to recover; RPO = acceptable data loss window. 4.4 |
| A40 | How would you make an API highly available? | Multi-AZ, health checks, autoscaling, stateless compute, managed DBs with failover, retries + timeouts, graceful degradation. 7.3 |

---

## Section B — GenAI and Bedrock (45)

| # | Question | Brief answer / pointer |
|---|----------|------------------------|
| B1 | What is Amazon Bedrock? | Managed service to access foundation models via API, plus KBs, agents, guardrails, evaluations, customisation. P3 |
| B2 | Converse vs InvokeModel API? | Converse: unified message format across models, tool use, streaming variant. InvokeModel: model-specific payloads. P3 |
| B3 | What is an inference profile / cross-region inference? | Routes requests across regions for capacity; uses profile ID; check residency and IAM/SCP. 4.6 |
| B4 | On-demand vs provisioned throughput vs batch? | On-demand: pay per token, quotas. Provisioned: reserved capacity for steady high load/custom models. Batch: async, lower price. 6.3 |
| B5 | What limits Bedrock throughput? | Per-account/region/model RPM and TPM quotas. 4.4, 4.6 |
| B6 | How do you handle ThrottlingException? | Backoff + jitter, single retry layer, cap concurrency, queue, reduce tokens, quota increase. 6.2 Incident 1 |
| B7 | What is a token and why does it matter? | Sub-word unit; drives cost, latency, context limits, quotas. 7.3 |
| B8 | Temperature — what does it do; what for extraction? | Randomness of sampling; ~0 for extraction/classification. P3 |
| B9 | How do you get reliable JSON from an LLM? | Tool use / structured output with schema; validate with pydantic; retry with error. 6.2 Incident 9 |
| B10 | What is prompt caching? | Cache a stable prompt prefix to reduce latency/cost on repeated calls. 6.3 |
| B11 | Explain RAG in simple words. | Retrieve relevant documents, put them in the prompt, generate grounded answer with citations. P3 |
| B12 | RAG vs fine-tuning? | Knowledge → RAG; behaviour/format → prompt, then fine-tune. 6.3 |
| B13 | What are embeddings? | Vectors representing meaning; similar texts are close in vector space. P3 |
| B14 | Cosine similarity vs dot product? | Cosine = angle (normalised); dot = includes magnitude; equal for normalised vectors. P3 |
| B15 | How do you choose chunk size? | Depends on document structure and questions; test 2–3 strategies on evals; structure-aware chunking. 5.2 |
| B16 | What is hierarchical chunking? | Small child chunks for retrieval precision, parent chunks returned for context. 5.2 |
| B17 | What is hybrid search; when needed? | Combine BM25 and vector; needed for IDs, names, codes. 6.1 Case 4 |
| B18 | What is reranking? | Second-stage model scores query–chunk pairs to reorder top-N. 7.3 |
| B19 | How do you implement document-level access control in RAG? | ACL metadata + retrieval filters from verified identity, before generation. 5.2 |
| B20 | How do you keep a RAG index fresh? | Incremental sync, deletes, version metadata, ingestion monitoring, freshness canary. 6.2 Incident 5 |
| B21 | What is Bedrock Knowledge Bases? | Managed RAG: ingestion, chunking, embeddings, vector store integration, Retrieve/RetrieveAndGenerate. P3 |
| B22 | Vector store options on AWS? | OpenSearch (Serverless/managed), Aurora pgvector, S3 Vectors, others (MongoDB, Pinecone, Redis...). 6.3 |
| B23 | Why might RAG answer with outdated info? | Old versions indexed, failed sync, no effective-date filter. 6.1 Case 6, 6.2 |
| B24 | How do you debug a bad RAG answer? | Check retrieved chunks → data/parsing → generation; classify failure; add to evals. 4.6 |
| B25 | What is an AI agent? | LLM in a loop choosing tools/actions until goal is met. P3 |
| B26 | Agent vs workflow? | Known steps → workflow; variable paths → agent with constraints. 6.3 |
| B27 | How do you make tool use safe? | Least privilege, identity bound server-side, rules in tools, allow-lists, approvals, budgets. 5.3 |
| B28 | What is MCP? | Model Context Protocol: open standard for exposing tools/resources/prompts to AI apps via servers/clients. 5.5 |
| B29 | What is Bedrock AgentCore? | Set of services for running agents in production (runtime, gateway, memory, identity, observability, tools). P3 |
| B30 | What is Strands Agents? | Open-source Python SDK for model-driven agents with tools, MCP, multi-agent patterns. 5.3 |
| B31 | Multi-agent — when is it justified? | Distinct expertise/tools, parallelism, testability; only if single agent underperforms. 5.5 |
| B32 | How do you stop agent loops/runaway cost? | Max steps, token budgets, timeouts, structured non-retryable errors, alarms. 6.2 Incident 2 |
| B33 | What are Bedrock Guardrails? | Configurable filters: content, denied topics, words, sensitive info (PII), contextual grounding, prompt attack. P3 |
| B34 | What is prompt injection? Direct vs indirect? | Malicious instructions in input; direct (user) vs indirect (documents, tool outputs). 6.2 Incident 4 |
| B35 | Can guardrails fully prevent prompt injection? | No; defence in depth — limit tool power, validate outputs, human approval. 6.2 |
| B36 | How do you evaluate an LLM application? | Golden datasets, task metrics, LLM-as-judge (calibrated), human review, online feedback, CI gates. P3 |
| B37 | What is LLM-as-a-judge and its risks? | LLM scores outputs; risks: bias, inconsistency; calibrate vs humans, use rubrics, temperature 0. 5.2 |
| B38 | Metrics for RAG? | Retrieval hit/recall@k, MRR; answer correctness, faithfulness/groundedness, citation accuracy, refusal correctness. 5.2 |
| B39 | Metrics for agents? | Task success, tool-call precision, policy violations, steps, cost per task, escalation accuracy. 5.3 |
| B40 | How do you safely upgrade a model? | Pin versions; run evals; compare; canary; monitor; rollback; track EOL dates. 6.2 Incident 9 |
| B41 | What's model distillation? | Train a smaller model to imitate a larger one on a task for cost/latency. 6.3 |
| B42 | Hallucination — causes and mitigations? | Missing/irrelevant context, ambiguity, pressure to answer; grounding, citations, "I don't know", grounding checks, evals. 6.2 Incident 8 |
| B43 | How do you reduce LLM latency? | Streaming, smaller models, shorter prompts/outputs, caching, parallel calls, fewer chunks, keep out of hot path. 7.3 |
| B44 | How do you handle multilingual (e.g., Hindi/Hinglish) users? | Multilingual models/embeddings, per-language eval sets, native reviewers, transliteration handling. 6.1 Case 4 |
| B45 | Does Bedrock use customer data to train models? | Per AWS documentation, prompts/outputs aren't used to train base models or shared with model providers; verify current docs for the security review. 4.4 |

---

## Section C — Coding (20)

| # | Question | Pointer |
|---|----------|---------|
| C1 | Two Sum | Hash map, O(n). 7.2 |
| C2 | Group anagrams | Sorted-key dict. 7.2 |
| C3 | Top K frequent elements | Counter + heap. 7.2 |
| C4 | Longest substring without repeating chars | Sliding window. 7.2 |
| C5 | Minimum window substring | Sliding window with counts. 7.2 |
| C6 | Valid parentheses | Stack. 7.2 |
| C7 | Daily temperatures | Monotonic stack. 7.2 |
| C8 | Number of islands | BFS/DFS. 7.2 |
| C9 | Course schedule (detect cycle / order) | Topological sort. 7.2 |
| C10 | K-th largest element | Min-heap of size k. 7.2 |
| C11 | Merge intervals | Sort + merge. 7.2 |
| C12 | Meeting rooms II / peak concurrency | Heap of end times. 7.2 |
| C13 | Coin change | DP. 7.2 |
| C14 | Edit distance | DP. 7.2 |
| C15 | LRU cache | OrderedDict. 7.2 |
| C16 | Implement a rate limiter | Token bucket / sliding window. 7.2 |
| C17 | Parse logs: top IPs, error rate, p95 | Regex + Counter + percentile. 7.2 |
| C18 | HTTP client with retries, backoff, jitter, idempotency | 7.2 |
| C19 | Chunk text with overlap for RAG | 7.2 |
| C20 | Bounded-concurrency async fetch | asyncio.Semaphore. 7.2 |

---

## Section D — System design (20)

| # | Question | Pointer / key points |
|---|----------|---------------------|
| D1 | Design an enterprise RAG assistant for 50k employees. | ACLs, hybrid retrieval, rerank, streaming, evals, freshness. 7.3 |
| D2 | Design an AI customer-support agent with actions. | Router, tool rules, handoff, guardrails, scenario evals. 7.3 |
| D3 | Design document processing for 1M docs/day. | Queues, OCR skip, templates, batch inference, validation, human review. 7.3 |
| D4 | Design a multi-tenant LLM gateway. | Auth, quotas per tenant, metering, guardrails, aliases, fallback. 7.3 |
| D5 | Design product search with GenAI at 5k QPS. | LLM offline, hybrid retrieval, LTR, A/B. 7.3 |
| D6 | Design a text-to-SQL assistant for finance. | Semantic layer, validator, read-only, execution accuracy. 5.4 |
| D7 | Design a meeting summarisation system. | Consent, transcripts, action items, ACL search. 7.3 exercise |
| D8 | Design a call-centre analytics system for 200k calls/day. | Channel ID, task split, batch, QA rubric consistency. 6.1 Case 5 |
| D9 | Design a code-review assistant for an engineering org. | Repo integration, diff context, tool use, false-positive control, opt-in. |
| D10 | Design a contract review assistant. | Clause extraction, playbook rules in code, citations, lawyer review. |
| D11 | Design an AI system for KYC document verification. | LLM extraction, deterministic matching, PII masking. 6.1 Case 1 |
| D12 | Design a field-technician assistant with offline support. | Applicability metadata, page images, offline packs. 6.1 Case 6 |
| D13 | Design an eval platform for 30 GenAI apps. | Dataset registry, graders, CI integration, dashboards, human review queues. |
| D14 | Design a vendor due-diligence multi-agent system. | 5.5 |
| D15 | Design a semantic cache for an LLM app. | Embedding similarity threshold, tenant/ACL-scoped keys, TTL, invalidation on doc updates. 7.3 |
| D16 | Design an email triage + draft reply system. | Classification, macros, tool data fill, human send. 6.1 Case 7 |
| D17 | Design a system to detect PII in documents before indexing. | Detection (rules + Comprehend/guardrails), redaction, audit, exceptions. |
| D18 | Design a chat app with conversation memory. | Short-term history (DynamoDB), summarisation, long-term memory store, privacy controls. |
| D19 | Design an LLM cost monitoring and chargeback system. | Usage events, EMF/Firehose → S3/Athena, budgets per tenant, alarms. 5.5, 7.3 |
| D20 | How would you migrate a POC on a laptop to production on AWS? | IaC, customer account, security, evals, observability, handover. 4.4 |

---

## Section E — FDE / customer scenarios (20)

| # | Question | Pointer |
|---|----------|---------|
| E1 | A customer says "We want AI." What do you do first? | Discovery; use-case scoring. 4.2, 7.5 |
| E2 | How do you define success for a POC? | Business KPI + adoption + technical metrics with baselines. 4.2 |
| E3 | How do you scope a 6-week POC? | One use case, real data, exit criteria, SOW-lite. 4.2 |
| E4 | Customer demands 100% accuracy. | Baseline comparison, human-in-loop, measured targets. 4.5 |
| E5 | Customer wants to fine-tune for knowledge. | Explain RAG fit; offer behaviour fine-tune later. 6.3 |
| E6 | Security team blocks your design two weeks before go-live. | Understand concern, propose fixes, re-scope, communicate dates; prevention: engage early. 4.4 |
| E7 | Customer engineer resists your approach. | 1:1, listen, adopt good ideas, make them owner. 4.5 |
| E8 | Data access delayed 3 weeks. | Escalate via sponsor with precise request; build with samples; adjust plan. 4.1 |
| E9 | How do you explain hallucinations to an executive? | Numbers on their eval; safety design. 4.5 |
| E10 | How do you run a demo that wins? | Pain → happy path → trust moment → numbers → ask. 4.5 |
| E11 | Why do POCs fail to reach production? | No owner, no budget, late security, toy data, not measured, not integrated. 4.4 |
| E12 | How do you hand over a system? | 4-week graduated plan, runbooks, game day, RACI. 4.4 |
| E13 | Customer wants scope added mid-POC. | Acknowledge → impact → options → sponsor decides. 4.2 |
| E14 | Customer's only champion leaves. | Broaden stakeholders, documented decisions, re-engage sponsor. 4.4 |
| E15 | You find a security issue the customer created. | Report promptly, factually, with fix options; don't blame. 4.5 |
| E16 | How do you work in a locked-down account? | Request specific read access, pair with customer engineers, approved package mirrors, endpoints. 4.6 |
| E17 | The pilot hits technical targets but users don't adopt. | Shadow users, workflow integration, training, measure friction. 6.1 Case 7 |
| E18 | How do you estimate run cost for the customer? | Token model per request × volume + infra + OCR; levers. 4.3 |
| E19 | When do you recommend buying instead of building? | ≥ 80% fit, non-differentiating, faster value. 6.3 |
| E20 | How do you capture field learnings for your own company? | Field notes, reusable assets, product feedback. 4.1 |

---

## Section F — Behavioural (Amazon LPs and general) (15)

| # | Question | LP / pointer |
|---|----------|--------------|
| F1 | Tell me about a time you went above and beyond for a customer. | Customer Obsession. 7.4 |
| F2 | Tell me about a time you took ownership of a problem outside your scope. | Ownership |
| F3 | Tell me about the hardest bug you debugged. | Dive Deep |
| F4 | Tell me about a decision you made with incomplete information. | Bias for Action / Are Right, A Lot |
| F5 | Tell me about a time you missed a deadline or failed. | Deliver Results / Earn Trust |
| F6 | Tell me about a time you disagreed with your manager or customer. | Have Backbone; Disagree and Commit |
| F7 | Tell me about a time you simplified something complex. | Invent and Simplify |
| F8 | Tell me about something you learned quickly. | Learn and Be Curious |
| F9 | Tell me about a time you raised the quality bar. | Insist on the Highest Standards |
| F10 | Tell me about a time you did more with less. | Frugality |
| F11 | Tell me about mentoring someone. | Hire and Develop the Best |
| F12 | Tell me about a bold idea you proposed. | Think Big |
| F13 | Tell me about a time you considered ethical impacts of a system. | Success and Scale Bring Broad Responsibility |
| F14 | Tell me about a time you built trust with a sceptical stakeholder. | Earn Trust |
| F15 | How have you made your team a better place to work? | Strive to be Earth's Best Employer |

---

## Section G — Security & responsible AI (15)

| # | Question | Brief answer / pointer |
|---|----------|------------------------|
| G1 | What data leaves the customer's account when calling Bedrock? | Prompts/outputs go to the Bedrock service endpoint (privately via VPC endpoint if configured); review data protection docs; not used to train base models. 4.4 |
| G2 | How do you keep traffic to Bedrock private? | Interface VPC endpoints (bedrock-runtime, bedrock-agent-runtime) with private DNS and endpoint policies. 4.6 |
| G3 | How do you restrict which models a team can use? | IAM resource ARNs for specific models/inference profiles; SCPs; gateway policies. 7.3 |
| G4 | Where should PII masking happen? | Before storing (logs, indexes); guardrails on outputs; minimise data retrieved. 6.1 Case 1 |
| G5 | What would a threat model for a RAG app include? | Spoofing, data disclosure via retrieval, prompt injection via docs, DoS via large inputs, tool misuse. 4.4 |
| G6 | How do you audit AI decisions? | Store inputs (refs), model ID, prompt version, retrieved sources, outputs, human actions; immutable storage. 5.5 |
| G7 | What is "excessive agency" in LLM apps? | Agents with too-powerful tools/permissions; limit tools, scope, approvals. 6.2 Incident 4 |
| G8 | How do you handle data residency requirements? | In-region models/services; avoid cross-region inference unless approved; SCP region restrictions. 4.6 |
| G9 | How do you test for bias in an AI system? | Segment eval metrics by language, region, demographic proxies where lawful; review with stakeholders. 6.1 Case 5 |
| G10 | How do you protect secrets used by tools? | Secrets Manager, least-privilege roles, no secrets in prompts/logs. P2 |
| G11 | How should logs of prompts be treated? | As sensitive data: classification, masking, encryption, retention, access control. 6.2 Incident 1/5 |
| G12 | User asks the bot to reveal its system prompt — risk? | Prompt leakage; don't put secrets in prompts; instructions to refuse; assume prompts may leak. P3 |
| G13 | How do you secure an MCP server? | Private network, authentication (OAuth/IAM), least-privilege data access, input validation, logging. 5.5 |
| G14 | What is a human-in-the-loop requirement and when needed? | Human approves high-impact outputs/actions (money, health, legal, customer-facing commitments). 4.2 |
| G15 | How do you explain AI limitations in a security review? | Probabilistic outputs, controls (guardrails, citations, reviews), evals, monitoring, incident process. 4.5 |

---

## Section H — Project deep-dive follow-ups (15)

Interviewers use these to test whether you really built what's on your resume. Answer for **each** of your projects.

| # | Follow-up | What a strong answer includes |
|---|-----------|-------------------------------|
| H1 | Why that chunk size / model / vector store? | Options tried, eval numbers, cost |
| H2 | How did you build the eval set? | Source of questions, who labelled, size, categories, edge cases |
| H3 | What was your baseline? | Numbers before your change |
| H4 | What was the hardest bug? | Symptom → investigation → root cause → fix |
| H5 | What would break at 10× load? | Quotas, DB connections, index size, cost |
| H6 | What did it cost per request? | Token counts × price + infra; how you measured |
| H7 | How do you deploy a change? | Pipeline, tests, evals, approvals |
| H8 | How do you know it works in production? | Dashboards, alarms, online quality signals |
| H9 | What would you do differently? | Honest reflection, specific |
| H10 | Which part did you personally build? | Precise ownership |
| H11 | How did you handle security? | IAM, encryption, network, guardrails, PII |
| H12 | What did users say? | Feedback and what you changed |
| H13 | What did you decide *not* to build? | Scope decisions and why |
| H14 | Show me the architecture in 2 minutes | Practised diagram |
| H15 | What did you learn that surprised you? | A non-obvious lesson |

---

## Model answers for 8 high-frequency questions

<details>
<summary>B12 — RAG vs fine-tuning</summary>

"They solve different problems. RAG adds knowledge at query time: it's updatable in minutes, gives citations, and respects per-user permissions. Fine-tuning changes behaviour — format, style, task skill — and needs good labelled examples and retraining when things change. For 'answer from our documents', RAG. If after good prompting the style or format still isn't right, fine-tune on examples — often combined with RAG for the facts."
</details>

<details>
<summary>B36 — How do you evaluate an LLM application?</summary>

"I start with a golden dataset built with domain experts, covering normal, edge, adversarial and out-of-scope cases. I measure task-specific metrics — for RAG, retrieval hit rate, answer correctness, groundedness, citation accuracy and refusals; for agents, task success and tool-call correctness. I use LLM-as-judge where needed, calibrated against human grading. Evals run in CI as quality gates and on samples of production traffic, combined with user feedback."
</details>

<details>
<summary>A5 — Debug AccessDenied</summary>

"Read the full message — principal, action, resource and which policy type denied. Confirm the identity with get-caller-identity from the same compute. Check the identity policy's resource ARNs and conditions, then SCPs, permission boundaries, resource policies, VPC endpoint policies and KMS key policies. CloudTrail shows recent changes. The policy simulator helps for identity policies; confirm with a real call."
</details>

<details>
<summary>B32 — Stop agent loops / runaway cost</summary>

"Budgets at every level: max steps per turn, max tokens per session, timeouts and realistic max output tokens. Tools return structured errors with a retryable flag so the agent stops retrying permanent failures. No automatic client retries on agent endpoints. And real-time cost metrics with alarms to on-call, plus Budgets and anomaly detection."
</details>

<details>
<summary>E1 — "We want AI"</summary>

"I'd run discovery: their business goals, the most painful processes, a walkthrough of one real case, data and constraints, and how they'd measure success. Then I'd shortlist use cases, score them on value, feasibility, data readiness and risk with them, and propose one narrow 4–8 week POC with clear exit criteria."
</details>

<details>
<summary>D1 — Enterprise RAG (30-second summary)</summary>

"SSO-authenticated chat service on ECS streaming answers; hybrid retrieval with ACL filters from the user's groups; reranking; generation with citations and guardrails; ingestion pipeline with connectors, structure-aware chunking, ACL and version metadata; evals per department and ACL leak tests; dashboards for latency, tokens vs quota, freshness and cost."
</details>

<details>
<summary>E11 — Why POCs die</summary>

"Usually non-technical: no business owner or KPI, no production budget, security engaged too late, built on toy data in a sandbox, never measured, not integrated into the user's workflow, and no team to run it. I design against each from day one."
</details>

<details>
<summary>F5 — A failure</summary>

Choose a real failure. Structure: what you owned, what went wrong (own it), how you recovered, the measurable outcome, and the habit you changed. Avoid "fake failures" like "I work too hard".
</details>

---

## Rapid-fire round (practise 30-second answers)

| # | Question | 30-second answer |
|---|----------|------------------|
| R1 | Why Python for GenAI work? | Ecosystem (SDKs, data, ML), readability, boto3, frameworks. |
| R2 | One thing you'd always log in an LLM app? | Request ID + model ID + prompt version + token counts + latency. |
| R3 | Best first metric for a RAG POC? | Answer correctness on an SME-built eval set (with retrieval hit rate to diagnose). |
| R4 | One way to cut LLM cost by half quickly? | Route simple requests to a smaller model after evals; cap max tokens; prompt caching. |
| R5 | When not to use RAG? | When facts are in structured systems → use tools/SQL; or when no knowledge gap. |
| R6 | What's the risk of `max_tokens` = 4096 everywhere? | Quota consumption, latency, cost spikes on runaway outputs. |
| R7 | Default retry advice? | Exponential backoff with jitter, bounded, one layer, idempotent operations. |
| R8 | Biggest RAG failure in enterprises? | Missing version/applicability metadata and permissions. |
| R9 | One reason to use Step Functions? | Visual, durable orchestration with per-step retries and long-running steps. |
| R10 | What does "deploy, not demo" mean? | Real data, customer environment, evals, IaC, operations from day one. |

---

## Mock interview plans

### 60-minute technical mock
1. 5 min: "Tell me about yourself" (pitch, 7.1)
2. 20 min: one coding question (Section C) + one practical extension
3. 25 min: one system design (Section D)
4. 10 min: two behavioural questions (Section F)

### 60-minute FDE mock
1. 40 min: customer scenario (7.5)
2. 10 min: two GenAI rapid-fire (Section B)
3. 10 min: one FDE scenario (Section E) + one behavioural

### Self-scoring sheet

| Area | Score 1–5 | Notes for improvement |
|------|-----------|----------------------|
| Clarity & structure | | |
| Technical correctness | | |
| Depth on follow-ups | | |
| Trade-off reasoning | | |
| Customer/business framing | | |
| Communication (pace, conciseness) | | |

---

## Exercises

**Exercise 1.** Do a 30-question self-test: pick 5 random questions from each of Sections A, B, D, E, F and C (code one). Mark ✅/🟡/❌.

<details>
<summary>Guidance</summary>

If more than 30% are 🟡/❌ in a section, revisit the pointed modules for that section before your next mock. Track your scores weekly; aim for 80% ✅ before interviews.
</details>

**Exercise 2.** Pick B19, B34 and E6 and answer each in under 90 seconds, recorded.

<details>
<summary>Model answer for B19 (summary)</summary>

"Every document gets ACL metadata — the groups allowed to read it — synced from the source system. At query time I take the user's identity from a verified token, resolve their groups, and apply a metadata filter in the retrieval query so only permitted chunks are returned; nothing restricted reaches the model. Caches are scoped by permission set. I test it with an access-control suite — e.g., an engineer asking about director compensation must get zero restricted sources."
</details>

---

## Further reading

- Amazon Bedrock User Guide: https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html
- AWS Well-Architected Framework: https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
- Amazon Leadership Principles: https://www.amazon.jobs/content/en/our-workplace/leadership-principles
- Model Context Protocol: https://modelcontextprotocol.io/
