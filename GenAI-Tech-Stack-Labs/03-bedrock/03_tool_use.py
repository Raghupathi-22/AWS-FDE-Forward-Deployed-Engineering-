"""03 - Bedrock tool use (function calling) with raw Converse shapes.

What you learn:
  * how to describe tools to Bedrock: toolConfig.tools[].toolSpec with a
    JSON-schema inputSchema
  * the loop: model replies stopReason="tool_use" -> YOUR code runs the tool
    -> you send a toolResult block back -> model writes the final answer
  * the exact Bedrock message payload at every step
    (printed with common.llm.BedrockLLM._to_converse)

Runs on any backend (mock included) because execution goes through common.llm.

Run:  python 03-bedrock\03_tool_use.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json

from common.llm import BedrockLLM, banner, get_llm

banner("03.03 - Bedrock tool use")
llm = get_llm()


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


# ---------------------------------------------------------------- tools (Bedrock shape)
# This is EXACTLY what goes into converse(toolConfig=...). The description is
# very important: the model decides WHEN to call a tool by reading it.
TOOL_CONFIG = {
    "tools": [
        {"toolSpec": {
            "name": "get_order_status",
            "description": "Get the current shipping status of a customer order by order ID (format ORD-1234).",
            "inputSchema": {"json": {
                "type": "object",
                "properties": {"order_id": {"type": "string", "description": "Order ID like ORD-1234"}},
                "required": ["order_id"],
            }},
        }},
        {"toolSpec": {
            "name": "get_weather",
            "description": "Get today's weather forecast for a city.",
            "inputSchema": {"json": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "City name, e.g. Seattle"}},
                "required": ["city"],
            }},
        }},
    ],
    # "toolChoice": {"auto": {}}  (default) | {"any": {}} | {"tool": {"name": "get_weather"}}
}


# ---------------------------------------------------------------- local implementations
def get_order_status(order_id: str) -> dict:
    fake_db = {"ORD-1234": {"status": "out for delivery", "eta": "today 6pm"}}
    return fake_db.get(order_id, {"error": f"order {order_id} not found"})


def get_weather(city: str) -> dict:
    return {"city": city, "forecast": "light rain", "temp_c": 14}


TOOL_FUNCTIONS = {"get_order_status": get_order_status, "get_weather": get_weather}

# common.llm uses a neutral tool format -> convert from the Bedrock shape.
neutral_tools = [
    {"name": t["toolSpec"]["name"], "description": t["toolSpec"]["description"],
     "parameters": t["toolSpec"]["inputSchema"]["json"]}
    for t in TOOL_CONFIG["tools"]
]

section("STEP 1: toolConfig sent with every request")
print(json.dumps(TOOL_CONFIG["tools"][0], indent=2))
print(f"... (first toolSpec shown) all tools: {[t['toolSpec']['name'] for t in TOOL_CONFIG['tools']]}")

# ---------------------------------------------------------------- the agent loop
SYSTEM = "You are a delivery assistant. Use tools for facts. Never guess order status."
messages = [{"role": "user", "content":
             "What is the status of order ORD-1234 and also what is the weather in Seattle?"}]

for turn in range(1, 6):  # ALWAYS cap the loop - a confused model can loop forever
    section(f"TURN {turn}: call the model")
    r = llm.chat(messages, system=SYSTEM, tools=neutral_tools, temperature=0.0)
    print(f"stopReason = {r.stop_reason}")
    if not r.tool_calls:
        print(f"Final answer: {r.text}")
        messages.append({"role": "assistant", "content": r.text})
        break
    # 1) Keep the assistant's toolUse message in history (Bedrock requires it).
    messages.append({"role": "assistant", "content": r.text, "tool_calls": r.tool_calls})
    # 2) Run each requested tool and add a toolResult with the SAME toolUseId.
    for call in r.tool_calls:
        print(f"Model wants: {call['name']}({call['args']})  id={call['id']}")
        try:
            result = TOOL_FUNCTIONS[call["name"]](**call["args"])
        except Exception as err:  # return errors to the model instead of crashing
            result = {"error": str(err)}
        print(f"Tool result: {result}")
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})

    # Show the raw Bedrock payload for the last assistant + tool messages.
    print("\nBedrock 'messages' payload for the next request (last 2 messages):")
    print(json.dumps(BedrockLLM._to_converse(messages)[-2:], indent=2))

section("SUMMARY: full conversation in Bedrock Converse format")
for m in BedrockLLM._to_converse(messages):
    kinds = [next(iter(block)) for block in m["content"]]
    print(f"  {m['role']:9s} blocks={kinds}")
print("\nKey rules: toolResult goes in a USER message; ids must match; validate tool")
print("arguments before running anything that changes data (refunds, deletes...).")
