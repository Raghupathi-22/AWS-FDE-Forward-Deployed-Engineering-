# 02. NLP and Embeddings

This chapter explains how raw language becomes machine-readable signal. If you understand tokenization, embeddings, and similarity search, RAG and vector databases become straightforward rather than mysterious.

## What You Must Understand
- How text is normalized and split into tokens.
- The difference between word, subword, sentence, and contextual embeddings.
- Why embeddings are the backbone of semantic search.
- How to design a retrieval workflow around text meaning.

## 2.1 Text Preprocessing
Traditional NLP pipelines often cleaned text aggressively. Modern GenAI still needs some preprocessing, but not so much that meaning is lost.

Useful steps:
- lowercasing when case is not meaningful
- removing duplicated whitespace
- normalizing punctuation in noisy text
- tokenization
- optional lemmatization for classical ML workflows

Do not remove too much when the source is enterprise documents, policies, or code.

## 2.2 Tokenization
Tokenization converts text into smaller pieces the model can process.

Important idea:
- one word may become multiple tokens
- punctuation and spacing can affect token counts
- token count matters for cost, latency, and context window usage

This is why prompts should be concise and structured.

## 2.3 Embeddings
Embeddings are dense numerical vectors that represent meaning.

Why they matter:
- similar meaning should be close in vector space
- retrieval works by comparing vectors rather than exact words
- semantic search can find intent even when the vocabulary differs

Examples:
- “reset password” and “change password” should be close
- “order status” and “shipping delay” may be related but not identical

## 2.4 Embedding Types
- Word embeddings: vector per word
- Sentence embeddings: vector per sentence or chunk
- Contextual embeddings: vector depends on surrounding text

For RAG and semantic search, sentence or chunk embeddings are most common.

## 2.5 Similarity Metrics
- Cosine similarity compares direction.
- Dot product is often used when embeddings are normalized.
- Euclidean distance is used in some indexes and retrieval systems.

## Worked Example
Suppose you have these documents:
- How to reset my password
- How to change my password
- Order tracking and shipping

The first two should be close because they express the same intent with different words.

## Hands-On Lab
Compare document embeddings with cosine similarity.

```python
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")
docs = ["How to reset my password", "How to change my password", "Order status request"]
vectors = model.encode(docs)

print(cosine_similarity([vectors[0]], [vectors[1]])[0][0])
print(cosine_similarity([vectors[0]], [vectors[2]])[0][0])
```

Try extending the lab:
- add a synonym-based query
- add a department label
- filter results by metadata before ranking

## 2.6 How This Is Used in Projects
In a real project, embeddings are used for:
- document search
- FAQ retrieval
- recommendation systems
- duplicate detection
- clustering related content
- RAG context selection

Pipeline example:
1. Ingest documents.
2. Chunk them.
3. Generate embeddings.
4. Store vectors and metadata.
5. Search by query embedding.
6. Feed top chunks to the LLM.

## 2.7 Common Mistakes
- Thinking similarity means correctness.
- Removing too much text during cleaning.
- Ignoring metadata.
- Using chunks that are too large or too small.

## 2.8 Interview Questions and Answers
Q1. What is an embedding?
A1. An embedding is a dense vector representation of meaning that lets the system compare semantic similarity.

Q2. Why are embeddings useful in RAG?
A2. They let the retrieval system find relevant chunks by meaning rather than exact keyword match.

Q3. What is the difference between tokenization and embedding?
A3. Tokenization splits text into model units; embedding turns those units into numeric vectors.

## 2.9 Chapter Summary
Embeddings turn text into meaning-rich vectors. Once you understand them, semantic search and RAG become easier to design and debug.
