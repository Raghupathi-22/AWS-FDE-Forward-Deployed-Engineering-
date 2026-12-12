"""03 - Chunking strategies

LLMs and embedding models have input limits, and one long document gives one
"blurry" vector. So we cut documents into CHUNKS and embed each chunk.
How you cut matters a lot for RAG quality. We compare 3 strategies:

  A. Fixed-size     - every N characters (simple, but cuts words/sentences)
  B. Sentence-based - pack whole sentences up to N chars, with overlap
  C. Structure-based - split on markdown headings, keep the heading as metadata

Run:  python 04-embeddings\03_chunking_strategies.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import re

from common.embeddings import SimpleVectorStore, chunk_text
from common.llm import banner

banner("04-embeddings / 03 - Chunking strategies")

DOC = Path(__file__).parent / "data" / "employee_handbook.md"
text = DOC.read_text(encoding="utf-8")
print(f"\n[Step 1] Loaded {DOC.name}: {len(text)} characters, ~{len(text) // 4} tokens")


# --- Strategy A: fixed-size -------------------------------------------------
def fixed_size_chunks(t: str, size: int = 500) -> list[str]:
    # WHY it is risky: a cut can land in the middle of a word or a number,
    # e.g. "24 days" -> "24 d" | "ays". The meaning is split across chunks.
    return [t[i : i + size] for i in range(0, len(t), size)]


# --- Strategy B: sentence-based with overlap (common.embeddings.chunk_text) --
# Overlap repeats the end of the previous chunk at the start of the next one,
# so a fact near a boundary is not lost.
def sentence_chunks(t: str) -> list[str]:
    return chunk_text(t, chunk_size=500, overlap=100)


# --- Strategy C: structure-based (markdown headings) ------------------------
def heading_chunks(t: str, max_size: int = 800) -> list[dict]:
    """Split on '#', '##', '###' headings. Each chunk remembers its heading path
    (e.g. 'Leave Policy > Sick Leave') - great for citations and filtering.
    Sections that are still too long are sub-split by sentences."""
    chunks, path, buf = [], {}, []

    def flush():
        body = "\n".join(buf).strip()
        if body:
            # Skip level 1 (the document title) to keep the path short.
            title = " > ".join(path[k] for k in sorted(path) if k > 1) or "Introduction"
            for piece in chunk_text(body, chunk_size=max_size, overlap=100):
                # Prefix the heading so the chunk is self-explaining when embedded.
                chunks.append({"text": f"[{title}] {piece}", "section": title})
        buf.clear()

    for line in t.splitlines():
        m = re.match(r"^(#{1,3})\s+(.*)", line)
        if m:
            flush()
            level = len(m.group(1))
            path = {k: v for k, v in path.items() if k < level}  # drop deeper levels
            path[level] = re.sub(r"^[\d.]+\s*", "", m.group(2)).strip()
        else:
            buf.append(line)
    flush()
    return chunks


strategies = {
    "A. Fixed-size (500 chars)": fixed_size_chunks(text),
    "B. Sentence + overlap (500/100)": sentence_chunks(text),
    "C. Markdown headings": [c["text"] for c in heading_chunks(text)],
}

# ---------------------------------------------------------------------------
# Step 2: compare chunk counts and sizes.
# ---------------------------------------------------------------------------
print("\n[Step 2] Chunk statistics")
print(f"  {'Strategy':<34}{'Chunks':>7}{'Avg':>7}{'Min':>7}{'Max':>7}")
for name, chunks in strategies.items():
    sizes = [len(c) for c in chunks]
    print(f"  {name:<34}{len(chunks):>7}{sum(sizes) // len(sizes):>7}{min(sizes):>7}{max(sizes):>7}")

# ---------------------------------------------------------------------------
# Step 3: look at chunk boundaries. Where does chunk #2 end and #3 start?
# ---------------------------------------------------------------------------
print("\n[Step 3] Boundary check (end of chunk 2 | start of chunk 3)")
for name, chunks in strategies.items():
    end = chunks[1][-45:].replace("\n", " ")
    start = chunks[2][:45].replace("\n", " ")
    print(f"  {name:<34} ...{end!r} | {start!r}...")

print("\n  Section metadata from strategy C (first 6 chunks):")
for c in heading_chunks(text)[:6]:
    print(f"   - {c['section']}  ({len(c['text'])} chars)")

# ---------------------------------------------------------------------------
# Step 4: does chunking change retrieval? Index each strategy and ask questions.
# ---------------------------------------------------------------------------
questions = [
    "How many sick leave days do I get and can they be carried forward?",
    "What is the hotel limit per night in metro cities?",
]
print("\n[Step 4] Retrieval quality per strategy (top-1 chunk)")
for q in questions:
    print(f"\n  Q: {q}")
    for name, chunks in strategies.items():
        store = SimpleVectorStore()
        store.add(chunks)
        hit = store.search(q, k=1)[0]
        snippet = " ".join(hit["text"].split())[:110]
        print(f"   {name[:2]} score={hit['score']:.2f}  {snippet}...")

print("\nTakeaways:")
print("  - Fixed-size is fast but cuts sentences; avoid for prose.")
print("  - Sentence + overlap is a solid default (Bedrock Knowledge Bases 'fixed size' uses tokens + overlap %).")
print("  - Heading-based keeps topics together and gives section metadata for citations.")
print("  - Always TEST chunk size on real questions; 300-1000 tokens with 10-20% overlap is a common start.")
