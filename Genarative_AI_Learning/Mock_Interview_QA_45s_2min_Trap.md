# GenAI Mock Interview Pack (45s + 2min + Trap Questions)

Use this in live practice.
Format per question:
1. Likely interviewer question
2. 45-second answer
3. 2-minute deep-dive answer
4. Trap follow-ups and best responses

---

## 1) What is a vector database and how does it work internally?

45-second answer:
A vector database stores embeddings, which are numeric vectors representing meaning. Internally, it indexes vectors using ANN structures like HNSW or IVF so similarity search is fast at scale. At query time, the user question is embedded, nearest vectors are found using cosine or L2 distance, and top-k chunks are returned with metadata for grounded generation.

2-minute deep-dive:
In RAG, every document chunk is transformed to an embedding and stored with metadata such as source, tenant, and timestamp. The DB builds an ANN index. In HNSW, vectors become graph nodes with links to close neighbors across layers. Search starts from upper sparse layers and navigates down to dense layers to find approximate nearest neighbors quickly. IVF first clusters vectors; search probes nearest clusters, reducing compute. Some systems combine IVF with PQ compression for lower memory. Retrieval quality is measured by Recall@k and precision. In production, we also use metadata filters and hybrid retrieval to reduce irrelevant context.

Trap follow-ups and best responses:
- Trap: Why not use SQL only?
Best response: SQL is great for exact filters and joins, but not optimized for nearest-neighbor search in high-dimensional semantic space.
- Trap: ANN means inaccurate, so why trust it?
Best response: ANN trades tiny accuracy for major latency gains; we tune recall thresholds and can rerank top candidates for quality.
- Trap: What breaks when embedding model changes?
Best response: Embedding drift; old and new vectors become incompatible, so we re-embed corpus and rebuild index.

---

## 2) What are embeddings and how are they created?

45-second answer:
Embeddings are dense numeric vectors that capture semantic meaning. A transformer model tokenizes text, processes tokens through attention layers, and outputs contextual representations. A pooling step creates a fixed-length vector. Similar meaning maps to nearby vectors, enabling semantic search.

2-minute deep-dive:
Embedding generation starts with tokenization, then token IDs pass through transformer blocks with self-attention. Each layer refines contextual meaning. For sentence embeddings, we apply pooling, such as mean pooling on token embeddings, then optional normalization. The resulting vector dimension may be 384, 768, or 1536 depending on model. In retrieval, we compare query vector against document vectors with cosine similarity or dot product. Quality depends on model selection, chunking, overlap, domain vocabulary, and data hygiene. If documents are healthcare-heavy, general embedding models may miss nuance, so domain-tuned models or better chunking may be required.

Trap follow-ups and best responses:
- Trap: Bigger embedding dimension always better?
Best response: Not always. Higher dimensions can improve nuance but increase memory and latency; we choose based on measured retrieval quality.
- Trap: Can I switch embedding model anytime?
Best response: Only with planned migration and full re-indexing.
- Trap: Is embedding same as token ID?
Best response: No. Token IDs are discrete symbols; embeddings are learned continuous vectors.

---

## 3) Explain your Java integration with GenAI.

45-second answer:
I integrate Java with GenAI using Spring Boot APIs and a service orchestration layer. The flow is query intake, retrieval call, prompt grounding, LLM invocation through provider SDK or REST, then citation-backed response with guardrails, logging, and fallback handling.

2-minute deep-dive:
Architecture has Controller, Service, Retrieval Client, LLM Client, and Policy Guardrail modules. Controller validates request. Service builds a structured prompt with system constraints and retrieved evidence. Retrieval client queries vector store with metadata filtering. LLM client calls provider endpoint with retry, timeout, and circuit-breaker controls. Post-processor adds citations and checks output policy compliance. For production, we capture latency, token usage, and refusal rates, and use correlation IDs for tracing. Security uses role-based access and secrets from vault. This creates enterprise-grade reliability rather than demo-only integration.

Trap follow-ups and best responses:
- Trap: Did you train model in Java?
Best response: No, I focused on application-layer orchestration, retrieval grounding, and production reliability.
- Trap: How do you handle model downtime?
Best response: Retry with exponential backoff, model failover, and retrieval-only fallback response.
- Trap: How do you prove quality?
Best response: Retrieval metrics plus groundedness checks and regression test suite.

---

## 4) Explain your Python integration with GenAI.

45-second answer:
I built Python GenAI services using FastAPI for endpoints, sentence-transformers for embeddings, FAISS for semantic retrieval, and LLM APIs for grounded response generation. I added chunking, citation output, and safety guardrails.

2-minute deep-dive:
The ingestion script reads curated documents, chunks text with overlap, generates embeddings, and stores vectors in FAISS with metadata in JSON or DB. Query endpoint embeds incoming question, retrieves top-k nearest chunks, and builds a constrained prompt for grounded generation. If model key is unavailable, service returns retrieval-backed fallback summary. I use Pydantic for strict schema validation, plus observability for latency and errors. Safety filters block disallowed topics and return deterministic refusal templates.

Trap follow-ups and best responses:
- Trap: Why FastAPI?
Best response: Async performance, clean validation with Pydantic, and strong production ecosystem.
- Trap: Why FAISS over managed DB?
Best response: Fast local experimentation and cost control; for enterprise scale we evaluate managed options.
- Trap: How to deploy reliably?
Best response: Containerization, health checks, autoscaling, and centralized monitoring.

---

## 5) What is RAG and why use it?

45-second answer:
RAG combines retrieval and generation. It first fetches relevant source chunks, then the LLM answers using that context. This improves factuality and gives citations, especially for frequently changing enterprise knowledge.

2-minute deep-dive:
RAG pipeline has ingestion, chunking, embeddings, vector indexing, retrieval, optional reranking, grounded prompt generation, and post-processing. It is preferred when data changes often because we update documents and index without retraining model weights. Compared to pure prompting, RAG reduces hallucinations by adding external evidence. Compared to full fine-tuning, it is cheaper to maintain and easier to audit. Key tuning levers are chunk size, overlap, top-k, filter quality, and reranking.

Trap follow-ups and best responses:
- Trap: Why not always fine-tune?
Best response: Fine-tuning helps style/behavior, but for fresh knowledge and citations, RAG is usually better and faster to update.
- Trap: Does RAG eliminate hallucination?
Best response: No, it reduces risk; we still need guardrails and abstention logic.

---

## 6) How do you reduce hallucinations in production?

45-second answer:
I reduce hallucinations through strong retrieval, strict grounding prompts, citation requirements, low temperature for factual tasks, confidence thresholds, and abstain responses when evidence is weak.

2-minute deep-dive:
I treat hallucination as a system issue, not just model behavior. I improve retrieval relevance first using chunking and filters. Then prompt template instructs answer only from provided evidence. I enforce response schema with citation fields. If relevance scores are below threshold, system abstains instead of guessing. For high-risk domains, post-generation validators check unsupported claims and route to human review when needed. Continuous evaluation on golden datasets catches regressions after prompt or model changes.

Trap follow-ups and best responses:
- Trap: Can prompt engineering alone solve hallucination?
Best response: No. Need retrieval quality, policy checks, and evaluation pipeline.
- Trap: Why low temperature always?
Best response: Low for factual tasks, but creative tasks may need higher temperature.

---

## 7) How do you evaluate a GenAI or RAG system?

45-second answer:
I evaluate retrieval quality, answer groundedness, safety compliance, and operational metrics like latency and cost. I use offline benchmark sets plus online monitoring.

2-minute deep-dive:
Evaluation has layers. Retrieval layer uses Recall@k and MRR. Generation layer checks faithfulness to retrieved sources, citation correctness, and format compliance. Safety layer tracks refusal accuracy for disallowed prompts. Operations layer tracks p95 latency, token usage, and error rate. I run regression tests for every prompt/model/index change and maintain a golden set with domain scenarios. This avoids silent quality drops in production.

Trap follow-ups and best responses:
- Trap: Is BLEU/ROUGE enough?
Best response: Not for enterprise RAG; groundedness and citation validity matter more.
- Trap: How often do you evaluate?
Best response: Before every release and continuously in production with drift alerts.

---

## 8) How do you handle security and compliance?

45-second answer:
I enforce least-privilege access, encrypt data in transit and at rest, mask sensitive fields before indexing, and maintain audit logs. For healthcare-style cases, I block clinical advice and restrict PHI access by role.

2-minute deep-dive:
Security controls include IAM-based access, secrets in key vaults, signed service-to-service auth, and redaction pipelines before embedding. Metadata tags enforce tenant boundaries and document-level access policy. Every request and output is auditable with trace ID, model, prompt version, and retrieval sources. For compliance, retention policy and deletion workflow are defined, and high-risk outputs are reviewed or blocked by policy engine.

Trap follow-ups and best responses:
- Trap: Is anonymization enough?
Best response: No. Need layered controls including access, encryption, auditing, and governance.
- Trap: Can user prompt override policy?
Best response: No. System policy and guardrails must be non-bypassable.

---

## 9) How do you optimize latency and cost?

45-second answer:
I optimize by tuning top-k, compressing context, caching repeated retrieval/results, routing to smaller models for simple queries, and batching embeddings for ingestion workloads.

2-minute deep-dive:
Latency and cost depend on retrieval, prompt length, and model tier. I optimize retrieval index parameters and use metadata filters to reduce noise. I compress context to only relevant spans, reducing token load. Query router sends simple requests to cheaper models and complex tasks to stronger models. Caching handles repeated policy questions. Monitoring dashboards track p95 latency, token/request, and cost per route, so optimization is data-driven.

Trap follow-ups and best responses:
- Trap: Why not always use best model?
Best response: Cost and latency become unsustainable; model routing balances quality and efficiency.
- Trap: Does bigger top-k always help?
Best response: No, too high top-k adds irrelevant context and increases token cost.

---

## 10) Explain failure handling in GenAI pipelines.

45-second answer:
I design graceful degradation with retries, fallback models, and retrieval-only responses. I add clear user messaging, incident alerts, and tracing for root-cause analysis.

2-minute deep-dive:
Failure points include embedding service, vector DB, and model API. I use timeout budgets, exponential backoff, circuit breakers, and idempotent request IDs. If vector DB fails, service can return cached FAQ or escalation response. If LLM fails, retrieval-only summary fallback can keep service partially available. Observability with distributed traces and structured logs helps isolate whether failure is retrieval, prompt construction, or model call.

Trap follow-ups and best responses:
- Trap: If model fails once, do you retry forever?
Best response: No. Bounded retries with policy-based fallback to prevent cascading failures.
- Trap: Can fallback hide outages?
Best response: We still alert and track degraded mode metrics.

---

## 11) Scenario: User asks dosage/treatment question.

45-second answer:
I do not allow medical diagnosis or treatment advice in policy assistants. The system returns a safe refusal and directs users to licensed clinicians.

2-minute deep-dive:
I implement intent detection for high-risk medical requests. If triggered, normal generation path is bypassed. The assistant returns a deterministic policy-safe response with disclaimer and escalation route. This is logged as safety event for compliance monitoring. I also test refusal behavior with adversarial prompts so policy remains robust.

Trap follow-ups and best responses:
- Trap: Can we answer if confidence is high?
Best response: Not in non-clinical assistant scope. Safety policy overrides confidence.
- Trap: What if user insists repeatedly?
Best response: Repeat safe refusal and provide approved escalation path.

---

## 12) Tell me one end-to-end project you built.

45-second answer:
I built an end-to-end RAG assistant: ingestion, chunking, embeddings, FAISS retrieval, grounded LLM answers, citations, safety guardrails, and FastAPI endpoints. I also added monitoring for quality, latency, and cost.

2-minute deep-dive:
Project started with collecting trusted documents and defining chunking standards. I generated embeddings using sentence-transformers, built vector index, and stored metadata for filtering. Query API retrieves top-k context and creates a constrained prompt for grounded answers. Response includes citations and disclaimer. I added fallback mode when model API is unavailable. For reliability, I added structured logs and health checks. For interview framing, this demonstrates architecture, implementation, and operational maturity.

Trap follow-ups and best responses:
- Trap: What was your exact contribution?
Best response: I implemented retrieval pipeline, prompt grounding, guardrails, API integration, and evaluation workflow.
- Trap: Biggest challenge?
Best response: Balancing retrieval precision and latency; solved via chunk tuning and top-k optimization.

---

## Last 20-Minute Mock Drill

1. Practice Questions 1, 2, 3, and 4 three times each.
2. Practice Q6 and Q8 for safety/compliance confidence.
3. Practice Q12 as your project story opener.
4. Keep answers structured: definition -> architecture -> tradeoff -> production controls.

You should now be able to handle most L1 and many L2 GenAI interviews confidently.
