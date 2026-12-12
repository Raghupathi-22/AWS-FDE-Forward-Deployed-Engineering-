"""03 - Structured output with Pydantic (ticket triage)

Free text is hard for programs to use. with_structured_output(PydanticModel)
makes the model return an object that matches your schema, so you can route
tickets, fill databases or call APIs safely.

How it works: LangChain turns the Pydantic class into a tool/JSON schema, forces
the model to "call" it, then validates the arguments with Pydantic.

Run:  python 06-langchain\03_structured_output.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

from common.lc_models import get_chat_model
from common.llm import banner

banner("06-langchain / 03 - Structured output (ticket triage)")


# ---------------------------------------------------------------------------
# Step 1: describe the output you want. Field descriptions ARE prompt text -
# the model reads them, so write them clearly. Literal[...] = allowed values only.
# ---------------------------------------------------------------------------
class TicketTriage(BaseModel):
    """Triage result for one customer support ticket."""

    category: Literal["billing", "delivery", "technical", "account", "other"] = Field(
        description="Main topic of the ticket")
    priority: Literal["low", "medium", "high", "urgent"] = Field(
        description="urgent = customer says urgent/asap or legal threat; high = broken product or money lost")
    sentiment: Literal["positive", "neutral", "negative"] = Field(description="Customer mood")
    order_id: Optional[str] = Field(default=None, description="Order id like ORD-1234, or null if none")
    summary: str = Field(description="One short sentence describing the problem")
    escalate_to_human: bool = Field(description="True if urgent, angry, or legal threat")

    # Never trust model output blindly: validate and normalise it.
    @field_validator("order_id")
    @classmethod
    def normalise_order_id(cls, v: Optional[str]) -> Optional[str]:
        m = re.search(r"ORD-?\d+", v or "", re.I)
        return m.group(0).upper() if m else None


print("\n[Step 1] JSON schema sent to the model (trimmed):")
schema = TicketTriage.model_json_schema()
print("  fields:", list(schema["properties"]))
print("  category enum:", schema["properties"]["category"]["enum"])

# ---------------------------------------------------------------------------
# Step 2: wrap the model. The result of invoke() is a TicketTriage object.
# ---------------------------------------------------------------------------
model = get_chat_model(temperature=0.0)
triage_model = model.with_structured_output(TicketTriage)

tickets = [
    "My order ORD-1234 was delivered late and the box was damaged. I am disappointed.",
    "URGENT: I was charged twice on my bill for ORD-5678! I am angry. Fix this ASAP or I will call my lawyer.",
    "Technical problem: the mobile app crashes with an error every time I open it.",
    "Great service, the delivery was fast and the product is excellent. Thank you!",
]

print("\n[Step 2] Triage results")
results: list[TicketTriage] = []
for t in tickets:
    r: TicketTriage = triage_model.invoke(
        [("system", "You are a support triage assistant. Fill every field."), ("human", t)]
    )
    results.append(r)
    print(f"\n  Ticket : {t}")
    print(f"  Result : {r.model_dump()}")

# ---------------------------------------------------------------------------
# Step 3: because the output is typed, routing is normal Python code.
# ---------------------------------------------------------------------------
QUEUES = {"billing": "Finance-L1", "delivery": "Logistics", "technical": "Tech-Support", "account": "Identity"}
print("\n[Step 3] Routing table")
print(f"  {'#':<3}{'category':<11}{'priority':<9}{'sentiment':<10}{'order':<10}{'queue':<14}{'human?'}")
for i, r in enumerate(results, start=1):
    queue = QUEUES.get(r.category, "General")
    print(f"  {i:<3}{r.category:<11}{r.priority:<9}{r.sentiment:<10}{str(r.order_id):<10}{queue:<14}{r.escalate_to_human}")

# ---------------------------------------------------------------------------
# Step 4: include_raw=True returns the raw AIMessage + parsed object + any
# parsing error. Use it in production to LOG failures instead of crashing.
# ---------------------------------------------------------------------------
safe_model = model.with_structured_output(TicketTriage, include_raw=True)
out = safe_model.invoke("Where is my refund for ORD-9999? It has been 10 days.")
print("\n[Step 4] include_raw=True")
print("  parsing_error:", out["parsing_error"])
print("  tool call the model made:", json.dumps(out["raw"].tool_calls[0]["args"]) if out["raw"].tool_calls else None)
print("  parsed:", out["parsed"])
print("\nKey takeaway: schema in, validated object out. On Bedrock this uses Converse tool use under the hood.")
