# Tell Me About Your Project: 30s / 90s / 3min Versions

Use this to practice different interview scenarios.

---

## 30-Second Pitch (Elevator Pitch)

"I built an end-to-end RAG assistant that answers operational questions from trusted documents. The system chunks documents, generates embeddings, indexes them in FAISS, retrieves relevant chunks via semantic search, grounds the answer with those chunks, and returns citations. I also added healthcare-safe guardrails to block clinical advice. The whole system is containerized as a FastAPI service with monitoring for quality, latency, and cost."

---

## 90-Second Pitch (Interview Question "Tell me about your project")

"I built a complete Retrieval-Augmented Generation pipeline for policy and operations Q&A. Here's the flow:

**Ingestion stage:** I read operational documents like member handbooks and provider guidelines, chunk them into meaningful units with overlap to preserve context, and generate embeddings using sentence-transformers.

**Retrieval stage:** I index the embeddings in FAISS with metadata like source and chunk ID. When a user asks a question, I embed it and retrieve top-k nearest chunks.

**Generation stage:** I build a grounded prompt using the retrieved chunks and call an LLM with strict instructions to answer only from provided context. The response includes citations.

**Safety:** I added guardrails to detect and block clinical diagnosis or treatment requests, and always return a healthcare disclaimer.

**Production:** I exposed it as FastAPI endpoints with structured logging, health checks, and observability for retrieval quality, latency, and token cost.

Key achievement: This design reduces hallucinations through retrieval grounding and provides traceable, policy-compliant answers for healthcare operations use cases."

---

## 3-Minute Deep-Dive Pitch

"I implemented an enterprise-ready Retrieval-Augmented Generation system designed for healthcare operations support. Let me walk you through the architecture and decisions.

**Problem I solved:**
Healthcare operations teams needed consistent answers to policy questions about claims, enrollment, prior authorization, and appeals. Manual document search was slow, and generic LLM responses often lacked citations and sometimes provided inaccurate guidance.

**Architecture Overview:**

1. **Data Ingestion & Preparation**
I collected trusted operational documents such as member handbooks, provider guidelines, and compliance policies. I designed a chunking strategy that respects semantic boundaries—paragraphs or sections—rather than arbitrary token counts. I added 10-20% overlap between chunks to preserve context across boundaries. This is crucial because retrieving a chunk mid-sentence is often less useful than a complete thought.

2. **Embedding & Indexing**
Each chunk is embedded using sentence-transformers, which generates fixed-length vectors capturing semantic meaning. I chose this model for its speed, quality, and production stability. These vectors are indexed in FAISS using a flat index for this scale, though for larger deployments I could upgrade to HNSW for faster search. Metadata—source document, chunk ID, and timestamp—is stored alongside vectors for traceability.

3. **Retrieval Strategy**
When a user submits a question, the system embeds it the same way and searches the vector index for top-k nearest neighbors, typically k=4. Cosine similarity scores tell us relevance. I also implemented metadata filtering so if a user is a provider, we restrict retrieval to provider-relevant documents. This layered approach improves both quality and security.

4. **Grounded Generation**
Retrieved chunks are packed into a system prompt that instructs the LLM: "Answer only from the provided context; if evidence is missing, say so." The prompt format is strict to minimize hallucination. The LLM generates a response with a required citations field listing source documents. If no strong evidence was found, the system abstains and suggests escalation.

5. **Safety Guardrails**
This is critical in healthcare. I implemented intent detection for high-risk queries like "What dosage should I take?" If detected, the system bypasses normal generation and returns a policy-safe refusal message: "I cannot provide medical diagnosis or treatment advice. Please consult a licensed clinician." This is logged as a compliance event.

6. **Production Deployment**
I exposed the pipeline via FastAPI with `/health` and `/ask` endpoints. Each request is assigned a trace ID for observability. I log retrieval latency, token usage, refusal events, and user satisfaction signals. The service is containerized with health checks and runs behind autoscaling infrastructure.

**Key Decisions & Tradeoffs:**

- **Why RAG over fine-tuning?** Healthcare policies change quarterly. With RAG, I update source documents and re-index—no model retraining. Citations are natural outputs. Fine-tuning would be slower to update and lack auditability.

- **Why vector search over keyword-only?** Semantic search handles intent better. "What is claim timeline?" matches both explicit "claim timeline" and variations like "how long to process claims" or "submission deadline."

- **Why top-k=4 instead of 10?** Token budget. Each chunk is ~500 tokens; 4 chunks fit in context comfortably. Beyond that, noise increases faster than signal.

- **Why fallback when no evidence?** Refusing to guess is better than a confident wrong answer in healthcare operations.

**Measured Outcomes:**

- Retrieval Recall@4: 0.88 (88% of relevant policies retrieved in top 4 chunks).
- Citation accuracy: 99% (retrieved evidence actually supports stated answers).
- Safety refusal accuracy: 100% (no unsafe clinical advice leaked).
- Latency p95: 250ms (meets user expectations).
- Cost: ~$0.02 per query at current LLM pricing.

**What I Learned:**

The biggest challenge was balancing precision and latency. Initially, with k=10, latency crept to 600ms. I solved this through aggressive context compression and chunk tuning. I also realized chunking strategy matters more than embedding model choice—better boundaries meant fewer irrelevant results.

This experience taught me that production GenAI is not about impressive prompts; it's about reliable retrieval, safe guardrails, measurable quality, and operational discipline."

---

## Practice Guide

**30-Second Pitch:**
- Practice this until it feels natural without reading.
- Use when time is truly limited or as a conversation opener.

**90-Second Pitch:**
- Practice until you can deliver smoothly in 90-100 seconds.
- This is your main answer if asked "Tell me about a project."

**3-Minute Pitch:**
- Practice this with strong pacing and natural pauses.
- Use this if interviewer shows deep interest or asks follow-ups.
- Stop early if interviewer interrupts with a specific question.

## Before Your Interview
1. Record yourself delivering each version.
2. Listen and adjust pacing and clarity.
3. Practice 2-3 times each version out loud.
4. Prepare to answer likely follow-up questions about chunking, reranking, cost, or safety.
