"""01 - LangGraph basics: State, Nodes, Edges, START/END, compile, invoke.

Think of LangGraph like a flow-chart that runs code:
  * STATE  = a shared dictionary (TypedDict) that flows through the graph
  * NODE   = a Python function: takes state, returns ONLY the keys it changes
  * EDGE   = "after node A, go to node B"
  * START / END = special entry and exit points
compile() checks the graph and turns it into a runnable app (invoke/stream).
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from common.lc_models import get_chat_model
from common.llm import banner

banner("08-langgraph / 01 StateGraph basics")


# ---------------------------------------------------------------------------
# 1) STATE. Annotated[list, operator.add] is a "reducer": when a node returns
#    {"log": [...]}, LangGraph APPENDS it instead of replacing the old list.
#    Keys without a reducer are simply overwritten.
# ---------------------------------------------------------------------------
class State(TypedDict):
    question: str
    clean_question: str
    answer: str
    log: Annotated[list[str], operator.add]


model = get_chat_model()


# ---------------------------------------------------------------------------
# 2) NODES - small, single-purpose functions (easy to test one by one).
# ---------------------------------------------------------------------------
def clean_input(state: State) -> dict:
    q = " ".join(state["question"].split()).strip()
    return {"clean_question": q, "log": [f"clean_input: '{q}'"]}


def call_llm(state: State) -> dict:
    msg = model.invoke([("system", "Answer in one or two sentences."), ("human", state["clean_question"])])
    # .text works for plain strings AND for content-block lists (Bedrock/Claude style)
    return {"answer": msg.text, "log": [f"call_llm: {len(msg.text)} chars"]}


def format_answer(state: State) -> dict:
    return {"answer": f"Q: {state['clean_question']}\nA: {state['answer']}", "log": ["format_answer: done"]}


# ---------------------------------------------------------------------------
# 3) GRAPH = nodes + edges. 4) compile().
# ---------------------------------------------------------------------------
builder = StateGraph(State)
builder.add_node("clean_input", clean_input)
builder.add_node("call_llm", call_llm)
builder.add_node("format_answer", format_answer)
builder.add_edge(START, "clean_input")
builder.add_edge("clean_input", "call_llm")
builder.add_edge("call_llm", "format_answer")
builder.add_edge("format_answer", END)
graph = builder.compile()

print("\n--- Graph structure (Mermaid - paste into https://mermaid.live or a GitHub README) ---")
print(graph.get_graph().draw_mermaid())
try:
    print(graph.get_graph().draw_ascii())  # needs 'grandalf' package
except ImportError:
    print("(ASCII drawing needs 'pip install grandalf' - skipped. Mermaid above shows the same graph.)")

# ---------------------------------------------------------------------------
# 5) invoke() = run start to end and return the FINAL state.
# ---------------------------------------------------------------------------
print("\n--- invoke() ---")
final = graph.invoke({"question": "   What is   an embedding?  ", "log": []})
print(final["answer"])
print("Execution log:", *final["log"], sep="\n  ")

# stream() yields the update from each node as it finishes - great for progress UIs.
print("\n--- stream(stream_mode='updates') ---")
for update in graph.stream({"question": "What is RAG?", "log": []}, stream_mode="updates"):
    for node, change in update.items():
        print(f"  [{node}] changed keys: {list(change)}")
