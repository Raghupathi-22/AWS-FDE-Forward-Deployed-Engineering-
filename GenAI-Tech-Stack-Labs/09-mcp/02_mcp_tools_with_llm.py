"""02 - MCP tools + an LLM: the full agent loop.

MCP gives us tools at RUNTIME (discovered, not hard-coded). We:
  1. list_tools() from the MCP server
  2. convert each MCP tool -> common.llm tool format {name, description, parameters}
     (MCP's inputSchema is already JSON Schema, so this is almost 1:1;
      Bedrock Converse wants the same thing inside toolSpec.inputSchema.json)
  3. let the LLM choose a tool, execute it with session.call_tool(), feed the
     result back, repeat until the LLM gives a final answer.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncio
import json

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from common.llm import banner, get_llm

banner("09-mcp / 02 MCP tools with an LLM")

SERVER = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).parent / "server_tools.py")])
SYSTEM = "You are a shop support assistant. Use the available tools to answer. Never invent order data."
QUESTIONS = [
    "How much is shipping for 2.5 kg to Mumbai, and also what is the status of order ORD-1234?",
    "What does the refund policy say about manager approval?",
]


def mcp_tool_to_llm_tool(tool) -> dict:
    """MCP Tool object -> provider-neutral tool dict used by common.llm."""
    return {"name": tool.name, "description": tool.description or "", "parameters": tool.inputSchema}


async def ask(session: ClientSession, llm, tools: list[dict], question: str, max_steps: int = 5) -> str:
    messages = [{"role": "user", "content": question}]
    for step in range(1, max_steps + 1):
        resp = llm.chat(messages, system=SYSTEM, tools=tools)
        if not resp.tool_calls:
            return resp.text
        messages.append({"role": "assistant", "content": resp.text, "tool_calls": resp.tool_calls})
        for call in resp.tool_calls:
            # The LLM only PROPOSES the call; the MCP client executes it on the server.
            result = await session.call_tool(call["name"], call["args"])
            text = "\n".join(c.text for c in result.content if getattr(c, "type", "") == "text")
            if result.isError:
                text = f"ERROR from tool: {text}"
            print(f"  step {step}: {call['name']}({json.dumps(call['args'])}) -> {text}")
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": text})
    return "Stopped: too many steps."


async def main() -> None:
    llm = get_llm()
    async with stdio_client(SERVER) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        mcp_tools = (await session.list_tools()).tools
        tools = [mcp_tool_to_llm_tool(t) for t in mcp_tools]
        print("\nTools discovered from MCP and converted for the LLM:")
        for t in tools:
            print(" ", json.dumps(t)[:150], "...")

        for q in QUESTIONS:
            print(f"\nUSER: {q}")
            answer = await ask(session, llm, tools, q)
            print(f"ASSISTANT: {answer}")
    print("\nDone - MCP server subprocess closed.")


if __name__ == "__main__":
    asyncio.run(main())
