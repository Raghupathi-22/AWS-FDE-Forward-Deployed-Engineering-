"""01 - When should you fine-tune? Prompting vs RAG vs fine-tuning vs distillation.

Fine-tuning is NOT the first tool. The usual order is:
  1. Prompt engineering  - cheapest, fastest, try first (minutes).
  2. RAG                 - when the model lacks YOUR knowledge, or knowledge changes often (days).
  3. Fine-tuning         - when you need a consistent STYLE/FORMAT/behaviour, a narrow task done cheaper by a
                           small model, or a long prompt "baked in" (weeks, needs 100s-1000s good examples).
  4. Distillation        - when a big "teacher" model is good but too slow/expensive: train a small "student"
                           on the teacher's answers (Bedrock Model Distillation).
Remember: fine-tuning teaches BEHAVIOUR, RAG supplies FACTS. Many real systems use both.
This script scores each option against a few customer scenarios with a simple weighted rule set.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.llm import banner

banner("13-finetuning / 01 - When to fine-tune (decision helper)")

# Each scenario answers the same questions (True/False or a number). These are the real FDE discovery questions.
SCENARIOS = {
    "A. Bank FAQ bot, policies change monthly": dict(
        needs_private_knowledge=True, knowledge_changes_often=True, needs_strict_style=False, labelled_examples=50,
        high_volume_cost_pressure=False, big_model_already_good=False, needs_citations=True, latency_critical=False),
    "B. Insurance claim notes -> fixed JSON + tone": dict(
        needs_private_knowledge=False, knowledge_changes_often=False, needs_strict_style=True, labelled_examples=5000,
        high_volume_cost_pressure=True, big_model_already_good=False, needs_citations=False, latency_critical=False),
    "C. 10M/day ticket routing, Claude works but costly": dict(
        needs_private_knowledge=False, knowledge_changes_often=False, needs_strict_style=False, labelled_examples=200,
        high_volume_cost_pressure=True, big_model_already_good=True, needs_citations=False, latency_critical=True),
    "D. Internal tool, 30 users, summarise meeting notes": dict(
        needs_private_knowledge=False, knowledge_changes_often=False, needs_strict_style=False, labelled_examples=0,
        high_volume_cost_pressure=False, big_model_already_good=True, needs_citations=False, latency_critical=False),
}


def score(s: dict) -> dict:
    """Rule-of-thumb scoring. Positive = signal for, negative = signal against. Explain every rule to the customer."""
    sc = {"Prompt engineering": 3, "RAG": 0, "Fine-tuning": 0, "Distillation": 0}  # prompting always starts with a head start
    why = {k: [] for k in sc}

    def add(option, points, reason):
        sc[option] += points
        why[option].append(f"{points:+d} {reason}")

    if s["needs_private_knowledge"]:
        add("RAG", 4, "needs private/company knowledge")
    if s["knowledge_changes_often"]:
        add("RAG", 3, "facts change often (re-index, no retraining)")
        add("Fine-tuning", -3, "retraining for every fact change is slow")
    if s["needs_citations"]:
        add("RAG", 2, "citations come from retrieved docs")
    if s["needs_strict_style"]:
        add("Fine-tuning", 4, "strict format/tone is learned well by fine-tuning")
        add("Prompt engineering", -1, "long few-shot prompts get expensive and drift")
    if s["labelled_examples"] >= 500:
        add("Fine-tuning", 3, f"{s['labelled_examples']} labelled examples available")
    elif s["labelled_examples"] < 100:
        add("Fine-tuning", -4, f"only {s['labelled_examples']} examples (need 100s+)")
    if s["high_volume_cost_pressure"]:
        add("Fine-tuning", 2, "small tuned model is cheaper per call")
        add("Distillation", 2, "student model cuts cost at high volume")
    if s["big_model_already_good"] and s["high_volume_cost_pressure"]:
        add("Distillation", 4, "a teacher already gives good answers -> distil it")
    if s["latency_critical"]:
        add("Distillation", 2, "smaller student = lower latency")
        add("RAG", -1, "retrieval adds latency")
    if not s["high_volume_cost_pressure"] and not s["needs_strict_style"]:
        add("Prompt engineering", 2, "low volume + flexible output: keep it simple")
    return {"scores": sc, "why": why}


for name, s in SCENARIOS.items():
    result = score(s)
    ranked = sorted(result["scores"].items(), key=lambda kv: -kv[1])
    print(f"\n{name}")
    print("  " + " | ".join(f"{opt}: {pts:+d}" for opt, pts in ranked))
    best = ranked[0][0]
    print(f"  -> Recommendation: {best}" + (f" (+ {ranked[1][0]})" if ranked[1][1] >= ranked[0][1] - 1 else ""))
    for reason in result["why"][best]:
        print(f"       {reason}")

print("\n[Cheat-sheet]")
rows = [("", "Prompting", "RAG", "Fine-tuning", "Distillation"),
        ("Teaches", "instructions", "facts (fresh)", "style/format/skill", "teacher's behaviour"),
        ("Data needed", "a few examples", "documents", "100s-1000s pairs", "prompts (+teacher)"),
        ("Time to first result", "minutes", "days", "days-weeks", "days-weeks"),
        ("Update facts", "edit prompt", "re-index", "retrain", "retrain"),
        ("AWS", "Bedrock Converse", "Bedrock Knowledge Bases", "Bedrock custom models", "Bedrock Model Distillation")]
for r in rows:
    print("  " + "".join(f"{c:<25}" for c in r))
