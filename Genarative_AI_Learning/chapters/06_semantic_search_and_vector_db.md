# 06. Semantic Search and Vector Databases

This chapter explains how semantic retrieval works in production. Semantic search is the retrieval layer that makes GenAI grounded, relevant, and scalable.

## What You Must Understand
- Why semantic search is different from keyword search.
- How vector databases store and search embeddings.
- Why metadata, chunking, and reranking matter.
- How vector retrieval fits into a real app.

## 6.1 Retrieval Problem
Keyword search matches words. Semantic search matches meaning.

Example:
- Query: “How do I change my login password?”
- Semantic matches: “reset password”, “update credentials”, “account access help”

This is why vector retrieval is so effective for natural-language user queries.

## 6.2 What a Vector Database Does
A vector database stores:
- embeddings
- payload text
- metadata
- index structures for fast nearest-neighbor search

Useful metadata fields:
- source file
- section title
- document type
- author
- timestamp
- tenant or permission group

## 6.3 ANN Search
Brute-force search over huge vector sets is expensive. Approximate nearest neighbor search reduces time while keeping results good enough.

Common index strategies:
- HNSW
- IVF
- quantization methods

Tradeoff:
- faster search often means slightly lower recall
- higher recall often costs more compute

## 6.4 Hybrid Retrieval
Production systems often use a hybrid design:
- keyword retrieval for exact names and codes
- vector retrieval for semantics
- reranking for final precision

This helps when users mix intent words with product IDs, policy codes, or technical terms.

## 6.5 Chunking and Index Design
Chunking quality directly affects retrieval quality.

Good chunks are:
- semantically coherent
- not too large
- not too small
- tagged with headings and metadata

Poor chunking causes broken answers, missing context, or noisy retrieval.

## Worked Example
If a user asks about leave carryover, semantic search should locate the policy section even if the exact query terms are different.

## Hands-On Lab
Build a tiny semantic search index.

```python
import faiss
import numpy as np

vectors = np.array([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0]], dtype="float32")
index = faiss.IndexFlatL2(2)
index.add(vectors)

query = np.array([[0.95, 0.05]], dtype="float32")
distances, ids = index.search(query, 2)
print(ids)
```

Extend the lab by storing:
- text for each vector
- a source label
- a department filter

## 6.6 How to Use in Real Projects
Vector search powers:
- FAQ systems
- document retrieval
- enterprise search
- knowledge assistants
- duplicate detection
- recommendation systems

Typical workflow:
1. Ingest content.
2. Chunk it.
3. Generate embeddings.
4. Store vectors and metadata.
5. Search using a query embedding.
6. Send the best chunks to the LLM.

## 6.7 Production Notes
- Re-embed when the embedding model changes.
- Re-index when source documents change.
- Deduplicate near-identical chunks.
- Apply access control before retrieval.

## 6.8 Common Pitfalls
- No metadata.
- Chunking without document structure.
- Ignoring permissions.
- Measuring only speed, not answer quality.

## 6.9 Interview Questions and Answers
Q1. Why is semantic search better than keyword search for GenAI apps?
A1. Because it retrieves results based on meaning, which matches how users ask questions in natural language.

Q2. What is ANN?
A2. Approximate nearest neighbor search, a fast method for finding similar vectors at scale.

Q3. Why do we need metadata in vector search?
A3. Metadata helps filter results by source, access level, time, or document type.

## 6.10 Chapter Summary
Vector databases are the retrieval backbone of RAG and enterprise search. Good vector search depends on embeddings, index design, chunking, and metadata.
