"""06 - Multi-agent SUPERVISOR pattern, built from a plain StateGraph.

            +--------------+
   START -> |  supervisor  | -> FINISH -> END
            +--------------+
              ^   |   ^   \
              |   v   |    v
        researcher  writer  reviewer      (every worker reports back to the supervisor)

* Each worker is a small "agent" with ONE job and its own prompt.
* The supervisor (an LLM with structured output) decides who works next.
* Code keeps control: it tells the supervisor which workers are still pending,
  VALIDATES the choice, and stops after MAX_STEPS / MAX_REVISIONS.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from common.lc_models import get_chat_model
from common.llm import banner

banner("08-langgraph / 06 Multi-agent supervisor")

WORKERS = ["researcher", "writer", "reviewer"]
MAX_REVISIONS = 2
KNOWLEDGE = """RAG reduces hallucinations by grounding answers in retrieved company documents.
Amazon Bedrock Knowledge Bases manages chunking, embeddings and the vector store for RAG.
RAG answers can include citations, so customers can verify the source document.
Fine-tuning changes model weights and is slower to update than RAG."""


class Route(BaseModel):
    next: Literal["researcher", "writer", "reviewer", "FINISH"] = Field(description="Who should act next")
    reason: str = Field(description="Short reason")


class Review(BaseModel):
    score: int = Field(description="Quality 1-5: is the draft correct and supported by the notes?")
    feedback: str = Field(description="What to improve")


class State(TypedDict, total=False):
    task: str
    notes: str
    draft: str
    score: int
    feedback: str
    revisions: int
    pending: list[str]
    next: str
    trace: Annotated[list[str], operator.add]


model = get_chat_model()
router = model.with_structured_output(Route)
reviewer_llm = model.with_structured_output(Review)


def supervisor(state: State) -> dict:
    pending = state.get("pending", WORKERS.copy())
    status = f"Task: {state['task']}\nWorkers still pending: {', '.join(pending) or 'none - all work is complete, FINISH'}"
    choice = router.invoke([("system", "You are a supervisor. Pick the next worker from the pending list, "
                                       "in order. Reply FINISH when nothing is pending."), ("human", status)])
    nxt = choice.next
    allowed = pending[:1] or ["FINISH"]
    if nxt not in allowed:  # guardrail: never trust LLM routing blindly
        print(f"  [supervisor] LLM chose '{nxt}', not allowed now -> using '{allowed[0]}'")
        nxt = allowed[0]
    print(f"  [supervisor] pending={pending} -> next: {nxt}")
    return {"next": nxt, "pending": pending, "trace": [f"supervisor->{nxt}"]}


def researcher(state: State) -> dict:
    msg = model.invoke([("system", "Extract the facts relevant to the task."),
                        ("human", f"<context>{KNOWLEDGE}</context>\n<question>{state['task']}</question>")])
    print(f"  [researcher] notes: {msg.text}")
    return {"notes": msg.text, "pending": state["pending"][1:], "trace": ["researcher"]}


def writer(state: State) -> dict:
    feedback = f"\nImprove the previous draft using this reviewer feedback: {state['feedback']}" if state.get("revisions") else ""
    msg = model.invoke([("system", "You write short, clear customer briefs. Use only the notes."),
                        ("human", f"Summarise these notes into a 2 sentence customer brief.{feedback}\n\n{state['notes']}")])
    print(f"  [writer] draft: {msg.text}")
    return {"draft": msg.text, "pending": state["pending"][1:], "trace": ["writer"]}


def reviewer(state: State) -> dict:
    review = reviewer_llm.invoke([("system", "You are a strict reviewer. Score the answer against the reference."),
                                  ("human", f"<answer>{state['draft']}</answer>\n<reference>{state['notes']}</reference>")])
    revisions = state.get("revisions", 0)
    pending = state["pending"][1:]
    if review.score < 4 and revisions < MAX_REVISIONS:
        pending = ["writer", "reviewer"]  # send back for a rewrite
        revisions += 1
    print(f"  [reviewer] score={review.score}/5 -> {'REVISE' if pending else 'APPROVED'}")
    return {"score": review.score, "feedback": review.feedback, "revisions": revisions, "pending": pending, "trace": ["reviewer"]}


builder = StateGraph(State)
builder.add_node("supervisor", supervisor)
for name, fn in (("researcher", researcher), ("writer", writer), ("reviewer", reviewer)):
    builder.add_node(name, fn)
    builder.add_edge(name, "supervisor")  # workers always report back
builder.add_edge(START, "supervisor")
builder.add_conditional_edges("supervisor", lambda s: s["next"],
                              {"researcher": "researcher", "writer": "writer", "reviewer": "reviewer", "FINISH": END})
graph = builder.compile()

print("\n--- Graph (Mermaid) ---")
print(graph.get_graph().draw_mermaid())

task = "Write a short customer brief: how does RAG reduce hallucinations and give citations?"
print(f"--- Running task ---\nTASK: {task}\n")
final = graph.invoke({"task": task, "trace": []}, config={"recursion_limit": 20})
print("\n=== FINAL BRIEF ===")
print(final["draft"])
print(f"\nReview score: {final['score']}/5 | revisions: {final.get('revisions', 0)}")
print("Trace:", " -> ".join(final["trace"]))
