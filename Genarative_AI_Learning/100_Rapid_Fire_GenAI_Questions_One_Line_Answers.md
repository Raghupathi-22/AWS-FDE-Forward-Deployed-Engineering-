# 100 Rapid-Fire GenAI Questions (One-Line Answers)

Use this for last-day revision and mock rounds.

## Foundations
1. What is Generative AI? - AI that creates new content such as text, code, image, or audio.
2. What is an LLM? - A large language model trained to predict next tokens from context.
3. What is a token? - Small text unit processed by the model for input and output.
4. What is context window? - Maximum number of tokens a model can handle in one request.
5. What is hallucination? - Fluent but unsupported or incorrect model output.
6. Why do hallucinations happen? - Weak grounding, ambiguous prompts, or insufficient context.
7. How do you reduce hallucinations? - Use RAG, strict prompts, citations, and abstain logic.
8. What is temperature? - Parameter controlling randomness of generated responses.
9. What is top-p? - Nucleus sampling limit based on cumulative token probability.
10. What is deterministic output? - Stable responses achieved with low randomness settings.

## Vector DB and Retrieval
11. What is a vector database? - A store optimized for semantic nearest-neighbor search on embeddings.
12. Why use vector DB instead of SQL only? - Semantic similarity search is inefficient in traditional relational indexing.
13. What is ANN? - Approximate Nearest Neighbor search for fast large-scale retrieval.
14. What is top-k retrieval? - Returning the k most similar chunks for a query.
15. What is cosine similarity? - Similarity based on angle between two vectors.
16. What is dot product similarity? - Similarity score from vector multiplication, often with normalized embeddings.
17. What is L2 distance? - Euclidean distance measuring geometric closeness in vector space.
18. What is HNSW? - Graph-based ANN index enabling high-speed high-recall search.
19. What is IVF? - Cluster-based index that searches nearest partitions rather than full space.
20. What is PQ? - Product Quantization that compresses vectors to reduce memory.
21. What is recall@k? - Fraction of relevant documents found in top-k retrieval.
22. What is precision in retrieval? - Fraction of retrieved chunks that are truly relevant.
23. What is reranking? - Reordering retrieved chunks with a stronger relevance model.
24. What is hybrid search? - Combining keyword search and vector search for better robustness.
25. What is metadata filtering? - Restricting retrieval by attributes like tenant, date, or document type.
26. What is embedding drift? - Retrieval quality drop after embedding-model change without re-indexing.
27. Why re-index after model switch? - Old and new vectors may not be comparable.
28. What is index rebuild? - Regenerating ANN structures after bulk data or model changes.
29. What is retrieval latency? - Time taken to fetch relevant chunks from the vector store.
30. What is retrieval failure mode? - Missing relevant chunks due to poor indexing or chunking.

## Embeddings
31. What is an embedding? - Dense numeric vector representing semantic meaning.
32. How are embeddings generated? - Transformer encodes tokens and pooling creates fixed-size vectors.
33. What is embedding dimension? - Length of the vector such as 384, 768, or 1536.
34. Are larger dimensions always better? - No, they increase cost and may not always improve relevance.
35. Why normalize embeddings? - To make cosine/dot similarity behavior stable.
36. Can one embedding model fit all domains? - Not always, domain-specific language may need different models.
37. What is sentence embedding? - A single vector representation for a full sentence or passage.
38. What is semantic similarity? - Degree of meaning overlap between two texts.
39. Why embeddings for RAG? - They enable meaning-based retrieval beyond exact keywords.
40. What hurts embedding quality? - Noisy text, poor chunking, weak model choice, and bad preprocessing.

## Chunking and Prompting
41. What is chunking? - Splitting long documents into manageable retrievable units.
42. Why chunk overlap? - Preserves context continuity across adjacent chunks.
43. Ideal chunk size? - Depends on domain, usually tuned experimentally around moderate lengths.
44. What is over-chunking? - Too many tiny chunks that lose coherent context.
45. What is under-chunking? - Large chunks that mix topics and reduce precision.
46. What is prompt engineering? - Structured prompt design for reliable model behavior.
47. What is a system prompt? - High-priority instruction defining role and behavior constraints.
48. What is few-shot prompting? - Including examples to guide output style or format.
49. What is chain-of-thought risk? - Revealing internal reasoning can expose sensitive behavior and noise.
50. How to defend prompt injection? - Treat external text as data, enforce policies, and gate tools.

## RAG End-to-End
51. What is RAG? - Retrieval-Augmented Generation that grounds answers with external evidence.
52. RAG vs fine-tuning? - RAG updates knowledge faster; fine-tuning alters model behavior.
53. Main RAG stages? - Ingest, chunk, embed, index, retrieve, ground prompt, generate, validate.
54. What is grounded answer? - Response supported by retrieved source evidence.
55. Why citations in RAG? - They improve trust, auditability, and explainability.
56. What is abstain policy? - Return "insufficient context" instead of guessing.
57. What is context packing? - Selecting and ordering retrieved chunks within token budget.
58. What is context truncation? - Cutting input to fit model limits, risking lost evidence.
59. Why can RAG still fail? - Retrieval misses, noisy context, or weak prompt constraints.
60. How to improve RAG quality? - Better chunking, hybrid retrieval, reranking, and evaluation loops.

## Java + GenAI
61. How integrate Java with GenAI? - Use Spring-based API orchestration with retrieval and LLM clients.
62. Typical Java stack? - Spring Boot, provider SDK/REST, vector client, and observability tools.
63. Why service layer in Java GenAI? - Centralizes prompt logic, policy checks, and fallback rules.
64. How handle retries in Java? - Use bounded retries with exponential backoff and circuit breakers.
65. Why circuit breaker? - Prevent cascading failures during provider instability.
66. How secure Java GenAI APIs? - RBAC, token auth, input validation, and secret management.
67. How test Java GenAI apps? - Unit tests, integration tests, and safety regression cases.
68. How reduce Java token costs? - Top-k tuning, context compression, and model routing.
69. How trace Java requests? - Correlation IDs plus structured logs across pipeline stages.
70. How design Java fallback? - Switch model tier or return retrieval-only response safely.

## Python + GenAI
71. How integrate Python with GenAI? - FastAPI endpoints plus embedding, retrieval, and generation modules.
72. Common Python tools? - FastAPI, sentence-transformers, FAISS, Pydantic, and LLM SDKs.
73. Why FastAPI? - High performance, async support, and schema validation.
74. How build Python ingestion? - Read docs, chunk text, create embeddings, and persist index.
75. How handle missing API key? - Return deterministic retrieval-based fallback response.
76. Why Pydantic in GenAI APIs? - Strong request/response validation and schema consistency.
77. How deploy Python GenAI? - Containerize and run with health checks and autoscaling.
78. How monitor Python GenAI? - Track latency, cost, errors, retrieval quality, and refusals.
79. How cache in Python GenAI? - Cache repeated retrieval results or stable response fragments.
80. How manage async calls? - Use async endpoints and non-blocking network clients where possible.

## Safety, Compliance, and Ops
81. What is LLMOps? - Operational discipline for deploying and governing LLM systems.
82. What to monitor in production? - Latency, quality, safety, drift, token usage, and cost.
83. What is safety guardrail? - Rule layer that blocks unsafe or policy-violating outputs.
84. What is refusal accuracy? - Correctly rejecting disallowed prompts without overblocking valid ones.
85. What is PHI/PII handling rule? - Minimize, mask, protect access, and audit all usage.
86. How secure vector data? - Encrypt at rest/in transit and enforce strict access control.
87. What is tenant isolation? - Keeping each customer data logically or physically separated.
88. Why audit logs matter? - Required for compliance, forensics, and accountability.
89. What is model fallback strategy? - Controlled downgrade path when primary model fails.
90. What is graceful degradation? - Maintaining partial service safely during component failure.

## Interview and Scenario Readiness
91. Best way to explain architecture fast? - State flow in one line from query to cited response.
92. What if interviewer asks unknown topic? - Clarify assumptions, answer framework-first, avoid bluffing.
93. How answer tradeoff question? - Compare quality, latency, cost, and safety implications.
94. What project metric to mention first? - Business impact plus quality/safety metric.
95. What is strong project contribution answer? - Retrieval tuning, guardrails, evaluation, and productionization.
96. How answer "did you train model"? - Be clear if you focused on application-layer GenAI engineering.
97. How handle conflicting sources? - Use document versioning rules and cite chosen source.
98. How handle no-evidence query? - Abstain with clear escalation path.
99. What closes interview strongly? - Emphasize reliability, safety, and measurable outcomes.
100. Final one-line self pitch? - I build production-ready GenAI systems with grounded retrieval, safety controls, and measurable quality.

---

## 15-Minute Final Drill
1. Revise questions 11-30 for vector DB confidence.
2. Revise questions 31-40 for embeddings clarity.
3. Revise questions 61-80 for Java/Python integration.
4. Revise questions 81-90 for safety and production depth.
5. Practice answers 91-100 aloud with confident delivery.
