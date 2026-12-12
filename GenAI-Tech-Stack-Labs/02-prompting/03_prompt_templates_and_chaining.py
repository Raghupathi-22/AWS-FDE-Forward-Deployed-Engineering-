"""03 - Reusable prompt templates (with versions) and prompt chaining.

What you learn:
  * keep prompts as versioned TEMPLATES, not strings scattered in code
  * fail fast if a template variable is missing
  * CHAINING: split a big task into small steps (extract -> classify -> draft reply)
    where each step's output is the next step's input

Run:  python 02-prompting\03_prompt_templates_and_chaining.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hashlib
import json
import string
from dataclasses import dataclass

from common.llm import banner, get_llm

banner("02.03 - Prompt templates and chaining")
llm = get_llm()


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


# ---------------------------------------------------------------- templates
@dataclass(frozen=True)
class PromptTemplate:
    name: str
    version: str
    system: str
    user: str  # uses $variable placeholders (string.Template) so JSON braces are safe

    @property
    def fingerprint(self) -> str:
        """Short hash of the text - log it with every call so you can trace
        which exact prompt produced an answer (very useful in incidents)."""
        return hashlib.sha256((self.system + self.user).encode()).hexdigest()[:8]

    def render(self, **variables) -> str:
        # substitute() raises KeyError if a variable is missing -> fail fast.
        return string.Template(self.user).substitute(**variables)


# A tiny "prompt registry". In production this lives in a file, a database,
# or Amazon Bedrock Prompt Management, so prompts can change without a redeploy.
REGISTRY = {
    ("extract", "v1"): PromptTemplate(
        "extract", "v1", "You extract data.",
        "Get the order id and name from: $email",
    ),
    ("extract", "v2"): PromptTemplate(
        "extract", "v2",
        "You extract fields from customer emails. Reply with JSON only.",
        'Return JSON exactly like {"order_id": "ORD-0000", "customer_name": "First Last", '
        '"issue": "short description"}\n<input>$email</input>',
    ),
    ("classify", "v1"): PromptTemplate(
        "classify", "v1",
        "You route support tickets. Reply with JSON only.",
        'Classify the issue. Return JSON like {"category": "billing|delivery|technical|account", '
        '"urgent": false}\n<input>$issue</input>',
    ),
    ("reply", "v1"): PromptTemplate(
        "reply", "v1",
        "You are a polite support agent. Use ONLY the policy inside the context tags. Be brief.",
        "<context>$policy</context>\n<customer_message>From $customer: $issue</customer_message>\n"
        "<question>What does our policy say we should do for this $category issue?</question>",
    ),
}
ACTIVE = {"extract": "v2", "classify": "v1", "reply": "v1"}  # change versions here


def run_step(step: str, /, **variables) -> str:
    tpl = REGISTRY[(step, ACTIVE[step])]
    r = llm.chat([{"role": "user", "content": tpl.render(**variables)}], system=tpl.system, max_tokens=300)
    print(f"[{tpl.name}@{tpl.version} #{tpl.fingerprint}] tokens in/out={r.input_tokens}/{r.output_tokens}")
    print(f"  output: {r.text}")
    return r.text


def parse_json(text: str) -> dict:
    """Real models sometimes add ```json fences - keep only the {...} part."""
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


# ---------------------------------------------------------------- Step 1
section("STEP 1: Templates fail fast when a variable is missing")
try:
    REGISTRY[("reply", "v1")].render(policy="...", customer="Priya")
except KeyError as missing:
    print(f"KeyError: missing variable {missing} -> bug found BEFORE calling the LLM (no cost)")

for key, tpl in REGISTRY.items():
    print(f"  registry: {key[0]:8s} {key[1]}  fingerprint={tpl.fingerprint}")

# ---------------------------------------------------------------- Step 2
section("STEP 2: The chain  extract -> classify -> draft reply")
EMAIL = ("Hi, I am Priya Sharma. My order ORD-1234 was not delivered. "
         "The tracking page says delivered but the delivery never arrived. This is urgent.")
POLICY = ("If a delivery is marked delivered but not received, we open a carrier investigation within 24 hours. "
          "Customers get a full refund or a free replacement if the package is not found in 3 days. "
          "Billing questions are answered by the finance team within 2 business days.")

print("\n>> Step A: extract")
extracted = parse_json(run_step("extract", email=EMAIL))

print("\n>> Step B: classify (input = output of step A)")
classified = parse_json(run_step("classify", issue=extracted["issue"]))

print("\n>> Step C: draft reply (input = outputs of A and B + policy)")
reply = run_step("reply", policy=POLICY, customer=extracted["customer_name"],
                 issue=extracted["issue"], category=classified["category"])

# ---------------------------------------------------------------- Step 3
section("STEP 3: Final result assembled by CODE, not by one giant prompt")
print(json.dumps({**extracted, **classified, "draft_reply": reply}, indent=2))
print("\nWhy chain? Each step is small, testable, can use a cheaper model,")
print("and when something breaks you know WHICH step failed.")
print("AWS: Bedrock Prompt Management stores versions; Bedrock Flows / Step Functions run chains.")
