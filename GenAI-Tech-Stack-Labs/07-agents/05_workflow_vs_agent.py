"""05 - Workflow vs Agent: same task, two designs.

TASK: a customer email asks for a refund. We must (1) find the order,
(2) check refund eligibility, (3) issue the refund if allowed, (4) reply.

WORKFLOW = YOU write the steps in code. The LLM is used only where language
           understanding is needed (extract fields, write the reply).
           Predictable, cheap, easy to test.
AGENT    = the LLM decides which tools to call and in which order.
           Flexible for open-ended requests, but more LLM calls, more tokens,
           and less predictable.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import re

from common import config
from common.llm import banner, get_llm

banner("07-agents / 05 Workflow vs Agent")

EMAIL = "Hello, can I get a refund for order ORD-5555? Please check the order status and also process the refund."
ORDERS = {"ORD-5555": {"status": "delivered", "days_since_delivery": 12, "total": 80.0}}
llm = get_llm()


class Meter:
    """Counts LLM calls and tokens so we can compare the two designs fairly."""

    def __init__(self):
        self.calls = self.tin = self.tout = 0

    def add(self, resp):
        self.calls += 1
        self.tin += resp.input_tokens
        self.tout += resp.output_tokens
        return resp

    def cost(self, model="us.amazon.nova-lite-v1:0"):
        # Mock tokens are free, so we estimate what the same tokens would cost on Nova Lite.
        pin, pout = config.price_for(model)
        return (self.tin * pin + self.tout * pout) / 1_000_000


# ----------------------------------------------------------------- shared tools (plain code)
def get_order_status(order_id: str) -> str:
    o = ORDERS.get(order_id)
    return f"{order_id}: {o['status']}, delivered {o['days_since_delivery']} days ago" if o else "not found"


def check_refund_eligibility(order_id: str) -> str:
    o = ORDERS.get(order_id)
    ok = bool(o) and o["status"] == "delivered" and o["days_since_delivery"] <= 30
    return f"{order_id}: eligible={ok} (30 day policy)"


def process_refund(order_id: str) -> str:
    return f"Refund of {ORDERS[order_id]['total']} issued for {order_id}."


# ================================================================ A) WORKFLOW
print("\n=== A) Deterministic WORKFLOW (code decides the steps) ===")
wf = Meter()
steps = []
# Step 1: LLM extracts structured fields (JSON). Code validates with a regex as a guard.
prompt = ('Extract fields from the customer email. Reply with JSON only, like '
          '{"intent": "refund|order_status|other", "order_id": ""}\n<input>' + EMAIL + "</input>")
raw = wf.add(llm.chat([{"role": "user", "content": prompt}], max_tokens=100)).text
fields = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])  # real models sometimes add text around JSON
if not re.fullmatch(r"ORD-\d+", fields.get("order_id", "")):
    sys.exit("Workflow stopped: no valid order id")  # fail fast and clearly
steps.append(f"LLM extract -> {fields}")
oid = fields["order_id"]
# Steps 2-3: pure code, no LLM, always in the same order.
status = get_order_status(oid)
steps.append(f"code: get_order_status -> {status}")
elig = check_refund_eligibility(oid)
steps.append(f"code: check_refund_eligibility -> {elig}")
action = process_refund(oid) if fields["intent"] == "refund" and "eligible=True" in elig else "No refund issued."
steps.append(f"code: decision -> {action}")
# Step 4: LLM writes the reply grounded ONLY on the facts we give it.
reply = wf.add(llm.chat([{"role": "user", "content":
                          f"<context>{status}. {elig}. {action}</context>\n"
                          f"<question>Write a short reply to: {EMAIL}</question>"}])).text
steps.append(f"LLM reply -> {reply}")
for i, s in enumerate(steps, 1):
    print(f"  {i}. {s}")

# ================================================================ B) AGENT
print("\n=== B) Autonomous AGENT (LLM decides the steps) ===")
ag = Meter()
funcs = {f.__name__: f for f in (get_order_status, check_refund_eligibility, process_refund)}
oid_schema = {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}
tools = [
    {"name": "get_order_status", "description": "Get the status of an order ID such as ORD-1234.", "parameters": oid_schema},
    {"name": "check_refund_eligibility", "description": "Check if an order can get a refund under the 30 day policy.", "parameters": oid_schema},
    {"name": "process_refund", "description": "Process the refund for an order. Only call after eligibility is confirmed.", "parameters": oid_schema},
]
messages = [{"role": "user", "content": EMAIL}]
for step in range(1, 8):
    resp = ag.add(llm.chat(messages, system="You are a support agent. Use tools. Check eligibility before refunds.", tools=tools))
    if not resp.tool_calls:
        print(f"  {step}. LLM final answer -> {resp.text}")
        break
    messages.append({"role": "assistant", "content": resp.text, "tool_calls": resp.tool_calls})
    for c in resp.tool_calls:
        out = funcs[c["name"]](**c["args"])
        print(f"  {step}. LLM chose {c['name']}({c['args']}) -> {out}")
        messages.append({"role": "tool", "tool_call_id": c["id"], "content": out})
print("  NOTE: the agent picked its own order of tools. A real model usually follows the system rule,")
print("        but nothing in CODE forces 'check eligibility before refund' -> add a guard in the tool!")

# ================================================================ comparison
print("\n=== Comparison ===")
print(f"{'design':<10}{'LLM calls':>10}{'in tok':>8}{'out tok':>8}{'est. cost (Nova Lite)':>24}")
for name, m in (("workflow", wf), ("agent", ag)):
    print(f"{name:<10}{m.calls:>10}{m.tin:>8}{m.tout:>8}{'$' + format(m.cost(), '.7f'):>24}")
print(f"At 1 million emails/month: workflow ~${wf.cost() * 1e6:,.2f} vs agent ~${ag.cost() * 1e6:,.2f} (Nova Lite prices)")
print("""
Choose a WORKFLOW when the steps are known, compliance matters, and you need
predictable cost/latency (most enterprise automations start here).
Choose an AGENT when requests are open-ended, the path depends on what tools
return, and some variation is acceptable. Common mix: a workflow with one small
agent step inside it.""")
