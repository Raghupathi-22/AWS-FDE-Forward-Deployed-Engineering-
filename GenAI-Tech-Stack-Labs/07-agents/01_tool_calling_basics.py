"""01 - Tool calling basics: ONE full round trip.

Tool calling (also called "function calling") = the model does NOT run code.
It only says: "please call tool X with arguments Y". YOUR code runs the tool
and sends the result back. Then the model writes the final answer.

    user question -> model -> tool_call -> your code runs tool -> tool result -> model -> answer
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
from types import SimpleNamespace

from common import config
from common.llm import BedrockLLM, banner, get_llm

banner("07-agents / 01 Tool calling basics")

# ---------------------------------------------------------------------------
# STEP 1: Describe the tool with a JSON schema.
# The model only sees name + description + parameters. A clear description
# is the MOST important part: the model uses it to decide WHEN to call the tool.
# ---------------------------------------------------------------------------
WEATHER_TOOL = {
    "name": "get_weather",
    "description": "Get the current weather for a city. Use this when the user asks about weather or temperature.",
    "parameters": {
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "City name, for example Paris"},
            "unit": {"type": "string", "enum": ["celsius", "fahrenheit"], "description": "Temperature unit"},
        },
        "required": ["city"],
    },
}


# The real Python function behind the tool (normally this calls an API / database).
def get_weather(city: str, unit: str = "celsius") -> str:
    fake_db = {"paris": 18, "mumbai": 31, "london": 12}
    temp_c = fake_db.get(city.lower())
    if temp_c is None:
        return f"No weather data for {city}"
    temp = temp_c if unit == "celsius" else round(temp_c * 9 / 5 + 32)
    return f"{city}: {temp} degrees {unit}, partly cloudy"


llm = get_llm()
question = "What is the weather in Paris today?"
messages = [{"role": "user", "content": question}]

print("\n--- STEP 1: Send question + tool definition to the model ---")
print("User:", question)
print("Tool schema:\n" + json.dumps(WEATHER_TOOL, indent=2))

# ---------------------------------------------------------------------------
# STEP 2: The model replies with a tool call (not text).
# ---------------------------------------------------------------------------
resp = llm.chat(messages, system="You are a helpful assistant.", tools=[WEATHER_TOOL])
print("\n--- STEP 2: Model response ---")
print("stop_reason:", resp.stop_reason, "| tool_calls:", resp.tool_calls)

if not resp.tool_calls:
    print("Model answered directly:", resp.text)
    sys.exit(0)

# ---------------------------------------------------------------------------
# STEP 3: OUR code runs the tool. Never trust the args blindly - validate them.
# ---------------------------------------------------------------------------
call = resp.tool_calls[0]
args = call["args"]
if args.get("unit") not in ("celsius", "fahrenheit"):
    args["unit"] = "celsius"  # simple validation / default
result = get_weather(**args)
print("\n--- STEP 3: We execute the tool ---")
print(f"get_weather({args}) -> {result!r}")

# ---------------------------------------------------------------------------
# STEP 4: Add BOTH the assistant tool-call message AND the tool result to the
# history. The tool_call_id links the result to the request.
# ---------------------------------------------------------------------------
messages.append({"role": "assistant", "content": resp.text, "tool_calls": resp.tool_calls})
messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})

final = llm.chat(messages, system="You are a helpful assistant.", tools=[WEATHER_TOOL])
print("\n--- STEP 4: Model writes the final answer using the tool result ---")
print("Assistant:", final.text)
print(f"Tokens: call1={resp.usage} call2={final.usage}")

# ---------------------------------------------------------------------------
# BONUS: What does this look like on the wire for Amazon Bedrock (Converse API)?
# We reuse common.llm's converter, so this is the exact request shape.
# No AWS call is made here - it is only printed.
# ---------------------------------------------------------------------------
fake_self = SimpleNamespace(model=config.BEDROCK_CHAT_MODEL, _to_converse=BedrockLLM._to_converse)
payload = BedrockLLM._request(fake_self, messages, "You are a helpful assistant.", [WEATHER_TOOL], None, 0.0, 512, None)
print("\n--- BONUS: Bedrock Converse request for the 2nd call (toolUse / toolResult blocks) ---")
print(json.dumps(payload, indent=2))
