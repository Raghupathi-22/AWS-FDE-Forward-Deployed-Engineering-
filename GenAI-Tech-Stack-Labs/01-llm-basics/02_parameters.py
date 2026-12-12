"""02 - Inference parameters: temperature, top_p, max_tokens.

What you learn:
  * temperature = how "random" the next-token choice is
  * top_p       = only sample from the smallest set of tokens whose
                  probabilities add up to p (nucleus sampling)
  * max_tokens  = hard limit on output length -> stop_reason "max_tokens"

Run:  python 01-llm-basics\02_parameters.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import math

from common.llm import banner, get_llm

banner("02 - Inference parameters")
llm = get_llm()


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


# ---------------------------------------------------------------- Step 1
section("STEP 1: How temperature changes probabilities (toy example, no LLM)")
# An LLM gives a score (logit) for every possible next token.
# softmax(logit / temperature) turns scores into probabilities.
# Low temperature -> the top token wins almost always (predictable).
# High temperature -> probabilities become flatter (more creative / random).
logits = {"refund": 3.0, "return": 2.0, "exchange": 1.0, "banana": -1.0}
for temp in [0.2, 1.0, 2.0]:
    exps = {tok: math.exp(score / temp) for tok, score in logits.items()}
    total = sum(exps.values())
    probs = "  ".join(f"{tok}={v / total:.2f}" for tok, v in exps.items())
    print(f"temperature={temp:<4} {probs}")

# top_p demo on the same distribution at temperature 1.0
exps = {tok: math.exp(score) for tok, score in logits.items()}
total = sum(exps.values())
ranked = sorted(((v / total, tok) for tok, v in exps.items()), reverse=True)
kept, running = [], 0.0
for p, tok in ranked:
    kept.append(tok)
    running += p
    if running >= 0.9:
        break
print(f"top_p=0.9 keeps only: {kept}  (the unlikely 'banana' can never be picked)")

# ---------------------------------------------------------------- Step 2
section("STEP 2: Same prompt 3 times at temperature 0 vs temperature 1")
prompt = "Explain what an LLM is in one sentence."
for temp in [0.0, 1.0]:
    print(f"\n>> temperature = {temp}")
    answers = []
    for i in range(3):
        r = llm.chat([{"role": "user", "content": prompt}], temperature=temp, max_tokens=120)
        answers.append(r.text)
        print(f"  run {i + 1}: {r.text}")
    print(f"  distinct answers: {len(set(answers))} of 3")
# Rule of thumb:
#   0.0 - 0.3 : extraction, classification, JSON, RAG answers, code  (want repeatable)
#   0.7 - 1.0 : brainstorming, marketing copy, creative writing     (want variety)
# NOTE: even temperature 0 is not 100% deterministic on real cloud models.

# ---------------------------------------------------------------- Step 3
section("STEP 3: top_p (nucleus sampling)")
# Tip: change temperature OR top_p, not both. Some newer Claude models on
# Bedrock reject requests that set both together.
r = llm.chat([{"role": "user", "content": prompt}], temperature=0.0, top_p=0.9, max_tokens=120)
print("top_p=0.9 answer:", r.text)

# ---------------------------------------------------------------- Step 4
section("STEP 4: max_tokens truncation and stop_reason")
long_prompt = "Explain what RAG is and why companies use it."
for limit in [400, 12]:
    r = llm.chat([{"role": "user", "content": long_prompt}], max_tokens=limit)
    print(f"\nmax_tokens={limit}")
    print(f"  output_tokens : {r.output_tokens}")
    print(f"  stop_reason   : {r.stop_reason}")
    print(f"  text          : {r.text}")
    if r.stop_reason in ("max_tokens", "length"):
        # Bedrock says "max_tokens", OpenAI says "length". ALWAYS check this,
        # otherwise you may show a cut-off answer or parse broken JSON.
        print("  WARNING: answer was cut off -> raise max_tokens or ask for a shorter answer")

print("\nDone. Next: 03_tokens_context_cost.py")
