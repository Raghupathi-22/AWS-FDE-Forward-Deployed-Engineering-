# Module 3.4 — Embeddings and Vector Databases

> Phase 3 · GenAI on AWS | Level: Beginner → Advanced | Est. time: 10 hours

---

## Why this matters for an FDE

Almost every enterprise GenAI project needs **search over the customer's own data**: policy PDFs, KYC rules, product manuals, support tickets, discharge summaries. Keyword search misses meaning ("SIM not working" vs "no network on new card"). **Embeddings + vector databases** solve that — they are the "R" in RAG.

As an FDE you will be asked:

- "Which vector database should we use — OpenSearch, Aurora, S3 Vectors, or Pinecone?"
- "How big should our chunks be?"
- "Why does the search return the wrong document?"
- "How do we make sure a branch manager only sees documents for their branch?"
- "How much will 50 million vectors cost?"

Good answers depend on understanding embeddings, similarity, chunking, index algorithms, and the trade-offs between AWS vector stores. Bad choices here cause most RAG failures later.

---

## Learning objectives

- [ ] Explain what an embedding is using an everyday analogy.
- [ ] Compute cosine similarity, dot product, and Euclidean distance, and know when each is used.
- [ ] Generate embeddings with Amazon Titan Text Embeddings V2 and Cohere Embed on Bedrock.
- [ ] Choose embedding dimensions and normalization settings.
- [ ] Apply fixed-size, recursive, structure-aware, and semantic chunking strategies.
- [ ] Explain exact (flat) search vs approximate nearest neighbor (ANN) indexes: HNSW and IVF.
- [ ] Compare AWS vector store options: OpenSearch Serverless, Aurora PostgreSQL pgvector, S3 Vectors, MemoryDB, plus Pinecone and others.
- [ ] Build vector search with metadata filtering on pgvector, OpenSearch, and S3 Vectors.
- [ ] Estimate storage and cost for a vector workload.

---

## Part 1 — Basics

### 1.1 What is an embedding?

An **embedding** is a list of numbers (a **vector**) that captures the **meaning** of text, an image, or other data. A model (the **embedding model**) converts input into that vector.

**Analogy — a library with a smart librarian.** A normal library sorts books by title (alphabetical = keyword search). A smart librarian places books on a giant map where books about similar topics are physically close: all cricket books together, near other sports books, far from cooking books. To find books about "IPL auctions", you walk to the "cricket business" area and pick the nearest books. Embeddings are the coordinates on that map; a vector database is the map plus a fast way to find the nearest books.

```
            2-D picture of a 1024-D space (simplified)

   "reset SIM PIN" ●  ● "forgot SIM card PIN"
                     ● "PUK code blocked"
                                               ● "home loan interest rate"
                                                ● "EMI calculation"
        ● "no network after SIM swap"
                                         ● "GST on gold jewellery"
```

Key facts:
- Each embedding model produces vectors of a **fixed length** (dimension), e.g. 256, 512, 1024.
- Vectors from **different models are not comparable**. If you change the model, re-embed everything.
- Embeddings capture meaning across wording: "car" ≈ "automobile"; good multilingual models put "नमस्ते" near "hello".

### 1.2 Similarity metrics

How do we measure "close"?

| Metric | Formula (intuition) | Range | Higher or lower = more similar? |
|---|---|---|---|
| **Cosine similarity** | Angle between vectors (ignores length) | -1 to 1 | Higher |
| **Dot product (inner product)** | Sum of element-wise products | any | Higher |
| **Euclidean (L2) distance** | Straight-line distance | 0 to ∞ | Lower |

```
          ▲
          │   B
          │  /
          │ /  θ small → cosine close to 1 (similar)
          │/____ A
          └──────────►
```

**Important:** If vectors are **normalized** (length = 1), cosine similarity = dot product, and L2 distance ranks results the same way. Titan V2 can return normalized vectors (`"normalize": true`), so all three metrics give the same ranking. Many vector DBs are fastest with dot product / inner product on normalized vectors.

```python
# similarity.py  — pure Python, no libraries
import math

def dot(a, b): return sum(x * y for x, y in zip(a, b))
def norm(a): return math.sqrt(dot(a, a))
def cosine(a, b): return dot(a, b) / (norm(a) * norm(b))
def l2(a, b): return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))

a = [1.0, 2.0, 3.0]
b = [2.0, 4.0, 6.1]      # almost same direction as a, but longer
c = [-3.0, 0.5, 1.0]

print(f"cos(a,b)={cosine(a,b):.3f}  cos(a,c)={cosine(a,c):.3f}")
print(f"l2(a,b)={l2(a,b):.3f}       l2(a,c)={l2(a,c):.3f}")
```

Sample output:

```
cos(a,b)=1.000  cos(a,c)=0.083
l2(a,b)=3.822       l2(a,c)=4.717
```

Note: by cosine, `a` and `b` are almost identical (same direction). By L2 they look farther apart because `b` is longer. This is why normalization matters.

### 1.3 Embedding models on Bedrock

| Model | Model ID (verify in console) | Dimensions | Max input | Notes |
|---|---|---|---|---|
| Amazon Titan Text Embeddings V2 | `amazon.titan-embed-text-v2:0` | 1024 (default), 512, 256 | 8,192 tokens | Multilingual (100+ languages), cheap, optional normalization |
| Amazon Titan Multimodal Embeddings G1 | `amazon.titan-embed-image-v1` | 1024 (default), 384, 256 | text + image | Image + text in same space |
| Cohere Embed English v3 | `cohere.embed-english-v3` | 1024 | 512 tokens per text | `input_type` distinguishes documents vs queries; batch of texts |
| Cohere Embed Multilingual v3 | `cohere.embed-multilingual-v3` | 1024 | 512 tokens per text | Strong multilingual (good for Indic languages) |
| Newer models (e.g. Cohere Embed v4, Amazon Nova multimodal embeddings) | check console | varies | varies | Availability varies by region |

### 1.4 Generating embeddings with Titan V2

Embeddings use **`invoke_model`** (not Converse).

```python
# titan_embed.py
import json
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

def titan_embed(text: str, dimensions: int = 1024) -> list[float]:
    body = {"inputText": text, "dimensions": dimensions, "normalize": True}
    resp = brt.invoke_model(
        modelId="amazon.titan-embed-text-v2:0",
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json",
    )
    payload = json.loads(resp["body"].read())
    return payload["embedding"]          # also: payload["inputTextTokenCount"]

vec = titan_embed("What documents are needed for a home loan?")
print(len(vec), [round(x, 4) for x in vec[:5]])
```

Sample output:

```
1024 [-0.0412, 0.0187, 0.0523, -0.0096, 0.0311]
```

Titan V2 takes **one text per call**. For bulk embedding, call in parallel threads (watch quotas) or use **batch inference** for millions of documents.

### 1.5 Generating embeddings with Cohere Embed

Cohere accepts a **list** of texts per call and needs `input_type`:
- `search_document` — when embedding chunks to store.
- `search_query` — when embedding the user's question.

```python
# cohere_embed.py
import json
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

def cohere_embed(texts: list[str], input_type: str) -> list[list[float]]:
    body = {"texts": texts, "input_type": input_type, "truncate": "END"}
    resp = brt.invoke_model(modelId="cohere.embed-multilingual-v3", body=json.dumps(body))
    return json.loads(resp["body"].read())["embeddings"]

docs = ["आधार कार्ड पते का प्रमाण है।", "PAN card is proof of identity, not address."]
doc_vecs = cohere_embed(docs, "search_document")
q_vec = cohere_embed(["Is Aadhaar valid address proof?"], "search_query")[0]

dot = lambda a, b: sum(x * y for x, y in zip(a, b))
for d, v in zip(docs, doc_vecs):
    print(f"{dot(q_vec, v):.3f}  {d}")
```

Sample output:

```
0.612  आधार कार्ड पते का प्रमाण है।
0.418  PAN card is proof of identity, not address.
```

The English question matched the Hindi sentence best — that is multilingual embedding at work.

### 1.6 Brute-force semantic search in 20 lines

Before using any database, understand the core operation: **embed query → compare with all stored vectors → return top-k**.

```python
# brute_force_search.py
import json
import numpy as np
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

def embed(text):
    r = brt.invoke_model(modelId="amazon.titan-embed-text-v2:0",
                         body=json.dumps({"inputText": text, "dimensions": 512, "normalize": True}))
    return np.array(json.loads(r["body"].read())["embedding"], dtype=np.float32)

faq = [
    "To reset your SIM PIN, dial *#*#PIN# or use the PUK code on the SIM holder.",
    "Postpaid bills are generated on the 5th of every month.",
    "International roaming can be activated from the app under Services > Roaming.",
    "If there is no network after a SIM swap, restart the phone and wait 4 hours.",
]
matrix = np.vstack([embed(t) for t in faq])        # shape: (4, 512)

def search(query, k=2):
    q = embed(query)
    scores = matrix @ q                             # dot product = cosine (normalized)
    top = np.argsort(-scores)[:k]
    return [(float(scores[i]), faq[i]) for i in top]

for score, text in search("my new sim card shows no signal"):
    print(f"{score:.3f}  {text}")
```

Sample output:

```
0.642  If there is no network after a SIM swap, restart the phone and wait 4 hours.
0.401  To reset your SIM PIN, dial *#*#PIN# or use the PUK code on the SIM holder.
```

This "flat" search is **exact** and is fine up to ~100k vectors in memory. Beyond that you need an index (Part 2).

---

## Part 2 — Intermediate

### 2.1 Chunking — the most underrated decision

Embedding models have input limits, and a vector of a 50-page document is a blurry "average" of everything. So we split documents into **chunks** and embed each chunk.

**Analogy:** If you index a whole textbook as one entry, searching "photosynthesis" returns "Biology Textbook" — useless. Index each section, and you land on the right page.

| Strategy | How | Pros | Cons | Use when |
|---|---|---|---|---|
| **Fixed-size** | N tokens/characters with overlap (e.g. 500 tokens, 10–20% overlap) | Simple, predictable | Cuts sentences/tables mid-way | Uniform plain text, quick start |
| **Recursive / separator-based** | Split by paragraphs → sentences → words until size fits | Respects natural boundaries | Uneven sizes | Most general documents |
| **Structure-aware** | Split by headings, sections, clauses, Markdown/HTML tags | Keeps logical units; great metadata | Needs parsing | Policies, contracts, manuals |
| **Semantic** | Split where embedding similarity between adjacent sentences drops | Topic-coherent chunks | More compute, tuning | Long narrative docs |
| **Hierarchical (parent-child)** | Small child chunks for search, larger parent for context | Precise search + rich context | More storage/complexity | Module 3.6 |

Chunk size trade-off:

```
 Small chunks (100–200 tokens)            Large chunks (1,000+ tokens)
 + precise matching                       + more context per hit
 - lose surrounding context               - diluted embedding, less precise
 - more vectors (storage/cost)            - more tokens sent to LLM (cost)
            Sweet spot for many docs: 300–600 tokens, 10–20% overlap
```

A recursive chunker with overlap (no external libraries):

```python
# chunker.py
import re

def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?।])\s+", text) if s.strip()]  # । = Hindi full stop

def chunk_text(text: str, max_chars: int = 1500, overlap_chars: int = 200) -> list[str]:
    """Paragraph-first, then sentence-level packing, with character overlap."""
    chunks, current = [], ""
    for para in re.split(r"\n\s*\n", text):
        pieces = [para] if len(para) <= max_chars else split_sentences(para)
        for piece in pieces:
            if len(current) + len(piece) + 1 <= max_chars:
                current = f"{current}\n{piece}".strip()
            else:
                if current:
                    chunks.append(current)
                tail = current[-overlap_chars:] if overlap_chars else ""
                current = f"{tail} {piece}".strip()
    if current:
        chunks.append(current)
    return chunks

doc = open("health_policy.txt", encoding="utf-8").read()
chunks = chunk_text(doc)
print(len(chunks), "chunks; first chunk:\n", chunks[0][:300])
```

> Rule of thumb: ~4 characters ≈ 1 token in English, so 1,500 characters ≈ 375 tokens. Use fewer characters per chunk for Indic scripts (more tokens per character).

Structure-aware chunking for policy documents — keep clause numbers as metadata:

```python
# clause_chunker.py
import re

CLAUSE = re.compile(r"^(\d+(\.\d+)*)\s+(.+)$", re.MULTILINE)   # e.g. "4.2 Waiting Period"

def chunk_by_clause(text: str, doc_id: str) -> list[dict]:
    matches = list(CLAUSE.finditer(text))
    out = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        out.append({
            "doc_id": doc_id,
            "clause": m.group(1),
            "title": m.group(3).strip(),
            "text": text[m.start():end].strip(),
        })
    return out
```

**Always store metadata with each chunk**: `doc_id`, `source_uri`, `page`, `section/clause`, `language`, `doc_type`, `effective_date`, `access_groups`. You will need it for filtering, citations, and access control.

**Contextual chunk headers:** prepend the document title and section to the chunk text *before embedding* (e.g. `"Arogya Gold Policy > 4.2 Waiting Period: ..."`). This simple trick often improves retrieval noticeably because isolated chunks lose context.

### 2.2 Vector indexes: exact vs approximate search

Comparing a query to every vector (flat search) is O(N). With 50 million vectors and 1024 dimensions, that's too slow. **Approximate Nearest Neighbor (ANN)** indexes trade a tiny bit of accuracy (**recall**) for huge speed-ups.

**HNSW (Hierarchical Navigable Small World)**

**Analogy — travelling across India.** To go from a village in Kerala to a village in Punjab, you don't walk village by village. You take a flight (top layer: few big cities), then a train (middle layer: more towns), then a bus (bottom layer: all villages). HNSW builds layers of graphs like this.

```
Layer 2 (sparse):   A ─────────────────── B
                    │                      │
Layer 1:            A ──── C ──── D ────── B
                    │      │      │        │
Layer 0 (all):      A─E─F─C─G─H─D─I─J─K─B─...   ← every vector lives here
Search: start at top layer, greedily move closer to the query, drop a layer, repeat.
```

HNSW parameters:

| Parameter | Meaning | Effect of increasing |
|---|---|---|
| `M` (`m` in OpenSearch) | Links per node | Better recall, more memory, slower build |
| `ef_construction` | Candidate list size while building | Better index quality, slower build |
| `ef_search` | Candidate list size while querying | Better recall, slower queries |

**IVF (Inverted File Index)**

**Analogy — post office PIN codes.** First divide all vectors into `nlist` clusters (PIN code areas). At query time, find the nearest few clusters (`nprobe`) and only search inside them.

```
     Cluster 1 ●●●        Cluster 2 ○○○
                ●●     q→ ○○○○   ← search only nearest nprobe clusters
     Cluster 3 ▲▲▲        Cluster 4 ■■■
```

| | Flat (exact) | HNSW | IVF |
|---|---|---|---|
| Recall | 100% | Very high (95–99%+) | High (depends on `nprobe`) |
| Query speed | Slow at scale | Very fast | Fast |
| Memory | Vectors only | Vectors + graph (high) | Lower |
| Build time | None | Slower | Needs training step (clustering) |
| Updates | Easy | Good incremental inserts | May need re-training as data drifts |
| Typical use | < 100k vectors, or with strong pre-filters | **Default choice** for most RAG | Very large, memory-constrained |

**Quantization** (e.g. product quantization, scalar/byte/binary quantization) compresses vectors to save memory (4–32x) at some recall cost. OpenSearch, pgvector (`halfvec`, `bit`), and others support variants.

### 2.3 Vector store options on AWS

| Option | What it is | Strengths | Watch outs | Good fit |
|---|---|---|---|---|
| **Amazon OpenSearch Serverless** (vector search collection) | Managed search engine with k-NN | Hybrid search (BM25 + vector), rich filters, default for Bedrock KB quick-create, scales automatically | Minimum OCU baseline cost even when idle (can be a few hundred $/month; dev/test mode with lower minimum available) | Production RAG needing hybrid search & filters |
| **Amazon OpenSearch Service** (managed clusters) | Provisioned OpenSearch | Full control, engines (FAISS, Lucene), tuning | You manage sizing | Large/steady workloads, existing OpenSearch users |
| **Aurora PostgreSQL / RDS with pgvector** | Vector extension in Postgres | SQL joins with business data, transactions, familiar, HNSW & IVFFlat | Scaling very large vector sets needs tuning | Customers already on Postgres; vectors + relational data |
| **Amazon S3 Vectors** | Vector buckets & indexes in S3 | Very low storage cost, serverless, huge scale, Bedrock KB integration | Higher query latency than in-memory DBs (sub-second), fewer query features | Large, infrequently queried corpora; cost-sensitive RAG; archive tier |
| **Amazon MemoryDB** (vector search) | In-memory, Redis/Valkey-compatible | Single-digit millisecond latency, high QPS | Memory cost; dataset must fit in memory | Real-time apps: semantic cache, fraud, recommendations |
| **Amazon DocumentDB / Neptune Analytics** | Vector search in document DB / graph | Fits existing stacks; Neptune for GraphRAG | Narrower use | Existing users; graph use cases |
| **Pinecone, Redis Enterprise Cloud, MongoDB Atlas, Weaviate** | Third-party (several integrate with Bedrock KB) | Mature features, customer may already use them | Data leaves AWS account boundary; separate contract | Customer standard is already one of these |

Decision helper:

```
Need hybrid keyword + vector search, rich filters?  ──► OpenSearch (Serverless or managed)
Already on Postgres, want SQL joins & simplicity?   ──► Aurora PostgreSQL + pgvector
Huge corpus, low QPS, lowest cost?                  ──► S3 Vectors (optionally tiered with OpenSearch)
Ultra-low latency, high QPS, fits in RAM?           ──► MemoryDB
Customer mandates Pinecone/MongoDB/etc.?            ──► Use it (check Bedrock KB support)
```

### 2.4 Aurora PostgreSQL + pgvector

```sql
-- schema.sql  (run on Aurora PostgreSQL 15+/16+ with pgvector available)
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS doc_chunks (
    id            BIGSERIAL PRIMARY KEY,
    doc_id        TEXT NOT NULL,
    chunk_index   INT  NOT NULL,
    content       TEXT NOT NULL,
    source_uri    TEXT,
    department    TEXT,                 -- metadata for filtering
    language      TEXT DEFAULT 'en',
    access_groups TEXT[] DEFAULT '{}',  -- for document-level security
    embedding     vector(1024) NOT NULL
);

-- HNSW index using cosine distance (operator <=>)
CREATE INDEX IF NOT EXISTS doc_chunks_embedding_hnsw
    ON doc_chunks USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS doc_chunks_department ON doc_chunks (department);
```

pgvector operators:

| Operator | Meaning | Index ops class |
|---|---|---|
| `<->` | L2 distance | `vector_l2_ops` |
| `<#>` | **Negative** inner product | `vector_ip_ops` |
| `<=>` | Cosine distance (1 − cosine similarity) | `vector_cosine_ops` |

Python: insert and query with filters.

```python
# pgvector_demo.py — pip install "psycopg[binary]" pgvector numpy boto3
import json
import boto3
import numpy as np
import psycopg
from pgvector.psycopg import register_vector

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

def embed(text: str) -> np.ndarray:
    r = brt.invoke_model(modelId="amazon.titan-embed-text-v2:0",
                         body=json.dumps({"inputText": text, "dimensions": 1024, "normalize": True}))
    return np.array(json.loads(r["body"].read())["embedding"], dtype=np.float32)

# In production, fetch credentials from Secrets Manager or use IAM database auth.
conn = psycopg.connect("host=my-aurora.cluster-xxxx.us-east-1.rds.amazonaws.com "
                       "dbname=rag user=rag_app password=*** sslmode=require", autocommit=True)
register_vector(conn)          # lets us pass numpy arrays as vector values

chunks = [
    ("POL-HEALTH-2024", 0, "Waiting period for pre-existing diseases is 36 months.", "claims", ["claims", "underwriting"]),
    ("POL-HEALTH-2024", 1, "Room rent is capped at 1% of sum insured per day.", "claims", ["claims"]),
    ("HR-LEAVE-2024", 0, "Employees get 24 days of earned leave per year.", "hr", ["hr"]),
]
with conn.cursor() as cur:
    for doc_id, idx, text, dept, groups in chunks:
        cur.execute(
            """INSERT INTO doc_chunks (doc_id, chunk_index, content, department, access_groups, embedding)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (doc_id, idx, text, dept, groups, embed(text)),
        )

def search(query: str, user_groups: list[str], department: str | None = None, k: int = 3):
    sql = """
        SELECT doc_id, content, 1 - (embedding <=> %(q)s) AS cosine_sim
        FROM doc_chunks
        WHERE access_groups && %(groups)s              -- user shares at least one group
          AND (%(dept)s::text IS NULL OR department = %(dept)s)
        ORDER BY embedding <=> %(q)s
        LIMIT %(k)s
    """
    with conn.cursor() as cur:
        cur.execute("SET hnsw.ef_search = 100")        # higher = better recall
        cur.execute(sql, {"q": embed(query), "groups": user_groups, "dept": department, "k": k})
        return cur.fetchall()

for row in search("How long before pre-existing illness is covered?", user_groups=["claims"]):
    print(f"{row[2]:.3f}  {row[0]}  {row[1]}")
```

Sample output:

```
0.681  POL-HEALTH-2024  Waiting period for pre-existing diseases is 36 months.
0.402  POL-HEALTH-2024  Room rent is capped at 1% of sum insured per day.
```

The HR chunk is never returned to a claims user, even if it were semantically close — that is **document-level security via metadata filtering**.

> **Filtering + ANN gotcha:** With HNSW, PostgreSQL applies the `WHERE` filter *after* the index finds `ef_search` candidates. A very selective filter may return fewer than `k` rows. Fixes: raise `hnsw.ef_search`, use partial indexes per tenant, or (pgvector 0.8+) enable iterative index scans (`SET hnsw.iterative_scan = relaxed_order`).

### 2.5 OpenSearch Serverless vector search

Create a **vector search** collection (console or IaC) with encryption, network, and data access policies. Then:

```python
# opensearch_vectors.py — pip install opensearch-py boto3
import json
import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection, AWSV4SignerAuth

REGION = "us-east-1"
HOST = "abc123xyz.us-east-1.aoss.amazonaws.com"     # collection endpoint without https://
INDEX = "policy-chunks"

credentials = boto3.Session().get_credentials()
auth = AWSV4SignerAuth(credentials, REGION, "aoss")   # "aoss" = OpenSearch Serverless
client = OpenSearch(hosts=[{"host": HOST, "port": 443}], http_auth=auth,
                    use_ssl=True, verify_certs=True, connection_class=RequestsHttpConnection,
                    timeout=60)

brt = boto3.client("bedrock-runtime", region_name=REGION)
def embed(text):
    r = brt.invoke_model(modelId="amazon.titan-embed-text-v2:0",
                         body=json.dumps({"inputText": text, "dimensions": 1024, "normalize": True}))
    return json.loads(r["body"].read())["embedding"]

# 1. Create index with a knn_vector field (FAISS engine, HNSW, inner product on normalized vectors)
if not client.indices.exists(index=INDEX):
    client.indices.create(index=INDEX, body={
        "settings": {"index": {"knn": True}},
        "mappings": {"properties": {
            "embedding": {"type": "knn_vector", "dimension": 1024,
                          "method": {"name": "hnsw", "engine": "faiss", "space_type": "innerproduct",
                                     "parameters": {"m": 16, "ef_construction": 128}}},
            "content": {"type": "text"},                 # also enables BM25 keyword search
            "doc_id": {"type": "keyword"},
            "department": {"type": "keyword"},
            "access_groups": {"type": "keyword"},
        }},
    })

# 2. Index documents (we let OpenSearch assign document IDs; keep your own doc_id field for updates/deletes)
docs = [
    {"doc_id": "POL-1", "department": "claims", "access_groups": ["claims"],
     "content": "Cataract surgery is covered after a 24-month waiting period."},
    {"doc_id": "POL-2", "department": "claims", "access_groups": ["claims", "sales"],
     "content": "Maternity benefits are covered after 9 months of continuous coverage."},
]
for d in docs:
    client.index(index=INDEX, body={**d, "embedding": embed(d["content"])})

# 3. k-NN query with an efficient filter (applied during the search)
query = {
    "size": 3,
    "_source": ["doc_id", "content"],
    "query": {"knn": {"embedding": {
        "vector": embed("When is cataract operation covered?"),
        "k": 3,
        "filter": {"bool": {"must": [
            {"term": {"department": "claims"}},
            {"terms": {"access_groups": ["claims"]}},
        ]}},
    }}},
}
# Note: newly indexed docs in Serverless can take a short time to become searchable.
for hit in client.search(index=INDEX, body=query)["hits"]["hits"]:
    print(f"{hit['_score']:.3f}  {hit['_source']['doc_id']}  {hit['_source']['content']}")
```

Sample output:

```
1.712  POL-1  Cataract surgery is covered after a 24-month waiting period.
1.298  POL-2  Maternity benefits are covered after 9 months of continuous coverage.
```

(OpenSearch converts raw inner-product values into scores, so scores are not plain cosine values — compare them relatively.)

IAM / data access: the caller needs `aoss:APIAccessAll` on the collection **and** a matching **data access policy** inside OpenSearch Serverless granting index permissions to that IAM principal. Forgetting the data access policy is the #1 cause of `403` errors.

### 2.6 Amazon S3 Vectors

S3 Vectors adds **vector buckets** and **vector indexes** to S3 — very cheap storage for large vector sets, with sub-second queries and metadata filters. It integrates as a vector store for Bedrock Knowledge Bases and can be paired with OpenSearch for a hot/cold tier.

```python
# s3_vectors_demo.py — requires a recent boto3 with the "s3vectors" client
import json
import boto3

REGION = "us-east-1"
s3v = boto3.client("s3vectors", region_name=REGION)
brt = boto3.client("bedrock-runtime", region_name=REGION)
BUCKET, INDEX = "acme-rag-vectors", "policies"

def embed(text):
    r = brt.invoke_model(modelId="amazon.titan-embed-text-v2:0",
                         body=json.dumps({"inputText": text, "dimensions": 1024, "normalize": True}))
    return json.loads(r["body"].read())["embedding"]

s3v.create_vector_bucket(vectorBucketName=BUCKET)
s3v.create_index(vectorBucketName=BUCKET, indexName=INDEX,
                 dataType="float32", dimension=1024, distanceMetric="cosine")

texts = {
    "pol-1#0": ("Cataract surgery is covered after 24 months.", "claims"),
    "hr-1#0": ("Earned leave is 24 days per year.", "hr"),
}
s3v.put_vectors(vectorBucketName=BUCKET, indexName=INDEX, vectors=[
    {"key": key, "data": {"float32": embed(text)},
     "metadata": {"department": dept, "source_text": text}}
    for key, (text, dept) in texts.items()
])

resp = s3v.query_vectors(
    vectorBucketName=BUCKET, indexName=INDEX,
    queryVector={"float32": embed("cataract operation waiting time")},
    topK=3,
    filter={"department": "claims"},          # metadata filter
    returnDistance=True, returnMetadata=True,
)
for v in resp["vectors"]:
    print(f"{v['distance']:.3f}  {v['key']}  {v['metadata']['source_text']}")
```

Sample output (cosine **distance**: lower is closer):

```
0.318  pol-1#0  Cataract surgery is covered after 24 months.
```

### 2.7 MemoryDB vector search (brief)

MemoryDB supports vector search with Redis/Valkey-style commands, keeping the index in memory for very low latency:

```
FT.CREATE idx:faq ON HASH PREFIX 1 faq: SCHEMA
    question TEXT
    category TAG
    embedding VECTOR HNSW 6 TYPE FLOAT32 DIM 1024 DISTANCE_METRIC COSINE

FT.SEARCH idx:faq "(@category:{billing})=>[KNN 3 @embedding $vec AS score]"
    PARAMS 2 vec <1024 float32 bytes> DIALECT 2
```

A classic FDE use case is a **semantic cache**: embed incoming questions; if a previous question is within a similarity threshold, return the cached answer and skip the LLM call.

---

## Part 3 — Advanced / Production

### 3.1 Sizing and cost estimation

Raw vector storage: `num_vectors × dimensions × 4 bytes` (float32).

```python
# sizing.py
def vector_storage_gb(num_vectors: int, dims: int, bytes_per_value: int = 4, overhead: float = 1.5) -> float:
    """overhead ~1.5-2x for HNSW graph + metadata (rough)."""
    return num_vectors * dims * bytes_per_value * overhead / 1024**3

for dims in (1024, 512, 256):
    print(f"10M vectors @ {dims:4d} dims ≈ {vector_storage_gb(10_000_000, dims):6.1f} GB")
```

Sample output:

```
10M vectors @ 1024 dims ≈   57.2 GB
10M vectors @  512 dims ≈   28.6 GB
10M vectors @  256 dims ≈   14.3 GB
```

Embedding cost: Titan V2 is roughly **$0.02 per 1M input tokens** (check pricing). Embedding 100,000 pages × 650 tokens = 65M tokens ≈ **$1.30** — embeddings are cheap; the **vector store** and the **LLM generation** usually dominate cost.

Lower dimensions (Titan V2 at 512 or 256) cut storage and speed up search with a modest accuracy drop — measure on your eval set. Titan V2 reports ~97% (512) and ~94% (256) retrieval accuracy relative to 1024 dims on its benchmarks.

### 3.2 Measuring retrieval quality

Never pick chunk sizes or embedding models by guesswork. Build a small **retrieval eval set**: questions + the IDs of chunks that answer them.

| Metric | Meaning |
|---|---|
| **Recall@k** | Fraction of questions where a correct chunk appears in the top k |
| **MRR (Mean Reciprocal Rank)** | Average of 1/rank of first correct chunk — rewards correct chunk ranked high |
| **nDCG@k** | Graded relevance with position discount |
| **ANN recall** | Fraction of true (exact) nearest neighbors returned by the ANN index |

```python
# retrieval_eval.py
def recall_at_k(results: dict[str, list[str]], gold: dict[str, set[str]], k: int) -> float:
    hits = sum(1 for q, ids in results.items() if gold[q] & set(ids[:k]))
    return hits / len(results)

def mrr(results, gold):
    total = 0.0
    for q, ids in results.items():
        for rank, cid in enumerate(ids, start=1):
            if cid in gold[q]:
                total += 1 / rank
                break
    return total / len(results)

results = {"q1": ["c7", "c2", "c9"], "q2": ["c4", "c1", "c3"], "q3": ["c8", "c6", "c5"]}
gold = {"q1": {"c2"}, "q2": {"c4"}, "q3": {"c1"}}
print(f"Recall@3={recall_at_k(results, gold, 3):.2f}  MRR={mrr(results, gold):.2f}")
# Recall@3=0.67  MRR=0.50
```

Run the same eval for: chunk size 300 vs 600 tokens, Titan vs Cohere, 1024 vs 512 dims, with vs without contextual headers. Pick with data.

### 3.3 Multi-tenancy and access control patterns

| Pattern | How | Pros | Cons |
|---|---|---|---|
| **Metadata filter per query** | `tenant_id` / `access_groups` field; filter every query | One index, simple | One bug = data leak; must enforce in backend, never trust client |
| **Index per tenant** | Separate index/collection/table per customer | Strong isolation, easy delete | Many indexes to manage; cost |
| **Row-level security (Postgres)** | RLS policies using session variable | Enforced by DB | Postgres-specific; HNSW filter caveats |
| **Account per tenant** | Separate AWS accounts | Strongest isolation | Highest overhead |

Golden rule: **derive the filter from the authenticated identity on the server side** (e.g., from Cognito JWT groups), never from a parameter sent by the browser.

### 3.4 Operational concerns

| Concern | Practice |
|---|---|
| Re-embedding | Store `embedding_model_id` and `dims` with each vector; re-embed everything on model change (blue/green index) |
| Updates & deletes | Use deterministic chunk IDs (`doc_id#chunk_no`); on document update delete old chunks first |
| Freshness | Event-driven ingestion (S3 event → SQS → Lambda) |
| Index rebuilds | HNSW tolerates inserts; IVF may need re-training; schedule rebuilds off-peak |
| Backups | Aurora snapshots; OpenSearch snapshots; S3 versioning for source docs (re-ingest is often simplest) |
| Encryption | KMS at rest; TLS in transit; VPC endpoints for OpenSearch Serverless / Aurora in private subnets |
| Observability | Log query, filters, top-k IDs and scores (careful with PII), latency |

---

## Real-world FDE scenario

**Customer:** "Bharat Telecom", 40 million subscribers. They want a support assistant for 6,000 call-center agents that searches **2.5 million** documents: troubleshooting guides, tariff circulars (some in Hindi, Tamil, Bengali), and 2 years of resolved tickets.

**Requirements:** < 1.5s retrieval latency, agents see only their circle's (region's) tariffs, ticket data must be filterable by product and date, cost-sensitive.

**FDE analysis:**

1. **Volume:** 2.5M documents → ~30M chunks (avg 12 per doc). At 1024 dims ≈ 170 GB with index overhead.
2. **Embedding model:** eval of 200 real agent queries (40% Hinglish/Hindi). Cohere Embed Multilingual: Recall@5 = 0.86; Titan V2 (1024): 0.83; Titan V2 (512): 0.81. Chose **Cohere multilingual** for the guides/circulars (quality), knowing that it needs separate `search_query` / `search_document` input types.
3. **Storage tiering:**
   - Hot tier — current guides and circulars (~3M chunks) in **OpenSearch Serverless** with hybrid search (agents often search exact tariff codes like "RC-349").
   - Cold tier — old tickets (~27M chunks) in **S3 Vectors** (queried only when agent clicks "search past tickets"; ~500ms acceptable).
4. **Chunking:** structure-aware for circulars (one chunk per clause, with circle and effective date as metadata); ticket = one chunk (problem + resolution) with product, date, circle metadata.
5. **Access control:** `circle` field derived from agent's Cognito group in the backend; every query carries a mandatory filter. Pen-test confirmed agents cannot query other circles.
6. **Cost:** Embedding 30M chunks × ~250 tokens ≈ 7.5B tokens — the FDE used **batch inference** where supported and parallel workers with quota increases otherwise, finished in 3 days.

**Trade-offs accepted:** Two stores add complexity (two query paths), but S3 Vectors cut storage cost for the 27M ticket chunks by an order of magnitude versus keeping them all in an in-memory index.

---

## Common mistakes & how to avoid them

| Mistake | Symptom | Fix |
|---|---|---|
| Mixing embeddings from different models/dimensions | Garbage results | Store model ID + dims; one model per index; re-embed on change |
| Using `search_document` for queries (Cohere) | Lower relevance | `search_query` for queries, `search_document` for chunks |
| Wrong distance metric for index vs vectors | Poor ranking | Normalize + inner product/cosine consistently |
| Chunks too large ("whole PDF") | Vague matches, high LLM cost | 300–600 tokens, structure-aware |
| Chunks too small (one sentence) | Missing context, fragmented answers | Add overlap / parent-child |
| No metadata stored | Can't filter, cite, or delete | Store doc_id, source, page, section, ACL fields |
| Filtering on the client side | Data leakage | Server-side filters from authenticated identity |
| Post-filter with small k | Fewer results than requested | Efficient filtering (OpenSearch FAISS filter), raise ef_search, iterative scans |
| Forgetting OpenSearch Serverless data access policy | 403 Forbidden | Create data access policy for the IAM role |
| Choosing the vector DB by popularity | Overpaying or missing features | Decide on hybrid need, scale, latency, existing stack, cost |
| No retrieval evaluation | "It feels worse" debates | Recall@k / MRR on a labeled set |

---

## Best practices / strategies

1. **Evaluate retrieval separately from generation.** If the right chunk is not retrieved, no prompt will fix the answer.
2. **Start with Titan V2 (1024, normalized) or Cohere multilingual**, measure, then optimize dims.
3. **Use structure-aware chunking + contextual headers** for business documents; keep clause/page numbers for citations.
4. **Make chunk IDs deterministic** so updates and deletes are easy.
5. **Metadata is a first-class citizen:** plan your filter fields (tenant, ACL, doc type, date, language) before ingestion.
6. **Prefer the customer's existing platform** when it meets requirements (Postgres shop → pgvector).
7. **Hybrid search** (keyword + vector) when users search codes, IDs, or exact phrases (Module 3.6).
8. **Tier storage** by access pattern: hot in OpenSearch/MemoryDB, cold in S3 Vectors.
9. **Load-test with realistic filters** — filters change ANN performance dramatically.
10. **Plan re-embedding**: it will happen (new model, new chunking). Keep raw text + metadata in S3 as the source of truth.

---

## Hands-on labs

> **Prerequisites:** Python 3.11+, `pip install -U boto3 numpy`. Bedrock access to Titan Text Embeddings V2 (and Cohere Embed for Lab 2). **Cost notes:** Embeddings cost cents. **OpenSearch Serverless has a minimum hourly OCU charge** (can be ~$0.24 per OCU-hour; dev/test collections use fewer OCUs) — delete the collection after Lab 4. Aurora Serverless v2 also bills while running — use the smallest capacity and delete afterwards. S3 Vectors costs are very low for lab sizes.

### Lab 1 (Easy) — Semantic FAQ search in memory

**Acceptance criteria:**
- Embed 20 FAQ entries (write your own: banking or telecom) with Titan V2 (512 dims, normalized).
- Search function returns top-3 with scores.
- 5 test queries using different wording from the FAQ all return the correct FAQ in top-3.

<details><summary>Solution</summary>

Use `brute_force_search.py` from section 1.6 with 20 entries. Write test queries as paraphrases (e.g. FAQ "How to block a lost debit card" ↔ query "I misplaced my ATM card, what to do"). Assert:

```python
tests = {"I misplaced my ATM card, what to do": 3, "when does my bill get generated": 1}
for q, expected_idx in tests.items():
    top_ids = [faq.index(t) for _, t in search(q, k=3)]
    assert expected_idx in top_ids, (q, top_ids)
print("all passed")
```
</details>

### Lab 2 (Medium) — Compare embedding models and dimensions

**Acceptance criteria:**
- Same 30 chunks and 15 labeled queries (include 5 Hindi or Hinglish queries).
- Compute Recall@3 and MRR for: Titan V2 1024, Titan V2 256, Cohere multilingual.
- One-paragraph recommendation with numbers.

<details><summary>Solution</summary>

Write `embed_titan(text, dims)` and `embed_cohere(texts, input_type)` (sections 1.4–1.5). For each configuration build a matrix of chunk vectors, run queries, collect ranked chunk IDs, then use `recall_at_k` and `mrr` from section 3.2. Typical outcome: Cohere multilingual wins on Hindi queries; Titan 256 is slightly lower than 1024 but 4x smaller. Recommendation should balance quality, storage, and the customer's language mix.
</details>

### Lab 3 (Medium) — pgvector with metadata filtering and ACLs

**Acceptance criteria:**
- Postgres with pgvector (Aurora PostgreSQL, RDS, or local Docker `pgvector/pgvector:pg16` for practice).
- Table + HNSW index from section 2.4; at least 30 chunks across 3 departments.
- Search function enforces `access_groups` filter; a test proves an HR-only chunk is never returned for a claims user.
- Print query plan (`EXPLAIN`) showing the HNSW index is used.

<details><summary>Solution</summary>

Local practice: `docker run -d -e POSTGRES_PASSWORD=pw -p 5432:5432 pgvector/pgvector:pg16`. Run `schema.sql`, insert with `pgvector_demo.py`. Test:

```python
rows = search("How many days of earned leave?", user_groups=["claims"])
assert all(r[0] != "HR-LEAVE-2024" for r in rows)
```

Query plan:

```python
with conn.cursor() as cur:
    cur.execute("EXPLAIN SELECT id FROM doc_chunks ORDER BY embedding <=> %s LIMIT 5", (embed("test"),))
    print("\n".join(r[0] for r in cur.fetchall()))   # look for "Index Scan using doc_chunks_embedding_hnsw"
```

With very few rows the planner may choose a sequential scan; `SET enable_seqscan = off` for the demonstration.
</details>

### Lab 4 (Hard) — OpenSearch Serverless vector collection end-to-end

**Acceptance criteria:**
- Create a vector search collection with encryption, network, and data access policies (console or boto3 `opensearchserverless` client).
- Create the k-NN index and load 50 chunks from a real public PDF (e.g. an IRDAI or RBI circular you converted to text).
- Run a filtered k-NN query and a plain BM25 `match` query for the same question; compare results.
- Delete the collection at the end.

<details><summary>Solution</summary>

Policies with boto3:

```python
import json, boto3
aoss = boto3.client("opensearchserverless", region_name="us-east-1")
name = "rag-lab"
role_arn = "arn:aws:iam::123456789012:role/MyLabRole"   # or your user ARN

aoss.create_security_policy(name=f"{name}-enc", type="encryption", policy=json.dumps(
    {"Rules": [{"ResourceType": "collection", "Resource": [f"collection/{name}"]}], "AWSOwnedKey": True}))
aoss.create_security_policy(name=f"{name}-net", type="network", policy=json.dumps(
    [{"Rules": [{"ResourceType": "collection", "Resource": [f"collection/{name}"]},
                {"ResourceType": "dashboard", "Resource": [f"collection/{name}"]}], "AllowFromPublic": True}]))
aoss.create_access_policy(name=f"{name}-access", type="data", policy=json.dumps([{
    "Rules": [{"ResourceType": "index", "Resource": [f"index/{name}/*"], "Permission": ["aoss:*"]},
              {"ResourceType": "collection", "Resource": [f"collection/{name}"], "Permission": ["aoss:*"]}],
    "Principal": [role_arn]}]))
c = aoss.create_collection(name=name, type="VECTORSEARCH", standbyReplicas="DISABLED")
print(c["createCollectionDetail"]["id"])   # wait until ACTIVE, then get endpoint via batch_get_collection
```

Use `AllowFromPublic` only for labs; production uses VPC endpoints. Then run `opensearch_vectors.py`. BM25 query: `{"query": {"match": {"content": "cataract waiting period"}}}`. Cleanup: `aoss.delete_collection(id=...)` and delete policies.
</details>

### Lab 5 (Medium) — S3 Vectors as a low-cost tier

**Acceptance criteria:**
- Create a vector bucket and index (1024 dims, cosine).
- Insert 100 vectors with metadata `{"department", "year"}`.
- Query with and without a metadata filter; measure latency for 20 queries (p50/p95).
- Delete index and bucket at the end.

<details><summary>Solution</summary>

Use `s3_vectors_demo.py`. Batch `put_vectors` calls (e.g. 50 vectors per call). Latency:

```python
import time, statistics
query_vecs = [embed(q) for q in queries]          # pre-compute so we time only the vector query
lat = []
for vec in query_vecs:
    t = time.perf_counter()
    s3v.query_vectors(vectorBucketName=BUCKET, indexName=INDEX, queryVector={"float32": vec},
                      topK=5, filter={"department": "claims"}, returnMetadata=True)
    lat.append((time.perf_counter() - t) * 1000)
lat.sort()
print(f"p50={statistics.median(lat):.0f}ms p95={lat[int(0.95 * len(lat)) - 1]:.0f}ms")
```

Cleanup: `s3v.delete_index(...)`, `s3v.delete_vector_bucket(...)`.
</details>

---

## Interview questions

<details><summary>1. What is an embedding and why does semantic search work better than keyword search for support queries?</summary>

An embedding is a fixed-length vector produced by a model so that texts with similar meaning are close in vector space. Semantic search compares query and document vectors, so it matches paraphrases and synonyms ("no signal on new SIM" ↔ "network issue after SIM swap") that keyword search misses. Keyword search is still better for exact codes and IDs, which is why hybrid search is common.
</details>

<details><summary>2. Cosine similarity vs dot product vs L2 — which do you use?</summary>

Use the metric the embedding model was trained for. With normalized vectors, cosine and dot product are equal and L2 gives the same ranking, so normalized + inner product is efficient. Keep the index metric consistent with how vectors were generated.
</details>

<details><summary>3. Explain HNSW and its key parameters.</summary>

HNSW builds a multi-layer proximity graph: sparse top layers for long jumps, dense bottom layer with all vectors. Search greedily navigates from the top layer down. `M` controls links per node (recall vs memory), `ef_construction` controls build quality, `ef_search` controls query-time candidate list size (recall vs latency). It's the default ANN choice for most RAG systems.
</details>

<details><summary>4. How do you choose chunk size?</summary>

Start with structure-aware chunks of ~300–600 tokens with 10–20% overlap, include contextual headers and metadata, then evaluate Recall@k/MRR on labeled queries and compare alternatives. Smaller chunks give precision but lose context; larger chunks give context but dilute embeddings and increase LLM tokens. Parent-child chunking combines both.
</details>

<details><summary>5. OpenSearch Serverless vs Aurora pgvector vs S3 Vectors — how do you decide?</summary>

OpenSearch: hybrid search, rich filtering, high QPS — best general RAG store, but has baseline OCU cost. Aurora pgvector: best when the customer already runs Postgres and wants SQL joins/transactions with vectors; moderate scale. S3 Vectors: lowest-cost storage for very large, lower-QPS corpora with sub-second latency; fewer features. MemoryDB for ultra-low-latency in-memory use cases. Decide on scale, latency, hybrid needs, existing skills, and cost.
</details>

<details><summary>6. How do you implement document-level security in vector search?</summary>

Store ACL metadata (groups, tenant, classification) on each chunk at ingestion, derived from the source system's permissions. At query time, the backend derives filters from the authenticated identity (e.g. Cognito groups) and applies them inside the vector query (pre-/efficient filtering). Never trust filters from the client. For strict isolation use index-per-tenant or account-per-tenant. Test with negative cases.
</details>

<details><summary>7. Your filtered vector query returns only 2 results when k=10. Why?</summary>

The ANN index retrieved candidates first and the filter removed most of them (post-filtering). Fixes: use engines with efficient/pre-filtering (OpenSearch FAISS/Lucene filter in the knn clause), increase `ef_search`/k candidates, pgvector iterative scans, partition indexes by the filter field, or use separate indexes per tenant.
</details>

<details><summary>8. The customer wants to switch embedding models. What's the plan?</summary>

Evaluate the new model on the retrieval eval set. If better, build a new index (blue/green), re-embed all chunks from the source-of-truth text in S3 (batch inference/parallel workers), validate metrics, switch the query path to the new model and index atomically, then delete the old index. Queries and documents must use the same model.
</details>

---

## Self-check

1. Why can't you compare a Titan vector with a Cohere vector? *(Different models create different vector spaces.)*
2. With normalized vectors, which metrics give the same ranking? *(Cosine, dot product, and L2.)*
3. Which HNSW parameter do you raise at query time to improve recall? *(`ef_search`.)*
4. What metadata would you store for a policy clause chunk? *(doc_id, source URI, page, clause number, effective date, language, access groups.)*
5. Which AWS option is best for 500M rarely queried vectors at minimum cost? *(Amazon S3 Vectors.)*

---

## Further reading

- Amazon Titan Text Embeddings: https://docs.aws.amazon.com/bedrock/latest/userguide/titan-embedding-models.html
- Cohere Embed models on Bedrock: https://docs.aws.amazon.com/bedrock/latest/userguide/model-parameters-embed.html
- OpenSearch Serverless vector search: https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless-vector-search.html
- OpenSearch k-NN plugin docs: https://opensearch.org/docs/latest/search-plugins/knn/index/
- Aurora PostgreSQL pgvector: https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/AuroraPostgreSQL.VectorDB.html
- pgvector on GitHub: https://github.com/pgvector/pgvector
- Amazon S3 Vectors: https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors.html
- MemoryDB vector search: https://docs.aws.amazon.com/memorydb/latest/devguide/vector-search.html
- Vector store options for Bedrock Knowledge Bases: https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-setup.html
- AWS Prescriptive Guidance — Choosing an AWS vector database for RAG: https://docs.aws.amazon.com/prescriptive-guidance/latest/choosing-an-aws-vector-database-for-rag-use-cases/introduction.html
- HNSW paper (Malkov & Yashunin): https://arxiv.org/abs/1603.09320
