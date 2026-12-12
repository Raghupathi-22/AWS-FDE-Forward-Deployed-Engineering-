"""04 - Regression testing for prompts: never ship a prompt change without running the evals.

A prompt is code. A "small" edit (shorter instructions to save tokens, new tone, new model) can
silently break answers. So we:
  1. run the BASELINE prompt (v1, in production) and a CANDIDATE prompt on the same golden dataset,
  2. show a diff table (which items got better / worse),
  3. apply a QUALITY GATE: absolute minimums + "no metric drops more than X" -> PASS / FAIL.
In CI (GitHub Actions, CodeBuild, CodePipeline) a FAIL would block the merge - see test_prompt_quality.py.
This demo only PRINTS the gate result and exits 0 so the lab keeps running.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.llm import banner
from eval_lib import PROMPTS, RagQA, load_golden, mean, print_table, score_item

banner("10-evals / 04 - Regression testing prompts (v1 vs candidates)")

# Gate settings - agree on these with the business owner BEFORE looking at results.
MIN_ABSOLUTE = {"f1": 0.45, "kw": 0.75, "refusal_ok": 0.85}
MAX_DROP = 0.03  # a candidate may not be worse than baseline by more than 3 points on any metric
METRICS = ["f1", "kw", "refusal_ok"]

qa = RagQA()
golden = load_golden()


def run(version: str) -> dict:
    """Run one prompt version over the whole dataset and return per-item results + averages."""
    items = {}
    for g in golden:
        out = qa.answer(g["question"], version=version)
        items[g["id"]] = {**out, **score_item(g, out["answer"])}
    avg = {m: mean(r[m] for r in items.values()) for m in METRICS}
    avg["tokens"] = mean(r["input_tokens"] + r["output_tokens"] for r in items.values())
    return {"items": items, "avg": avg}


def gate(base: dict, cand: dict) -> tuple[bool, list[str]]:
    reasons = []
    for m, minimum in MIN_ABSOLUTE.items():
        if cand["avg"][m] < minimum:
            reasons.append(f"{m}={cand['avg'][m]:.2f} is below minimum {minimum}")
    for m in METRICS:
        drop = base["avg"][m] - cand["avg"][m]
        if drop > MAX_DROP:
            reasons.append(f"{m} dropped by {drop:.3f} (allowed {MAX_DROP})")
    return not reasons, reasons


print("\n[Step 1] Prompt versions under test")
for v, p in PROMPTS.items():
    print(f"  {v}: system='{p['system'][:70]}...' doc_chars={p['max_doc_chars'] or 'full'}")

print("\n[Step 2] Running every version on the golden dataset...")
runs = {v: run(v) for v in PROMPTS}
rows = [[v, f"{r['avg']['f1']:.2f}", f"{r['avg']['kw']:.2f}", f"{r['avg']['refusal_ok']:.2f}", f"{r['avg']['tokens']:.0f}"]
        for v, r in runs.items()]
print_table(["version", "TokenF1", "KwRecall", "RefusalAcc", "avg tokens"], rows)

for cand in ("v2", "v3"):
    base, new = runs["v1"], runs[cand]
    print(f"\n[Step 3] Diff: baseline v1  vs  candidate {cand}  (only changed items)")
    rows = []
    for g in golden:
        b, c = base["items"][g["id"]], new["items"][g["id"]]
        delta = (c["f1"] + c["kw"] + c["refusal_ok"]) - (b["f1"] + b["kw"] + b["refusal_ok"])
        if abs(delta) > 1e-9:
            rows.append([g["id"], f"{delta:+.2f}", "BETTER" if delta > 0 else "WORSE", b["answer"], c["answer"]])
    if rows:
        print_table(["id", "delta", "status", "v1 answer", f"{cand} answer"], rows, [4, 6, 6, 38, 38])
    else:
        print("  (no answer changed)")
    ok, reasons = gate(base, new)
    saved = 1 - new["avg"]["tokens"] / base["avg"]["tokens"]
    print(f"\n  QUALITY GATE for {cand}: {'PASS' if ok else 'FAIL'}   (token change: {-saved:+.0%})")
    for r in reasons:
        print(f"    - {r}")

print("\n[Lessons]")
print("  * v2 halves tokens but loses key facts and wrongly refuses answerable questions -> gate blocks it.")
print("  * v3 only changes tone/instructions; quality is unchanged -> safe to release (then A/B test, see 12-llmops).")
print("  * Run this in CI on every prompt/model change:  python -m pytest 10-evals -q")
