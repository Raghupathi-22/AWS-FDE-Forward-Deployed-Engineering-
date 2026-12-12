"""04 - Query rewriting and multi-query retrieval

Real users do not type perfect search queries:
  - Follow-ups depend on chat history:  "Can I carry them forward?"  (them = ?)
  - One message can hold two questions:  "meal allowance AND when are claims paid?"
Fixes:
  A. QUERY REWRITING : use the chat history to turn a follow-up into a standalone question.
  B. MULTI-QUERY     : generate several search queries, retrieve for each, merge + dedupe.

Run:  python 05-rag\04_query_rewriting_multi_query.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import re

from common.embeddings import SimpleVectorStore, chunk_text
from common.llm import banner, get_llm
from common.mock_llm import STOPWORDS, keywords

banner("05-rag / 04 - Query rewriting and multi-query")
DATA = Path(__file__).parent / "data"

store = SimpleVectorStore()
for path in sorted(DATA.glob("*.*")):
    chunks = chunk_text(path.read_text(encoding="utf-8"), chunk_size=400, overlap=60)
    store.add(chunks, [{"source": path.name, "chunk": i} for i in range(len(chunks))])
llm = get_llm()
print(f"\n[Ingest] {len(store.items)} chunks")


def top1(query: str) -> str:
    h = store.search(query, k=1)[0]
    best = max(re.split(r"(?<=[.!?])\s+", " ".join(h["text"].split())),
               key=lambda s: len(set(keywords(query)) & set(keywords(s))))
    return f"{h['metadata']['source']} (score {h['score']:.2f}) '{best[:75]}'"


# ---------------------------------------------------------------------------
# A. Query rewriting with chat history
# ---------------------------------------------------------------------------
REWRITE_PROMPT = """Rewrite the follow-up question so it can be understood WITHOUT the chat history.
Replace pronouns (it, them, that) with the real topic. Do not answer the question.
Return JSON only, like this example: {{"standalone_question": "How many sick leave days can I carry forward?"}}

<history>
{history}
</history>
<input>{question}</input>"""


def rewrite(history: list[dict], question: str) -> tuple[str, str]:
    hist = "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:])  # last 3 turns is enough
    raw = llm.ask(REWRITE_PROMPT.format(history=hist, question=question), temperature=0.0)
    try:
        new_q = json.loads(raw)["standalone_question"].strip()
    except (json.JSONDecodeError, KeyError, TypeError, AttributeError):
        new_q = ""
    # Always VALIDATE model output. If the rewrite is empty or unchanged (the offline
    # mock cannot rewrite), fall back to a simple rule: add the previous topic words.
    if new_q and new_q.lower() != question.lower():
        return new_q, "llm"
    last_user = next(m["content"] for m in reversed(history) if m["role"] == "user")
    topic = [w for w in re.findall(r"[A-Za-z]+", last_user) if w.lower() not in STOPWORDS]
    return f"{question} (topic: {' '.join(topic)})", "fallback rule"


conversations = [
    ([{"role": "user", "content": "How many sick leave days do I get?"},
      {"role": "assistant", "content": "You get 12 days of paid sick leave per year [S1]."}],
     "Can I carry them forward?"),
    ([{"role": "user", "content": "What is the hotel limit in metro cities for travel?"},
      {"role": "assistant", "content": "6,000 INR per night in metro cities [S1]."}],
     "And in smaller towns?"),
]
print("\n[A] Query rewriting")
for history, follow_up in conversations:
    new_q, how = rewrite(history, follow_up)
    print(f"\n  Follow-up : {follow_up}")
    print(f"  Rewritten : {new_q}   [{how}]")
    print(f"  Top-1 BEFORE: {top1(follow_up)}")
    print(f"  Top-1 AFTER : {top1(new_q)}")


# ---------------------------------------------------------------------------
# B. Multi-query retrieval
# ---------------------------------------------------------------------------
MULTI_PROMPT = """Generate 3 different search queries that together cover every part of the user question.
Split questions that ask two things. Use different words (synonyms) in each query.
Return JSON only, like this example: {{"queries": ["query one", "query two", "query three"]}}

<input>{question}</input>"""


def multi_queries(question: str) -> list[tuple[str, str]]:
    raw = llm.ask(MULTI_PROMPT.format(question=question), temperature=0.0)
    try:
        llm_qs = [q for q in json.loads(raw)["queries"] if isinstance(q, str)]
    except (json.JSONDecodeError, KeyError, TypeError):
        llm_qs = []
    out = [(question, "original")]
    # Keep only real queries (3+ words). The mock returns single keywords, so they are dropped.
    out += [(q, "llm") for q in llm_qs if len(q.split()) >= 3]
    if len(out) < 3:
        # Rule-based backup: split on "and" (decomposition) - cheap and predictable.
        parts = [p.strip(" ?") for p in re.split(r"\band\b", question) if len(p.split()) >= 2]
        out += [(p, "split on 'and'") for p in parts if len(parts) > 1]
    return out


question = "What is the daily meal allowance and when are approved travel expense claims paid?"
print("\n" + "-" * 70)
print(f"[B] Multi-query for: {question}")
queries = multi_queries(question)
merged: dict[tuple, dict] = {}
for q, how in queries:
    hits = store.search(q, k=2)
    print(f"  query [{how:<14}] '{q}'")
    for h in hits:
        key = (h["metadata"]["source"], h["metadata"]["chunk"])
        print(f"      -> {key[0]}#{key[1]} score={h['score']:.2f}")
        # Dedupe: the same chunk found by several queries is kept once, with its best score.
        if key not in merged or h["score"] > merged[key]["score"]:
            merged[key] = h

final = sorted(merged.values(), key=lambda h: -h["score"])
print(f"\n  Total hits {sum(1 for _ in queries) * 2} -> {len(final)} unique chunks after dedupe:")
for h in final:
    print(f"   {h['score']:.2f} {h['metadata']['source']}#{h['metadata']['chunk']}")

context = "\n\n".join(h["text"] for h in final[:4])
answer = llm.chat([{"role": "user", "content": f"<context>\n{context}\n</context>\n<question>{question}</question>"}],
                  system="Answer only from the context. Answer every part of the question.").text
print(f"\n  ANSWER: {answer}")
print("\nKey takeaway: fix the QUERY before you blame the model. Rewriting costs one small LLM call.")
