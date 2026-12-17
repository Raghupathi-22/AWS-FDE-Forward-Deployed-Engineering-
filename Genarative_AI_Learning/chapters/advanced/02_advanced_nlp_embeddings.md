# Chapter 02 Advanced Guide: NLP and Embeddings

## Why This Chapter Matters
Embeddings power semantic retrieval, RAG, recommendation, clustering, and long-term memory systems.

## Deep Theory
Embedding spaces capture semantic proximity. Good embedding models preserve neighborhood structure so semantically related texts are close under similarity metrics.

Important concepts:
- Tokenization granularity influences meaning capture and cost.
- Contextual embeddings differ for same word across contexts.
- Similarity metrics change retrieval behavior.

## Real-Time Project Usage
Project: FAQ semantic search service.

Pipeline:
1. Normalize and chunk text.
2. Generate embeddings.
3. Store vectors with metadata.
4. Query embedding + top-k retrieval.
5. Return result + confidence + source.

## Code Pattern
```python
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer("all-MiniLM-L6-v2")
docs = ["reset password", "change credentials", "track order"]
vecs = model.encode(docs)
q = model.encode(["how to change my password"])
scores = cosine_similarity(q, vecs)[0]
print(scores)
```

## Advanced Retrieval Notes
- Use metadata filters before reranking.
- Use hybrid retrieval when exact terms matter.
- Re-embed documents when embedding model changes.

## Failure Modes
- Over-cleaning text and losing semantics.
- Ignoring permission metadata.
- Using fixed chunk size for all document types.

## Interview Q&A
Q1: Why cosine similarity is common for text embeddings?
A1: It compares directional similarity and is robust when vector magnitude varies.

Q2: Difference between BM25 and vector search?
A2: BM25 is lexical matching; vector search is semantic matching.

Q3: Why metadata is critical?
A3: It enforces relevance filters, access control, and explainability.
