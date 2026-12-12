"""03 - A realistic customer-support agent.

Tools:
  get_order_status   - read-only lookup (safe)
  process_refund     - WRITE action with a business rule: above REFUND_LIMIT a
                       human must approve (policy is enforced in CODE, not in the prompt)
  search_faq         - semantic search over FAQ articles (SimpleVectorStore = mini RAG)
  escalate_to_human  - hand-off when the customer is angry or asks for a person
We run several scripted customer conversations through the same agent loop.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json

from common.embeddings import SimpleVectorStore
from common.llm import banner, get_llm

banner("07-agents / 03 Customer support agent")

DATA = Path(__file__).parent / "data"
REFUND_LIMIT = 100.0  # refunds above this need a human manager

# ----------------------------------------------------------------- fake backend systems
ORDERS = {
    "ORD-1001": {"status": "shipped", "eta": "2 days", "total": 60.0},
    "ORD-1002": {"status": "delivered", "eta": "-", "total": 45.0},
    "ORD-1003": {"status": "delivered", "eta": "-", "total": 250.0},
}
faq_store = SimpleVectorStore()
faqs = json.loads((DATA / "faq.json").read_text(encoding="utf-8-sig"))  # utf-8-sig also accepts Notepad BOM
faq_store.add([f["text"] for f in faqs], [{"id": f["id"]} for f in faqs])

# Scripted "human manager" decisions (no input() - labs must run unattended).
MANAGER_DECISIONS = {"ORD-1003": True}
TICKETS: list[dict] = []


def human_approval(order_id: str, amount: float) -> bool:
    approved = MANAGER_DECISIONS.get(order_id, False)
    print(f"      >> HUMAN APPROVAL needed: refund {amount} for {order_id} -> manager says "
          f"{'APPROVE' if approved else 'REJECT'}")
    return approved


# ----------------------------------------------------------------- tool implementations
def get_order_status(order_id: str) -> str:
    order = ORDERS.get(order_id.upper())
    if not order:
        return f"No order found with ID {order_id}. Ask the customer to check the ID."
    return f"{order_id}: status={order['status']}, eta={order['eta']}"


def process_refund(order_id: str, amount: float, reason: str) -> str:
    order = ORDERS.get(order_id.upper())
    if not order:
        return f"Refund failed: unknown order {order_id}"
    if amount <= 0 or amount > order["total"]:
        return f"Refund failed: amount {amount} is not valid for order total {order['total']}"
    if amount > REFUND_LIMIT and not human_approval(order_id, amount):
        return f"Refund of {amount} for {order_id} was NOT approved by a manager."
    return f"Refund of {amount} for {order_id} approved and issued (reason: {reason[:60]})."


def search_faq(query: str) -> str:
    hits = faq_store.search(query, k=1)
    return f"[{hits[0]['metadata']['id']}] {hits[0]['text']}" if hits else "No FAQ found."


def escalate_to_human(reason: str) -> str:
    ticket = {"ticket": f"TCK-{len(TICKETS) + 501}", "reason": reason[:80]}
    TICKETS.append(ticket)
    return f"Escalated to a human agent. Ticket {ticket['ticket']} created; a person will reply within 1 hour."


TOOL_FUNCS = {f.__name__: f for f in (get_order_status, process_refund, search_faq, escalate_to_human)}
TOOL_SPECS = [
    {"name": "get_order_status", "description": "Get the delivery status of an order by order ID such as ORD-1234.",
     "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}},
    {"name": "process_refund", "description": "Issue a refund (money back) for an order ID such as ORD-1234. Needs amount and reason.",
     "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}, "amount": {"type": "number"},
                                                     "reason": {"type": "string"}},
                    "required": ["order_id", "amount", "reason"]}},
    {"name": "search_faq", "description": "Search the FAQ help articles for policy questions: return policy, shipping times, warranty, payment.",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "escalate_to_human", "description": "Escalate to a human manager when the customer is angry, upset or wants to talk to a person.",
     "parameters": {"type": "object", "properties": {"reason": {"type": "string"}}, "required": ["reason"]}},
]

SYSTEM = f"""You are ShopKart's customer support agent. Be polite and short.
Rules:
- Always use tools for order data, refunds and policies. Never invent facts.
- Refunds above {REFUND_LIMIT} need manager approval; the refund tool handles this automatically.
- If the customer is angry or asks for a human, call escalate_to_human.
"""


def support_agent(customer_msg: str, max_steps: int = 5) -> dict:
    llm = get_llm()
    messages = [{"role": "user", "content": customer_msg}]
    used, tokens = [], 0
    for _ in range(max_steps):
        resp = llm.chat(messages, system=SYSTEM, tools=TOOL_SPECS)
        tokens += resp.input_tokens + resp.output_tokens
        if not resp.tool_calls:
            return {"answer": resp.text, "tools": used, "tokens": tokens}
        messages.append({"role": "assistant", "content": resp.text, "tool_calls": resp.tool_calls})
        for call in resp.tool_calls:
            print(f"    tool -> {call['name']}({call['args']})")
            try:
                result = TOOL_FUNCS[call["name"]](**call["args"])
            except Exception as exc:  # noqa: BLE001
                result = f"ERROR: {exc}"
            print(f"    result <- {result}")
            used.append(call["name"])
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    return {"answer": "Sorry, I could not finish. Escalating to a human.", "tools": used, "tokens": tokens}


CONVERSATIONS = [
    "Hi, where is my order ORD-1001? I want to know the delivery status.",
    "Please refund 45 for order ORD-1002, the item arrived broken.",
    "I need a refund of 250 for order ORD-1003 because it is the wrong size.",
    "What is your return policy for opened electronics?",
    "This is the worst service ever! I am angry and want to talk to a human manager now.",
]

summary = []
for i, msg in enumerate(CONVERSATIONS, 1):
    print(f"\n=== Conversation {i} ===")
    print(f"  CUSTOMER: {msg}")
    out = support_agent(msg)
    print(f"  AGENT   : {out['answer']}")
    summary.append((i, ", ".join(out["tools"]) or "-", out["tokens"]))

print("\n=== Summary ===")
print(f"{'#':<3}{'tools used':<45}{'tokens':>7}")
for i, tools, tok in summary:
    print(f"{i:<3}{tools:<45}{tok:>7}")
print("Escalation tickets:", TICKETS)
