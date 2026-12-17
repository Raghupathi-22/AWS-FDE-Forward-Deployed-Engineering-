# Chapter 06 Advanced Guide: Semantic Search and Vector Databases

## Why This Chapter Matters
Retrieval quality determines answer quality in RAG-heavy applications.

## Deep Technical Concepts
- ANN index design: HNSW, IVF, PQ.
- Recall-latency tradeoff.
- Metadata-aware retrieval.
- Hybrid retrieval: lexical + semantic.

## Real-Time Project Usage
Project: Enterprise document retrieval API.

Architecture:
1. Ingest documents.
2. Chunk and embed.
3. Store vectors + metadata.
4. Query with semantic + lexical search.
5. Rerank and return top evidence.

## Code Pattern
```python
import faiss
import numpy as np

emb = np.array([[0.1, 0.9], [0.2, 0.8], [0.9, 0.1]], dtype="float32")
idx = faiss.IndexFlatL2(2)
idx.add(emb)
q = np.array([[0.15, 0.85]], dtype="float32")
d, i = idx.search(q, 2)
print(i)
```

## Production Tuning
- Measure retrieval recall on golden queries.
- Tune chunk size by document type.
- Use filters for tenant and policy boundaries.

## Failure Modes
- Large chunks with mixed topics.
- No reranking.
- No refresh strategy for updated docs.

## Interview Q&A
Q1: Why combine BM25 and vector search?
A1: Hybrid retrieval improves both exact match and semantic coverage.

Q2: What is top-k risk?
A2: Too low loses relevant context, too high introduces noise and token bloat.

Q3: How to evaluate retrieval quality?
A3: Use labeled query-document relevance sets and measure recall@k and precision@k.
