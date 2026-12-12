"""03 - A tool-calling (ReAct) agent in LangGraph, two ways.

PART A - build it by hand (best for learning and for custom control):
    START -> agent --(tool_calls?)--> tools --> agent ... --(no tool_calls)--> END
    * agent node : model.bind_tools(tools).invoke(messages)
    * ToolNode   : runs every tool call in the last AIMessage, returns ToolMessages
    * tools_condition : routes to "tools" if the AIMessage has tool_calls, else END
PART B - the one-line prebuilt agent. In LangChain 1.x the recommended API is
    langchain.agents.create_agent (it builds a LangGraph graph like Part A).
    langgraph.prebuilt.create_react_agent still exists but is deprecated.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import warnings

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from common.lc_models import get_chat_model
from common.llm import banner

banner("08-langgraph / 03 ReAct agent with tools")


# @tool turns a typed, documented function into a tool. The docstring IS the description.
@tool
def get_weather(city: str) -> str:
    """Get the current weather for a city."""
    return {"paris": "18C cloudy", "bengaluru": "26C light rain"}.get(city.lower(), f"no data for {city}")


@tool
def calculate(expression: str) -> str:
    """Calculate a math expression like 12 * 7."""
    if not set(expression) <= set("0123456789+-*/(). "):
        return "ERROR: invalid characters"
    return str(eval(expression, {"__builtins__": {}}))


TOOLS = [get_weather, calculate]
SYSTEM = "You are a helpful assistant. Use tools for weather and math."
model = get_chat_model()


def print_messages(messages) -> None:
    for m in messages:
        if m.type == "ai" and m.tool_calls:
            print(f"  AI   -> tool calls: {[(tc['name'], tc['args']) for tc in m.tool_calls]}")
        elif m.type == "tool":
            print(f"  TOOL <- {m.name}: {m.content}")
        elif m.type in ("ai", "human"):
            print(f"  {m.type.upper():<5}: {m.text}")


# ============================================================ PART A: manual graph
print("\n=== PART A: StateGraph + ToolNode + tools_condition ===")
model_with_tools = model.bind_tools(TOOLS)


def agent(state: MessagesState) -> dict:
    # MessagesState has one key "messages" with an add_messages reducer (appends).
    response = model_with_tools.invoke([SystemMessage(SYSTEM)] + state["messages"])
    return {"messages": [response]}


builder = StateGraph(MessagesState)
builder.add_node("agent", agent)
builder.add_node("tools", ToolNode(TOOLS))
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)  # -> "tools" or END
builder.add_edge("tools", "agent")  # after tools, think again (the loop!)
graph = builder.compile()
print(graph.get_graph().draw_mermaid())

question = "What is the weather in Paris and also calculate 12 * 7?"
# recursion_limit = max graph steps: the LangGraph version of max_steps.
result = graph.invoke({"messages": [HumanMessage(question)]}, config={"recursion_limit": 10})
print_messages(result["messages"])

# ============================================================ PART B: prebuilt agent
print("\n=== PART B: prebuilt agent (one line) ===")
try:
    from langchain.agents import create_agent  # LangChain 1.x

    prebuilt = create_agent(model, tools=TOOLS, system_prompt=SYSTEM)
    print("Using langchain.agents.create_agent")
except ImportError:  # older installs
    from langgraph.prebuilt import create_react_agent

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        prebuilt = create_react_agent(model, TOOLS, prompt=SYSTEM)
    print("Using langgraph.prebuilt.create_react_agent")

result = prebuilt.invoke({"messages": [HumanMessage("What is the weather in Bengaluru?")]})
print_messages(result["messages"])
print("Graph nodes of the prebuilt agent:", list(prebuilt.get_graph().nodes))
