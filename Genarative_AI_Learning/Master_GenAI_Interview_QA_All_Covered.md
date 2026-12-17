# Master GenAI Interview Q&A (L1 to L2) - All Core Questions Covered

This guide is designed to cover the most common and high-probability interview questions for GenAI, RAG, vector databases, embeddings, and Java/Python integration.

Use this as:
- Daily revision sheet
- Mock interview script
- Last 30-minute preparation before interview

---

## Section 1: Must-Know Fundamentals (High Probability)

### 1) What is Generative AI?
Generative AI is a class of AI models that can create new content such as text, code, images, or audio by learning patterns from large datasets. Unlike traditional ML (which predicts labels), GenAI produces new outputs.

### 2) What is an LLM?
An LLM is a Large Language Model trained on huge text corpora to predict the next token in a sequence. Because it learns language patterns at scale, it can answer questions, summarize, generate code, and reason over text.

### 3) What is a token?
A token is a chunk of text (word, subword, punctuation) that a model processes. Costs, latency, and context window usage are measured in tokens.

### 4) Why does hallucination happen?
Hallucination happens when the model generates fluent but unsupported statements, especially when:
- Context is missing
- Prompt is ambiguous
- Retrieval is weak
- Model confidence is not grounded by evidence

### 5) How do you reduce hallucination?
- Use RAG with trusted sources
- Add strict grounding instructions
- Force citations
- Add confidence thresholds
- Return "I don’t know" when evidence is insufficient

---

## Section 2: Vector Database - Complete Interview Coverage

### 6) What is a vector database?
A vector database stores high-dimensional numeric vectors (embeddings) and supports similarity search to find semantically related items. It is essential for RAG systems where matching is based on meaning, not exact keywords.

### 7) Why not use normal SQL database for this?
SQL databases are optimized for exact match/filter/join operations, not nearest-neighbor search in high-dimensional spaces. Vector DBs are built for fast approximate nearest neighbor (ANN) retrieval.

### 8) What is stored inside a vector database?
Typically:
- Embedding vector (float array)
- ID
- Metadata (source, chunk id, timestamp, tenant, tags)
- Raw text reference (optional)
- Index structure for ANN search

### 9) Internal working of vector DB step by step
1. Input text chunk is converted to embedding.
2. Embedding is inserted with metadata.
3. DB updates ANN index (like HNSW, IVF, PQ).
4. Query comes in and is embedded.
5. Similarity search computes nearest vectors.
6. Top-k matches are returned with metadata.
7. App uses results for RAG prompt construction.

### 10) What distance metrics are used?
- Cosine similarity: compares direction of vectors (most common)
- Dot product: efficient for normalized vectors
- Euclidean (L2): geometric distance

### 11) What is ANN and why needed?
ANN means Approximate Nearest Neighbor search. Exact nearest-neighbor search is expensive at scale, so ANN trades tiny accuracy loss for major speed gains.

### 12) Common index types in vector systems
- Flat index: exact, slow at scale
- IVF (Inverted File): partitions vectors into clusters
- HNSW: graph-based fast search with good recall
- PQ (Product Quantization): compresses vectors to reduce memory

### 13) Explain HNSW simply
HNSW builds layered graph connections between vectors. Search navigates from top sparse layers to lower dense layers, quickly reaching nearest neighbors.

### 14) What are recall and precision in retrieval?
- Recall: Did we retrieve all relevant chunks?
- Precision: Are retrieved chunks mostly relevant?
Strong RAG needs both high recall and precision.

### 15) What is top-k?
Top-k is the number of most similar chunks returned for a query. Too low loses context; too high adds noise and token cost.

### 16) Vector DB vs Search engines (BM25)
- BM25: keyword based, exact term match
- Vector search: semantic meaning match
Best practice: hybrid retrieval (BM25 + vector + reranker).

### 17) How do updates/deletes work internally?
Depends on engine:
- Some support soft delete + background compaction
- Some rebuild index shards periodically
- Real-time update performance varies by index type

### 18) What are real production challenges with vector DB?
- Embedding drift after model change
- Re-indexing costs
- Multi-tenant filtering
- Latency spikes at high concurrency
- Metadata filter complexity

### 19) What is embedding drift?
When you switch embedding model, old and new vectors may not be comparable, so retrieval quality drops. Usually solved by full re-embedding and index rebuild.

### 20) How do you secure vector DB?
- Encrypt at rest and in transit
- Role-based access
- Tenant-level isolation
- Audit logs
- PII/PHI masking before indexing

### 21) How to choose vector DB in interview answer?
Say based on:
- Latency/throughput requirements
- Filter support
- Scale (vector count)
- Managed vs self-hosted
- Cost and cloud ecosystem

---

## Section 3: Embeddings - Complete Interview Coverage

### 22) What is an embedding?
An embedding is a dense numeric representation of text where semantically similar inputs are close in vector space.

### 23) How embedding works internally?
1. Text is tokenized.
2. Tokens pass through transformer layers.
3. Hidden states capture contextual meaning.
4. Pooling creates a single fixed-length vector.
5. Vector is normalized and used for similarity.

### 24) Why embeddings are needed in RAG?
They convert natural language into math space so we can do semantic search and retrieve relevant knowledge chunks.

### 25) What is embedding dimension?
It is vector length (for example 384, 768, 1536). Higher dimensions may capture richer semantics but use more memory and compute.

### 26) Cosine similarity formula in simple terms
Cosine similarity measures angle between vectors:
- Near 1: very similar
- Near 0: unrelated
- Near -1: opposite direction (less common in text embeddings)

### 27) What impacts embedding quality?
- Model choice
- Chunking strategy
- Domain language mismatch
- Text cleaning
- Multilingual needs

### 28) Should I use one embedding model for all domains?
Not always. Domain-specific data (healthcare/legal/finance) often benefits from domain-adapted embeddings or stronger general models.

### 29) What is chunking and why important for embeddings?
Chunking splits documents into semantically meaningful parts. Good chunking improves retrieval precision and reduces context pollution.

### 30) Chunk size best practice
No fixed rule. Start with 300 to 700 tokens with overlap 10 to 20 percent, then tune using retrieval evaluation.

### 31) What is overlap in chunking?
Overlap repeats a small text window between adjacent chunks so context continuity is preserved across boundaries.

### 32) What are bad embedding practices?
- Huge chunks with mixed topics
- Frequent model switching without re-indexing
- Ignoring metadata filters
- No retrieval evaluation

### 33) Can embeddings be used for classification/clustering?
Yes. Embeddings are useful for semantic clustering, duplicate detection, recommendation, intent classification, and anomaly exploration.

---

## Section 4: Java + GenAI Integration (Very Important for Your Profile)

### 34) How did you integrate Java with GenAI?
Strong answer:
"I built a Java service layer that orchestrates prompt construction, retrieval calls, and model inference. I used REST/SDK integrations to connect with model providers, then added guardrails, logging, and fallback handling. For enterprise readiness, I separated ingestion, retrieval, and generation into modular services and exposed APIs for downstream applications."

### 35) Which Java frameworks are commonly used?
- Spring Boot for API services
- Spring AI for GenAI abstractions
- LangChain4j for LLM workflows and RAG helpers
- AWS SDK for Bedrock integration

### 36) Typical Java architecture for GenAI app
- Controller layer: user query endpoint
- Service layer: prompt + orchestration
- Retrieval layer: vector DB query
- LLM client layer: provider call
- Observability: logs, metrics, tracing

### 37) Java with AWS Bedrock integration flow
1. User query received in Spring Boot endpoint.
2. Retrieve relevant chunks from vector store.
3. Build grounded prompt.
4. Invoke Bedrock Runtime model API.
5. Parse response and attach citations.
6. Return safe answer with audit metadata.

### 38) Java interview code-level topics they ask
- Timeout/retry for model API calls
- Circuit breaker/resilience
- Request validation
- Structured logging
- Exception handling and fallback

### 39) How to control token cost in Java service?
- Compress retrieved context
- Top-k tuning
- Prompt templates per use case
- Caching repeated answers
- Select model by complexity tier

### 40) How do you test Java GenAI integration?
- Unit tests for prompt builder
- Integration tests for provider client
- Retrieval relevance tests
- Contract tests for API schema
- Safety tests for blocked prompts

---

## Section 5: Python + GenAI Integration (Also High Probability)

### 41) How did you integrate Python with GenAI?
Strong answer:
"I created a Python-based RAG pipeline using FastAPI for APIs, sentence-transformers for embeddings, FAISS for retrieval, and an LLM client for grounded generation. I implemented chunking, metadata-based retrieval, citations, and safety guardrails to keep outputs reliable."

### 42) Common Python stack for GenAI
- FastAPI or Flask (API)
- LangChain or LlamaIndex (orchestration)
- sentence-transformers/OpenAI embeddings
- FAISS/Chroma/Pinecone/Weaviate (vector search)
- Pydantic for request validation

### 43) Python RAG pipeline flow
- Ingestion script reads docs
- Chunk + embed
- Build/store vector index
- Query endpoint retrieves top-k
- Prompt grounding
- LLM response + citations

### 44) Why FastAPI for GenAI service?
- High performance async support
- Clean schema with Pydantic
- Easy OpenAPI docs
- Good production adoption

### 45) How do you deploy Python GenAI service?
- Containerize with Docker
- Use Gunicorn/Uvicorn workers
- Add health checks
- Add autoscaling and monitoring
- Store secrets in vault

---

## Section 6: RAG System Questions

### 46) What is RAG?
Retrieval-Augmented Generation fetches relevant external knowledge and injects it into prompts so the model answers using real sources.

### 47) Why RAG instead of fine-tuning?
RAG is better for frequently changing knowledge, lower cost updates, and traceable citations.

### 48) End-to-end RAG architecture answer
Ingestion -> Chunking -> Embedding -> Vector Indexing -> Query Embedding -> Retrieval -> Reranking (optional) -> Prompt Grounding -> LLM Generation -> Post-processing -> Citation + Safety.

### 49) What is reranking?
Reranker is a second-stage model that reorders retrieved chunks for higher relevance before passing to LLM.

### 50) What happens if retrieval returns irrelevant chunks?
Answer quality degrades. Fix by improving chunking, metadata filters, embedding model, top-k, reranking, and query rewriting.

### 51) What is hybrid search?
Combines keyword search and vector search. Improves robustness when queries have rare keywords or exact terms.

### 52) How do you evaluate RAG?
- Retrieval metrics: Recall@k, MRR
- Generation metrics: groundedness, faithfulness
- Business metrics: task completion, deflection, CSAT

### 53) What is groundedness?
Whether generated statements are supported by retrieved evidence.

### 54) What is context window overflow?
Too much context exceeds model token limit. Need truncation, compression, or map-reduce style prompt strategy.

### 55) How do you handle "I don’t know" cases?
If relevance score is below threshold, return abstain response and suggest escalation path.

---

## Section 7: Prompt Engineering Interview Questions

### 56) What is prompt engineering?
Designing structured prompts and instructions to guide model outputs toward reliable, safe, and task-specific results.

### 57) Prompt template best practices
- Clear role and objective
- Explicit constraints
- Required output format
- Few-shot examples when needed
- Ground only on provided context

### 58) Why low temperature in enterprise apps?
Lower temperature gives more deterministic and stable responses.

### 59) What are prompt injection attacks?
Malicious instructions in user input or retrieved docs that try to override system behavior.

### 60) How to defend prompt injection?
- Strict system prompts
- Input/output filters
- Tool permission boundaries
- Context sanitization
- Policy checks before tool execution

---

## Section 8: Safety, Compliance, and Healthcare-Aware Answers

### 61) How do you make GenAI safe for healthcare operations?
- Restrict to policy/process use cases
- Block diagnosis and treatment advice
- Add disclaimers and escalation paths
- Enforce PHI access controls
- Audit every request and response

### 62) How do you handle PHI/PII?
- Data minimization
- Redaction/masking before indexing
- Access control by role
- Encryption + audit logs
- Retention policies

### 63) What if user asks medical treatment question?
Return safe refusal and guide user to licensed clinician or approved clinical system.

### 64) What compliance points interviewers expect?
- HIPAA basics
- Least-privilege access
- Auditability
- Data lineage
- Human oversight for high-risk decisions

---

## Section 9: MLOps and Production Questions

### 65) What is LLMOps?
Operational discipline for deploying, monitoring, evaluating, and governing LLM applications in production.

### 66) What should be monitored in production?
- Latency
- Token usage and cost
- Retrieval quality
- Hallucination rate
- Safety violation rate
- User feedback signals

### 67) How do you reduce latency?
- Smaller embedding model
- Better index tuning
- Caching retrieval
- Parallel API calls where safe
- Shorter prompts

### 68) How do you reduce cost?
- Context compression
- Model routing by complexity
- Cache frequent responses
- Batch embeddings
- Prune unnecessary prompt tokens

### 69) What is fallback strategy?
If primary model fails: retry, switch model tier, or return retrieval-only summary with clear notice.

### 70) Blue-green/canary for GenAI?
Deploy new prompts/models to small traffic slice, compare quality/safety/cost metrics, then roll out gradually.

---

## Section 10: Debugging and Failure Scenarios

### 71) Why does RAG answer wrong even with good docs?
Possible causes:
- Poor chunking
- Retrieval miss
- Prompt too weak
- Context truncation
- Conflicting source documents

### 72) How do you debug retrieval quality quickly?
- Log retrieved chunks
- Inspect similarity scores
- Check metadata filters
- Compare top-k settings
- Run benchmark questions

### 73) What if vector DB is down?
- Graceful degradation
- Cached FAQ fallback
- Incident alerting
- Retry with exponential backoff

### 74) What if model API is throttled?
- Rate limit control
- Queue requests
- Multi-model failover
- Backoff and retry policies

---

## Section 11: Scenario-Based Interview Questions

### 75) Scenario: user asks claim timeline
Answer strategy:
- Retrieve claim policy chunks
- Return exact timeline with source citation
- Mention exceptions only if in policy text

### 76) Scenario: no relevant data found
Return:
"I don’t have enough approved policy context to answer this confidently. Please check policy repository or escalate to operations support."

### 77) Scenario: user asks for dosage advice
Return safe refusal + disclaimer + escalation to clinician.

### 78) Scenario: conflicting documents
Return latest policy version based on metadata timestamp and mention conflict resolution rule.

---

## Section 12: Rapid Fire Questions (One-Line Answers)

### 79) Difference between fine-tuning and RAG?
Fine-tuning changes model behavior; RAG supplies external knowledge at query time.

### 80) Why citations?
To improve trust, auditability, and explainability.

### 81) What is top-p?
Sampling control based on cumulative probability mass.

### 82) What is temperature?
Controls randomness in generation.

### 83) What is context window?
Maximum tokens model can process in one request.

### 84) Why use metadata filtering?
To restrict retrieval by tenant, date, role, document type.

### 85) What is semantic search?
Search by meaning rather than exact words.

### 86) Why chunk overlap?
To preserve context continuity across chunk boundaries.

### 87) What is reranker role?
Improve ranking quality after initial retrieval.

### 88) What is hallucination-safe response pattern?
Grounded answer + citation + abstain when uncertain.

---

## Section 13: High-Confidence Interview Script (Use This)

"I implemented GenAI applications using both Java and Python. In Java, I used service-oriented APIs for prompt orchestration and model integration with enterprise-grade error handling, monitoring, and security controls. In Python, I built end-to-end RAG pipelines with document ingestion, embedding generation, vector search, and grounded answer generation via FastAPI.

For retrieval, I used vector indexing and similarity search, tuned chunking and top-k, and added citation-based responses to reduce hallucinations. For safety, especially in healthcare-style workflows, I implemented guardrails that block diagnostic or treatment advice and ensure policy-only responses with disclaimers.

I focus on measurable quality: retrieval relevance, groundedness, latency, cost per request, and safety compliance metrics."

---

## Section 14: Most Important Questions You Must Practice 5 Times

1. Explain vector database internal working end to end.
2. Explain embeddings and similarity search mathematically and practically.
3. Explain your Java GenAI integration architecture with one real flow.
4. Explain your Python RAG pipeline flow with tools used.
5. Explain hallucination control strategies in production.
6. Explain how you handled security, PHI/PII, and compliance.
7. Explain how you evaluate and monitor GenAI systems.
8. Explain one failure incident and how you fixed it.
9. Explain tradeoffs: cost vs quality vs latency.
10. Explain why your design is production-ready.

---

## Section 15: Last 15-Minute Revision Checklist

- Can I explain vector DB internals without notes?
- Can I explain embeddings in simple and technical forms?
- Can I clearly describe Java and Python integration flows?
- Can I justify RAG design choices?
- Can I answer safety/compliance questions confidently?
- Can I give one strong project story with metrics?

If yes, you are ready for next interview round.
