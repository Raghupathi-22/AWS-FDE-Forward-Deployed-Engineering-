"""02 - Conditional routing: classify a support ticket, then branch.

    START -> classify -> (billing | technical | general) -> END

The router node asks the LLM for STRUCTURED output (a Pydantic model), so
the result is always one of our allowed categories - not free text that we
have to parse. add_conditional_edges() then picks the next node.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from common.lc_models import get_chat_model
from common.llm import banner

banner("08-langgraph / 02 Conditional routing")


class Ticket(BaseModel):
    """Classification of a customer support ticket."""

    category: Literal["general", "billing", "technical_issue"] = Field(
        description="billing = payments, bills, charges; technical_issue = errors, login, app problems; general = anything else")
    urgent: bool = Field(description="True if the customer says urgent / asap or is very angry")
    reason: str = Field(description="One short sentence explaining the choice")


class State(TypedDict, total=False):
    ticket: str
    category: str
    urgent: bool
    reply: str
    handled_by: str


model = get_chat_model()
classifier = model.with_structured_output(Ticket)  # LLM -> validated Pydantic object


def classify(state: State) -> dict:
    result: Ticket = classifier.invoke([
        ("system", "Classify the support ticket."),
        ("human", state["ticket"]),
    ])
    print(f"  [classify] category={result.category} urgent={result.urgent} reason='{result.reason[:60]}'")
    return {"category": result.category, "urgent": result.urgent}


# Specialist nodes. In a real system each could have its own prompt, tools or even its own agent.
def billing(state: State) -> dict:
    return {"handled_by": "billing", "reply": "Billing team: we will check the charge and reply within 24 hours."}


def technical(state: State) -> dict:
    prefix = "PRIORITY P1 - " if state.get("urgent") else ""
    return {"handled_by": "technical", "reply": prefix + "Tech team: please try resetting your password; a ticket is open."}


def general(state: State) -> dict:
    return {"handled_by": "general", "reply": "Support: thanks for asking! Our office hours are 9am-6pm IST."}


# The routing function reads state and returns the NAME of the next node.
def route(state: State) -> str:
    return {"billing": "billing", "technical_issue": "technical"}.get(state["category"], "general")


builder = StateGraph(State)
builder.add_node("classify", classify)
builder.add_node("billing", billing)
builder.add_node("technical", technical)
builder.add_node("general", general)
builder.add_edge(START, "classify")
# The dict maps router return values -> node names (also used for drawing the graph).
builder.add_conditional_edges("classify", route, {"billing": "billing", "technical": "technical", "general": "general"})
for node in ("billing", "technical", "general"):
    builder.add_edge(node, END)
graph = builder.compile()

print("\n--- Graph (Mermaid) ---")
print(graph.get_graph().draw_mermaid())

TICKETS = [
    "My bill shows a double charge this month.",
    "The app shows an error when I login, please fix it urgent!",
    "What are your office hours?",
]
print("--- Running tickets ---")
for t in TICKETS:
    print(f"\nTICKET: {t}")
    out = graph.invoke({"ticket": t})
    print(f"  -> routed to '{out['handled_by']}': {out['reply']}")
