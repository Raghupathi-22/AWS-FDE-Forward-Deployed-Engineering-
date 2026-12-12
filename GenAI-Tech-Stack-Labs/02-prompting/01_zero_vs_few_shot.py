"""01 - Zero-shot vs few-shot prompting.

What you learn:
  * zero-shot  = only an instruction, no examples
  * few-shot   = instruction + a few input -> output examples
  * few-shot makes the OUTPUT FORMAT predictable, which matters when code
    (not a human) reads the answer
  * how to measure the difference with a tiny labelled test set

Run:  python 02-prompting\01_zero_vs_few_shot.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json

from common.llm import banner, get_llm

banner("02.01 - Zero-shot vs few-shot")
llm = get_llm()
LABELS = {"positive", "negative", "neutral"}

# A tiny "golden" test set. In real projects use 50-200 labelled examples.
TEST_SET = [
    ("The delivery was fast and the support team was helpful.", "positive"),
    ("Terrible experience, the app is broken and slow.", "negative"),
    ("The package arrived on Tuesday.", "neutral"),
    ("I love the new dashboard, it is easy to use.", "positive"),
    ("Support was rude and my refund is still late.", "negative"),
]


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


def parse_label(text: str) -> str:
    """Code must turn free text into ONE label. If the model's format is
    unpredictable, this parsing fails -> 'UNPARSEABLE'."""
    cleaned = text.strip().lower()
    try:
        cleaned = str(json.loads(text).get("sentiment", "")).lower()
    except (json.JSONDecodeError, AttributeError):
        pass
    cleaned = cleaned.strip(" .!\"'")
    return cleaned if cleaned in LABELS else "UNPARSEABLE"


def zero_shot(review: str) -> str:
    # Only an instruction. A real model may answer "Positive.", "The sentiment
    # is positive because...", or a whole paragraph - hard for code to parse.
    return llm.ask(f"Classify the sentiment of this customer review: {review}", temperature=0.0)


# Few-shot as a CHAT: each example is a user turn + the ideal assistant turn.
# The model copies the pattern. This is also the format Bedrock Converse expects.
FEW_SHOT_SYSTEM = (
    "You classify customer review sentiment. "
    'Reply with JSON only, exactly like: {"sentiment": "positive|negative|neutral"}'
)
FEW_SHOT_EXAMPLES = [
    {"role": "user", "content": "<input>Great price and the staff were nice.</input>"},
    {"role": "assistant", "content": '{"sentiment": "positive"}'},
    {"role": "user", "content": "<input>The screen cracked after one day. Awful.</input>"},
    {"role": "assistant", "content": '{"sentiment": "negative"}'},
    {"role": "user", "content": "<input>My order number is 5521.</input>"},
    {"role": "assistant", "content": '{"sentiment": "neutral"}'},
]


def few_shot(review: str) -> str:
    messages = FEW_SHOT_EXAMPLES + [{"role": "user", "content": f"<input>{review}</input>"}]
    return llm.chat(messages, system=FEW_SHOT_SYSTEM, temperature=0.0, max_tokens=50).text


# ---------------------------------------------------------------- run both
results = {}
for name, fn in [("ZERO-SHOT", zero_shot), ("FEW-SHOT", few_shot)]:
    section(f"{name} prompting")
    correct = parseable = 0
    for review, expected in TEST_SET:
        raw = fn(review)
        label = parse_label(raw)
        parseable += label != "UNPARSEABLE"
        correct += label == expected
        mark = "OK " if label == expected else "BAD"
        print(f"[{mark}] expected={expected:8s} got={label:11s} raw={raw[:55]!r}")
    results[name] = (correct, parseable)

section("SUMMARY")
for name, (correct, parseable) in results.items():
    print(f"{name:10s} accuracy {correct}/{len(TEST_SET)}   parseable {parseable}/{len(TEST_SET)}")
print("\nLessons:")
print(" * Few-shot examples teach FORMAT + edge cases (e.g. what counts as 'neutral').")
print(" * Pick diverse examples that cover every label; 3-5 is often enough.")
print(" * Always measure on a labelled set - do not trust one good-looking answer.")
