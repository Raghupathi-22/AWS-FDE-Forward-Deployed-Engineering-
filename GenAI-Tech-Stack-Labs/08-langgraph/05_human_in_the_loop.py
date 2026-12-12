"""05 - Human-in-the-loop: pause BEFORE a risky action, resume after approval.

Flow:  START -> extract_request -> (amount > LIMIT ?) -> human_approval -> refund | reject -> END
                                     +-- small amount ----------------> refund

How the pause works in LangGraph 1.x:
  * inside a node, call  interrupt(payload)  -> the graph STOPS and saves its state
    (needs a checkpointer + thread_id, because the run must be resumed later,
     maybe hours later, maybe from another server).
  * the caller sees result["__interrupt__"] and shows payload to a human.
  * resume with  graph.invoke(Command(resume=<human answer>), same_config)
    -> interrupt() RETURNS the human answer and the node continues.
(Older style: compile(interrupt_before=["refund"]) pauses before a node; interrupt()
 is more flexible because the node can send data to the human and get data back.)
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import re
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from common.llm import banner

banner("08-langgraph / 05 Human-in-the-loop")

LIMIT = 100.0


class State(TypedDict, total=False):
    message: str
    order_id: str
    amount: float
    approved: bool
    reviewer_note: str
    result: str


def extract_request(state: State) -> dict:
    # Deterministic extraction keeps this lab focused on HITL (an LLM could do this step).
    order = re.search(r"ORD-\d+", state["message"])
    amount = re.search(r"refund\s+(?:of\s+)?(\d+(?:\.\d+)?)", state["message"], re.I)
    out = {"order_id": order.group(0) if order else "UNKNOWN", "amount": float(amount.group(1)) if amount else 0.0}
    print(f"  [extract_request] {out}")
    return out


def needs_approval(state: State) -> str:
    return "human_approval" if state["amount"] > LIMIT else "refund"


def human_approval(state: State) -> dict:
    print(f"  [human_approval] node starts (it re-starts from the top on resume): amount {state['amount']} > {LIMIT}")
    # Everything BEFORE interrupt() runs again on resume, so keep side effects AFTER it.
    decision = interrupt({"question": "Approve this refund?", "order_id": state["order_id"], "amount": state["amount"]})
    print(f"  [human_approval] resumed with decision: {decision}")
    return {"approved": decision.get("approve", False), "reviewer_note": decision.get("note", "")}


def route_after_approval(state: State) -> str:
    return "refund" if state.get("approved") else "reject"


def refund(state: State) -> dict:
    # The sensitive action. It only runs after policy check or human approval.
    return {"result": f"REFUND ISSUED: {state['amount']} for {state['order_id']}"}


def reject(state: State) -> dict:
    return {"result": f"REFUND REJECTED for {state['order_id']}: {state.get('reviewer_note', '')}"}


builder = StateGraph(State)
for name, fn in [("extract_request", extract_request), ("human_approval", human_approval),
                 ("refund", refund), ("reject", reject)]:
    builder.add_node(name, fn)
builder.add_edge(START, "extract_request")
builder.add_conditional_edges("extract_request", needs_approval, ["human_approval", "refund"])
builder.add_conditional_edges("human_approval", route_after_approval, ["refund", "reject"])
builder.add_edge("refund", END)
builder.add_edge("reject", END)
graph = builder.compile(checkpointer=InMemorySaver())

# Scripted human decisions (in real life: a Slack button, a web form, an email link...).
CASES = [
    ("case-1", "Please refund 40 for ORD-2001, damaged box.", None),
    ("case-2", "Please refund 450 for ORD-2002, item never arrived.", {"approve": True, "note": "courier confirmed loss"}),
    ("case-3", "Please refund 900 for ORD-2003, changed my mind.", {"approve": False, "note": "outside policy"}),
]

for thread_id, msg, human_decision in CASES:
    print(f"\n=== {thread_id}: {msg}")
    config = {"configurable": {"thread_id": thread_id}}
    result = graph.invoke({"message": msg}, config)

    if "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        print(f"  >> PAUSED. Waiting for human. Payload shown to reviewer: {payload}")
        print(f"  >> graph.get_state().next = {graph.get_state(config).next}")
        print(f"  >> Human answers: {human_decision}")
        result = graph.invoke(Command(resume=human_decision), config)  # same thread_id!

    print(f"  RESULT: {result['result']}")
