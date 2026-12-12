"""03 - MCP + LangChain + LangGraph with langchain-mcp-adapters.

MultiServerMCPClient connects to one or MANY MCP servers and converts their
tools into normal LangChain tools. After that, LangGraph does not care that
the tools live in another process (or on another machine).

    client = MultiServerMCPClient({"shop": {"transport": "stdio", "command": ..., "args": [...]}})
    tools  = await client.get_tools()          # -> list[BaseTool]
    model.bind_tools(tools)  /  ToolNode(tools)  /  create_agent(model, tools)

MCP tools are ASYNC, so we use graph.ainvoke(...) (not invoke).
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncio

from langchain.agents import create_agent  # LangChain 1.x prebuilt agent (runs on LangGraph)
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from common.lc_models import get_chat_model
from common.llm import banner

banner("09-mcp / 03 MCP with LangChain + LangGraph")

SERVERS = {
    "shop": {  # you could add more servers here, e.g. "aws-docs": {...}, "github": {...}
        "transport": "stdio",
        "command": sys.executable,
        "args": [str(Path(__file__).parent / "server_tools.py")],
    }
}
SYSTEM = "You are a shop support assistant. Use tools; never invent order data."


def show(messages) -> None:
    for m in messages:
        if m.type == "ai" and m.tool_calls:
            print(f"  AI   -> {[(tc['name'], tc['args']) for tc in m.tool_calls]}")
        elif m.type == "tool":
            print(f"  TOOL <- {m.name}: {m.text}")
        elif m.type in ("human", "ai"):
            print(f"  {m.type.upper():<5}: {m.text}")


def build_graph(model, tools):
    """Same ReAct graph as 08-langgraph/03 - only the tools come from MCP."""
    model_with_tools = model.bind_tools(tools)

    async def agent(state: MessagesState) -> dict:
        return {"messages": [await model_with_tools.ainvoke([SystemMessage(SYSTEM)] + state["messages"])]}

    g = StateGraph(MessagesState)
    g.add_node("agent", agent)
    g.add_node("tools", ToolNode(tools))
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", tools_condition)
    g.add_edge("tools", "agent")
    return g.compile()


async def main() -> None:
    client = MultiServerMCPClient(SERVERS)
    model = get_chat_model()

    print("\n=== PART A: client.get_tools() -> LangGraph agent ===")
    tools = await client.get_tools()
    for t in tools:
        print(f"* {t.name}: {t.description[:70]}  args={list(t.args)}")
    graph = build_graph(model, tools)
    q = "What is the status of order ORD-5678?"
    result = await graph.ainvoke({"messages": [HumanMessage(q)]}, config={"recursion_limit": 10})
    show(result["messages"])
    # Note: with get_tools(), EACH tool call opens a new short MCP session
    # (for stdio = a new subprocess). Simple and safe, but slower.

    print("\n=== PART B: one long-lived session + prebuilt create_agent ===")
    # client.session() keeps ONE server process for many calls; closed automatically at the end.
    async with client.session("shop") as session:
        tools = await load_mcp_tools(session)
        agent = create_agent(model, tools=tools, system_prompt=SYSTEM)
        q = "Calculate shipping for 4 kg to London and also check order ORD-9999."
        result = await agent.ainvoke({"messages": [HumanMessage(q)]})
        show(result["messages"])

    print("\n=== PART C: MCP prompts and resources through the adapter ===")
    prompt_msgs = await client.get_prompt("shop", "support_reply",
                                          arguments={"customer_name": "Vikram", "issue": "wrong item"})
    print("  prompt  ->", prompt_msgs[0].text[:90], "...")
    blobs = await client.get_resources("shop", uris="policy://refund")
    print("  resource ->", blobs[0].as_string())
    print("\nAll MCP sessions closed.")


if __name__ == "__main__":
    asyncio.run(main())
