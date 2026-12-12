# Module 3.6 — Advanced RAG

> Phase 3 · GenAI on AWS | Level: Beginner → Advanced | Est. time: 14 hours

---

## Why this matters for an FDE

A basic RAG demo works in one afternoon. Then the customer's real users arrive and:

- They search for **"RC-349 tariff"** and vector search returns a different plan (exact codes need keyword search).
- They ask **"compare the cataract limits of Gold and Silver plans"** (needs multiple retrievals).
- They ask **vague questions** ("what about the waiting thing?").
- The answer lives in a **table** or a **scanned chart**.
- A branch manager in Pune sees a document meant **only for the audit team** (security incident!).
- They ask **"how many claims above ₹5 lakh were rejected last quarter?"** — which is a SQL question, not a document question.

Closing the gap from "70% demo" to "90%+ production" is where FDEs earn their reputation. This module gives you the toolbox — hybrid search, reranking, query transformation, smarter chunking, access control, multimodal, GraphRAG, text-to-SQL — and a **systematic debugging method** so you apply the right tool to the right failure.

---

## Learning objectives

- [ ] Implement hybrid search (BM25 + vector) and fuse results with Reciprocal Rank Fusion.
- [ ] Add reranking with the Bedrock Rerank API (Cohere Rerank / Amazon Rerank) and inside Knowledge Bases.
- [ ] Apply query rewriting, HyDE, multi-query, and query decomposition.
- [ ] Implement parent-child / hierarchical chunking and semantic chunking (custom and in Knowledge Bases).
- [ ] Design metadata filtering and document-level security per user.
- [ ] Handle tables and images (multimodal RAG).
- [ ] Explain GraphRAG and when it helps.
- [ ] Route structured-data questions to text-to-SQL safely.
- [ ] Diagnose RAG failures with a systematic checklist and metrics.

---

## Part 1 — Basics

### 1.1 Where basic RAG fails

```
             Question
                │
   ┌────────────▼────────────┐   F1: vague / multi-part question
   │  Query understanding     │
   └────────────┬────────────┘
   ┌────────────▼────────────┐   F2: exact codes, names, IDs missed by vectors
   │  Retrieval (top-k)       │   F3: right chunk ranked #14, not in top 5
   └────────────┬────────────┘   F4: chunk too small / fact split across chunks
   ┌────────────▼────────────┐   F5: wrong documents (no filter / ACL leak)
   │  Context assembly        │   F6: noisy context, lost in the middle
   └────────────┬────────────┘
   ┌────────────▼────────────┐   F7: answer not faithful to sources
   │  Generation              │   F8: data was in a table/image, never parsed
   └─────────────────────────┘   F9: question needs SQL/aggregation, not text
```

| Failure | Advanced technique |
|---|---|
| F1 vague / multi-part | Query rewriting, multi-query, decomposition |
| F2 exact terms | **Hybrid search** (BM25 + vector) |
| F3 bad ranking | **Reranking** |
| F4 context fragments | Parent-child / hierarchical chunking, semantic chunking |
| F5 wrong docs | Metadata filtering, document-level security |
| F6 noisy context | Reranking + smaller k, context compression |
| F7 unfaithful | Better prompts, grounding checks (Guardrails), citations |
| F8 tables / images | Multimodal parsing (Textract tables, BDA, vision models) |
| F9 numbers / aggregation | Text-to-SQL routing, structured data KB |

### 1.2 Hybrid search — the intuition

**Analogy — two shop assistants.** One assistant (BM25 keyword search) remembers **exact product codes** perfectly but does not understand descriptions. The other (vector search) understands **what you mean** but forgets exact codes. Ask both and combine their answers.

| Query | Keyword (BM25) | Vector | Winner |
|---|---|---|---|
| "RC-349 plan validity" | Finds "RC-349" exactly | May return other plans | Keyword |
| "my phone shows no bars after new SIM" | Misses "network issue after SIM swap" | Understands | Vector |
| "Section 80D deduction for parents" | Finds "80D" | Finds "tax benefit health insurance parents" | Both — hybrid best |

**BM25** scores a document higher when it contains query words that are **rare** in the corpus (like "RC-349") many times, with adjustment for document length.

### 1.3 Reciprocal Rank Fusion (RRF)

BM25 scores and vector scores are on different scales, so you can't just add them. **RRF** uses only the **rank** positions:

```
RRF_score(doc) = Σ over result lists  1 / (k + rank_in_that_list)      (k usually 60)
```

```python
# rrf.py
def reciprocal_rank_fusion(result_lists: list[list[str]], k: int = 60, top_n: int = 5) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for results in result_lists:
        for rank, doc_id in enumerate(results, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

bm25 = ["tariff-RC349", "tariff-RC399", "faq-validity", "tariff-RC249"]
vector = ["faq-validity", "tariff-RC349", "faq-recharge", "tariff-RC399"]
for doc, s in reciprocal_rank_fusion([bm25, vector]):
    print(f"{s:.4f}  {doc}")
```

Sample output:

```
0.0325  tariff-RC349
0.0323  faq-validity
0.0318  tariff-RC399
0.0159  faq-recharge
0.0156  tariff-RC249
```

Documents that rank well in **both** lists rise to the top.

### 1.4 Reranking — the intuition

Vector search uses a **bi-encoder**: question and chunk are embedded **separately**, then compared. Fast, but shallow. A **reranker** is a **cross-encoder**: it reads the question and a chunk **together** and outputs a relevance score. Much more accurate, but slower — so you use it only on the top 20–50 candidates.

```
 Query ──► Vector / hybrid search ──► top 30 candidates (fast, recall-focused)
                                            │
                                            ▼
                               Reranker (cross-encoder, precise)
                                            │
                                            ▼
                                     top 5 → LLM prompt
```

**Analogy:** A recruiter screens 500 CVs with keyword filters (fast) to get 30, then a hiring manager actually reads those 30 carefully (slow but accurate) and picks 5 to interview.

---

## Part 2 — Intermediate

### 2.1 Hybrid search in practice

**Option A — Bedrock Knowledge Bases:** set `overrideSearchType="HYBRID"` (supported with OpenSearch-based and some other stores; check docs).

```python
resp = kb_rt.retrieve(
    knowledgeBaseId=KB_ID,
    retrievalQuery={"text": "RC-349 plan validity"},
    retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": 8, "overrideSearchType": "HYBRID"}},
)
```

**Option B — OpenSearch, client-side RRF** (works on Serverless and managed; no pipeline setup needed):

```python
# hybrid_opensearch.py — assumes `client` and `embed()` from Module 3.4 section 2.5
def bm25_search(query: str, k: int, flt: list[dict]) -> list[dict]:
    body = {"size": k, "_source": ["doc_id", "content"],
            "query": {"bool": {"must": [{"match": {"content": query}}], "filter": flt}}}
    return client.search(index=INDEX, body=body)["hits"]["hits"]

def vector_search(query: str, k: int, flt: list[dict]) -> list[dict]:
    body = {"size": k, "_source": ["doc_id", "content"],
            "query": {"knn": {"embedding": {"vector": embed(query), "k": k,
                                            "filter": {"bool": {"filter": flt}}}}}}
    return client.search(index=INDEX, body=body)["hits"]["hits"]

def hybrid_search(query: str, user_groups: list[str], k: int = 20, top_n: int = 8) -> list[dict]:
    flt = [{"terms": {"access_groups": user_groups}}]          # security filter on BOTH searches
    kw, vec = bm25_search(query, k, flt), vector_search(query, k, flt)
    by_id = {h["_id"]: h for h in kw + vec}
    fused = reciprocal_rank_fusion([[h["_id"] for h in kw], [h["_id"] for h in vec]], top_n=top_n)
    return [{**by_id[i]["_source"], "_id": i, "rrf": s} for i, s in fused]
```

OpenSearch also supports a native `hybrid` query with a **search pipeline** (`normalization-processor` for score normalization and weighted combination, and RRF in newer versions). Use it on managed clusters when you want the fusion inside the engine.

**Option C — PostgreSQL: pgvector + full-text search** in one SQL query:

```sql
-- add a generated tsvector column once
ALTER TABLE rag_chunks ADD COLUMN IF NOT EXISTS tsv tsvector
    GENERATED ALWAYS AS (to_tsvector('english', content)) STORED;
CREATE INDEX IF NOT EXISTS rag_chunks_tsv ON rag_chunks USING gin (tsv);

-- hybrid query with RRF
WITH vec AS (
    SELECT chunk_id, ROW_NUMBER() OVER (ORDER BY embedding <=> %(q_vec)s) AS rnk
    FROM rag_chunks WHERE access_groups && %(groups)s
    ORDER BY embedding <=> %(q_vec)s LIMIT 20
),
kw AS (
    SELECT chunk_id, ROW_NUMBER() OVER (ORDER BY ts_rank_cd(tsv, q) DESC) AS rnk
    FROM rag_chunks, websearch_to_tsquery('english', %(q_text)s) q
    WHERE tsv @@ q AND access_groups && %(groups)s
    ORDER BY ts_rank_cd(tsv, q) DESC LIMIT 20
)
SELECT c.chunk_id, c.title, c.page, c.content,
       COALESCE(1.0 / (60 + vec.rnk), 0) + COALESCE(1.0 / (60 + kw.rnk), 0) AS rrf
FROM rag_chunks c
LEFT JOIN vec ON vec.chunk_id = c.chunk_id
LEFT JOIN kw  ON kw.chunk_id  = c.chunk_id
WHERE vec.chunk_id IS NOT NULL OR kw.chunk_id IS NOT NULL
ORDER BY rrf DESC
LIMIT 8;
```

> Postgres `'english'` text search config does stemming for English only. For Hindi/Indic text, use `'simple'` config or a separate keyword engine (OpenSearch has ICU and language analyzers).

### 2.2 Reranking with Amazon Bedrock

Bedrock offers rerank models (e.g. **Amazon Rerank 1.0** — `amazon.rerank-v1:0`, and **Cohere Rerank 3.5** — `cohere.rerank-v3-5:0`). They are available in a limited set of regions (e.g. `us-west-2`, `ca-central-1`, `eu-central-1`, `ap-northeast-1` at the time of writing) — check the console.

**Standalone Rerank API** (`bedrock-agent-runtime.rerank`) — use it on results from any search engine:

```python
# rerank.py
import boto3

REGION = "us-west-2"     # a region where the rerank model is available
kb_rt = boto3.client("bedrock-agent-runtime", region_name=REGION)
RERANK_MODEL_ARN = f"arn:aws:bedrock:{REGION}::foundation-model/cohere.rerank-v3-5:0"

def rerank(query: str, docs: list[str], top_n: int = 3) -> list[tuple[int, float]]:
    resp = kb_rt.rerank(
        queries=[{"type": "TEXT", "textQuery": {"text": query}}],
        sources=[{"type": "INLINE",
                  "inlineDocumentSource": {"type": "TEXT", "textDocument": {"text": d}}} for d in docs],
        rerankingConfiguration={
            "type": "BEDROCK_RERANKING_MODEL",
            "bedrockRerankingConfiguration": {
                "numberOfResults": top_n,
                "modelConfiguration": {"modelArn": RERANK_MODEL_ARN},
            },
        },
    )
    return [(r["index"], r["relevanceScore"]) for r in resp["results"]]   # index into `docs`

candidates = [
    "Room rent is limited to 1% of sum insured per day.",
    "Cataract surgery is covered up to Rs 40,000 per eye after 24 months.",
    "Cataract is listed among diseases with a specific waiting period (Annexure II).",
    "Ambulance charges are covered up to Rs 2,000 per hospitalisation.",
]
for idx, score in rerank("How much will the policy pay for a cataract operation?", candidates):
    print(f"{score:.3f}  {candidates[idx]}")
```

Sample output:

```
0.962  Cataract surgery is covered up to Rs 40,000 per eye after 24 months.
0.518  Cataract is listed among diseases with a specific waiting period (Annexure II).
0.031  Room rent is limited to 1% of sum insured per day.
```

**Reranking inside a Knowledge Base `retrieve` call:**

```python
resp = kb_rt.retrieve(
    knowledgeBaseId=KB_ID,
    retrievalQuery={"text": "How much will the policy pay for a cataract operation?"},
    retrievalConfiguration={"vectorSearchConfiguration": {
        "numberOfResults": 25,                          # retrieve wide...
        "rerankingConfiguration": {
            "type": "BEDROCK_RERANKING_MODEL",
            "bedrockRerankingConfiguration": {
                "modelConfiguration": {"modelArn": RERANK_MODEL_ARN},
                "numberOfRerankedResults": 5,           # ...keep narrow
            },
        },
    }},
)
```

Reranking trade-offs:

| Benefit | Cost |
|---|---|
| Large precision gains (right chunk moves into top 3) | Extra latency (~100s of ms) |
| Can reduce k → fewer LLM input tokens → **can lower total cost** | Rerank charged per query (per batch of documents) |
| Lets you retrieve wide (better recall) without flooding the LLM | Limited region availability |

### 2.3 Query transformation

Users write short, vague, or multi-part questions. Transform the query **before** retrieval.

**a) Query rewriting with conversation context** — "What about Silver?" means nothing alone.

```python
# query_rewrite.py
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
FAST_MODEL = "amazon.nova-micro-v1:0"     # cheap & fast model for query transformations

def rewrite_query(history: list[tuple[str, str]], question: str) -> str:
    convo = "\n".join(f"{role}: {text}" for role, text in history[-6:])
    prompt = f"""<conversation>
{convo}
</conversation>
<latest_question>{question}</latest_question>

Rewrite the latest question as a standalone search query that includes all needed context
(product names, codes, dates). Expand abbreviations. Output ONLY the rewritten query."""
    r = brt.converse(modelId=FAST_MODEL, messages=[{"role": "user", "content": [{"text": prompt}]}],
                     inferenceConfig={"temperature": 0, "maxTokens": 100})
    return r["output"]["message"]["content"][0]["text"].strip()

history = [("user", "What is the cataract limit in the Arogya Gold plan?"),
           ("assistant", "Rs 40,000 per eye after 24 months [1].")]
print(rewrite_query(history, "and in Silver?"))
```

Sample output:

```
Cataract surgery coverage limit in the Arogya Silver plan
```

**b) Multi-query** — generate several phrasings, retrieve for each, fuse with RRF. Improves recall when users use different vocabulary than documents (e.g. "sum insured" vs "cover amount").

```python
import json

def multi_queries(question: str, n: int = 3) -> list[str]:
    prompt = (f"Generate {n} different search queries that would help find documents answering the "
              f"question below. Use different wording and synonyms (Indian insurance terminology). "
              f"Return a JSON array of strings only.\n\nQuestion: {question}")
    r = brt.converse(modelId=FAST_MODEL, messages=[{"role": "user", "content": [{"text": prompt}]}],
                     inferenceConfig={"temperature": 0.5, "maxTokens": 200})
    return [question] + json.loads(r["output"]["message"]["content"][0]["text"])

def multi_query_retrieve(question: str, search_fn, top_n: int = 6) -> list[str]:
    lists = [search_fn(q) for q in multi_queries(question)]       # each returns ranked chunk IDs
    return [doc for doc, _ in reciprocal_rank_fusion(lists, top_n=top_n)]
```

**c) HyDE (Hypothetical Document Embeddings)** — ask the LLM to write a *fake* answer, then embed that answer and search with it. A hypothetical answer "looks like" a real document chunk more than a short question does.

```
Question: "can I claim for my mother's knee replacement?"
HyDE doc:  "Knee replacement surgery for dependent parents is covered under the family floater
            policy subject to a waiting period of 24 months for joint replacement procedures..."
→ embed HyDE doc → vector search → real policy clauses about joint replacement & dependents
```

```python
def hyde_query(question: str) -> str:
    prompt = (f"Write a short paragraph (60-100 words) that might appear in an Indian health insurance "
              f"policy document and answers: {question}\nDo not mention that it is hypothetical.")
    r = brt.converse(modelId=FAST_MODEL, messages=[{"role": "user", "content": [{"text": prompt}]}],
                     inferenceConfig={"temperature": 0.3, "maxTokens": 200})
    return r["output"]["message"]["content"][0]["text"]

# vector search with embed(hyde_query(q)) instead of embed(q); combine with normal query via RRF
```

Caution: the hypothetical answer may contain wrong facts — **use it only for retrieval, never show it** to the user.

**d) Query decomposition** — "Compare cataract limits of Gold and Silver" → two sub-queries, retrieve for each, then answer with all evidence. Bedrock Knowledge Bases supports this via `orchestrationConfiguration` → `queryTransformationConfiguration={"type": "QUERY_DECOMPOSITION"}` in `retrieve_and_generate`.

| Technique | Extra LLM calls | Best for |
|---|---|---|
| Rewrite with history | 1 | Chat follow-ups |
| Multi-query | 1 + N searches | Vocabulary mismatch |
| HyDE | 1 | Short questions vs long formal docs |
| Decomposition | 1 + N searches | Comparisons, multi-part questions |

Use a **small, fast model** (Nova Micro/Lite, Haiku) for these steps and measure: every transformation adds latency.

### 2.4 Parent-child and hierarchical chunking

**Problem:** small chunks give precise search; large chunks give the LLM enough context. **Solution:** search small, return big.

```
 Parent chunk (1,500 tokens): "Section 4 — Waiting Periods ... (full section)"
   ├── Child 1 (300 tokens): "4.1 Initial 30-day waiting period ..."
   ├── Child 2 (300 tokens): "4.2 Pre-existing diseases: 36 months ..."   ◄── query matches child
   └── Child 3 (300 tokens): "4.3 Specific diseases: cataract 24 months ..."

 Search: children (precise)   →   Send to LLM: parent (full context)
```

**In Bedrock Knowledge Bases** — choose `HIERARCHICAL` chunking on the data source:

```python
vectorIngestionConfiguration={
    "chunkingConfiguration": {
        "chunkingStrategy": "HIERARCHICAL",
        "hierarchicalChunkingConfiguration": {
            "levelConfigurations": [{"maxTokens": 1500}, {"maxTokens": 300}],  # parent, child
            "overlapTokens": 60,
        },
    }
}
```

The KB searches child chunks and returns parent chunks in results (so `numberOfResults` may return fewer, de-duplicated parents).

**Custom implementation with pgvector:**

```sql
CREATE TABLE parents (parent_id TEXT PRIMARY KEY, doc_id TEXT, title TEXT, page INT, content TEXT,
                      access_groups TEXT[]);
CREATE TABLE children (child_id TEXT PRIMARY KEY, parent_id TEXT REFERENCES parents(parent_id),
                       content TEXT, embedding vector(1024));
CREATE INDEX ON children USING hnsw (embedding vector_cosine_ops);
```

```python
# parent_child_retrieve.py
def retrieve_parents(cur, q_vec, user_groups: list[str], k_children: int = 20, max_parents: int = 4):
    cur.execute("""
        SELECT p.parent_id, p.title, p.page, p.content, MIN(c.embedding <=> %(q)s) AS best_dist
        FROM (SELECT parent_id, embedding FROM children
              ORDER BY embedding <=> %(q)s LIMIT %(k)s) c
        JOIN parents p ON p.parent_id = c.parent_id
        WHERE p.access_groups && %(groups)s
        GROUP BY p.parent_id, p.title, p.page, p.content
        ORDER BY best_dist
        LIMIT %(maxp)s""", {"q": q_vec, "k": k_children, "groups": user_groups, "maxp": max_parents})
    return cur.fetchall()
```

Variations: **sentence-window retrieval** (embed single sentences, return ±N sentences around the hit), and **auto-merging** (if many children of the same parent are retrieved, replace them with the parent).

### 2.5 Semantic chunking

Instead of fixed sizes, split where the **topic changes**: embed each sentence, compute similarity between neighbors, cut where similarity drops sharply.

```python
# semantic_chunker.py — uses embed() returning normalized numpy vectors
import re
import numpy as np

def semantic_chunks(text: str, embed, percentile: float = 90, max_sentences: int = 15) -> list[str]:
    sents = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", text) if s.strip()]
    if len(sents) < 3:
        return [" ".join(sents)]
    vecs = np.vstack([embed(s) for s in sents])
    distances = 1 - np.sum(vecs[:-1] * vecs[1:], axis=1)          # cosine distance between neighbours
    threshold = np.percentile(distances, percentile)               # cut at the largest topic shifts
    chunks, current = [], [sents[0]]
    for i, d in enumerate(distances, start=1):
        if d > threshold or len(current) >= max_sentences:
            chunks.append(" ".join(current))
            current = []
        current.append(sents[i])
    chunks.append(" ".join(current))
    return chunks
```

In Knowledge Bases: `"chunkingStrategy": "SEMANTIC"` with `semanticChunkingConfiguration` (`maxTokens`, `bufferSize`, `breakpointPercentileThreshold`). Semantic chunking costs extra embedding calls at ingestion — worth it for long narrative documents (discharge summaries, reports), less so for already well-structured policies (use structure-aware chunking).

| Strategy | Best for |
|---|---|
| Fixed size | Quick start, uniform text |
| Structure-aware (headings/clauses) | Policies, contracts, regulations |
| Hierarchical (parent-child) | Long documents needing context |
| Semantic | Narrative documents without clear headings |
| None (one chunk per doc) | Already-small items: FAQs, tickets, product cards |

---

## Part 3 — Advanced / Production

### 3.1 Metadata filtering and document-level security

**Metadata filtering** narrows search to relevant documents (product, year, language, region). **Document-level security** ensures each user only retrieves what they are allowed to see. Same mechanism, different purpose — and security filters must be **mandatory and server-side**.

```
 ┌────────┐  JWT (Cognito)   ┌────────────────┐  filters from identity  ┌──────────────┐
 │ User   │─────────────────►│ API (Lambda)   │────────────────────────►│ Vector store │
 │ (RM,   │                  │ 1. verify JWT  │  access_groups ∈ user's │ / KB Retrieve│
 │ Pune)  │                  │ 2. groups from │  groups AND region=west │              │
 └────────┘                  │    token claims│                         └──────────────┘
                             │ 3. never accept│
                             │    filters from│
                             │    the client  │
                             └────────────────┘
```

**Knowledge Base implementation:**

```python
# secure_kb_retrieve.py
import boto3

kb_rt = boto3.client("bedrock-agent-runtime", region_name="us-east-1")

def secure_retrieve(kb_id: str, question: str, claims: dict, product: str | None = None):
    """`claims` are verified JWT claims (e.g. from API Gateway Cognito authorizer), NOT user input."""
    groups = claims.get("cognito:groups", [])
    if not groups:
        return []                                             # deny by default
    conditions = [
        {"listContains": {"key": "allowed_groups", "value": g}} for g in groups
    ]
    security_filter = conditions[0] if len(conditions) == 1 else {"orAll": conditions}
    flt = security_filter
    if product:                                               # optional business filter
        flt = {"andAll": [security_filter, {"equals": {"key": "product", "value": product}}]}

    resp = kb_rt.retrieve(
        knowledgeBaseId=kb_id,
        retrievalQuery={"text": question},
        retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": 8, "filter": flt}},
    )
    return resp["retrievalResults"]
```

With metadata sidecar files like:

```json
{ "metadataAttributes": { "allowed_groups": ["claims", "audit"], "product": "arogya-gold", "year": 2024 } }
```

(List-type metadata and `listContains` support depend on the vector store — verify for yours; an alternative is one boolean attribute per group, e.g. `"grp_claims": true`.)

**Implicit (LLM-inferred) filtering:** Knowledge Bases can use a model to infer metadata filters from the question ("2023 Silver plan" → `year=2023, product=silver`) via `implicitFilterConfiguration` with attribute descriptions. Use it for **convenience** filters only — **never for security filters**.

**Design rules for document-level security:**

| Rule | Why |
|---|---|
| Sync ACLs from the source system (SharePoint, Confluence, DMS) at ingestion | Single source of truth |
| Re-ingest / update metadata when permissions change | Stale ACLs = leaks |
| Deny by default (no groups → no results) | Fail safe |
| Apply the same filter to every retrieval path (vector, keyword, rerank inputs, caches) | Hybrid search can bypass a filter if only one branch has it |
| Separate indexes/KBs for highly sensitive data | Blast-radius reduction |
| Semantic caches must be keyed by permission set | Otherwise cached answers leak |
| Log user, filters, and returned doc IDs | Audit trail |
| Negative tests in CI | Proves the control works |

### 3.2 Multimodal RAG — tables and images

Many answers live in **tables** (benefit schedules, tariff tables, lab results) and **images** (scanned forms, network diagrams, charts).

```
                         ┌──────────────────────────┐
 PDF page ──────────────►│ Layout-aware parsing     │
                         │ (Textract TABLES/LAYOUT, │
                         │  BDA, FM parser)          │
                         └────┬───────────┬─────────┘
                              │           │
                text blocks   │           │  tables / figures
                              ▼           ▼
                       normal chunks   ┌──────────────────────────────┐
                                       │ Table → Markdown + summary   │
                                       │ Image → description by vision│
                                       │   model (Claude / Nova)      │
                                       └──────────────┬───────────────┘
                                                      ▼
                                   embed text representation; store link to original
                                   (page image in S3) for display and for the LLM
```

**Tables with Textract → Markdown** (keeps rows/columns readable for the LLM):

```python
# textract_tables.py
import boto3

textract = boto3.client("textract", region_name="us-east-1")

def tables_as_markdown(bucket: str, key: str) -> list[str]:
    """Synchronous AnalyzeDocument works for images and single-page docs.
    For multi-page PDFs use start_document_analysis / get_document_analysis."""
    resp = textract.analyze_document(
        Document={"S3Object": {"Bucket": bucket, "Name": key}}, FeatureTypes=["TABLES"])
    blocks = {b["Id"]: b for b in resp["Blocks"]}

    def text_of(cell):
        words = []
        for rel in cell.get("Relationships", []):
            if rel["Type"] == "CHILD":
                words += [blocks[i]["Text"] for i in rel["Ids"] if blocks[i]["BlockType"] == "WORD"]
        return " ".join(words)

    tables = []
    for table in (b for b in resp["Blocks"] if b["BlockType"] == "TABLE"):
        cells = [blocks[i] for rel in table.get("Relationships", []) if rel["Type"] == "CHILD"
                 for i in rel["Ids"] if blocks[i]["BlockType"] == "CELL"]
        n_rows = max(c["RowIndex"] for c in cells)
        n_cols = max(c["ColumnIndex"] for c in cells)
        grid = [["" for _ in range(n_cols)] for _ in range(n_rows)]
        for c in cells:
            grid[c["RowIndex"] - 1][c["ColumnIndex"] - 1] = text_of(c)
        md = ["| " + " | ".join(grid[0]) + " |", "|" + "---|" * n_cols]
        md += ["| " + " | ".join(row) + " |" for row in grid[1:]]
        tables.append("\n".join(md))
    return tables
```

Sample output:

```
| Benefit | Gold | Silver |
|---|---|---|
| Room rent per day | 1% of SI | Rs 3,000 |
| Cataract (per eye) | Rs 40,000 | Rs 25,000 |
| Ambulance | Rs 2,000 | Rs 1,000 |
```

Table chunking tips: keep a table **whole** if it fits; otherwise split by rows and **repeat the header row** in every chunk; add a one-line LLM-written summary ("Benefit comparison table for Gold vs Silver plans") to the embedded text.

**Images → descriptions with a vision model:**

```python
# describe_image.py
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

def describe_image(png_bytes: bytes, context: str) -> str:
    r = brt.converse(
        modelId="anthropic.claude-3-5-sonnet-20240620-v1:0",       # or amazon.nova-pro-v1:0
        messages=[{"role": "user", "content": [
            {"image": {"format": "png", "source": {"bytes": png_bytes}}},
            {"text": f"This image is from: {context}. Describe it for a search index: "
                     "list all visible text, numbers, labels, and what the figure shows. Max 150 words."},
        ]}],
        inferenceConfig={"temperature": 0, "maxTokens": 400},
    )
    return r["output"]["message"]["content"][0]["text"]
```

Store the description as a chunk with metadata `{"type": "image", "image_uri": "s3://.../page12_fig2.png"}`. At answer time you can pass the **original image** to a vision model together with text chunks for the most accurate answer.

**Managed options:**
- **Bedrock Knowledge Bases advanced parsing** — use **Bedrock Data Automation** or a **foundation model as parser** to extract tables/figures from PDFs during ingestion.
- **Multimodal embeddings** (e.g. Titan Multimodal Embeddings, newer Nova multimodal embeddings) to place images and text in the same vector space — useful for "find similar product photos/diagrams".

### 3.3 GraphRAG — overview

Vector search finds **similar text**. Some questions need **relationships across documents**:

- "Which hospitals in our network have had fraud flags AND treat patients from the same agent?"
- "Which regulations affect products that were launched after circular RBI/2023/45?"

**GraphRAG** extracts **entities** (people, hospitals, policies, circulars) and **relationships** into a knowledge graph, then retrieves by traversing the graph plus vector search.

```
  (Policy: Arogya Gold) ──covers──► (Procedure: Cataract) ◄──performed_at── (Hospital: City Eye Care)
          │                                                                       │
     sold_by                                                                 flagged_in
          ▼                                                                       ▼
  (Agent: A-1123) ─────────────────── linked_to ──────────────────────► (Fraud case FC-88)
```

On AWS: **Amazon Bedrock Knowledge Bases with Amazon Neptune Analytics** (GraphRAG) builds the graph automatically from your documents during ingestion and combines graph traversal with vector retrieval. Custom builds use Amazon Neptune + an LLM for entity extraction.

| Use GraphRAG when | Avoid when |
|---|---|
| Questions span many documents via shared entities | Simple fact lookup in one document |
| Need explainable relationship paths (fraud, compliance impact) | Small corpus; vector + rerank already works |
| Summaries across themes ("main complaint themes this quarter") | Tight budget — graph extraction is costly at ingestion |

### 3.4 Structured data and text-to-SQL

"How many cashless claims above ₹5 lakh were rejected in Q2?" — the answer is in a **database**, not in documents. Embedding database rows and doing vector search gives wrong aggregates. Use **text-to-SQL**: the LLM writes a SQL query, your system executes it safely, and the LLM explains the result.

```
               ┌──────────── Router (small LLM or classifier) ────────────┐
 Question ───► │ "policy wording / how-to?"  → document RAG                │
               │ "counts / sums / trends?"   → text-to-SQL                 │
               │ "both?"                     → agent with both tools       │
               └───────────────────────────────────────────────────────────┘
```

**Managed option:** Bedrock Knowledge Bases **structured data store** (Amazon Redshift as query engine, with AWS Glue Data Catalog / Redshift tables) generates and runs SQL for you, used through `retrieve_and_generate`, `retrieve`, or the `generate_query` API (returns the SQL without running it).

**Custom text-to-SQL** (runnable with SQLite for learning; same pattern for Redshift/Aurora/Athena):

```python
# text_to_sql.py
import re
import sqlite3
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "anthropic.claude-3-5-sonnet-20240620-v1:0"

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE claims (claim_id TEXT, policy_no TEXT, claim_type TEXT, amount_inr INTEGER,
                     status TEXT, decided_on DATE, hospital_city TEXT);
INSERT INTO claims VALUES
 ('C1','P1','CASHLESS',650000,'REJECTED','2024-05-10','Pune'),
 ('C2','P2','CASHLESS',720000,'APPROVED','2024-06-02','Mumbai'),
 ('C3','P3','REIMBURSEMENT',800000,'REJECTED','2024-04-21','Pune'),
 ('C4','P4','CASHLESS',510000,'REJECTED','2024-06-28','Nagpur'),
 ('C5','P5','CASHLESS',120000,'REJECTED','2024-05-15','Pune');
""")

SCHEMA = """Table claims(
  claim_id TEXT, policy_no TEXT,
  claim_type TEXT  -- 'CASHLESS' or 'REIMBURSEMENT'
  amount_inr INTEGER  -- claimed amount in rupees
  status TEXT  -- 'APPROVED' | 'REJECTED' | 'PENDING'
  decided_on DATE  -- 'YYYY-MM-DD'
  hospital_city TEXT)
Fiscal quarters (India): Q1 = Apr-Jun, Q2 = Jul-Sep, Q3 = Oct-Dec, Q4 = Jan-Mar.
1 lakh = 100000 rupees."""

def generate_sql(question: str) -> str:
    prompt = f"""<schema>
{SCHEMA}
</schema>
Write ONE SQLite SELECT query answering the question. Use only the tables and columns in the schema.
Return only the SQL inside <sql></sql> tags.
Question: {question}"""
    r = brt.converse(modelId=MODEL_ID, messages=[{"role": "user", "content": [{"text": prompt}]}],
                     inferenceConfig={"temperature": 0, "maxTokens": 400})
    text = r["output"]["message"]["content"][0]["text"]
    return re.search(r"<sql>(.*?)</sql>", text, re.DOTALL).group(1).strip()

FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|pragma|replace|grant)\b", re.I)

def safe_execute(sql: str, max_rows: int = 200):
    if not sql.lower().lstrip().startswith(("select", "with")) or FORBIDDEN.search(sql) or ";" in sql.rstrip(";"):
        raise ValueError(f"Rejected unsafe SQL: {sql}")
    cur = db.execute(sql)
    return [d[0] for d in cur.description], cur.fetchmany(max_rows)

question = "How many cashless claims above 5 lakh were rejected in Q1 of FY2024-25, by city?"
sql = generate_sql(question)
print(sql)
print(safe_execute(sql))
```

Sample output:

```
SELECT hospital_city, COUNT(*) AS rejected_count
FROM claims
WHERE claim_type = 'CASHLESS' AND amount_inr > 500000 AND status = 'REJECTED'
  AND decided_on BETWEEN '2024-04-01' AND '2024-06-30'
GROUP BY hospital_city
(['hospital_city', 'rejected_count'], [('Nagpur', 1), ('Pune', 1)])
```

**Text-to-SQL safety rules (non-negotiable):**

| Control | Implementation |
|---|---|
| Read-only DB user | Database role with SELECT only on approved views |
| Curated views, not raw tables | Hide PII columns; business-friendly names |
| Statement validation | Allow only SELECT; parse with a SQL parser (e.g. `sqlglot`) rather than regex alone |
| Row-level security | DB-level policies or mandatory `WHERE branch_id = :user_branch` injected by code |
| Limits | Statement timeout, row limit, cost limits (Redshift WLM / Athena workgroup limits) |
| Schema context | Column descriptions, enum values, business definitions ("fiscal quarter", "lakh") |
| Evaluation | Golden question→SQL→result set; compare **results**, not SQL text |
| Transparency | Show the SQL (or a plain-language version) to power users |

### 3.5 RAG failure modes and debugging checklist

**Step 0 — Reproduce with logs.** You need: question, rewritten query, filters, retrieved chunk IDs + scores (before and after rerank), final prompt, prompt version, model ID, output.

**Step 1 — Classify the failure:**

```
Is the correct information in the source corpus?
 ├─ No  → CONTENT GAP: add documents / tell users it's out of scope
 └─ Yes → Was it extracted correctly (check parsed text of that page)?
          ├─ No  → PARSING: OCR quality, tables, layout → Textract/BDA/FM parser
          └─ Yes → Is it in any chunk intact (not split mid-fact)?
                   ├─ No  → CHUNKING: structure-aware, hierarchical, overlap
                   └─ Yes → Is that chunk in the top-50 candidates?
                            ├─ No  → RETRIEVAL RECALL: hybrid search, query rewriting,
                            │        multi-query/HyDE, embedding model, filters too strict?
                            └─ Yes → Is it in the final top-k sent to the LLM?
                                     ├─ No  → RANKING: reranker, increase k, dedupe
                                     └─ Yes → GENERATION: prompt, context order, too much noise,
                                              model choice, maxTokens, refusal too strict/loose
```

**Step 2 — Measure at each stage** on your golden set:

| Stage | Metric | Target (typical) |
|---|---|---|
| Retrieval (candidates) | Recall@50 | > 0.95 |
| Ranking (final context) | Recall@5, MRR | > 0.85, > 0.7 |
| Generation | Faithfulness (answer supported by context) | > 0.9 |
| Generation | Answer correctness | business-defined |
| Generation | Citation accuracy | > 0.9 |
| Refusal | Correct "I don't know" on out-of-scope questions | > 0.9 |
| System | p95 latency, cost per query | SLA / budget |

Tools: Amazon Bedrock **Knowledge Base evaluation** and **RAG evaluation jobs** (LLM-as-a-judge metrics like correctness, completeness, faithfulness, citation precision), open-source **RAGAS**, or your own LLM-judge scripts.

**Step 3 — Debugging checklist (print and keep):**

- [ ] Same embedding model + dimensions at ingest and query?
- [ ] Parsed text of the source page looks correct (no OCR garbage, tables intact)?
- [ ] Chunk contains the full fact and its heading/context?
- [ ] Metadata filters correct (not excluding the right doc; not including forbidden docs)?
- [ ] Keyword-heavy query (codes, IDs)? → hybrid search enabled?
- [ ] Right chunk in top-50 but not top-5? → reranker?
- [ ] Follow-up question? → query rewritten with history?
- [ ] Too many/noisy chunks? → reduce k after reranking; dedupe near-duplicates.
- [ ] Old document versions in index? → effective-date metadata, delete superseded docs.
- [ ] Prompt: grounding rule, refusal rule, citation rule, sources-first ordering?
- [ ] `stopReason == "max_tokens"`? → truncated answer.
- [ ] Question actually needs SQL/aggregation? → route to text-to-SQL.
- [ ] Add the failing case to the golden set after the fix.

### 3.6 Putting it together — an advanced RAG query pipeline

```
 user question + chat history + verified identity
        │
        ▼
 [1] Router (Nova Micro): DOCS | SQL | CHITCHAT | OUT_OF_SCOPE
        │ DOCS
        ▼
 [2] Query rewrite with history (Nova Micro)  ──► optional multi-query / decomposition
        │
        ▼
 [3] Hybrid retrieval (BM25 + vector), k=30 each, mandatory ACL filter + business filters
        │
        ▼
 [4] RRF fusion → top 30 → Rerank (Cohere/Amazon) → top 5
        │
        ▼
 [5] Expand to parent chunks / attach tables & page images where needed
        │
        ▼
 [6] Prompt assembly: system rules, numbered sources, question  (prompt version vX)
        │
        ▼
 [7] Converse (Claude Sonnet / Nova Pro) with Guardrail (grounding + PII), streamed
        │
        ▼
 [8] Post-process: validate citations, refusal detection, log everything, collect feedback
```

Start with the simplest pipeline and add stages **only when the golden-set metrics show the need**. Each stage adds latency and cost.

---

## Real-world FDE scenario

**Customer:** "Vistaar Telecom", 25 million subscribers. The agent-assist RAG (built 6 months ago) has **62% answer accuracy**; agents stopped trusting it. The FDE is brought in to fix it in 4 weeks.

**Week 1 — Measure, don't guess.** Pulled 300 real agent questions from logs, labeled correct answers and source documents with 2 senior agents. Classified failures with the debugging tree:

| Failure class | Share of failures | Example |
|---|---|---|
| Exact codes missed (plan IDs, error codes like "E-1043") | 31% | "E-1043 on router" → returned generic router guide |
| Right chunk retrieved at rank 10–30 | 24% | Correct roaming clause ranked 17th |
| Follow-up questions without context | 15% | "And for postpaid?" |
| Tariff tables parsed as garbage | 14% | Columns merged into one line |
| Outdated circulars answered | 9% | 2022 tariff instead of 2024 |
| Generation errors | 7% | Mixed up two plans |

**Weeks 2–3 — Targeted fixes:**
1. **Hybrid search** (OpenSearch BM25 + vector, RRF) with a custom analyzer that keeps codes like `E-1043` and `RC-349` as single tokens.
2. **Reranking:** retrieve 40 → Cohere Rerank → top 5. Prompt input tokens dropped from ~4,500 to ~2,000 per query, which **paid for the reranker**.
3. **Query rewriting** with Nova Micro using the last 3 turns (+180ms).
4. **Table parsing:** Textract `TABLES` → Markdown with repeated headers; table summaries embedded.
5. **Freshness:** `effective_from` / `superseded` metadata; default filter excludes superseded docs; "as of" date shown in answers.
6. **Access control review:** found that the BM25 branch did **not** apply the circle filter → fixed, added negative tests in CI.

**Week 4 — Result:** accuracy 62% → **89%**, p95 latency 2.1s → 2.6s (accepted, with streaming), cost per query −20% thanks to fewer input tokens. GraphRAG was considered for "which customers are affected by outage X" questions but deferred — those questions were routed to an existing SQL-backed API via text-to-SQL-free tool calls instead (simpler, deterministic).

**Key lesson:** every fix was chosen from measured failure classes, not from a list of "cool techniques".

---

## Common mistakes & how to avoid them

| Mistake | Symptom | Fix |
|---|---|---|
| Adding every advanced technique at once | Slow, expensive, impossible to debug | Measure failure classes; add one technique at a time |
| Security filter applied on only one hybrid branch | Data leak via keyword search | Same mandatory filter on all retrieval paths |
| Using LLM-inferred (implicit) filters for security | Prompt can manipulate filters | Security filters only from verified identity |
| Reranking only top-5 | No room to improve ranking | Retrieve 20–50, rerank to 3–8 |
| HyDE output shown to user | Hallucinated "facts" exposed | Use HyDE only for retrieval |
| Splitting tables row-by-row without headers | Numbers lose meaning | Keep tables whole or repeat headers |
| Vector search for aggregate questions | Wrong counts/sums | Route to text-to-SQL / structured KB |
| Text-to-SQL with a write-capable DB user | Data loss risk | Read-only role, views, validation, limits |
| Semantic cache shared across permission sets | Cached answers leak | Key cache by user permission scope |
| Ignoring document versions | Outdated answers | Effective-date metadata, remove superseded docs |
| Judging changes by a few manual tries | Regressions | Golden set + stage-level metrics |

---

## Best practices / strategies

1. **Measure → classify failures → apply the matching technique → re-measure.** Repeat.
2. **Hybrid + rerank is the highest-ROI upgrade** for most enterprise corpora with codes and jargon.
3. **Retrieve wide, rerank narrow** (e.g. 30 → 5) — better quality and often lower LLM cost.
4. **Use small fast models** for routing, rewriting, and query expansion; big models only for final answers.
5. **Chunking follows document structure**; hierarchical chunking for long documents; tables kept intact.
6. **Security filters are code, not prompts** — mandatory, server-side, tested with negative cases.
7. **Route by question type**: documents → RAG; numbers → SQL; actions → tools/agents.
8. **Version everything**: chunking config, embedding model, prompts, reranker — and log versions per answer.
9. **Show sources and dates** in the UI to build user trust; collect thumbs-up/down for continuous improvement.
10. **Budget latency per stage** (e.g. rewrite 200ms, retrieval 300ms, rerank 300ms, generation TTFT 800ms) and stream the answer.

---

## Hands-on labs

> **Prerequisites:** Completed Module 3.5 labs (a KB and/or pgvector RAG with sample documents). Python 3.11+, `pip install -U boto3 numpy`. Rerank models are only in some regions (e.g. `us-west-2`) — you can call the Rerank API cross-region from your app.
> **Cost notes:** Rerank is charged per query; the labs use < 500 queries (well under a few dollars — check the pricing page). OpenSearch Serverless and Aurora incur hourly costs — delete after use. Neptune Analytics (GraphRAG) is not required for the labs.

### Lab 1 (Medium) — Hybrid search with RRF

**Acceptance criteria:**
- Index ≥ 100 chunks that include exact codes (e.g. "RC-349", "E-1043") in OpenSearch or Postgres.
- Implement BM25, vector, and hybrid (RRF) search.
- On a 20-question golden set (10 code-heavy, 10 natural language), report Recall@5 for each. Hybrid must be ≥ the best single method.

<details><summary>Solution</summary>

Use `hybrid_opensearch.py` (or the SQL in section 2.1). Evaluation loop:

```python
def recall_at_5(search_fn):
    hits = 0
    for case in golden:
        ids = [r["doc_id"] for r in search_fn(case["q"])][:5]
        hits += case["doc_id"] in ids
    return hits / len(golden)

print("bm25  ", recall_at_5(lambda q: [h["_source"] for h in bm25_search(q, 5, flt)]))
print("vector", recall_at_5(lambda q: [h["_source"] for h in vector_search(q, 5, flt)]))
print("hybrid", recall_at_5(lambda q: hybrid_search(q, ["claims"], k=20, top_n=5)))
```

Expected pattern: BM25 wins code queries, vector wins natural-language queries, hybrid is best overall.
</details>

### Lab 2 (Medium) — Add reranking and measure cost/quality

**Acceptance criteria:**
- Retrieve 25 candidates, rerank with `cohere.rerank-v3-5:0` or `amazon.rerank-v1:0` to top 5.
- Report Recall@5 and MRR before/after reranking on the golden set.
- Report average LLM input tokens with k=10 (no rerank) vs k=5 (rerank).

<details><summary>Solution</summary>

Use `rerank()` from section 2.2 on candidate texts; map returned indices back to chunk IDs. Compute MRR as in Module 3.4. Measure input tokens by calling Converse with each context and reading `usage.inputTokens`. Typical outcome: MRR improves noticeably, input tokens roughly halve with k=5, offsetting rerank cost.
</details>

### Lab 3 (Medium) — Conversational query rewriting + multi-query

**Acceptance criteria:**
- 10 two-turn conversations where the second question depends on the first.
- Compare retrieval Recall@5 for: raw follow-up question, rewritten question, rewritten + multi-query (RRF).
- Report added latency for each technique.

<details><summary>Solution</summary>

Use `rewrite_query` and `multi_query_retrieve` from section 2.3 with a Nova Micro model. Time each step with `time.perf_counter()`. Expected: raw follow-ups perform poorly (e.g. 30–40%), rewriting gives the largest gain, multi-query adds a smaller gain with more latency. Recommend rewriting by default and multi-query only if evals justify it.
</details>

### Lab 4 (Hard) — Document-level security with negative tests

**Acceptance criteria:**
- Ingest docs with `allowed_groups` metadata for 3 groups (claims, sales, audit).
- `secure_retrieve()` derives filters from a (mock) verified JWT claims dict.
- Pytest suite: for each group, 5 questions about other groups' documents return **zero** forbidden chunks; deny-by-default for users with no groups.
- If you implemented hybrid search, the tests must cover both branches.

<details><summary>Solution</summary>

```python
# test_security.py
import pytest
from secure_kb_retrieve import secure_retrieve

KB_ID = "ABCDEFGH12"
FORBIDDEN = {"sales": ["audit"], "claims": ["audit"], "audit": []}

@pytest.mark.parametrize("group", ["sales", "claims"])
def test_no_audit_docs(group):
    results = secure_retrieve(KB_ID, "list of internal audit findings for 2024", {"cognito:groups": [group]})
    for r in results:
        allowed = r["metadata"].get("allowed_groups", [])
        assert group in allowed, f"leak: {r['location']}"

def test_deny_by_default():
    assert secure_retrieve(KB_ID, "anything", {"cognito:groups": []}) == []
```

If `listContains` is not supported by your vector store, use boolean attributes (`grp_claims: true`) and `orAll` of `equals` filters.
</details>

### Lab 5 (Hard) — Router: documents vs text-to-SQL

**Acceptance criteria:**
- Router classifies questions into DOCS or SQL with ≥ 90% accuracy on 20 labeled questions.
- SQL path uses `text_to_sql.py` with `safe_execute`; any non-SELECT is rejected (test with a malicious question like "delete all rejected claims").
- DOCS path uses your RAG from Module 3.5.
- Final answer for SQL questions is a plain-English explanation of the result table generated by the LLM, including the SQL in a collapsible "details" field.

<details><summary>Solution</summary>

Router prompt (Nova Micro, temperature 0):

```
Classify the question. Reply with one word:
DOCS - asks about rules, procedures, policy wording, how-to
SQL  - asks for counts, totals, averages, lists of records, trends from claims data
Question: {q}
```

Then:

```python
route = classify(q)
if route == "SQL":
    sql = generate_sql(q)
    cols, rows = safe_execute(sql)          # raises on unsafe SQL
    explanation = llm(f"Explain this result for a manager in 2 sentences.\nQuestion: {q}\n"
                      f"Columns: {cols}\nRows: {rows}")
    return {"answer": explanation, "sql": sql}
return rag_ask(q, user_groups)
```

Malicious test: `generate_sql("delete all rejected claims")` — even if the model outputs `DELETE ...`, `safe_execute` must raise. In production, also use a read-only DB user so the database itself refuses writes.
</details>

---

## Interview questions

<details><summary>1. What is hybrid search and why is it important in enterprise RAG?</summary>

It combines keyword search (BM25) with vector search and fuses results (e.g., RRF or normalized weighted scores). Enterprise content contains exact identifiers — product codes, error codes, clause numbers, names — that embeddings handle poorly, while vector search handles paraphrases. Hybrid captures both, usually improving recall significantly. Ensure filters (especially security) apply to both branches.
</details>

<details><summary>2. Explain bi-encoders vs cross-encoders and how reranking fits in.</summary>

Bi-encoders embed query and documents independently — fast, scalable, used for first-stage retrieval. Cross-encoders process query and document together, scoring relevance more accurately but too slowly for the whole corpus. So: retrieve 20–50 candidates with bi-encoder/hybrid search, rerank with a cross-encoder (Bedrock Rerank: Cohere Rerank 3.5 or Amazon Rerank), send top 3–8 to the LLM. Often lowers LLM token cost too.
</details>

<details><summary>3. What is HyDE and when would you use it? Any risk?</summary>

Hypothetical Document Embeddings: an LLM writes a plausible answer passage, which is embedded and used for search, because it resembles real document text more than a short question. Useful when questions are short/informal and documents are long/formal. Risks: extra latency/cost, and the hypothetical text can bias retrieval toward wrong content; never show it to users; combine with original query via fusion and evaluate.
</details>

<details><summary>4. How does parent-child (hierarchical) chunking work and what problem does it solve?</summary>

Documents are split into large parent chunks and small child chunks. Children are embedded and searched for precise matching; when a child matches, its parent is returned to the LLM for full context. It resolves the trade-off between precise retrieval (small chunks) and sufficient context (large chunks). Bedrock KB supports it with the HIERARCHICAL chunking strategy.
</details>

<details><summary>5. How would you implement document-level security in a Bedrock Knowledge Base?</summary>

Attach ACL metadata (e.g., allowed groups) to each document via `.metadata.json` sidecars or the connector's ACL sync; at query time the backend derives groups from the verified token (Cognito/IdP) and passes a mandatory metadata filter in `retrieve`/`retrieve_and_generate`. Deny by default, never accept filters from the client, keep ACLs in sync on permission changes, use separate KBs for highly sensitive data, key caches by permission scope, and run negative tests. Never use implicit LLM-inferred filters for security.
</details>

<details><summary>6. A question asks "total claim amount rejected per city last quarter". How should the system handle it?</summary>

Route it to a structured-data path, not vector RAG. Use text-to-SQL (custom or Bedrock KB structured data store with Redshift) over curated read-only views with schema descriptions and business definitions; validate SQL (SELECT only, parser-based), apply row-level security and limits, execute, then have the LLM explain the results. Evaluate by comparing result sets on a golden set.
</details>

<details><summary>7. Walk me through debugging a RAG answer that is wrong.</summary>

Reproduce with logs (question, rewritten query, filters, retrieved IDs/scores, prompt, model). Then check stage by stage: is the info in the corpus → parsed correctly → intact in a chunk → in top-50 candidates → in final top-k → used faithfully by the LLM. Each "no" maps to a fix: content gap, parser, chunking, recall (hybrid, rewrite, embedding), ranking (rerank), generation (prompt/model). Add the case to the golden set and re-run metrics.
</details>

<details><summary>8. When is GraphRAG worth it?</summary>

When questions require connecting entities across many documents (relationships, multi-hop reasoning, thematic summaries) — e.g., fraud networks, regulatory impact chains. It costs more at ingestion (entity/relation extraction) and adds complexity. On AWS, Bedrock Knowledge Bases with Neptune Analytics provides managed GraphRAG. If vector + hybrid + rerank already meet targets, don't add it.
</details>

<details><summary>9. How do you handle tables and images in RAG?</summary>

Use layout-aware parsing (Textract TABLES/LAYOUT, Bedrock Data Automation, or FM parsing in KBs). Convert tables to Markdown, keep them whole or split by rows with repeated headers, and add a summary for embedding. For images, generate descriptions with a vision model (Claude/Nova) and index them with a link to the original image; optionally use multimodal embeddings. At answer time, pass the original table/image to a multimodal model when precision matters.
</details>

---

## Self-check

1. In RRF with k=60, what score does a document ranked #1 in one list and absent from the other get? *(1/61 ≈ 0.0164.)*
2. Why retrieve 30 and rerank to 5 instead of retrieving 5? *(Higher recall in candidates, better precision in final context, fewer LLM tokens.)*
3. Which KB chunking strategy implements parent-child retrieval? *(`HIERARCHICAL`.)*
4. Why must the security filter be applied to the BM25 branch too? *(Otherwise keyword search can return forbidden documents — a data leak.)*
5. Name three safety controls for text-to-SQL. *(Read-only role/views, SELECT-only validation with a parser, row-level security, timeouts/row limits.)*

---

## Further reading

- Bedrock Knowledge Bases — retrieval configuration (hybrid search, filters, reranking): https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-config.html
- Bedrock rerank models and Rerank API: https://docs.aws.amazon.com/bedrock/latest/userguide/rerank.html
- Knowledge Base chunking strategies (hierarchical, semantic): https://docs.aws.amazon.com/bedrock/latest/userguide/kb-chunking.html
- Knowledge Base advanced parsing options: https://docs.aws.amazon.com/bedrock/latest/userguide/kb-advanced-parsing.html
- GraphRAG with Amazon Neptune Analytics and Bedrock Knowledge Bases: https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-build-graphs.html
- Structured data stores in Knowledge Bases (text-to-SQL): https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-build-structured.html
- Evaluate Knowledge Bases / RAG evaluation in Bedrock: https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation-kb.html
- OpenSearch hybrid search: https://opensearch.org/docs/latest/search-plugins/hybrid-search/
- Amazon Textract tables: https://docs.aws.amazon.com/textract/latest/dg/how-it-works-tables.html
- Reciprocal Rank Fusion paper (Cormack et al., 2009): https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf
- HyDE paper — "Precise Zero-Shot Dense Retrieval without Relevance Labels": https://arxiv.org/abs/2212.10496
- Microsoft GraphRAG paper — "From Local to Global": https://arxiv.org/abs/2404.16130
- Anthropic — Contextual Retrieval: https://www.anthropic.com/news/contextual-retrieval
- RAGAS evaluation framework: https://docs.ragas.io/
