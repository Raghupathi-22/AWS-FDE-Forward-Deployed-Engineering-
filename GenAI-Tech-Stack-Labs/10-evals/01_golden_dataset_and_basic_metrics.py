"""01 - Golden dataset + basic (deterministic) metrics.

Idea: before you trust an LLM app, run it over a fixed "golden dataset" of questions with known
good answers, and compute cheap, repeatable metrics. Same input -> same score -> easy to compare.

Metrics used here:
  * Exact Match (EM)      - answer text == expected text (after normalising). Very strict.
  * Token F1              - word overlap between answer and expected answer (SQuAD metric).
  * Keyword recall        - did the answer contain the must-have facts (e.g. "30 days")?
  * Refusal correctness   - did the bot say "I don't know" ONLY for unanswerable questions?
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
from collections import defaultdict

from common.llm import banner
from eval_lib import OUTPUT, RagQA, load_golden, mean, print_table, score_item

banner("10-evals / 01 - Golden dataset and basic metrics")

# ---------------------------------------------------------------------------------------------
# Step 1: load the golden dataset. Each line is one test case with the "right answer".
# ---------------------------------------------------------------------------------------------
golden = load_golden()
cats = defaultdict(int)
for item in golden:
    cats[item["category"]] += 1
print(f"\n[Step 1] Loaded {len(golden)} golden items. Categories: {dict(cats)}")
print(f"  Example item: {json.dumps({k: golden[0][k] for k in ('id', 'question', 'expected_answer', 'keywords')})}")

# ---------------------------------------------------------------------------------------------
# Step 2: run the system under test (a tiny RAG bot) on every question.
# We use temperature=0 so results are as repeatable as possible.
# ---------------------------------------------------------------------------------------------
print("\n[Step 2] Running the RAG QA system (prompt v1, top-2 documents) on every question...")
qa = RagQA()
results = []
for item in golden:
    out = qa.answer(item["question"], version="v1", k=2)
    scores = score_item(item, out["answer"])
    results.append({**item, **out, **scores})

# ---------------------------------------------------------------------------------------------
# Step 3: per-item table. Read the answers! Numbers alone hide WHY something failed.
# ---------------------------------------------------------------------------------------------
print("\n[Step 3] Per-item scores")
rows = [[r["id"], r["category"], f"{r['em']:.0f}", f"{r['f1']:.2f}", f"{r['kw']:.2f}",
         "ok" if r["refusal_ok"] else "WRONG", r["answer"].replace("\n", " ")] for r in results]
print_table(["id", "category", "EM", "F1", "KwRec", "refusal", "answer"], rows, [4, 12, 2, 4, 5, 7, 60])

# ---------------------------------------------------------------------------------------------
# Step 4: aggregate per category. A good overall score can hide one broken category.
# ---------------------------------------------------------------------------------------------
print("\n[Step 4] Per-category summary")
by_cat = defaultdict(list)
for r in results:
    by_cat[r["category"]].append(r)
rows = []
for cat, rs in sorted(by_cat.items()):
    rows.append([cat, len(rs), f"{mean(r['em'] for r in rs):.2f}", f"{mean(r['f1'] for r in rs):.2f}",
                 f"{mean(r['kw'] for r in rs):.2f}", f"{mean(r['refusal_ok'] for r in rs):.2f}"])
rows.append(["OVERALL", len(results), f"{mean(r['em'] for r in results):.2f}", f"{mean(r['f1'] for r in results):.2f}",
             f"{mean(r['kw'] for r in results):.2f}", f"{mean(r['refusal_ok'] for r in results):.2f}"])
print_table(["category", "n", "EM", "F1", "KwRecall", "RefusalAcc"], rows)

# ---------------------------------------------------------------------------------------------
# Step 5: lessons + save raw results (keep them: you will compare future runs against them).
# ---------------------------------------------------------------------------------------------
OUTPUT.mkdir(exist_ok=True)
out_file = OUTPUT / "01_results.jsonl"
with open(out_file, "w", encoding="utf-8") as f:
    for r in results:
        f.write(json.dumps({k: r[k] for k in ("id", "category", "question", "answer", "doc_ids", "em", "f1", "kw", "refusal_ok")}) + "\n")

worst = sorted((r for r in results if r["answerable"]), key=lambda r: r["kw"] + r["f1"])[:3]
print("\n[Step 5] Lessons")
print("  * EM is almost always 0 for free-text answers - correct answers are worded differently.")
print("  * Token F1 and keyword recall give partial credit; keyword recall checks the KEY FACT.")
print("  * Refusal accuracy shows whether the bot hallucinates on unanswerable questions.")
print("  * Weakest answerable items (look at these first):", ", ".join(r["id"] for r in worst))
print(f"  Saved raw results -> {out_file.relative_to(OUTPUT.parents[1])}")
