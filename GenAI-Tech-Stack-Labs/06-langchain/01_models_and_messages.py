"""01 - LangChain models and messages

LangChain gives every chat model (Bedrock, OpenAI, Ollama...) the SAME interface:
  model.invoke(...)   one call
  model.batch([...])  many calls in parallel
  model.stream(...)   tokens as they arrive
Messages are typed objects: SystemMessage, HumanMessage, AIMessage, ToolMessage.

Run:  python 06-langchain\01_models_and_messages.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import time

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from common.lc_models import get_chat_model
from common.llm import banner

banner("06-langchain / 01 - Models and messages")

# ---------------------------------------------------------------------------
# Step 1: get a chat model. On Bedrock this is ChatBedrockConverse (langchain-aws),
# on OpenAI it is ChatOpenAI. Your code below does not change.
# ---------------------------------------------------------------------------
model = get_chat_model(temperature=0.0)
print(f"\n[Step 1] Model class: {type(model).__name__}")

# ---------------------------------------------------------------------------
# Step 2: invoke with a plain string. LangChain wraps it in a HumanMessage.
# ---------------------------------------------------------------------------
reply = model.invoke("What is an embedding?")
print("\n[Step 2] invoke('What is an embedding?')")
print(f"  type    : {type(reply).__name__}")
print(f"  content : {reply.content}")
# usage_metadata is standardised across providers -> easy cost tracking.
print(f"  usage   : {reply.usage_metadata}")

# ---------------------------------------------------------------------------
# Step 3: a list of typed messages = full control of the conversation.
#   SystemMessage -> rules/persona   HumanMessage -> user   AIMessage -> past model replies
# ---------------------------------------------------------------------------
messages = [
    SystemMessage(content="You are a concise AWS tutor for new engineers. Answer in 1-2 sentences."),
    HumanMessage(content="What is RAG?"),
    AIMessage(content="RAG retrieves documents and adds them to the prompt."),
    HumanMessage(content="What is Amazon Bedrock?"),
]
print("\n[Step 3] invoke(list of messages)")
for m in messages:
    print(f"  {m.type:<6}: {m.content}")
reply = model.invoke(messages)
print(f"  -> ai  : {reply.content}")

# Messages can also be written as (role, text) tuples - handy and short.
reply = model.invoke([("system", "Answer in one sentence."), ("human", "What is a token?")])
print(f"\n  tuple-style -> {reply.content}")

# ---------------------------------------------------------------------------
# Step 4: batch - several independent prompts in parallel (thread pool).
# Use max_concurrency to stay under your Bedrock quota (requests per minute).
# ---------------------------------------------------------------------------
questions = ["What is an agent?", "What is MCP?", "What is LangGraph?"]
start = time.perf_counter()
replies = model.batch(questions, config={"max_concurrency": 3})
print(f"\n[Step 4] batch() of {len(questions)} prompts in {(time.perf_counter() - start) * 1000:.0f} ms")
for q, r in zip(questions, replies):
    print(f"  Q: {q}\n  A: {r.content}")

# ---------------------------------------------------------------------------
# Step 5: stream - print chunks as they arrive. Users see the first words fast,
# which feels much quicker in a chat UI (lower "time to first token").
# ---------------------------------------------------------------------------
print("\n[Step 5] stream('What is a good prompt?'):")
print("  ", end="")
n_chunks = 0
for chunk in model.stream("What is a good prompt?"):
    print(chunk.content, end="", flush=True)
    n_chunks += 1
print(f"\n  ({n_chunks} chunk(s) received; real models send many small chunks)")

print("\nKey takeaway: one interface for every provider. Switch Bedrock <-> OpenAI by config, not code.")
