"""04 - Vector stores, metadata filtering, top-k and score threshold

A vector store keeps (text, vector, metadata) and finds the nearest vectors
to a query. METADATA (department, access level, date, source...) lets you
filter BEFORE ranking - this is how you do multi-tenant search and
permission-aware RAG ("only show HR docs to HR staff").

Run:  python 04-embeddings\04_vector_store_and_metadata.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json

from common.embeddings import SimpleVectorStore
from common.llm import banner

banner("04-embeddings / 04 - Vector store + metadata")

# ---------------------------------------------------------------------------
# Step 1: documents with metadata. In real life, metadata comes from the
# source system (SharePoint site, S3 prefix, Confluence space, DB columns).
# ---------------------------------------------------------------------------
docs = [
    ("Employees get 24 days of paid annual leave per year.", {"dept": "hr", "access": "public", "source": "handbook.md"}),
    ("Sick leave above 2 days needs a physician certificate.", {"dept": "hr", "access": "public", "source": "handbook.md"}),
    ("Salary bands for level L5 engineers range from 28 to 40 lakh INR.", {"dept": "hr", "access": "confidential", "source": "comp_bands.xlsx"}),
    ("Layoff planning for Q3: reduce contractor headcount by 10 percent.", {"dept": "hr", "access": "restricted", "source": "board_memo.pdf"}),
    ("Customers can request a refund within 30 days of purchase.", {"dept": "finance", "access": "public", "source": "refund_policy.md"}),
    ("Refunds above 1 lakh INR need CFO approval.", {"dept": "finance", "access": "confidential", "source": "finance_sop.md"}),
    ("Report phishing emails to the security team within 1 hour.", {"dept": "it", "access": "public", "source": "security.md"}),
    ("The production database password rotates every 30 days via Secrets Manager.", {"dept": "it", "access": "restricted", "source": "runbook.md"}),
]
store = SimpleVectorStore()
store.add([t for t, _ in docs], [m for _, m in docs])
print(f"\n[Step 1] Added {len(store.items)} chunks to SimpleVectorStore (brute-force cosine)")


def show(hits):
    for h in hits:
        m = h["metadata"]
        print(f"    {h['score']:.2f}  [{m['dept']:<7}|{m['access']:<12}] {h['text']}")
    if not hits:
        print("    (no results)")


# ---------------------------------------------------------------------------
# Step 2: plain top-k search (no filter). Notice a CONFIDENTIAL doc can show up.
# ---------------------------------------------------------------------------
query = "How do refunds work?"
print(f"\n[Step 2] Top-3 for '{query}' with NO filter:")
show(store.search(query, k=3))

# ---------------------------------------------------------------------------
# Step 3: exact-match metadata filter (where=...). Filter first, then rank.
# ---------------------------------------------------------------------------
print(f"\n[Step 3] Same query, where={{'dept': 'finance', 'access': 'public'}}:")
show(store.search(query, k=3, where={"dept": "finance", "access": "public"}))

# ---------------------------------------------------------------------------
# Step 4: permission-aware search. Access levels are ORDERED, so we need a
# "less than or equal" filter, not just equality. We map the user's role to
# a max level and keep only allowed docs.
# ---------------------------------------------------------------------------
LEVEL = {"public": 0, "confidential": 1, "restricted": 2}
ROLE_MAX = {"employee": 0, "hr_manager": 1, "ciso": 2}


def secure_search(query: str, role: str, k: int = 3, min_score: float = 0.0) -> list[dict]:
    # Fetch ALL candidates and filter in Python. Real stores (OpenSearch, pgvector,
    # S3 Vectors) apply the filter INSIDE the index, which is faster and safer.
    hits = store.search(query, k=len(store.items))
    allowed = [h for h in hits if LEVEL[h["metadata"]["access"]] <= ROLE_MAX[role]]
    # Score threshold: drop weak matches so the LLM is not given noise.
    return [h for h in allowed if h["score"] >= min_score][:k]


query = "What is the salary band and headcount plan?"
for role in ROLE_MAX:
    print(f"\n[Step 4] role={role:<11} query='{query}'")
    # min_score=0.1 hides near-zero "junk" matches (see Step 5 for why).
    show(secure_search(query, role, k=3, min_score=0.1))

# ---------------------------------------------------------------------------
# Step 5: score threshold. Without it, top-k ALWAYS returns k results, even
# for questions your data cannot answer (e.g. the canteen menu).
# ---------------------------------------------------------------------------
query = "What is on the canteen menu today?"
print(f"\n[Step 5] Off-topic query: '{query}'")
print("  top-2 without threshold:")
show(secure_search(query, "ciso", k=2))
print("  top-2 with min_score=0.25:")
show(secure_search(query, "ciso", k=2, min_score=0.25))
print("  -> Tune the threshold on real queries; it depends on the embedding model.")

# ---------------------------------------------------------------------------
# Step 6: the same idea in AWS vector stores (DRY-RUN: payloads only).
# ---------------------------------------------------------------------------
qvec = store.embedder.embed("How do refunds work?")
# Placeholder string so the printout stays short; real code sends the full float list.
short_vec = f"<{len(qvec)} floats from the embedding model>"

opensearch_query = {
    "size": 3,
    "_source": ["text", "dept", "access", "source"],
    "query": {
        "knn": {
            "embedding": {
                "vector": short_vec,
                "k": 3,
                # Efficient filtering: applied during the ANN search (faiss / lucene engine).
                "filter": {"bool": {"must": [{"term": {"dept": "finance"}}, {"terms": {"access": ["public"]}}]}},
            }
        }
    },
}
print("\n[Step 6a] Amazon OpenSearch Serverless (vector search collection) - POST /docs-index/_search")
print(json.dumps(opensearch_query, indent=2))

pgvector_sql = """-- Amazon Aurora PostgreSQL / RDS with the pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE chunks (id bigserial PRIMARY KEY, text text, dept text, access text,
                     source text, embedding vector(%d));
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
-- <=> is cosine DISTANCE (0 = identical), so similarity = 1 - distance
SELECT text, source, 1 - (embedding <=> %%(qvec)s::vector) AS score
FROM chunks
WHERE dept = 'finance' AND access = ANY(ARRAY['public'])
ORDER BY embedding <=> %%(qvec)s::vector
LIMIT 3;""" % len(qvec)
print("\n[Step 6b] Aurora PostgreSQL + pgvector")
print(pgvector_sql)

s3_vectors_call = {
    "vectorBucketName": "my-vector-bucket", "indexName": "docs-index", "topK": 3,
    "queryVector": {"float32": short_vec},
    "filter": {"$and": [{"dept": {"$eq": "finance"}}, {"access": {"$in": ["public"]}}]},
    "returnMetadata": True, "returnDistance": True,
}
print("\n[Step 6c] Amazon S3 Vectors - boto3.client('s3vectors').query_vectors(**payload)")
print(json.dumps(s3_vectors_call, indent=2))
print("\nDRY-RUN only: no AWS calls were made. SimpleVectorStore = the same idea, in memory.")
