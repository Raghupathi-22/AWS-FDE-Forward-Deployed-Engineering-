"""01 - MCP client basics: launch a server, discover and use its capabilities.

Steps (this is what Claude Desktop / VS Code do behind the scenes):
  1. start the server as a subprocess (stdio transport)
  2. initialize  -> handshake: protocol version + capabilities
  3. list_tools / list_resources / list_prompts  -> discovery
  4. call_tool / read_resource / get_prompt      -> use them
The `async with` blocks guarantee the subprocess is closed at the end,
even if an error happens (important on Windows - no orphan python.exe).
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from common.llm import banner

banner("09-mcp / 01 MCP client basics")

SERVER = StdioServerParameters(
    command=sys.executable,  # the SAME python that runs this script -> same installed packages
    args=[str(Path(__file__).parent / "server_tools.py")],
)


async def main() -> None:
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            print("\n--- 1) initialize (handshake) ---")
            init = await session.initialize()
            print(f"Connected to server '{init.serverInfo.name}', protocol {init.protocolVersion}")
            print("Server capabilities:", [k for k, v in init.capabilities.model_dump().items() if v])

            print("\n--- 2) list_tools ---")
            tools = (await session.list_tools()).tools
            for t in tools:
                print(f"* {t.name}: {t.description}")
                print(f"    input schema properties: {list(t.inputSchema.get('properties', {}))}")

            print("\n--- 3) list_resources + read_resource ---")
            for r in (await session.list_resources()).resources:
                print(f"* {r.uri}  ({r.name}, {r.mimeType})")
            policy = await session.read_resource("policy://refund")
            print("policy://refund ->", policy.contents[0].text)

            print("\n--- 4) list_prompts + get_prompt ---")
            for p in (await session.list_prompts()).prompts:
                print(f"* {p.name}: args={[a.name for a in p.arguments or []]}")
            prompt = await session.get_prompt("support_reply", {"customer_name": "Anita", "issue": "late parcel"})
            print("rendered prompt ->", prompt.messages[0].content.text)

            print("\n--- 5) call_tool ---")
            calls = [
                ("get_order_status", {"order_id": "ORD-1234"}),
                ("calculate_shipping", {"weight_kg": 2.5, "destination": "Mumbai"}),
                ("search_docs", {"query": "refund approval"}),
                ("get_order_status", {"order_id": "DROP TABLE"}),  # bad input -> server validates
            ]
            for name, args in calls:
                result = await session.call_tool(name, args)
                text = result.content[0].text if result.content else ""
                print(f"{name}({args}) -> isError={result.isError} | {text}")
    print("\nSession closed and server subprocess stopped.")


if __name__ == "__main__":
    asyncio.run(main())
