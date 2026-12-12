"""02 - Keyword search vs semantic search

Keyword search matches the EXACT words. Customers rarely use the same words
as your documentation ("money back" vs "refund"). Semantic search compares
embeddings, so it can match by MEANING.

Run:  python 04-embeddings\02_semantic_search.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import re

from common.embeddings import cosine, get_embedder
from common.llm import banner

banner("04-embeddings / 02 - Keyword search vs semantic search")

DATA = Path(__file__).parent / "data" / "faq.json"
faqs = json.loads(DATA.read_text(encoding="utf-8"))
print(f"\n[Step 1] Loaded {len(faqs)} FAQ entries from {DATA.name}")

# We search over "question + answer" so both parts can match.
docs = [f"{f['question']} {f['answer']}" for f in faqs]

# ---------------------------------------------------------------------------
# Keyword search: the "classic" approach (like SQL LIKE or a simple search box).
# Lowercase, split into words, drop very common words, count shared words.
# No stemming, no synonyms -> "floods" != "flood", "money" != "refund".
# ---------------------------------------------------------------------------
STOP = {"a", "an", "the", "is", "do", "i", "my", "how", "what", "can", "to", "for", "in", "of", "when", "will", "it", "does"}


def tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP}


def keyword_search(query: str, k: int = 1) -> list[tuple[int, dict]]:
    q = tokens(query)
    scored = [(len(q & tokens(d)), f) for d, f in zip(docs, faqs)]
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]


# ---------------------------------------------------------------------------
# Semantic search: embed every document ONCE (this is "indexing"), then embed
# each query and rank documents by cosine similarity.
# ---------------------------------------------------------------------------
embedder = get_embedder()
doc_vectors = embedder.embed_many(docs)
print(f"[Step 2] Indexed {len(doc_vectors)} documents with '{embedder.model}' ({len(doc_vectors[0])} dims)")


def semantic_search(query: str, k: int = 1) -> list[tuple[float, dict]]:
    qv = embedder.embed(query)
    scored = [(cosine(qv, dv), f) for dv, f in zip(doc_vectors, faqs)]
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]


# Each test query has the FAQ id a human would expect.
# The queries use DIFFERENT words from the FAQ text on purpose.
tests = [
    ("How can I get my money back?", "FAQ-01"),
    ("I cannot remember my password", "FAQ-07"),
    ("My car got damaged in the flood", "FAQ-14"),
    ("Do I need a doctor note for a medical claim?", "FAQ-15"),
    ("How many vacation days will I have?", "FAQ-12"),
    ("When will my delivery arrive?", "FAQ-04"),
]

print("\n[Step 3] Compare top-1 result for each query")
print(f"  {'Query':<46}{'Expected':<10}{'Keyword':<18}{'Semantic':<18}")
print("  " + "-" * 90)
kw_ok = sem_ok = 0
for query, expected in tests:
    kw_score, kw_doc = keyword_search(query)[0]
    sem_score, sem_doc = semantic_search(query)[0]
    # A keyword score of 0 means NOTHING matched - the search returned junk.
    kw_id = kw_doc["id"] if kw_score > 0 else "(no match)"
    kw_mark = "OK " if kw_id == expected else "X  "
    sem_mark = "OK " if sem_doc["id"] == expected else "X  "
    kw_ok += kw_id == expected
    sem_ok += sem_doc["id"] == expected
    print(f"  {query:<46}{expected:<10}{kw_mark}{kw_id:<15}{sem_mark}{sem_doc['id']} ({sem_score:.2f})")

print(f"\n  Keyword search correct : {kw_ok}/{len(tests)}")
print(f"  Semantic search correct: {sem_ok}/{len(tests)}")

# ---------------------------------------------------------------------------
# Step 4: show the full top-3 for one query so you can see the ranking.
# ---------------------------------------------------------------------------
query = "How can I get my money back?"
print(f"\n[Step 4] Semantic top-3 for: '{query}'")
for rank, (score, f) in enumerate(semantic_search(query, k=3), start=1):
    print(f"  {rank}. {f['id']} score={score:.3f}  Q: {f['question']}")

# ---------------------------------------------------------------------------
# Step 5: where keyword search is STILL better - exact codes and IDs.
# Embeddings blur exact strings, so production systems use HYBRID search
# (keyword/BM25 + vectors). You will build that in 05-rag\03.
# ---------------------------------------------------------------------------
query = "ORD-1234"
kw_score, kw_doc = keyword_search(query)[0]
print(f"\n[Step 5] Exact-ID query '{query}': keyword search -> {kw_doc['id']} (matched {kw_score} words)")
print("  Lesson: use semantic search for meaning, keyword search for exact IDs, codes and names.")
