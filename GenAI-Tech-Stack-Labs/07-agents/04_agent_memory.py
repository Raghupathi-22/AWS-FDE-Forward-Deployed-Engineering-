"""04 - Agent memory: short-term (this conversation) + long-term (user profile).

SHORT-TERM memory = the message history of the current conversation.
  Problem: history grows -> more tokens, more cost, and the context window fills up.
  Fix: keep only the last WINDOW_TURNS turns as messages, and squeeze older
       turns into a small "running summary" that goes into the system prompt.
LONG-TERM memory = facts that survive across sessions (name, diet, city...).
  Stored here in data/user_profiles.json (in production: DynamoDB, a vector
  store, or Amazon Bedrock AgentCore Memory). The agent SAVES facts with a tool
  and we RETRIEVE them into the system prompt at the start of each session.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json

from common.llm import banner, get_llm

banner("07-agents / 04 Agent memory")

PROFILE_FILE = Path(__file__).parent / "data" / "user_profiles.json"
USER_ID = "user-ravi-01"
WINDOW_TURNS = 1  # keep only the latest full turn as raw messages (tiny on purpose, to show trimming)


# ----------------------------------------------------------------- long-term memory store
def load_profiles() -> dict:
    if PROFILE_FILE.exists():
        return json.loads(PROFILE_FILE.read_text(encoding="utf-8-sig"))
    return {}


def save_user_memory(fact: str) -> str:
    """Tool: save a long-term fact about the user."""
    profiles = load_profiles()
    facts = profiles.setdefault(USER_ID, {"facts": []})["facts"]
    if fact not in facts:  # avoid duplicates
        facts.append(fact)
    PROFILE_FILE.write_text(json.dumps(profiles, indent=2), encoding="utf-8")
    return f"Saved to long-term memory: {fact}"


def get_order_status(order_id: str) -> str:
    """Tool: look up an order."""
    return f"{order_id}: delayed at the courier hub, new delivery date is Friday"


TOOLS = [
    {"name": "save_user_memory",
     "description": "Remember a long-term personal fact or preference about the user, like name, diet or home city.",
     "parameters": {"type": "object", "properties": {"fact": {"type": "string"}}, "required": ["fact"]}},
    {"name": "get_order_status", "description": "Get the delivery status of an order ID such as ORD-1234.",
     "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}},
]
FUNCS = {"save_user_memory": save_user_memory, "get_order_status": get_order_status}


class MemoryAgent:
    def __init__(self, user_id: str):
        self.llm = get_llm()
        self.user_id = user_id
        self.turns: list[list[dict]] = []  # short-term memory: one list of messages per turn
        self.summary: list[str] = []  # compressed older turns

    def system_prompt(self) -> str:
        # Retrieve long-term memory EVERY turn, so new facts are used immediately.
        facts = load_profiles().get(self.user_id, {}).get("facts", [])
        context = "\n".join([f"User fact: {f}" for f in facts] + [f"Earlier in this chat: {s}" for s in self.summary])
        return ("You are a friendly personal shopping assistant. Use the user facts and chat notes below "
                "to personalise your answer. Save new personal facts with save_user_memory.\n"
                f"<context>\n{context or 'none yet'}\n</context>")

    def trim(self) -> None:
        # Move old turns out of the raw window into the summary. We trim WHOLE turns,
        # so a tool call is never separated from its tool result (that breaks the API).
        while len(self.turns) > WINDOW_TURNS:
            old = self.turns.pop(0)
            # Production tip: ask a cheap LLM to summarise. Here we keep a short clipped note.
            user_text = old[0]["content"][:120]
            answer = old[-1]["content"][:120]
            self.summary.append(f"User said: {user_text} Assistant replied: {answer}")

    def chat(self, text: str) -> str:
        self.trim()
        turn = [{"role": "user", "content": text}]
        for _ in range(4):  # small agent loop
            history = [m for t in self.turns for m in t] + turn
            resp = self.llm.chat(history, system=self.system_prompt(), tools=TOOLS)
            if not resp.tool_calls:
                turn.append({"role": "assistant", "content": resp.text})
                break
            turn.append({"role": "assistant", "content": resp.text, "tool_calls": resp.tool_calls})
            for call in resp.tool_calls:
                result = FUNCS[call["name"]](**call["args"])
                print(f"    tool {call['name']} -> {result}")
                turn.append({"role": "tool", "tool_call_id": call["id"], "content": result})
        self.turns.append(turn)
        print(f"    (raw messages in window: {sum(len(t) for t in self.turns)}, summary notes: {len(self.summary)})")
        return turn[-1]["content"]


# Start the demo from a clean profile so every run prints the same thing.
profiles = load_profiles()
profiles.pop(USER_ID, None)
PROFILE_FILE.write_text(json.dumps(profiles, indent=2), encoding="utf-8")

print("\n=== SESSION 1 (Monday) ===")
agent = MemoryAgent(USER_ID)
for msg in [
    "My order ORD-7788 is late. Can you check the delivery status?",
    "Please remember: my name is Ravi Kumar and I only eat vegetarian food.",
    "Thanks. Is it still late?",  # needs turn 1, which by now lives only in the summary notes
]:
    print(f"\n  USER : {msg}")
    print(f"  AGENT: {agent.chat(msg)}")

print("\n--- Long-term memory file after session 1:", PROFILE_FILE.name)
print(PROFILE_FILE.read_text(encoding="utf-8"))

print("\n=== SESSION 2 (Friday) - new agent object, short-term memory is EMPTY ===")
agent2 = MemoryAgent(USER_ID)
print("System prompt built from long-term memory:\n" + agent2.system_prompt())
msg = "Please suggest dinner food for me."
print(f"\n  USER : {msg}")
print(f"  AGENT: {agent2.chat(msg)}")
print("\nNote: the order ORD-7788 is NOT known in session 2 - it was only short-term memory.")
