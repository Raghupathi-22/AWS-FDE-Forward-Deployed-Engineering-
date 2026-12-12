"""03 - RAG metrics: evaluate RETRIEVAL separately from GENERATION.

A RAG answer can be wrong for two very different reasons:
  1. Retrieval failed  -> the right document never reached the LLM (fix: chunking, embeddings, hybrid search, reranker)
  2. Generation failed -> the right document was there but the LLM ignored or twisted it (fix: prompt, model)
So we label which document ids are relevant for each question and measure retrieval on its own.

Retrieval metrics (need labelled relevant_doc_ids):
  * Hit rate@k        - was at least one relevant doc in the top k?
  * MRR               - 1 / rank of the first relevant doc (rewards putting it at the top)
  * Context precision - how much of what we retrieved is relevant (rank-weighted, RAGAS style)
  * Context recall    - how much of the relevant docs did we retrieve?
RAGAS-style generation metrics (implemented simply here, no `ragas` install needed):
  * Faithfulness      - share of answer sentences (claims) supported by the retrieved context
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.llm import banner
from common.mock_llm import keywords, split_sentences
from eval_lib import RagQA, load_golden, mean, print_table

banner("10-evals / 03 - RAG retrieval metrics (hit rate, MRR, context precision/recall)")


def hit_rate(retrieved: list[str], relevant: set[str]) -> float:
    return float(any(d in relevant for d in retrieved))


def reciprocal_rank(retrieved: list[str], relevant: set[str]) -> float:
    for rank, d in enumerate(retrieved, start=1):
        if d in relevant:
            return 1.0 / rank
    return 0.0


def context_precision(retrieved: list[str], relevant: set[str]) -> float:
    """RAGAS-style: average of precision@i at every rank i where a relevant doc appears."""
    hits, total = 0, 0.0
    for i, d in enumerate(retrieved, start=1):
        if d in relevant:
            hits += 1
            total += hits / i
    return total / hits if hits else 0.0


def context_recall(retrieved: list[str], relevant: set[str]) -> float:
    return len(relevant & set(retrieved)) / len(relevant) if relevant else 1.0


def claim_faithfulness(answer: str, context: str) -> float:
    """Simplified RAGAS faithfulness: a claim (sentence) is 'supported' if >=60% of its keywords are in the context.
    Real RAGAS asks an LLM to split claims and verify each one - same idea, smarter checker."""
    ctx = set(keywords(context))
    claims = split_sentences(answer)
    if not claims:
        return 0.0
    supported = sum(1 for c in claims if keywords(c) and mean(w in ctx for w in keywords(c)) >= 0.6)
    return supported / len(claims)


qa = RagQA()
golden = [g for g in load_golden() if g["answerable"]]  # unanswerable items have no relevant docs
print(f"\nEvaluating retrieval on {len(golden)} answerable questions. Knowledge base: {len(qa.docs)} docs.")

# ---------------------------------------------------------------------------------------------
# Step 1: per-question retrieval at k=3
# ---------------------------------------------------------------------------------------------
K = 3
print(f"\n[Step 1] Per-question retrieval (k={K})")
rows = []
for g in golden:
    got, rel = qa.retrieve(g["question"], k=K), set(g["relevant_doc_ids"])
    rows.append([g["id"], ",".join(sorted(rel)), ",".join(got), f"{hit_rate(got, rel):.0f}",
                 f"{reciprocal_rank(got, rel):.2f}", f"{context_precision(got, rel):.2f}", f"{context_recall(got, rel):.2f}"])
print_table(["id", "relevant", f"retrieved@{K}", "hit", "RR", "ctxPrec", "ctxRec"], rows)

# ---------------------------------------------------------------------------------------------
# Step 2: how does k change things? Bigger k = better recall but more tokens + more noise.
# ---------------------------------------------------------------------------------------------
print("\n[Step 2] Effect of k (top-k documents sent to the LLM)")
rows = []
for k in (1, 2, 3, 5):
    res = [(qa.retrieve(g["question"], k=k), set(g["relevant_doc_ids"])) for g in golden]
    rows.append([k, f"{mean(hit_rate(r, s) for r, s in res):.2f}", f"{mean(reciprocal_rank(r, s) for r, s in res):.2f}",
                 f"{mean(context_precision(r, s) for r, s in res):.2f}", f"{mean(context_recall(r, s) for r, s in res):.2f}",
                 f"{mean(len(set(r) & s) / k for r, s in res):.2f}"])
print_table(["k", "HitRate", "MRR", "CtxPrecision", "CtxRecall", "Precision@k"], rows)

# ---------------------------------------------------------------------------------------------
# Step 3: end-to-end diagnosis - combine retrieval + answer quality to find the ROOT CAUSE.
# ---------------------------------------------------------------------------------------------
print("\n[Step 3] Root-cause table: retrieval vs generation (k=2)")
rows, causes = [], {"OK": 0, "RETRIEVAL miss": 0, "GENERATION issue": 0}
for g in golden:
    out = qa.answer(g["question"], k=2)
    ctx = " ".join(qa.docs[d]["text"] for d in out["doc_ids"])
    recall = context_recall(out["doc_ids"], set(g["relevant_doc_ids"]))
    faith = claim_faithfulness(out["answer"], ctx)
    has_fact = all(k.lower() in out["answer"].lower() for k in g["keywords"])
    cause = "OK" if has_fact else ("RETRIEVAL miss" if recall < 1 else "GENERATION issue")
    causes[cause] += 1
    rows.append([g["id"], f"{recall:.2f}", f"{faith:.2f}", "yes" if has_fact else "no", cause])
print_table(["id", "ctxRecall", "faithful", "key fact?", "diagnosis"], rows)
print(f"\n  Summary: {causes}")
print("  -> Fix the biggest bucket first. Retrieval misses need better search (hybrid/BM25, reranking,")
print("     metadata filters, better chunking); generation issues need prompt or model changes.")

print("\n[RAGAS cheat-sheet] (the popular open-source RAG eval library)")
print_table(["RAGAS metric", "needs", "question it answers"], [
    ["faithfulness", "answer + context", "Is the answer grounded (no hallucination)?"],
    ["answer_relevancy", "question + answer", "Does the answer address the question?"],
    ["context_precision", "question + contexts (+ref)", "Are relevant chunks ranked at the top?"],
    ["context_recall", "contexts + reference answer", "Did retrieval find everything needed?"],
])
print("  Bedrock equivalent: Knowledge Base 'RAG evaluation' jobs (see 05_bedrock_model_evaluation.py).")
