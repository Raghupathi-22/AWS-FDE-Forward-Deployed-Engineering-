"""02 - Structured JSON output + pydantic validation + retry loop.

What you learn:
  * ask the model for JSON with a clear example (schema by example)
  * clean the raw text (remove ```json fences / extra prose) before parsing
  * VALIDATE with pydantic: types, allowed values, ID patterns
  * if validation fails, send the error BACK to the model and retry

Run:  python 02-prompting\02_structured_json_output.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from common.llm import banner, get_llm

banner("02.02 - Structured JSON output")
llm = get_llm()


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


# ---------------------------------------------------------------- the contract
# The pydantic model is the CONTRACT between the LLM and the rest of your system.
class SupportTicket(BaseModel):
    order_id: str = Field(pattern=r"^ORD-\d{3,}$")
    customer_name: str = Field(min_length=2)
    category: Literal["billing", "shipping", "technical"]
    sentiment: Literal["positive", "negative", "neutral"]
    urgent: bool
    summary: str = Field(max_length=200)


EMAIL = (
    "Hello, this is Priya Sharma. My order ORD-1234 arrived today but the shipping box "
    "was damaged and the blender inside is broken. This is urgent because it is a gift "
    "for tomorrow. Please send a replacement."
)

EXAMPLE = {"order_id": "ORD-0000", "customer_name": "First Last",
           "category": "billing|shipping|technical", "sentiment": "positive|negative|neutral",
           "urgent": False, "summary": "one sentence"}


def clean_json_text(raw: str) -> str:
    """Models often wrap JSON in ```json fences or add a sentence before it.
    Keep only the part from the first '{' to the last '}'."""
    raw = re.sub(r"```(?:json)?", "", raw)
    start, end = raw.find("{"), raw.rfind("}")
    return raw[start:end + 1] if start != -1 and end > start else raw


# ---------------------------------------------------------------- Step 1
section("STEP 1: Cleaning messy model output (offline example)")
messy = 'Sure! Here is the JSON:\n```json\n{"order_id": "ORD-9", "urgent": "yes"}\n```'
print("raw    :", repr(messy))
print("cleaned:", clean_json_text(messy))

# ---------------------------------------------------------------- Step 2
section("STEP 2: Extract -> validate -> retry with error feedback")


def extract_ticket(email: str, max_attempts: int = 3) -> SupportTicket | None:
    # Attempt 1 uses a SHORT, weak prompt on purpose, so you can see the retry
    # path. In production start with the strong prompt below.
    messages = [{"role": "user", "content": f"Extract the support ticket details from this email:\n{email}"}]
    for attempt in range(1, max_attempts + 1):
        r = llm.chat(messages, temperature=0.0, max_tokens=400)
        print(f"\nAttempt {attempt} raw output: {r.text[:120]!r}")
        try:
            data = json.loads(clean_json_text(r.text))
            ticket = SupportTicket.model_validate(data)
            print(f"Attempt {attempt}: VALID")
            return ticket
        except (json.JSONDecodeError, ValidationError) as err:
            error_text = str(err).splitlines()[0] if isinstance(err, json.JSONDecodeError) else str(err)
            print(f"Attempt {attempt}: INVALID -> {error_text[:150]}")
            # Feed the error back: keep the bad answer in history and tell the
            # model exactly what to fix. Models are good at fixing their own errors.
            messages = messages + [
                {"role": "assistant", "content": r.text or "(empty)"},
                {"role": "user", "content": (
                    f"Your answer was not valid. Error: {error_text[:300]}\n"
                    "Return ONLY a JSON object with exactly these keys, like this example "
                    "('a|b' means pick one value):\n"
                    f"{json.dumps(EXAMPLE)}\n<input>{email}</input>"
                )},
            ]
    return None


ticket = extract_ticket(EMAIL)

# ---------------------------------------------------------------- Step 3
section("STEP 3: Use the validated, typed object in normal code")
if ticket:
    print(json.dumps(ticket.model_dump(), indent=2))
    # Because it is validated, normal code can trust the fields:
    queue = "PRIORITY" if ticket.urgent else "STANDARD"
    print(f"\nRouting {ticket.order_id} ({ticket.category}) to the {queue} queue.")
else:
    print("Giving up after retries -> send to a human / dead-letter queue.")

# ---------------------------------------------------------------- Step 4
section("STEP 4: Validation catches bad data (offline example)")
bad = {"order_id": "1234", "customer_name": "P", "category": "refunds",
       "sentiment": "angry", "urgent": "maybe", "summary": "x"}
try:
    SupportTicket.model_validate(bad)
except ValidationError as err:
    for e in err.errors():
        print(f"  field={e['loc'][0]:14s} problem={e['msg']}")
print("\nTip: Bedrock tool use (03-bedrock/03_tool_use.py) or with_structured_output()")
print("in LangChain give even stronger JSON guarantees - but still validate!")
