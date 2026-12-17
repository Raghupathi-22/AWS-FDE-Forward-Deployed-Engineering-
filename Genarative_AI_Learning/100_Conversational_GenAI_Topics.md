# 100 GenAI Interview Topics - Conversational Explanations

Each topic is written as a short conversational explanation you can speak naturally in interviews.

---

## Foundations

1. **What is Generative AI?** - Generative AI creates new content like text, images, or code by learning patterns from training data, unlike traditional ML which mainly predicts labels.

2. **What is an LLM?** - An LLM is a transformer neural network trained on massive text that predicts next tokens, enabling tasks like Q&A, writing, and code generation.

3. **What is a token?** - A token is a small text unit processed by models; everything is measured in tokens: cost, latency, and context limits.

4. **What is context window?** - Context window is the maximum tokens a model accepts in one request; exceeding it causes truncation and lost information.

5. **What is hallucination?** - Hallucination is when an LLM generates fluent but unsupported or false statements, especially with weak grounding.

6. **Why do hallucinations happen?** - Hallucinations occur when context is missing, prompts are ambiguous, retrieval is weak, or the model isn't grounded in real sources.

7. **How do you reduce hallucinations?** - Use RAG for real sources, strict grounding prompts, require citations, set confidence thresholds, and return "I don't know" when evidence is weak.

8. **What is temperature?** - Temperature controls randomness; low temperature makes responses deterministic and focused; high temperature makes them more creative but less predictable.

9. **What is top-p?** - Top-p is nucleus sampling that considers only tokens in the top p percent of probability mass, controlling diversity of generation.

10. **What is deterministic output?** - Deterministic output means the same input always produces the same output, achieved with low randomness settings like temperature=0.

---

## Vector Database and Retrieval

11. **What is a vector database?** - A vector database stores embeddings and performs fast semantic similarity search, essential for retrieving relevant context in RAG systems.

12. **Why not use SQL databases?** - SQL is optimized for exact matches and joins, not semantic nearest-neighbor search in high-dimensional space, which would be prohibitively slow.

13. **What is ANN?** - Approximate Nearest Neighbor search finds very good nearest neighbors quickly by trading tiny accuracy loss for massive speed gains at scale.

14. **What is top-k retrieval?** - Top-k returns the k most similar chunks for a query; too low misses context, too high adds noise and cost.

15. **What is cosine similarity?** - Cosine similarity measures the angle between two vectors; smaller angle means more similar vectors, useful for semantic search.

16. **What is dot product similarity?** - Dot product multiplies vectors element-wise to compute similarity; efficient for normalized vectors and commonly used in vector DBs.

17. **What is L2 distance?** - L2 distance measures Euclidean geometric distance between vectors; closer vectors are more similar.

18. **What is HNSW?** - HNSW is a graph-based index that layers vectors with sparse connections at top layers and dense at bottom, enabling fast nearest-neighbor navigation.

19. **What is IVF?** - IVF partitions vectors into clusters; during search, it finds nearest clusters then searches only within them, reducing computation.

20. **What is PQ?** - Product Quantization compresses vectors to reduce memory by encoding groups of dimensions, trading some accuracy for storage efficiency.

21. **What is recall in retrieval?** - Recall measures the fraction of all relevant documents found in top-k results; high recall means you find the knowledge you need.

22. **What is precision in retrieval?** - Precision measures the fraction of retrieved results that are actually relevant; high precision means less noise in results.

23. **What is reranking?** - Reranking reorders retrieved chunks using a stronger model to improve relevance; trades compute for better quality.

24. **What is hybrid search?** - Hybrid combines keyword search (BM25) and vector search to handle both exact terms and semantic intent.

25. **What is metadata filtering?** - Metadata filtering restricts retrieval by attributes like tenant, document type, or date to improve relevance and security.

26. **What is embedding drift?** - Embedding drift is quality degradation after changing embedding models without re-indexing; old and new vectors become incompatible.

27. **Why re-index after model switch?** - Old and new vectors are in different semantic spaces and shouldn't be compared directly; re-indexing regenerates all vectors with the new model.

28. **What is index rebuild?** - Index rebuild regenerates internal ANN data structures after bulk changes, necessary for consistency and search performance.

29. **What is retrieval latency?** - Retrieval latency is time to fetch relevant chunks; typically milliseconds, critical for real-time systems.

30. **What is retrieval failure?** - Retrieval failure means missing relevant chunks due to weak indexing, chunking, embedding model, or query mismatch.

---

## Embeddings

31. **What is an embedding?** - An embedding is a dense numeric vector representing semantic meaning; similar text produces nearby vectors, enabling semantic search.

32. **How are embeddings generated?** - Text is tokenized, processed through transformer layers learning context, pooled into a fixed-length vector.

33. **What is embedding dimension?** - Embedding dimension is vector length, like 384, 768, or 1536 numbers; higher dimensions potentially capture richer meaning but cost more.

34. **Are larger dimensions always better?** - Not necessarily; higher dimensions increase memory and compute, and don't always improve quality; tuning is empirical.

35. **Why normalize embeddings?** - Normalization makes vectors unit length, simplifying similarity computation and stabilizing ANN indexes.

36. **Can one embedding model fit all domains?** - General models work okay across domains, but specialized domains benefit from domain-tuned models that understand domain vocabulary.

37. **What is sentence embedding?** - Sentence embedding is a single vector representation for entire sentences or passages, enabling semantic sentence-level search.

38. **What is semantic similarity?** - Semantic similarity measures meaning overlap between texts; embeddings make this computable as vector distance.

39. **Why embeddings for RAG?** - Embeddings enable semantic search—finding relevant documents by meaning, not just keywords—crucial for RAG quality.

40. **What hurts embedding quality?** - Noisy text, poor chunking, weak embedding models, vocabulary mismatch, or multilingual mismatches degrade embedding quality.

---

## Chunking and Prompting

41. **What is chunking?** - Chunking splits documents into smaller retrievable units, improving both precision and efficiency compared to single-document vectors.

42. **Why chunk overlap?** - Overlap preserves context continuity across boundaries; sentences crossing boundaries appear in both adjacent chunks for robust retrieval.

43. **Ideal chunk size?** - No universal rule; typically 300-700 tokens tuned by measuring retrieval quality on domain questions.

44. **What is over-chunking?** - Over-chunking creates tiny chunks that lose coherent context, reducing quality despite higher retrieval count.

45. **What is under-chunking?** - Under-chunking creates huge chunks mixing multiple topics, reducing precision and bloating token counts.

46. **What is prompt engineering?** - Prompt engineering is designing structured instructions that guide LLMs toward reliable, safe, task-specific responses.

47. **What is a system prompt?** - System prompt is high-priority instruction defining the assistant's role, behavior, and constraints before user queries.

48. **What is few-shot prompting?** - Few-shot includes examples in the prompt to demonstrate desired output format or reasoning style.

49. **What is chain-of-thought risk?** - Showing reasoning steps can reveal behavior, expose attack surfaces, and add noise to outputs.

50. **How to defend prompt injection?** - Treat external text as data not instructions, enforce policies, validate outputs, gate tool access.

---

## RAG End-to-End

51. **What is RAG?** - RAG is Retrieval-Augmented Generation: retrieve relevant sources first, then ground LLM answers in those sources to improve factuality and citations.

52. **RAG vs fine-tuning?** - RAG updates knowledge fast without retraining; fine-tuning embeds knowledge into weights but takes time and is harder to change.

53. **Main RAG stages?** - Ingest, chunk, embed, index, retrieve, rerank (optional), ground prompt, generate, post-process.

54. **What is grounded answer?** - Grounded answer is supported by retrieved sources, reducing hallucination and enabling traceable citations.

55. **Why citations?** - Citations improve trust, auditability, explainability, and let users verify sources independently.

56. **What is abstain policy?** - Abstain means return "insufficient context" instead of guessing, transparent and helpful when knowledge is missing.

57. **What is context packing?** - Context packing selects and orders retrieved chunks to fit token budgets while preserving crucial information.

58. **What is context truncation?** - Context truncation happens when total prompt exceeds context limit, losing information; solved by compression or fewer chunks.

59. **Why RAG can fail?** - Poor retrieval, noisy context, weak prompts, or contradictory sources can degrade answers despite RAG.

60. **How to improve RAG?** - Better chunking, hybrid retrieval, reranking, evaluation loops, and prompt tuning improve quality.

---

## Java + GenAI

61. **Integrate Java with GenAI?** - Use Spring Boot APIs with retrieval client, LLM client, prompt orchestration, guardrails, and fallback logic.

62. **Java stack for GenAI?** - Spring Boot, Spring AI, LangChain4j, official LLM SDKs, vector DB clients, resilience libraries, monitoring tools.

63. **Why service layer in Java GenAI?** - Centralizes orchestration, policy checks, retries, caching, fallback logic, and observability.

64. **Handle retries in Java?** - Use bounded retries with exponential backoff; circuit breakers prevent cascading failures.

65. **Why circuit breaker?** - Circuit breaker stops retrying failing services temporarily, preventing cascades and allowing recovery time.

66. **Secure Java GenAI APIs?** - RBAC, token auth, input validation, secrets vault, encryption, audit logging.

67. **Test Java GenAI apps?** - Unit tests for components, integration tests for flow, regression tests for quality, safety tests for guardrails.

68. **Reduce Java token costs?** - Top-k tuning, context compression, model routing, caching, batching.

69. **Trace Java requests?** - Correlation IDs plus structured logging across all pipeline components enables end-to-end tracing.

70. **Design Java fallback?** - Model tier downgrade or retrieval-only response safely when LLM fails.

---

## Python + GenAI

71. **Integrate Python with GenAI?** - FastAPI endpoints, sentence-transformers for embeddings, FAISS for indexing, LLM clients, Pydantic validation.

72. **Python tools for GenAI?** - FastAPI, LangChain, sentence-transformers, FAISS, Pinecone SDK, Pydantic, async clients.

73. **Why FastAPI?** - Async support for concurrency, schema auto-validation, auto-docs, lightweight, production-ready.

74. **Build Python ingestion?** - Read docs, chunk, embed, build FAISS index, serialize metadata alongside.

75. **Missing API key handling?** - Set flag at startup, fall back to retrieval-only response at query time instead of crashing.

76. **Pydantic in GenAI APIs?** - Define request/response schemas; FastAPI auto-validates requests and responses, preventing bad data.

77. **Deploy Python GenAI?** - Docker containerization, ASGI server, health checks, autoscaling, centralized logging.

78. **Monitor Python GenAI?** - Application metrics (latency, errors), quality metrics (retrieval, citations), cost metrics (tokens).

79. **Cache in Python?** - Cache repeated retrieval results or stable responses to reduce latency and LLM calls.

80. **Async in Python GenAI?** - Use async endpoints and async clients so concurrent requests don't block each other.

---

## Safety, Compliance, LLMOps

81. **What is LLMOps?** - Operational discipline for GenAI: versioning, testing, deployment gates, monitoring, governance, incident response.

82. **What to monitor production?** - Latency, errors, retrieval quality, generation quality, safety violations, cost, user satisfaction.

83. **What is safety guardrail?** - Policy layer blocking unsafe or policy-violating outputs before they reach users.

84. **What is refusal accuracy?** - Correctly refusing disallowed prompts without falsely refusing valid ones; hard to balance.

85. **PHI/PII handling rule?** - Minimize, redact/mask, encrypt, access control, audit logs, retention policies.

86. **Secure vector data?** - Encryption at rest and in transit, strict access control, tenant isolation.

87. **What is tenant isolation?** - Each customer's data is logically or physically separated from others' for security and compliance.

88. **Why audit logs?** - Required for compliance, forensics, and accountability; track who accessed what and when.

89. **Model fallback strategy?** - Controlled downgrade to smaller model or retrieval-only response when primary model fails.

90. **What is graceful degradation?** - Maintaining partial service safely during component failure rather than crashing.

---

## Interview and Scenario Readiness

91. **Best way explain architecture fast?** - State one-line flow from query to cited response, then expand if asked.

92. **Unknown question strategy?** - Clarify assumptions, answer framework-first, avoid bluffing; say "I'd research that" if needed.

93. **Answer tradeoff question?** - Compare quality, latency, cost, safety dimensions systematically.

94. **Mention which project metric first?** - Business impact plus measurable quality or safety metric.

95. **Strong project contribution answer?** - Retrieval tuning, guardrails, evaluation, productionization, not training.

96. **Answer did you train model?** - Be clear if you focused on application-layer engineering, not model training.

97. **Handle conflicting sources?** - Use document versioning or dates, cite chosen source, mention conflict to compliance team.

98. **Handle no-evidence query?** - Abstain with clear escalation path; "insufficient context, contact support."

99. **Close interview strongly?** - Emphasize reliability, safety, measurable outcomes, production discipline.

100. **Final one-line self pitch?** - I build production-ready GenAI systems with grounded retrieval, safety controls, and measurable quality.

---

## Study Tips for These 100 Topics

1. Group related topics: foundations (1-10), vector/retrieval (11-30), embeddings (31-40), etc.
2. Practice explaining groups 1-5 aloud until natural.
3. Then practice 11-20, then 31-40, etc.
4. Focus on 50-100 as your specific interview topics.
5. By revision time, you should be able to explain any of these conversationally without notes.
