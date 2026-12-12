"""MCP SERVER: "shop-support" - exposes tools, a resource and a prompt over stdio.

You normally do NOT run this file yourself. An MCP *client* (01/02/03 scripts,
Claude Desktop, VS Code, Amazon Q...) starts it as a subprocess and talks to it
with JSON-RPC messages over stdin/stdout.

IMPORTANT for stdio servers: NEVER print() to stdout - stdout is the protocol
channel and any extra text corrupts it. Log to stderr instead (logging does that).

Manual test:  python 09-mcp\\server_tools.py   (it waits silently for JSON-RPC; Ctrl+C to stop)
Dev UI:       npx @modelcontextprotocol/inspector python 09-mcp\\server_tools.py
"""
import json
import logging
import re
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

logging.basicConfig(stream=sys.stderr, level=logging.WARNING, format="[server] %(message)s")
DOCS = json.loads((Path(__file__).parent / "data" / "docs.json").read_text(encoding="utf-8-sig"))
ORDERS = {
    "ORD-1234": "shipped - arriving in 2 days",
    "ORD-5678": "delivered on Monday",
    "ORD-9999": "cancelled by customer",
}

mcp = FastMCP("shop-support")


# ---------------------------------------------------------------- TOOLS (model-controlled actions)
# FastMCP reads the type hints + docstring and builds the JSON schema for you.
@mcp.tool()
def get_order_status(order_id: str) -> str:
    """Get the delivery status of an order by its order ID, for example ORD-1234."""
    order_id = order_id.strip().upper()
    if not re.fullmatch(r"ORD-\d{4}", order_id):  # validate input: servers must not trust the model
        return f"Invalid order ID '{order_id}'. Expected format ORD-1234."
    return f"{order_id}: {ORDERS.get(order_id, 'not found')}"


@mcp.tool()
def search_docs(query: str, top_k: int = 1) -> str:
    """Search help documents by keywords for policy questions (refunds, warranty, account security)."""
    q = set(re.findall(r"[a-z]+", query.lower()))
    scored = sorted(DOCS, key=lambda d: len(q & set(re.findall(r"[a-z]+", d["text"].lower()))), reverse=True)
    return "\n".join(f"[{d['id']}] {d['title']}: {d['text']}" for d in scored[: max(1, min(top_k, 3))])


@mcp.tool()
def calculate_shipping(weight_kg: float, destination: str) -> str:
    """Calculate the shipping cost in USD for a parcel weight in kg to a destination city or country."""
    if weight_kg <= 0 or weight_kg > 50:
        return "Weight must be between 0 and 50 kg."
    domestic = destination.strip().lower() in {"mumbai", "delhi", "hyderabad", "bengaluru", "chennai", "india"}
    base, per_kg = (5, 2) if domestic else (20, 8)
    cost = base + per_kg * weight_kg
    return f"Shipping {weight_kg} kg to {destination} ({'domestic' if domestic else 'international'}): {cost:.2f} USD"


# ---------------------------------------------------------------- RESOURCE (app-controlled read-only data)
@mcp.resource("policy://refund", name="refund_policy", description="The official refund policy text", mime_type="text/plain")
def refund_policy() -> str:
    return DOCS[0]["text"]


# ---------------------------------------------------------------- PROMPT (user-controlled template)
@mcp.prompt(name="support_reply", description="Template for a polite support reply")
def support_reply(customer_name: str, issue: str) -> str:
    return (f"You are a polite support agent. Write a short reply to {customer_name} about this issue: {issue}. "
            "Use tools to check facts. Do not invent order data.")


if __name__ == "__main__":
    mcp.run(transport="stdio")  # for remote servers use transport="streamable-http"
