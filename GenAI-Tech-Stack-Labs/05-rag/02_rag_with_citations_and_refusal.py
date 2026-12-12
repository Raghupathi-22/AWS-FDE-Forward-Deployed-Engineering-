"""02 - RAG with citations and refusal ("I don't know")

A trustworthy RAG assistant must:
  1. CITE where each fact came from (users and auditors can check it).
  2. REFUSE when the documents do not contain the answer (no hallucination).
We use TWO safety nets:
  - Retrieval gate : if the best chunk score < threshold, do not even call the LLM.
  - Prompt rule    : the LLM must say "I don't know" if the context is not enough.
Then we VALIDATE citations: every [S#] must point to a chunk we really sent.

Run:  python 05-rag\02_rag_with_citations_and_refusal.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import re

from common.embeddings import SimpleVectorStore, chunk_text
from common.llm import banner, get_llm

banner("05-rag / 02 - Citations and refusal")
DATA = Path(__file__).parent / "data"

# --- Ingestion (same as lab 01) ---------------------------------------------
store = SimpleVectorStore()
for path in sorted(DATA.glob("*.*")):
    chunks = chunk_text(path.read_text(encoding="utf-8"), chunk_size=500, overlap=80)
    store.add(chunks, [{"source": path.name, "chunk": i} for i in range(len(chunks))])
print(f"\n[Ingest] {len(store.items)} chunks indexed")

MIN_SCORE = 0.25          # tune this on real questions for YOUR embedding model
REFUSAL = "I don't know based on the provided documents."
SYSTEM = (
    "You answer questions about AnyCompany policies.\n"
    "Rules:\n"
    "1. Use ONLY the information inside <context>. Do not use outside knowledge.\n"
    "2. Put the source id after every fact, like [S1] or [S2].\n"
    f"3. If the context does not contain the answer, reply exactly: {REFUSAL}\n"
    "4. Be short: at most 3 sentences."
)
llm = get_llm()


def answer(question: str) -> dict:
    hits = store.search(question, k=3)
    best = hits[0]["score"] if hits else 0.0

    # Safety net 1: retrieval gate. Saves cost and avoids "creative" answers.
    if best < MIN_SCORE:
        return {"answer": REFUSAL, "citations": [], "refused": True,
                "reason": f"best retrieval score {best:.2f} < {MIN_SCORE}"}

    # Only keep chunks above the threshold, so weak chunks do not confuse the model.
    hits = [h for h in hits if h["score"] >= MIN_SCORE]
    context = "\n\n".join(f"[S{i}]\n{h['text']}" for i, h in enumerate(hits, start=1))
    prompt = f"<context>\n{context}\n</context>\n\n<question>{question}</question>"
    text = llm.chat([{"role": "user", "content": prompt}], system=SYSTEM, temperature=0.0).text.strip()

    # Safety net 2: the model itself refused.
    if "don't know" in text.lower() or "do not know" in text.lower():
        return {"answer": REFUSAL, "citations": [], "refused": True, "reason": "model said context is not enough"}

    # Attach [S#] if the model forgot (the offline mock never writes citations).
    if not re.search(r"\[S\d+\]", text):
        parts = []
        for sent in re.split(r"(?<=[.!?])\s+", text):
            ids = [i for i, h in enumerate(hits, start=1) if sent[:40] in h["text"]]
            parts.append(f"{sent} [S{ids[0]}]" if ids else sent)
        text = " ".join(parts)

    # Validate citations: drop any id that we did not send (a hallucinated source).
    cited = sorted({int(n) for n in re.findall(r"\[S(\d+)\]", text)})
    valid = [n for n in cited if 1 <= n <= len(hits)]
    citations = [{"id": f"S{n}", "source": hits[n - 1]["metadata"]["source"],
                  "chunk": hits[n - 1]["metadata"]["chunk"], "score": round(hits[n - 1]["score"], 2)} for n in valid]
    return {"answer": text, "citations": citations, "refused": False,
            "reason": "answered" if citations else "answered WITHOUT valid citation - review!"}


questions = [
    "Can I carry forward unused sick leave?",               # answerable
    "Who approves refunds above 1 lakh INR?",               # answerable
    "What is the dress code for client meetings?",          # not in documents
    "What is the CEO's salary?",                            # not in documents
    "Are personal laptops allowed for client demos?",       # related chunks found, but no answer
    "How many days of paternity leave do fathers get?",     # answerable ("paternity")
]

summary = []
for q in questions:
    print("\n" + "-" * 70)
    print(f"Q: {q}")
    result = answer(q)
    # A structured result is easy to log, test and show in a UI.
    print(json.dumps(result, indent=2))
    summary.append((q, "REFUSED" if result["refused"] else "ANSWERED", len(result["citations"])))

print("\n" + "=" * 70)
print(f"{'Question':<52}{'Result':<10}{'Citations':>9}")
for q, status, n in summary:
    print(f"{q:<52}{status:<10}{n:>9}")
print("\nKey takeaway: saying 'I don't know' is a FEATURE. A wrong confident answer about")
print("policy (refunds, leave, insurance) can cost real money or break compliance.")
