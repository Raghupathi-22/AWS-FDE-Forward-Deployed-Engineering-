"""02 - An agent loop from scratch (ReAct style: think -> act -> observe).

An "agent" is just a LOOP around tool calling:
    while not done and steps < max_steps:
        ask model (with tools)          # THINK
        if it wants tools -> run them   # ACT
        add results to history          # OBSERVE
        else -> final answer, stop
Frameworks (LangGraph, Strands, Bedrock Agents) all do this same loop for you.
Here we write it by hand so you understand every step.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import inspect
import json
import typing

from common.llm import banner, get_llm

banner("07-agents / 02 Agent loop from scratch")


# ---------------------------------------------------------------------------
# 1) Plain Python functions = our tools. Type hints + docstring are enough;
#    we build the JSON schema automatically (like Strands @tool or LangChain @tool).
# ---------------------------------------------------------------------------
def get_weather(city: str) -> str:
    """Get the current weather for a city."""
    data = {"tokyo": "22C and sunny", "delhi": "35C and hazy", "paris": "18C and cloudy"}
    if city.lower() not in data:
        raise ValueError(f"unknown city '{city}'")  # tools DO fail in real life
    return f"{city}: {data[city.lower()]}"


def calculate(expression: str) -> str:
    """Calculate a math expression such as 25 * 4 + 10."""
    allowed = set("0123456789+-*/(). %")
    if not set(expression) <= allowed:  # never eval() untrusted text without a check
        raise ValueError("expression has forbidden characters")
    return str(eval(expression, {"__builtins__": {}}))


PY_TO_JSON = {str: "string", int: "integer", float: "number", bool: "boolean", list: "array", dict: "object"}


def build_registry(*funcs) -> dict:
    """Turn Python functions into {name: {"fn": f, "spec": tool_schema}} using inspect."""
    registry = {}
    for fn in funcs:
        hints = typing.get_type_hints(fn)
        props, required = {}, []
        for name, param in inspect.signature(fn).parameters.items():
            props[name] = {"type": PY_TO_JSON.get(hints.get(name, str), "string")}
            if param.default is inspect.Parameter.empty:
                required.append(name)
        spec = {
            "name": fn.__name__,
            "description": (inspect.getdoc(fn) or "").split("\n")[0],
            "parameters": {"type": "object", "properties": props, "required": required},
        }
        registry[fn.__name__] = {"fn": fn, "spec": spec}
    return registry


TOOLS = build_registry(get_weather, calculate)
print("\n--- Tool registry built from Python functions ---")
for item in TOOLS.values():
    print(json.dumps(item["spec"]))


# ---------------------------------------------------------------------------
# 2) The loop. Note the three safety features:
#    - max_steps  : stops endless loops (and endless bills)
#    - try/except : a failing tool becomes an ERROR observation, not a crash.
#                   The model can then retry, use another tool or explain.
#    - unknown tool name check
# ---------------------------------------------------------------------------
SYSTEM = ("You are a helpful agent. Use tools when needed. Think step by step. "
          "If a tool returns an ERROR, explain the problem to the user instead of guessing.")


def run_agent(question: str, max_steps: int = 5) -> str:
    llm = get_llm()
    messages = [{"role": "user", "content": question}]
    specs = [t["spec"] for t in TOOLS.values()]
    total_in = total_out = 0
    print(f"\nUSER: {question}")
    for step in range(1, max_steps + 1):
        resp = llm.chat(messages, system=SYSTEM, tools=specs)
        total_in += resp.input_tokens
        total_out += resp.output_tokens
        if not resp.tool_calls:
            print(f"  [step {step}] ANSWER: model needs no more tools | tokens in/out: {total_in}/{total_out}")
            return resp.text  # final answer -> stop the loop
        # THINK: real models often write their reasoning text before the tool call
        print(f"  [step {step}] THINK : {resp.text or '(no visible text, model chose an action)'}")
        messages.append({"role": "assistant", "content": resp.text, "tool_calls": resp.tool_calls})
        for call in resp.tool_calls:
            print(f"  [step {step}] ACT   : {call['name']}({call['args']})")
            tool = TOOLS.get(call["name"])
            try:
                if tool is None:
                    raise KeyError(f"no tool named {call['name']}")
                observation = tool["fn"](**call["args"])
            except Exception as exc:  # noqa: BLE001 - we want ANY tool error to go back to the model
                observation = f"ERROR: {type(exc).__name__}: {exc}"
            print(f"  [step {step}] OBSERVE: {observation}")
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": observation})
    print(f"  tokens in/out: {total_in}/{total_out}")
    return f"Stopped: reached max_steps={max_steps} without a final answer."


print("\n=== Demo 1: multi-step question (two tools) ===")
print("FINAL:", run_agent("What is the weather in Tokyo and also calculate 25 * 4 + 10"))

print("\n=== Demo 2: a tool fails -> error is observed, agent does not crash ===")
print("FINAL:", run_agent("What is the weather in Atlantis?"))

print("\n=== Demo 3: max_steps guard (only 1 step allowed) ===")
print("FINAL:", run_agent("What is the weather in Delhi and also calculate 7 * 6", max_steps=1))
