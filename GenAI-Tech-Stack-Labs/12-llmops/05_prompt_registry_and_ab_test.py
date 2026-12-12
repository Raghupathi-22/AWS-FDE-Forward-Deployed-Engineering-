"""05 - Prompt registry + A/B testing.

Prompts change more often than code, so treat them like versioned artifacts:
  * Registry  - every prompt has immutable VERSIONS (template, model, params, author, change note) and
                movable LABELS ("production", "candidate"). Rollback = move the label back. No redeploy.
  * A/B test  - route a stable share of users to the candidate (hash of user id -> same user always gets
                the same variant), collect metrics, then decide with data (and a significance test).
AWS: Amazon Bedrock Prompt Management (create_prompt / create_prompt_version) stores versioned prompts;
AppConfig or SSM Parameter Store can hold the label/traffic split. Langfuse / LangSmith also offer registries.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hashlib
import json
import math
import random
from collections import defaultdict

from common.llm import banner, get_llm

HERE = Path(__file__).resolve().parent


class PromptRegistry:
    def __init__(self, path: Path):
        self.path, self.data = path, json.loads(path.read_text(encoding="utf-8"))

    def get(self, name: str, version: str | None = None, label: str = "production") -> dict:
        entry = self.data[name]
        version = version or entry["labels"][label]
        return {"name": name, "version": version, **entry["versions"][version]}

    def render(self, prompt: dict, **variables) -> str:
        return prompt["template"].format(**variables)  # KeyError here = missing variable -> fail fast

    def variant_for(self, name: str, user_id: str) -> str:
        """Deterministic bucketing: md5(experiment + user) -> 0..99. Same user -> same variant every time."""
        exp = self.data[name]["experiment"]
        bucket = int(hashlib.md5(f"{exp['name']}:{user_id}".encode()).hexdigest(), 16) % 100
        return "candidate" if bucket < exp["candidate_share"] * 100 else "production"


def two_proportion_z(s1: int, n1: int, s2: int, n2: int) -> float:
    """z-score for the difference between two rates (|z| > 1.96 ~ significant at 95%)."""
    p = (s1 + s2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) or 1e-9
    return (s2 / n2 - s1 / n1) / se


CONTEXT = ("Refunds are credited to the original payment method within 5 to 7 business days. "
           "Standard shipping takes 3 to 5 business days. Orders above Rs 499 get free standard shipping. "
           "To reset your password, click Forgot Password on the login page. The OTP is valid for 10 minutes. "
           "Plus membership costs Rs 999 per year and includes free express delivery.")
QUESTIONS = [("How many business days does a refund take to be credited?", "5 to 7"),
             ("How long does standard shipping take?", "3 to 5"),
             ("How do I reset my password on the login page?", "forgot password"),
             ("How much does Plus membership cost per year?", "999"),
             ("Which orders get free standard shipping?", "499")]

if __name__ == "__main__":
    banner("12-llmops / 05 - Prompt registry and A/B testing")
    reg, llm, rng = PromptRegistry(HERE / "data" / "prompts.json"), get_llm(), random.Random(11)

    print("\n[Step 1] Registry contents (data/prompts.json)")
    entry = reg.data["support_answer"]
    for v, p in entry["versions"].items():
        labels = [k for k, lv in entry["labels"].items() if lv == v]
        print(f"  v{v} {labels} by {p['author']} on {p['created']}: max_tokens={p['max_tokens']} - {p['change_note']}")
    prod = reg.get("support_answer")
    print(f"  get('support_answer') -> version {prod['version']} (label 'production')")

    print("\n[Step 2] Sticky A/B bucketing (same user -> same variant)")
    for uid in ["user-1", "user-2", "user-3", "user-4", "user-5", "user-1"]:
        print(f"  {uid} -> {reg.variant_for('support_answer', uid)}")

    print("\n[Step 3] Simulating 200 users, one question each...")
    metrics = defaultdict(lambda: {"n": 0, "fact": 0, "thumbs": 0, "out_tokens": 0, "latency": 0.0})
    for i in range(200):
        uid = f"user-{i}"
        label = reg.variant_for("support_answer", uid)
        p = reg.get("support_answer", label=label)
        q, fact = QUESTIONS[i % len(QUESTIONS)]
        r = llm.chat([{"role": "user", "content": reg.render(p, context=CONTEXT, question=q)}], system=p["system"],
                     temperature=p["temperature"], max_tokens=p["max_tokens"])
        has_fact = fact in r.text.lower()
        # Simulated user feedback: people like correct AND short answers. (In real life: thumbs up/down buttons.)
        p_like = 0.35 + 0.4 * has_fact + (0.15 if r.output_tokens <= 20 else 0)
        m = metrics[f"v{p['version']} ({label})"]
        m["n"] += 1
        m["fact"] += has_fact
        m["thumbs"] += rng.random() < p_like
        m["out_tokens"] += r.output_tokens
        m["latency"] += r.latency_ms

    print(f"\n  {'variant':<18} {'users':>5} {'has fact':>9} {'thumbs up':>10} {'avg out tok':>12}")
    for name, m in sorted(metrics.items()):
        print(f"  {name:<18} {m['n']:>5} {m['fact'] / m['n']:>9.0%} {m['thumbs'] / m['n']:>10.0%} {m['out_tokens'] / m['n']:>12.1f}")

    (a_name, a), (b_name, b) = sorted(metrics.items())
    z = two_proportion_z(a["thumbs"], a["n"], b["thumbs"], b["n"])
    print(f"\n[Step 4] Decision: thumbs-up z-score (candidate vs production) = {z:+.2f}")
    if z > 1.96:
        print("  Candidate is significantly better -> move label 'production' to v2 (keep v1 for rollback).")
    elif z < -1.96:
        print("  Candidate is significantly worse -> stop the experiment, keep v1.")
    else:
        print("  No significant difference yet -> collect more traffic, or decide on cost (v2 uses fewer tokens).")
    print("  Always check guardrail metrics (fact rate / refusals) too, not only thumbs up.")
