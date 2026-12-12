"""04 - Streaming responses and multi-turn chat memory.

What you learn:
  * streaming: print tokens as they arrive (better user experience)
  * LLMs are STATELESS - "memory" = you send the history again every call
  * sliding-window memory: keep only the last N turns / a token budget

Run:  python 01-llm-basics\04_streaming_and_chat_memory.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import time

from common.llm import banner, get_llm

banner("04 - Streaming and chat memory")
llm = get_llm()
SYSTEM = "You are a helpful GenAI tutor. Keep answers short and simple."


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


def approx_tokens(text: str) -> int:
    return max(1, round(len(text) / 4))


# ---------------------------------------------------------------- Step 1
section("STEP 1: Streaming - print each chunk as soon as it arrives")
# Without streaming the user waits for the WHOLE answer. With streaming the
# first words appear quickly. Metric to watch: Time To First Token (TTFT).
start = time.perf_counter()
first_token_ms = None
chunks = []
print("Assistant: ", end="", flush=True)
for chunk in llm.stream([{"role": "user", "content": "What is an AI agent?"}], system=SYSTEM):
    if first_token_ms is None:
        first_token_ms = (time.perf_counter() - start) * 1000
    chunks.append(chunk)
    print(chunk, end="", flush=True)  # flush=True so text appears immediately
total_ms = (time.perf_counter() - start) * 1000
print(f"\n\nTTFT: {first_token_ms:.0f} ms | total: {total_ms:.0f} ms | chunks: {len(chunks)}")


# ---------------------------------------------------------------- Step 2
section("STEP 2: Multi-turn chat - we keep and resend the history")


def trim_history(history: list[dict], max_turns: int, max_tokens: int) -> list[dict]:
    """Sliding window: keep the LAST max_turns user/assistant pairs, then
    drop the oldest messages until the total fits in max_tokens.
    Always start the kept window with a 'user' message (Bedrock requires it)."""
    kept = history[-max_turns * 2:]
    while kept and sum(approx_tokens(m["content"]) for m in kept) > max_tokens:
        kept = kept[2:]  # drop the oldest user+assistant pair
    while kept and kept[0]["role"] != "user":
        kept = kept[1:]
    return kept


history: list[dict] = []
questions = [
    "Hi, my name is Ravi. What is RAG?",
    "What is an embedding?",
    "What is a token?",
    "What is MCP?",
    "What is my name?",  # a real model can only answer if turn 1 is still in the window
]
MAX_TURNS, MAX_TOKENS = 3, 400
for q in questions:
    history.append({"role": "user", "content": q})
    window = trim_history(history, MAX_TURNS, MAX_TOKENS)
    r = llm.chat(window, system=SYSTEM, max_tokens=200)
    history.append({"role": "assistant", "content": r.text})
    print(f"\nUser     : {q}")
    print(f"Assistant: {r.text}")
    print(f"  [sent {len(window)} of {len(history) - 1} messages, input_tokens={r.input_tokens}]")

# ---------------------------------------------------------------- Step 3
section("STEP 3: What is inside the window now?")
window = trim_history(history, MAX_TURNS, MAX_TOKENS)
for m in window:
    print(f"  {m['role']:9s}: {m['content'][:60]}")
print("\nNotice: 'my name is Ravi' was trimmed away, so a real model would say it")
print("does not know the name. Trade-off: small window = cheap but forgetful.")
print("Better options: summary memory (summarise old turns), or store facts")
print("(name, order id) in a database like DynamoDB and inject them into the system prompt.")

print("\nDone. You finished 01-llm-basics. Next module: 02-prompting")
