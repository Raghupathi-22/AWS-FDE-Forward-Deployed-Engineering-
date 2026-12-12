"""04 - Tools and tool calling (the manual loop)

An LLM cannot look up your order database by itself. With TOOL CALLING:
  1. You describe tools (name, description, input schema).
  2. The model replies with a tool_call: {"name": ..., "args": {...}}  - it does NOT run it.
  3. YOUR code runs the tool and sends the result back as a ToolMessage.
  4. The model uses the result to answer (or asks for another tool).
This loop is the heart of every agent (see 07-agents and 08-langgraph).

Run:  python 06-langchain\04_tools_and_tool_calling.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from common.lc_models import get_chat_model
from common.llm import banner

banner("06-langchain / 04 - Tools and tool calling")


# ---------------------------------------------------------------------------
# Step 1: define tools with @tool. The docstring becomes the description and
# the type hints become the JSON schema - the model reads BOTH, so be clear.
# ---------------------------------------------------------------------------
@tool
def get_order_status(order_id: str) -> str:
    """Get the delivery status of a customer order by its order id, e.g. ORD-1234."""
    fake_db = {"ORD-1234": "Shipped - arriving tomorrow", "ORD-5678": "Delivered on 2 Dec"}
    return fake_db.get(order_id.upper(), f"No order found with id {order_id}")


@tool
def get_weather(city: str) -> str:
    """Get the current weather for a city."""
    fake = {"Mumbai": "31C, humid", "Hyderabad": "27C, sunny", "Pune": "24C, light rain"}
    return fake.get(city.title(), f"No weather data for {city}")


@tool
def convert_currency(amount: float, from_currency: str, to_currency: str) -> str:
    """Convert an amount of money from one currency code (e.g. USD) to another (e.g. INR)."""
    rates = {("USD", "INR"): 84.0, ("EUR", "INR"): 91.0, ("INR", "USD"): 1 / 84.0}
    rate = rates.get((from_currency.upper(), to_currency.upper()))
    if rate is None:
        raise ValueError(f"Unsupported pair {from_currency}->{to_currency}")
    return f"{amount} {from_currency} = {amount * rate:.2f} {to_currency}"


tools = [get_order_status, get_weather, convert_currency]
TOOLS_BY_NAME = {t.name: t for t in tools}

print("\n[Step 1] Tool schemas the model will see:")
for t in tools:
    print(f"  - {t.name}{json.dumps(t.args)}\n      {t.description}")

# ---------------------------------------------------------------------------
# Step 2: bind the tools to the model. Nothing runs yet - the model just knows them.
# ---------------------------------------------------------------------------
model = get_chat_model(temperature=0.0).bind_tools(tools)


def run_agent_loop(question: str, max_steps: int = 5) -> str:
    """Call model -> run requested tools -> send results back -> repeat."""
    messages = [
        SystemMessage(content="You are a helpful assistant. Use tools for live data. Never guess order status."),
        HumanMessage(content=question),
    ]
    for step in range(1, max_steps + 1):   # max_steps protects against infinite loops (and big bills)
        ai = model.invoke(messages)
        messages.append(ai)
        if not ai.tool_calls:
            return ai.content                  # no tool needed -> final answer
        for tc in ai.tool_calls:
            print(f"   step {step}: model asks for {tc['name']}({json.dumps(tc['args'])})")
            try:
                result = TOOLS_BY_NAME[tc["name"]].invoke(tc["args"])
            except Exception as e:             # send errors BACK so the model can recover
                result = f"ERROR: {e}"
            print(f"           tool returned: {result}")
            # tool_call_id links this result to the exact request.
            messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))
    return "Stopped: too many steps."


questions = [
    "What is the status of order ORD-1234?",
    "Check order ORD-5678 and also tell me the weather in Mumbai.",
    "Convert 250 USD to INR",
    "Convert 10 GBP to JPY",          # tool raises an error -> handled
    "What is RAG?",                   # no tool needed
]
for q in questions:
    print("\n" + "-" * 70)
    print(f"USER: {q}")
    print(f"FINAL: {run_agent_loop(q)}")

print("\nKey takeaway: the model CHOOSES the tool and arguments; your code EXECUTES it.")
print("Always validate arguments and permissions before running a tool that changes data.")
