"""04 - Memory with a checkpointer: multi-turn chat + per-user threads.

A graph by itself forgets everything after invoke(). A CHECKPOINTER saves the
state after every step, keyed by a thread_id:
    config = {"configurable": {"thread_id": "user-42"}}
Same thread_id  -> the conversation continues (short-term memory).
New thread_id   -> a fresh conversation.
InMemorySaver lives in RAM (demos/tests). Production: a persistent saver such as
Postgres, Redis, DynamoDB/S3-based savers, or AgentCore Memory.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

from common.lc_models import get_chat_model
from common.llm import banner

banner("08-langgraph / 04 Memory with checkpointer")

model = get_chat_model()
MAX_HISTORY = 6  # only send the last N messages to the model -> controls token cost


def chatbot(state: MessagesState) -> dict:
    recent = state["messages"][-MAX_HISTORY:]
    reply = model.invoke([SystemMessage("You are a friendly tutor. Keep answers short.")] + recent)
    return {"messages": [reply]}


builder = StateGraph(MessagesState)
builder.add_node("chatbot", chatbot)
builder.add_edge(START, "chatbot")
builder.add_edge("chatbot", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)  # <- the only change needed for memory


def say(thread_id: str, text: str) -> None:
    config = {"configurable": {"thread_id": thread_id}}
    # We send ONLY the new message; the checkpointer adds the old ones back.
    out = graph.invoke({"messages": [HumanMessage(text)]}, config)
    print(f"  [{thread_id}] USER: {text}")
    print(f"  [{thread_id}] BOT : {out['messages'][-1].text}")
    print(f"  [{thread_id}] messages stored in this thread: {len(out['messages'])}")


print("\n=== Thread 'ravi': three turns ===")
say("ravi", "Hi, I am Ravi. What is RAG?")
say("ravi", "And what is an embedding?")
say("ravi", "What is a token?")

print("\n=== Thread 'priya': a different user starts fresh ===")
say("priya", "What is MCP?")

print("\n=== Inspect saved state (get_state) ===")
snap = graph.get_state({"configurable": {"thread_id": "ravi"}})
print("  Current messages in 'ravi':")
for m in snap.values["messages"]:
    print(f"    {m.type:<6} {m.text[:70]}")
print("  next node to run:", snap.next or "(none - finished)")

print("\n=== State history (every checkpoint = a point you can 'time travel' to) ===")
for h in graph.get_state_history({"configurable": {"thread_id": "ravi"}}):
    cid = h.config["configurable"]["checkpoint_id"][-8:]
    print(f"  checkpoint ...{cid} step={h.metadata.get('step'):>2} "
          f"messages={len(h.values.get('messages', []))} next={h.next}")
print("\nTip: graph.invoke(None, config_with_old_checkpoint_id) replays from that point.")
