"""01 - Basic RAG (Retrieval-Augmented Generation)

The 5 steps of every RAG system:
  1. LOAD     documents (policies, FAQs, manuals...)
  2. CHUNK    them into small pieces
  3. EMBED    each chunk and store it in a vector store   (steps 1-3 = "ingestion", done once)
  4. RETRIEVE the chunks most similar to the user question  (done per question)
  5. GENERATE an answer with the LLM, using ONLY those chunks, with [source] citations

Run:  python 05-rag\01_basic_rag.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import re

from common.embeddings import SimpleVectorStore, chunk_text
from common.llm import banner, get_llm

banner("05-rag / 01 - Basic RAG")
DATA = Path(__file__).parent / "data"

# ---------------------------------------------------------------------------
# Step 1 + 2: LOAD and CHUNK. We keep the file name as metadata so we can cite it.
# ---------------------------------------------------------------------------
texts, metas = [], []
for path in sorted(DATA.glob("*.*")):
    doc = path.read_text(encoding="utf-8")
    for i, chunk in enumerate(chunk_text(doc, chunk_size=500, overlap=80)):
        texts.append(chunk)
        metas.append({"source": path.name, "chunk": i})
print(f"\n[Step 1-2] Loaded {len(set(m['source'] for m in metas))} documents -> {len(texts)} chunks")

# ---------------------------------------------------------------------------
# Step 3: EMBED + STORE. SimpleVectorStore calls the embedding model for us.
# ---------------------------------------------------------------------------
store = SimpleVectorStore()
store.add(texts, metas)
print(f"[Step 3]   Embedded and stored {len(store.items)} chunks ({store.embedder.model})")

# The system prompt sets the rules. Clear rules = fewer hallucinations.
SYSTEM = (
    "You are a helpful HR and policy assistant for AnyCompany. "
    "Answer ONLY from the documents inside the <context> tags. "
    "After each fact, cite its source id in square brackets, for example [S1]. "
    "If the documents do not contain the answer, say you don't know."
)


def build_prompt(question: str, hits: list[dict]) -> str:
    # Each chunk gets a short id ([S1], [S2]...) on its own line. Short ids are
    # easier for the model to copy than long file names.
    blocks = [f"[S{i}]\n{h['text']}" for i, h in enumerate(hits, start=1)]
    context = "\n\n".join(blocks)
    return f"<context>\n{context}\n</context>\n\n<question>{question}</question>"


def add_citations(answer: str, hits: list[dict]) -> str:
    """If the model forgot citations (the offline mock always does), attach the
    [S#] of the chunk that contains each answer sentence."""
    if re.search(r"\[S\d+\]", answer):
        return answer
    out = []
    for sent in re.split(r"(?<=[.!?])\s+", answer.strip()):
        ids = [f"[S{i}]" for i, h in enumerate(hits, start=1) if sent.strip()[:40] in h["text"]]
        out.append(f"{sent} {ids[0]}" if ids else sent)
    return " ".join(out)


llm = get_llm()
questions = [
    "How many sick leave days do employees get?",
    "What is the hotel limit per night in metro cities?",
    "How long do refunds to UPI take?",
]

for q in questions:
    print("\n" + "-" * 70)
    print(f"QUESTION: {q}")

    # Step 4: RETRIEVE top-3 chunks.
    hits = store.search(q, k=3)
    print("[Step 4] Retrieved chunks:")
    for i, h in enumerate(hits, start=1):
        print(f"   S{i} score={h['score']:.2f}  {h['metadata']['source']}#{h['metadata']['chunk']}"
              f"  '{' '.join(h['text'].split())[:60]}...'")

    # Step 5: GENERATE. temperature=0 -> stable, factual answers.
    prompt = build_prompt(q, hits)
    resp = llm.chat([{"role": "user", "content": prompt}], system=SYSTEM, temperature=0.0, max_tokens=300)
    answer = add_citations(resp.text, hits)
    print(f"[Step 5] ANSWER: {answer}")
    cited = sorted(set(re.findall(r"\[S(\d+)\]", answer)))
    for n in cited:
        print(f"         [S{n}] = {hits[int(n) - 1]['metadata']['source']}")
    print(f"         tokens in/out: {resp.input_tokens}/{resp.output_tokens}  latency: {resp.latency_ms:.0f} ms")

print("\nKey takeaway: the LLM did not 'know' our policies - we GAVE it the right chunks at question time.")
