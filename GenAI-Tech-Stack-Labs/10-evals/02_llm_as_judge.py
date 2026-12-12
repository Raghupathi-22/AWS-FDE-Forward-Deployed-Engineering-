"""02 - LLM-as-a-judge: use a (strong) LLM to grade answers with a rubric.

Why: token F1 cannot tell that "Rs 99" and "ninety-nine rupees" mean the same thing.
A judge LLM can, if you give it (1) a clear rubric, (2) the evidence in tagged sections and
(3) a strict JSON output format. Then you parse the JSON ROBUSTLY, because LLMs sometimes add
extra text or code fences around the JSON.

Three classic judges:
  * faithfulness - is every claim in the answer supported by the retrieved <context>? (hallucination check)
  * relevance    - does the answer actually address the <question>?
  * correctness  - does the answer match the <reference> (expected) answer?
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import re

from common.embeddings import cosine, get_embedder
from common.llm import banner, get_llm
from eval_lib import RagQA, load_golden, mean, print_table

banner("10-evals / 02 - LLM as a judge")

# ---------------------------------------------------------------------------------------------
# Rubrics. Tips: use a 1-5 scale with a meaning for EACH score, ask for the reason, ask for JSON only.
# The example JSON {"score": 1, "reason": ""} shows the exact shape we want back.
# ---------------------------------------------------------------------------------------------
JUDGE_SYSTEM = """You are a strict evaluator of a customer-support chatbot.
{rubric}
Scoring scale: 5 = fully meets the criterion, 4 = minor issue, 3 = partly, 2 = mostly fails, 1 = completely fails.
Think about the criterion carefully, then return ONLY valid JSON like {{"score": 1, "reason": ""}} with an integer score 1-5
and a one-sentence reason. No extra text."""

RUBRICS = {
    "faithfulness": ("Criterion FAITHFULNESS: every claim in the answer inside the answer tags must be supported by "
                     "the text inside the context tags. Unsupported or invented facts lower the score.", "context"),
    "relevance": ("Criterion RELEVANCE: the answer inside the answer tags must directly address the user question "
                  "inside the question tags, without unrelated information.", "question"),
    "correctness": ("Criterion CORRECTNESS: the answer inside the answer tags must state the same facts as the "
                    "reference answer inside the reference tags. Different wording is fine.", "reference"),
}


def build_judge_prompt(metric: str, item: dict, answer: str, context: str) -> tuple[str, str]:
    rubric, evidence = RUBRICS[metric]
    evidence_text = {"context": context, "question": item["question"], "reference": item["expected_answer"]}[evidence]
    user = f"<question>{item['question']}</question>\n"
    if evidence != "question":
        user += f"<{evidence}>{evidence_text}</{evidence}>\n"
    user += f"<answer>{answer}</answer>"
    return JUDGE_SYSTEM.format(rubric=rubric), user


def parse_judge_json(text: str) -> dict | None:
    """Robust parsing: strip ```json fences, find the first {...}, fall back to regex, clamp to 1-5."""
    cleaned = re.sub(r"```(?:json)?", "", text).strip()
    match = re.search(r"\{.*?\}", cleaned, re.S)
    if match:
        try:
            obj = json.loads(match.group(0))
            score = int(round(float(obj.get("score"))))
            return {"score": max(1, min(5, score)), "reason": str(obj.get("reason", ""))[:120]}
        except (ValueError, TypeError, json.JSONDecodeError):
            pass
    m = re.search(r"score\"?\s*[:=]\s*(\d+(?:\.\d+)?)", cleaned, re.I)
    if m:
        return {"score": max(1, min(5, round(float(m.group(1))))), "reason": "(parsed with regex fallback)"}
    return None  # unparseable -> count it, never silently treat as a score


# ---------------------------------------------------------------------------------------------
# Step 1: show the parser on messy real-world judge outputs.
# ---------------------------------------------------------------------------------------------
print("\n[Step 1] Robust JSON parsing of judge outputs")
samples = ['{"score": 4, "reason": "Mostly supported."}',
           'Here is my evaluation:\n```json\n{"score": 5, "reason": "All claims supported."}\n```',
           'score: 2 - the answer invents a fee.',
           '{"score": "9", "reason": "out of range"}',
           'I cannot evaluate this.']
for s in samples:
    print(f"  {s[:55].replace(chr(10), ' '):<57} -> {parse_judge_json(s)}")

# ---------------------------------------------------------------------------------------------
# Step 2: answer each answerable question with the RAG bot, then judge it 3 ways.
# Judge with temperature=0. In production use a STRONGER model than the one being judged.
# ---------------------------------------------------------------------------------------------
print("\n[Step 2] Judging answers (faithfulness / relevance / correctness)")
qa, judge, embedder = RagQA(), get_llm(), get_embedder()
golden = [g for g in load_golden() if g["answerable"]][:10]  # 10 items keeps the demo cheap
rows, records, unparsed = [], [], 0
for item in golden:
    out = qa.answer(item["question"])
    context = " ".join(qa.docs[d]["text"] for d in out["doc_ids"])
    scores = {}
    for metric in RUBRICS:
        system, user = build_judge_prompt(metric, item, out["answer"], context)
        parsed = parse_judge_json(judge.chat([{"role": "user", "content": user}], system=system, temperature=0.0).text)
        unparsed += parsed is None
        scores[metric] = parsed["score"] if parsed else None
    # Cheap deterministic cross-check: embedding similarity question<->answer (sanity check for the relevance judge).
    scores["emb_rel"] = cosine(embedder.embed(item["question"]), embedder.embed(out["answer"]))
    records.append(scores)
    rows.append([item["id"], scores["faithfulness"], scores["relevance"], scores["correctness"],
                 f"{scores['emb_rel']:.2f}", out["answer"]])
print_table(["id", "faith", "relev", "correct", "embRel", "answer"], rows, [4, 5, 5, 7, 6, 55])

# ---------------------------------------------------------------------------------------------
# Step 3: aggregate + flag low scores for HUMAN review (judges are not perfect).
# ---------------------------------------------------------------------------------------------
print("\n[Step 3] Aggregate judge scores (1-5)")
agg = [[m, f"{mean(r[m] for r in records if r[m] is not None):.2f}",
        f"{mean((r[m] or 0) >= 4 for r in records):.0%}"] for m in RUBRICS]
print_table(["metric", "mean", "% scored >=4"], agg)
flagged = [g["id"] for g, r in zip(golden, records) if min(r[m] or 0 for m in RUBRICS) <= 2]
print(f"  Unparseable judge outputs: {unparsed}")
print(f"  Items flagged for human review (any score <= 2): {flagged or 'none'}")

print("\n[Notes]")
print("  * With the offline mock, scores come from word overlap and relevance is a neutral 3 (no reference to compare).")
print("    With Bedrock (e.g. Claude Sonnet / Nova Pro as judge) you get real reasoning-based grades.")
print("  * Calibrate: have humans grade ~50 items, check the judge agrees (e.g. Cohen's kappa) before trusting it.")
print("  * Known judge biases: prefers longer answers, its own model family, and the first option in pairwise tests.")
