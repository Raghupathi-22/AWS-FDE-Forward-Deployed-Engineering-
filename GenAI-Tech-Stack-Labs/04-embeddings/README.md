# 04 — Embeddings
Turn text into vectors (lists of numbers) so a computer can compare **meaning**, search semantically, and feed RAG.

## What is it?
An **embedding model** reads a piece of text and returns a fixed-length vector, for example 1024 numbers.
Texts with similar meaning get vectors that point in a similar direction. We measure "how close" with **cosine similarity** (1.0 = same direction, 0 = unrelated).

**Analogy:** think of a library where every book gets GPS coordinates based on its *topic*, not its title. Books about "refunds" and "getting your money back" sit on the same shelf, even though they use different words. Searching = "walk to the shelf closest to my question".

## Why use it? / What problem does it solve?
- Customers do not use the same words as your documents ("money back" vs "refund", "doctor" vs "physician"). Keyword search misses these; semantic search finds them.
- Embeddings are the base of **RAG**, semantic search, recommendations, de-duplication, clustering and classification.
- One vector per chunk is cheap to store and fast to search with ANN indexes (HNSW) in OpenSearch, pgvector or S3 Vectors.

## When to use / when NOT to use
| Use embeddings when... | Do NOT rely only on embeddings when... |
|---|---|
| Users ask questions in their own words | You must match exact IDs, codes, SKUs (`ORD-1234`, error `E1102`) — use keyword/BM25 or hybrid |
| You build RAG over policies, manuals, tickets | The data is structured (SQL tables) — query the database instead |
| You need "similar items" (tickets, products, resumes) | You need exact counts/aggregations ("how many orders in May?") |
| Multi-language search (multilingual models) | The documents are tiny and few — just put them all in the prompt |

## Key concepts
| Concept | Meaning | AWS mapping |
|---|---|---|
| Embedding model | Text → vector | **Amazon Titan Text Embeddings v2** (256/512/1024 dims), **Cohere Embed** on Bedrock |
| Dimensions | Length of the vector; more dims = more detail, more storage | Titan v2 `dimensions` parameter |
| Normalisation | Vector length = 1, so cosine = dot product | Titan v2 `"normalize": true` |
| Cosine similarity | Angle-based similarity, -1..1 | Used by all vector stores (`cosinesimil`, `vector_cosine_ops`) |
| Chunking | Split long docs into pieces before embedding | **Bedrock Knowledge Bases** chunking: fixed-size, hierarchical, semantic, none |
| Vector store | Database that stores vectors + metadata and finds nearest ones | **OpenSearch Serverless**, **Aurora PostgreSQL pgvector**, **Amazon S3 Vectors**, MemoryDB, DocumentDB |
| ANN index (HNSW/IVF) | Approximate nearest neighbour = fast search over millions of vectors | OpenSearch k-NN (faiss/lucene), pgvector `hnsw` |
| Metadata filter | Restrict search by department, tenant, access level, date | OpenSearch `filter`, SQL `WHERE`, S3 Vectors `filter`, KB metadata files |
| Top-k / score threshold | How many results, and the minimum similarity to accept | KB `numberOfResults` |

## How it works
```
 INDEXING (once)                                   QUERY (every request)
 ---------------                                   ---------------------
 documents                                          "How can I get my money back?"
    |  chunk (03)                                              |
    v                                                          v
 chunks ---> embedding model ---> vectors          embedding model ---> query vector
                                     |                                     |
                                     v                                     v
                          vector store (+ metadata) <--- cosine / ANN search + filter
                                                               |
                                                               v
                                                  top-k chunks (score >= threshold)
```

## Files in this lab
| Script | What it teaches |
|---|---|
| `01_what_are_embeddings.py` | Embed sentences, vector length, normalisation, cosine similarity matrix, nearest neighbours |
| `02_semantic_search.py` | Keyword search vs semantic search over 15 FAQs (`data\faq.json`); where keyword fails; where keyword still wins (IDs) |
| `03_chunking_strategies.py` | Fixed-size vs sentence+overlap (`chunk_text`) vs markdown-heading chunking on `data\employee_handbook.md`; effect on retrieval |
| `04_vector_store_and_metadata.py` | `SimpleVectorStore` with metadata, exact filters, role-based access filtering, top-k, score threshold; dry-run OpenSearch k-NN query, pgvector SQL, S3 Vectors `query_vectors` |
| `data\faq.json` | 15 customer/HR FAQ entries |
| `data\employee_handbook.md` | Realistic ~2-page employee handbook with headings |

## How to run
From the repo root (`GenAI-Tech-Stack-Labs`):
```powershell
python 04-embeddings\01_what_are_embeddings.py
python 04-embeddings\02_semantic_search.py
python 04-embeddings\03_chunking_strategies.py
python 04-embeddings\04_vector_store_and_metadata.py
```
Switch to real Bedrock (Titan Text Embeddings v2):
```powershell
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
python 04-embeddings\02_semantic_search.py
```
(OpenAI: `$env:GENAI_BACKEND="openai"; $env:OPENAI_API_KEY="..."`. Ollama: `$env:GENAI_BACKEND="ollama"`.)
Note: the offline mock embedder hashes words + a few synonyms; real models give much better scores and nearest neighbours.

## Sample output
Real output in mock mode (trimmed):
```text
======================================================================
04-embeddings / 01 - What are embeddings?   [backend: mock]
======================================================================
[Step 2] Embedded 7 sentences in 0.9 ms
  Vector length (dimensions): 384
  Length (L2 norm) of vector 1: 1.000  (1.0 means normalised)

[Step 3] Cosine similarity matrix (S1..S7 = sentences above)
           S1     S2     S3     S4     S5     S6     S7
  S1     1.00   0.30   0.22   0.00   0.00   0.00   0.02
  S2     0.30   1.00   0.00   0.00  -0.01  -0.03   0.00
  S3     0.22   0.00   1.00   0.23   0.00   0.00   0.00
  S4     0.00   0.00   0.23   1.00  -0.02  -0.02  -0.02
  S5     0.00  -0.01   0.00  -0.02   1.00   0.36   0.00
  S6     0.00  -0.03   0.00  -0.02   0.36   1.00   0.00
  S7     0.02   0.00   0.00  -0.02   0.00   0.00   1.00
[Step 4] Nearest neighbour of each sentence
  S1 -> S2  (score 0.30)  'How do I get a refund for my order?' ~ 'I want my money back for this purch'
  S5 -> S6  (score 0.36)  'My car will not start in the mornin' ~ 'The vehicle battery is dead.'

04-embeddings / 02 - Keyword search vs semantic search   [backend: mock]
  Query                                         Expected  Keyword           Semantic
  How can I get my money back?                  FAQ-01    X  FAQ-12         OK FAQ-01 (0.34)
  I cannot remember my password                 FAQ-07    X  (no match)     OK FAQ-07 (0.30)
  My car got damaged in the flood               FAQ-14    OK FAQ-14         OK FAQ-14 (0.42)
  How many vacation days will I have?           FAQ-12    X  FAQ-01         OK FAQ-12 (0.42)
  When will my delivery arrive?                 FAQ-04    X  FAQ-02         OK FAQ-04 (0.41)
  Keyword search correct : 2/6
  Semantic search correct: 6/6
[Step 5] Exact-ID query 'ORD-1234': keyword search -> FAQ-05 (matched 2 words)

04-embeddings / 03 - Chunking strategies   [backend: mock]
  Strategy                           Chunks    Avg    Min    Max
  A. Fixed-size (500 chars)              13    485    314    500
  B. Sentence + overlap (500/100)        18    443    324    495
  C. Markdown headings                   15    419    181    774
  A. Fixed-size (500 chars)          ...'ours and Attendance  Our standard working wee' | 'k is 40 hours, Monday to Friday...
  Q: What is the hotel limit per night in metro cities?
   A. score=0.33  tification exams. AWS, Azure and Google Cloud certification exam fees are reimbursed...
   B. score=0.36  and Expenses Business travel must be approved by your manager in the travel portal...
   C. score=0.30  [Travel and Expenses] Business travel must be approved by your manager in the travel...

04-embeddings / 04 - Vector store + metadata   [backend: mock]
[Step 2] Top-3 for 'How do refunds work?' with NO filter:
    0.28  [finance|confidential] Refunds above 1 lakh INR need CFO approval.
    0.28  [finance|public      ] Customers can request a refund within 30 days of purchase.
[Step 4] role=employee    query='What is the salary band and headcount plan?'
    (no results)
[Step 4] role=ciso        query='What is the salary band and headcount plan?'
    0.34  [hr     |confidential] Salary bands for level L5 engineers range from 28 to 40 lakh INR.
    0.21  [hr     |restricted  ] Layoff planning for Q3: reduce contractor headcount by 10 percent.
[Step 5] Off-topic query: 'What is on the canteen menu today?'
  top-2 with min_score=0.25:
    (no results)
[Step 6b] Aurora PostgreSQL + pgvector
SELECT text, source, 1 - (embedding <=> %(qvec)s::vector) AS score
FROM chunks
WHERE dept = 'finance' AND access = ANY(ARRAY['public'])
ORDER BY embedding <=> %(qvec)s::vector
LIMIT 3;
```

## Real-world use cases
- **Insurance customer:** semantic search over 10,000 claim-handling SOPs so agents find "flood damage to car" even when the SOP says "vehicle water ingress".
- **Bank / HR chatbot:** permission-aware search — employees see public policy, HR managers also see confidential pay bands (metadata filter = access level).
- **Support deflection:** match an incoming ticket to similar resolved tickets and suggest the fix.
- **E-commerce:** "similar products" and duplicate-listing detection.
- **Migration project (FDE):** a customer has a self-hosted FAISS index; you move it to OpenSearch Serverless or S3 Vectors with metadata filters and IAM.

## Best practices & common mistakes
- ✅ Use the **same embedding model** (and same dimensions) for documents and queries. Mixing models = garbage scores.
- ✅ Store **metadata** (source, section, tenant, access level, date) with every chunk; filter *inside* the vector store.
- ✅ Embed in **batches** and cache vectors; re-embed only changed documents (content hash).
- ✅ Prefix chunks with their heading/title so each chunk is self-explaining.
- ✅ Tune `k` and the **score threshold** on real questions; thresholds differ per model.
- ❌ Fixed-size character chunks on prose (cuts sentences and numbers).
- ❌ Expecting embeddings to match exact IDs/codes — use hybrid search (see `05-rag\03`).
- ❌ Filtering permissions *after* the LLM answer — filter before retrieval so secrets never reach the prompt.
- ❌ Forgetting that changing the embedding model means **re-indexing everything**.

## Exercises
1. Add 3 new sentences to `01` (e.g. about passwords/login). Do they cluster together? *Hint: the mock knows `password -> login`.*
2. In `02`, add a query that semantic search gets wrong. Why does it fail? *Hint: words with no shared keywords or synonyms.*
3. In `03`, try `chunk_size=250` and `1000`. How do chunk counts and top-1 scores change? *Hint: small chunks = precise but lose context.*
4. In `04`, add a `tenant` field (`"acme"`, `"globex"`) and make sure one tenant can never see the other's chunks.
5. Run `02` with `$env:GENAI_BACKEND="bedrock"` and compare scores with the mock. *Hint: real scores are higher for paraphrases.*

## Interview questions
1. **What is an embedding?** A dense vector representing text meaning; similar meaning → high cosine similarity.
2. **Cosine similarity vs Euclidean distance?** Cosine compares direction (ignores length); with normalised vectors they rank results the same way, and cosine = dot product.
3. **How do you choose chunk size?** Start ~300–1000 tokens with 10–20% overlap, respect structure (headings), then measure retrieval quality on a golden question set.
4. **Which AWS vector stores can you use?** OpenSearch Serverless (rich filters, hybrid search), Aurora PostgreSQL pgvector (SQL + joins, existing Postgres skills), S3 Vectors (lowest cost, large scale, less frequent queries), plus MemoryDB/DocumentDB; Bedrock Knowledge Bases can manage several of them.
5. **How do you enforce document permissions in RAG?** Store access metadata per chunk and apply a filter in the vector query based on the user's identity — before the LLM sees anything.
6. **Why does semantic search fail on order IDs?** IDs carry no "meaning"; the embedding blurs them. Use BM25/keyword or hybrid search with rank fusion.
