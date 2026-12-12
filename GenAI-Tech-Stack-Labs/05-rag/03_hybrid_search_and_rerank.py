"""03 - Hybrid search (BM25 + vectors) + Reciprocal Rank Fusion + rerank

Vector search is great for MEANING ("money back" ~ "refund") but weak for exact
tokens (order ids like ORD-1234, error codes, product names).
BM25 keyword search is the opposite. HYBRID search runs both and merges them.

  question --> BM25 top-N ----\
                               >-- RRF merge --> rerank --> top-k to the LLM
  question --> vector top-N --/

Run:  python 05-rag\03_hybrid_search_and_rerank.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import math
import re
from collections import Counter

from common.embeddings import SimpleVectorStore, chunk_text, cosine
from common.llm import banner

banner("05-rag / 03 - Hybrid search and rerank")
DATA = Path(__file__).parent / "data"

chunks, metas = [], []
for path in sorted(DATA.glob("*.*")):
    for i, c in enumerate(chunk_text(path.read_text(encoding="utf-8"), chunk_size=400, overlap=60)):
        chunks.append(c)
        metas.append({"source": path.name, "chunk": i})
print(f"\n[Ingest] {len(chunks)} chunks")


# ---------------------------------------------------------------------------
# BM25 in pure Python. Same formula used by OpenSearch/Elasticsearch.
#   score = sum over query terms of  IDF(term) * tf*(k1+1) / (tf + k1*(1 - b + b*len/avg_len))
#   IDF : rare words (ORD-1234) matter more than common words (policy)
#   k1  : how fast repeated words stop adding score (saturation)
#   b   : how much long chunks are penalised
# ---------------------------------------------------------------------------
def tokenize(text: str) -> list[str]:
    # Keep hyphenated ids like "ord-1234" or "clm-2045" as ONE token.
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tfs = [Counter(tokenize(d)) for d in docs]
        self.lens = [sum(tf.values()) for tf in self.tfs]
        self.avg = sum(self.lens) / len(self.lens)
        df = Counter(t for tf in self.tfs for t in tf)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 5) -> list[tuple[int, float]]:
        scores = []
        for i, tf in enumerate(self.tfs):
            s = 0.0
            for t in tokenize(query):
                if t in tf:
                    norm = tf[t] + self.k1 * (1 - self.b + self.b * self.lens[i] / self.avg)
                    s += self.idf[t] * tf[t] * (self.k1 + 1) / norm
            scores.append((i, s))
        return sorted((x for x in scores if x[1] > 0), key=lambda x: -x[1])[:k]


bm25 = BM25(chunks)
store = SimpleVectorStore()
store.add(chunks, [{**m, "idx": i} for i, m in enumerate(metas)])


def vector_search(query: str, k: int = 5) -> list[tuple[int, float]]:
    return [(h["metadata"]["idx"], h["score"]) for h in store.search(query, k=k)]


# ---------------------------------------------------------------------------
# Reciprocal Rank Fusion: score = sum of 1 / (60 + rank) over each result list.
# WHY ranks and not raw scores? BM25 scores (0..20+) and cosine (0..1) are on
# different scales; ranks are comparable. 60 is the constant from the RRF paper.
# ---------------------------------------------------------------------------
def rrf(*result_lists: list[tuple[int, float]], k: int = 60) -> list[tuple[int, float]]:
    fused: dict[int, float] = {}
    for results in result_lists:
        for rank, (idx, _) in enumerate(results, start=1):
            fused[idx] = fused.get(idx, 0.0) + 1.0 / (k + rank)
    return sorted(fused.items(), key=lambda x: -x[1])


# ---------------------------------------------------------------------------
# Rerank: look at (question, chunk) TOGETHER and re-score the short list.
# Here: a simple, transparent scorer that mixes 3 signals:
#   0.6 * semantic similarity + 0.4 * query-term coverage + bonus for exact ids.
# In production use a cross-encoder reranker: Amazon Rerank 1.0 or Cohere
# Rerank 3.5 on Bedrock (bedrock-agent-runtime.rerank) - payload shown below.
# ---------------------------------------------------------------------------
STOP = {"how", "do", "i", "the", "a", "is", "for", "to", "of", "my", "what", "can", "and", "in", "long", "take", "where"}


def stem(t: str) -> str:
    return t[:-1] if len(t) > 3 and t.endswith("s") else t   # "wallets" -> "wallet"


def rerank(query: str, candidates: list[int], top_k: int = 3) -> list[tuple[int, float]]:
    q_terms = {stem(t) for t in tokenize(query) if t not in STOP}
    q_vec = store.embedder.embed(query)
    scored = []
    for idx in candidates:
        c_terms = {stem(t) for t in tokenize(chunks[idx])}
        coverage = len(q_terms & c_terms) / max(1, len(q_terms))
        semantic = cosine(q_vec, store.items[idx]["vector"])
        id_bonus = 0.5 if any("-" in t and t in c_terms for t in q_terms) else 0.0
        scored.append((idx, round(0.6 * semantic + 0.4 * coverage + id_bonus, 3)))
    return sorted(scored, key=lambda x: -x[1])[:top_k]


def label(idx: int) -> str:
    m = metas[idx]
    return f"{m['source']}#{m['chunk']}"


queries = [
    "How do I return ORD-1234 for a refund?",       # exact id -> BM25 helps
    "How long until my money comes back to my wallet?",   # paraphrase -> vectors help
    "Where do I track claim CLM-2045?",             # exact id + meaning
]
for q in queries:
    print("\n" + "-" * 70)
    print(f"QUERY: {q}")
    kw = bm25.search(q, k=5)
    vec = vector_search(q, k=5)
    fused = rrf(kw, vec)
    final = rerank(q, [i for i, _ in fused[:6]], top_k=3)
    print("  BM25   top-3:", ", ".join(f"{label(i)}({s:.1f})" for i, s in kw[:3]) or "(none)")
    print("  Vector top-3:", ", ".join(f"{label(i)}({s:.2f})" for i, s in vec[:3]))
    print("  RRF    top-3:", ", ".join(f"{label(i)}({s:.4f})" for i, s in fused[:3]))
    print("  Rerank top-3:", ", ".join(f"{label(i)}({s:.2f})" for i, s in final))
    # Show the sentence of the winning chunk that shares the most words with the query.
    q_terms = {stem(t) for t in tokenize(q) if t not in STOP}
    sentences = re.split(r"(?<=[.!?])\s+", " ".join(chunks[final[0][0]].split()))
    best = max(sentences, key=lambda s: len(q_terms & {stem(t) for t in tokenize(s)}))
    print(f"  Best chunk {label(final[0][0])}: '...{best[:110]}'")

# Dry-run: the managed reranker request (no AWS call is made here).
rerank_request = {
    "queries": [{"type": "TEXT", "textQuery": {"text": queries[0]}}],
    "sources": [{"type": "INLINE", "inlineDocumentSource": {"type": "TEXT", "textDocument": {"text": "<chunk text>"}}}],
    "rerankingConfiguration": {"type": "BEDROCK_RERANKING_MODEL", "bedrockRerankingConfiguration": {
        "numberOfResults": 3,
        "modelConfiguration": {"modelArn": "arn:aws:bedrock:us-west-2::foundation-model/amazon.rerank-v1:0"}}},
}
print("\n[DRY-RUN] boto3.client('bedrock-agent-runtime').rerank(**request):")
print(json.dumps(rerank_request, indent=1))
print("\nKey takeaway: hybrid + rerank is the default for production RAG. OpenSearch supports")
print("hybrid queries natively; Bedrock Knowledge Bases has a HYBRID search type and reranking.")
