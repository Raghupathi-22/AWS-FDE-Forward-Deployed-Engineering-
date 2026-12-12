"""01 - What are embeddings?

An embedding model turns text into a list of numbers (a vector).
Texts with similar MEANING get vectors that point in a similar direction.
We measure "how similar" with cosine similarity (1.0 = same direction, 0 = unrelated).

Run:  python 04-embeddings\01_what_are_embeddings.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import time

from common.embeddings import cosine, get_embedder
from common.llm import banner

banner("04-embeddings / 01 - What are embeddings?")

# ---------------------------------------------------------------------------
# Step 1: pick an embedding model.
# get_embedder() returns Bedrock Titan v2, OpenAI, Ollama or the offline mock,
# depending on GENAI_BACKEND. The API is the same for all of them.
# ---------------------------------------------------------------------------
embedder = get_embedder()
print(f"\n[Step 1] Embedding model: {embedder.model}")

# Sentences chosen in pairs: two about refunds, two about leave, two about cars,
# and one about the weather (the "odd one out").
sentences = [
    "How do I get a refund for my order?",
    "I want my money back for this purchase.",
    "How many vacation days do employees get?",
    "What is the annual leave policy?",
    "My car will not start in the morning.",
    "The vehicle battery is dead.",
    "It is sunny in Hyderabad today.",
]

# ---------------------------------------------------------------------------
# Step 2: embed all sentences. Use embed_many() for batches - real providers
# (e.g. OpenAI) accept many texts per API call, which is faster and cheaper.
# ---------------------------------------------------------------------------
start = time.perf_counter()
vectors = embedder.embed_many(sentences)
elapsed = (time.perf_counter() - start) * 1000
print(f"\n[Step 2] Embedded {len(sentences)} sentences in {elapsed:.1f} ms")
print(f"  Vector length (dimensions): {len(vectors[0])}")
# Real models fill every dimension; the mock hashes words into a few slots,
# so we print the first 4 NON-ZERO numbers as "index:value".
print("  First 4 non-zero numbers of each vector (index:value):")
for text, vec in zip(sentences, vectors):
    nonzero = [(i, x) for i, x in enumerate(vec) if abs(x) > 1e-9]
    preview = ", ".join(f"{i}:{x:+.3f}" for i, x in nonzero[:4])
    print(f"   [{preview}, ...] ({len(nonzero)} non-zero)  <- {text}")

# WHY normalise? Many embedding models (Titan v2 with normalize=True) return
# unit-length vectors. Then cosine similarity == dot product, which is fast.
length = sum(x * x for x in vectors[0]) ** 0.5
print(f"  Length (L2 norm) of vector 1: {length:.3f}  (1.0 means normalised)")

# ---------------------------------------------------------------------------
# Step 3: cosine similarity matrix. Each cell = similarity of row vs column.
# The diagonal is always 1.00 (a sentence compared with itself).
# ---------------------------------------------------------------------------
print("\n[Step 3] Cosine similarity matrix (S1..S7 = sentences above)")
labels = [f"S{i + 1}" for i in range(len(sentences))]
print("      " + "".join(f"{lab:>7}" for lab in labels))
for i, vi in enumerate(vectors):
    row = "".join(f"{cosine(vi, vj):7.2f}" for vj in vectors)
    print(f"  {labels[i]:<4}{row}")
for lab, text in zip(labels, sentences):
    print(f"  {lab} = {text}")

# ---------------------------------------------------------------------------
# Step 4: for each sentence, find its most similar neighbour (not itself).
# If embeddings capture meaning, the pairs we designed should find each other.
# ---------------------------------------------------------------------------
print("\n[Step 4] Nearest neighbour of each sentence")
for i, vi in enumerate(vectors):
    best_j = max((j for j in range(len(vectors)) if j != i), key=lambda j: cosine(vi, vectors[j]))
    score = cosine(vi, vectors[best_j])
    print(f"  {labels[i]} -> {labels[best_j]}  (score {score:.2f})  '{sentences[i][:35]}' ~ '{sentences[best_j][:35]}'")

print("\nKey takeaway: embeddings let computers compare MEANING with simple math.")
print("Note: the offline mock only knows a few synonyms (money->refund, vacation->leave,")
print("car->vehicle). A real model such as Titan Text Embeddings v2 learns these from data.")
