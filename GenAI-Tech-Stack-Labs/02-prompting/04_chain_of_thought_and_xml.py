"""04 - XML-tag structured prompts and chain-of-thought (reason, then answer).

What you learn:
  * use XML tags (<instructions>, <context>, <question>) so the model clearly
    sees which part is instruction and which part is data
  * chain-of-thought (CoT): ask the model to reason inside <thinking> first,
    then give the final result inside <answer> -> better multi-step answers
  * parse ONLY the <answer> part in code (users do not need the reasoning)

Run:  python 02-prompting\04_chain_of_thought_and_xml.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import re

from common.llm import banner, get_llm

banner("02.04 - Chain-of-thought and XML prompts")
llm = get_llm()


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


POLICY = (
    "New employees get 18 days of paid vacation per year. "
    "Employees with more than 5 years of service get 24 vacation days per year. "
    "Unused vacation up to 5 days can be carried forward to the next year. "
    "Sick leave is 12 days per year and cannot be carried forward."
)
QUESTION = ("An employee with 7 years of service did not use 3 vacation days last year. "
            "How many vacation days can she use this year?")

# NOTE: do not write the literal tag names inside the instructions text,
# otherwise a naive parser (and sometimes the model) gets confused about where
# the real data starts. Describe the tags in words instead.
SYSTEM = "You are an HR policy assistant. Answer only from the policy text provided."


def build_prompt(with_cot: bool) -> str:
    """Instruction first, then data in tags, then the question last.
    Putting long documents ABOVE the question usually works better."""
    if with_cot:
        steps = ("Think step by step inside thinking tags: find each relevant rule, "
                 "then do the arithmetic. Then write only the final result inside answer tags.")
    else:
        steps = "Reply with only the final number of days."
    return (
        f"<instructions>\nUse only the policy in the context tags. {steps}\n</instructions>\n"
        f"<context>\n{POLICY}\n</context>\n"
        f"<question>\n{QUESTION}\n</question>"
    )


def extract_answer(text: str) -> str:
    """Prefer the <answer> block. Fall back to the whole text if the model
    ignored the format (always have a fallback - models are not perfect)."""
    m = re.search(r"<answer>(.*?)</answer>", text, re.S)
    return m.group(1).strip() if m else text.strip()


# ---------------------------------------------------------------- Step 1
section("STEP 1: What an XML-structured prompt looks like")
print(build_prompt(with_cot=True))

# ---------------------------------------------------------------- Step 2
section("STEP 2: Direct answer (no reasoning)")
direct = llm.chat([{"role": "user", "content": build_prompt(False)}], system=SYSTEM, max_tokens=100)
print("Raw output :", direct.text)
print("Tokens out :", direct.output_tokens)

# ---------------------------------------------------------------- Step 3
section("STEP 3: Chain-of-thought (reason inside thinking tags, then answer)")
cot = llm.chat([{"role": "user", "content": build_prompt(True)}], system=SYSTEM, max_tokens=600)
thinking = re.search(r"<thinking>(.*?)</thinking>", cot.text, re.S)
print("Reasoning  :", thinking.group(1).strip() if thinking else "(none - the mock ignores formats; a real model shows its steps here)")
print("Answer     :", extract_answer(cot.text))
print("Tokens out :", cot.output_tokens)
print("\nExpected with a real model: 24 (7 years > 5) + 3 carried forward = 27 days.")
print("Trade-off: CoT = better accuracy on multi-step problems, but MORE output tokens")
print("(= more cost and latency). Do not use it for simple lookups.")

# ---------------------------------------------------------------- Step 4
section("STEP 4: Prefill trick (start the assistant's answer for it)")
# With Claude on Bedrock you can put a final ASSISTANT message that the model
# continues. Starting with "<thinking>" forces the format. (Not every model
# supports prefill - Amazon Nova and OpenAI handle it differently.)
prefill_messages = [
    {"role": "user", "content": [{"text": build_prompt(True)[:60] + "..."}]},
    {"role": "assistant", "content": [{"text": "<thinking>"}]},
]
for m in prefill_messages:
    print(f"  {m['role']:9s}: {m['content'][0]['text']}")
print("\nModern option: 'reasoning' models (e.g. Claude extended thinking via")
print("additionalModelRequestFields on Bedrock) do the thinking for you, billed as output tokens.")
