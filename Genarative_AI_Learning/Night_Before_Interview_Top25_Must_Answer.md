# Night Before Interview: Top 25 Must-Answer Questions (30-Min Revision)

How to use this sheet:
1. Read each question once.
2. Speak the model answer aloud in your own words.
3. Keep answer structure: definition -> how -> tradeoff -> production note.

---

## 1) What is Generative AI?
Model answer:
Generative AI is AI that creates new content such as text, code, images, and audio by learning patterns from large datasets.

## 2) What is an LLM?
Model answer:
An LLM is a transformer-based model trained to predict the next token, which enables tasks like Q&A, summarization, and code generation.

## 3) What is a token and why important?
Model answer:
A token is a unit of text processed by the model; token count affects cost, latency, and context-window usage.

## 4) What is RAG?
Model answer:
RAG is Retrieval-Augmented Generation, where relevant external documents are retrieved first and then used to ground the model answer.

## 5) Why RAG instead of fine-tuning?
Model answer:
RAG is easier to update for changing knowledge and gives citations, while fine-tuning is better for behavior/style changes.

## 6) What is a vector database?
Model answer:
A vector database stores embeddings and performs semantic nearest-neighbor search to find meaningfully related content quickly.

## 7) Explain vector DB internals in simple flow.
Model answer:
Documents are chunked, embedded, indexed with ANN structures, query is embedded, top-k nearest vectors are found, and metadata chunks are returned.

## 8) What is ANN and why required?
Model answer:
ANN means Approximate Nearest Neighbor; it gives much faster retrieval at scale with minimal quality tradeoff compared to exact search.

## 9) What are HNSW and IVF?
Model answer:
HNSW is graph-based ANN search and IVF is cluster-based partition search; both reduce query-time compute for large vector sets.

## 10) What is an embedding?
Model answer:
An embedding is a dense numeric vector representing semantic meaning so similar text appears close in vector space.

## 11) How are embeddings created?
Model answer:
Text is tokenized, passed through transformer layers, pooled into fixed-length vectors, and compared with cosine/dot similarity.

## 12) Why chunking matters in RAG?
Model answer:
Chunking controls retrieval quality; good chunk size and overlap improve relevance and reduce noisy context.

## 13) What is hallucination and how do you reduce it?
Model answer:
Hallucination is unsupported output; I reduce it with strong retrieval, strict grounding prompts, citations, and abstain responses.

## 14) What is hybrid retrieval?
Model answer:
Hybrid retrieval combines keyword search and vector search to improve robustness for both exact terms and semantic intent.

## 15) How do you evaluate RAG quality?
Model answer:
I evaluate retrieval (Recall@k), groundedness/citation correctness, safety refusal accuracy, and production metrics like latency and cost.

## 16) How did you integrate Java with GenAI?
Model answer:
I used a Java service architecture with Spring APIs, retrieval client, prompt orchestration, LLM provider calls, and guardrail/fallback controls.

## 17) How did you integrate Python with GenAI?
Model answer:
I built FastAPI-based RAG services with ingestion, embedding generation, FAISS retrieval, grounded generation, and citation output.

## 18) Why FastAPI for Python GenAI service?
Model answer:
FastAPI offers high performance, async support, strict schema validation, and clean API docs for production services.

## 19) How do you handle model/provider failure?
Model answer:
I use bounded retries, backoff, circuit-breaker policy, and graceful fallback to a safe retrieval-only response.

## 20) How do you optimize latency and cost?
Model answer:
I tune top-k, compress context, route by model tier, cache frequent queries, and monitor token/cost metrics continuously.

## 21) How do you secure GenAI systems?
Model answer:
I apply RBAC, encryption, secret management, input/output validation, and audit logging with trace IDs.

## 22) How do you handle PHI/PII in healthcare-style systems?
Model answer:
I enforce data minimization, masking/redaction before indexing, role-based access, and complete auditability.

## 23) What do you do when retrieval finds weak evidence?
Model answer:
I abstain instead of guessing, return a clear "insufficient context" message, and provide escalation path.

## 24) What was your biggest implementation challenge?
Model answer:
Balancing retrieval precision and latency; I solved it with chunk tuning, metadata filters, and top-k optimization.

## 25) Give your 30-second closing pitch.
Model answer:
I build production-ready GenAI systems with grounded retrieval, safety guardrails, and measurable quality, latency, and cost controls.

---

## 10-Minute Final Speaking Drill
1. Practice Q6, Q7, Q10, Q16, Q17 first.
2. Practice Q13, Q15, Q19, Q20 for production maturity.
3. End with Q25 closing pitch 3 times.

## High-Confidence Rule for Interview
If you do not know exact detail, state assumption clearly and answer with architecture-level reasoning rather than guessing.
