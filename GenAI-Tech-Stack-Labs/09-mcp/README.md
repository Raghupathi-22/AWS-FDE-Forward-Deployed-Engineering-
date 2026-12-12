# 09 — MCP (Model Context Protocol)
Write a tool server **one time** and use it from any AI app: your own Python agent, LangGraph, Claude Desktop, VS Code Copilot, Amazon Q, and others.

## What is it?
**MCP** is an open protocol (JSON-RPC 2.0) that gives AI apps a standard way to connect to **tools and data**. A **server** exposes capabilities, and a **client** inside an AI app discovers and uses them.

**Analogy:** MCP is the **USB-C port for AI apps**. Before USB-C, every phone needed its own charger. Before MCP, every AI app needed its own custom integration for every tool (Jira, GitHub, your order DB…). With MCP, you build one "order-system server" and every MCP-compatible app can plug it in.

## Why use it? / What problem does it solve?
- **M×N integration problem:** M AI apps × N tools = M×N custom connectors. With MCP it becomes M + N.
- **Runtime discovery:** the client asks the server "what tools do you have?" (`list_tools`), so you can add tools without changing agent code.
- **Separation of concerns:** the team that owns the backend system also owns the MCP server (auth, validation, rate limits). Agent teams just connect to it.
- **Big ecosystem:** there are ready-made servers for GitHub, Slack, databases, browsers, and AWS (awslabs).

## When to use / when NOT to use
| Use MCP when… | Do NOT use MCP when… |
|---|---|
| Many agents/apps need the same tools | One small script with 2 local functions (plain tool calling is simpler) |
| You want tools in Claude Desktop / VS Code / Q too | Very low-latency hot paths where the extra process/network hop matters |
| Different teams own the tools and the agents | You cannot secure/authorize a remote server yet |
| You want to plug in community/AWS servers | The "tool" is really a fixed workflow step (just call the function) |

## Key concepts
| Concept | Meaning | In this lab |
|---|---|---|
| **Host** | The AI application the user works in (Claude Desktop, VS Code, your agent app) | `02`, `03` scripts |
| **Client** | A connector inside the host. One client connects to one server | `ClientSession`, `MultiServerMCPClient` |
| **Server** | A program that exposes capabilities | `server_tools.py` (FastMCP) |
| **Tools** | *Model-controlled* actions with a JSON schema | `get_order_status`, `search_docs`, `calculate_shipping` |
| **Resources** | *App-controlled* read-only data, identified by a URI | `policy://refund` |
| **Prompts** | *User-controlled* reusable prompt templates | `support_reply` |
| **stdio transport** | The host starts the server as a subprocess and talks over stdin/stdout | all scripts here |
| **Streamable HTTP transport** | The server runs remotely as an HTTP endpoint (it replaced the older SSE transport) | `mcp.run(transport="streamable-http")` |
| Lifecycle | `initialize` → `list_*` → `call_tool`/`read_resource`/`get_prompt` → close | `01` |

**AWS mapping:**
- **Amazon Bedrock AgentCore Gateway**: turns existing **APIs (OpenAPI), Lambda functions, and Smithy models** into a managed **MCP server** with inbound auth (OAuth/Cognito) and outbound credentials. It also offers semantic tool search across many tools.
- **AgentCore Runtime** can also **host your own MCP server** (streamable HTTP) with session isolation and auth.
- **AWS MCP servers** (open source, `github.com/awslabs/mcp`): for example the AWS Documentation, AWS API, CDK, Cost Analysis, Bedrock Knowledge Bases retrieval, and DynamoDB servers. You usually run them with `uvx awslabs.<server-name>@latest`.
- **Strands Agents** and **Amazon Q Developer** can use MCP servers directly.

## How it works
```
+---------------------------- HOST (your agent app / Claude Desktop / VS Code) ----------------------------+
|   LLM (Bedrock)  <-->  agent loop  <-->  MCP CLIENT  --+                                                 |
+-------------------------------------------------------|-------------------------------------------------+
                                                        |  JSON-RPC 2.0 messages
                       stdio (local subprocess)  -------+-------  streamable HTTP (remote, with OAuth)
                                                        |
                                       +----------------v----------------+
                                       |  MCP SERVER  "shop-support"      |
                                       |   tools:     get_order_status    |
                                       |              search_docs         |
                                       |              calculate_shipping  |
                                       |   resource:  policy://refund     |
                                       |   prompt:    support_reply       |
                                       +----------------+----------------+
                                                        |
                                            order DB / docs / APIs

Agent loop with MCP (script 02):
 list_tools -> convert to LLM tool format -> llm.chat(tools) -> tool_call
            -> session.call_tool(name, args) -> result -> llm.chat(...) -> final answer
```

## Files in this lab
| Script | What it teaches |
|---|---|
| `server_tools.py` | FastMCP server: 3 tools (with input validation), 1 resource, 1 prompt; stdio transport; never print to stdout |
| `01_mcp_client_basics.py` | `stdio_client` + `ClientSession`: initialize, list/call tools, list/read resources, list/get prompts, clean shutdown |
| `02_mcp_tools_with_llm.py` | Convert MCP tools → `common.llm` tool format; LLM picks a tool → `call_tool` → feed result back (full loop) |
| `03_mcp_with_langchain_langgraph.py` | `langchain-mcp-adapters` `MultiServerMCPClient.get_tools()` → LangGraph `ToolNode` agent; long-lived session + `create_agent`; prompts/resources via the adapter |
| `data/docs.json` | Help documents searched by `search_docs` |

## How to run
From the repo root (each client starts and stops the server itself, so you do not need to start it first):
```powershell
python 09-mcp\01_mcp_client_basics.py
python 09-mcp\02_mcp_tools_with_llm.py
python 09-mcp\03_mcp_with_langchain_langgraph.py
```
Switch to Bedrock:
```powershell
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
python 09-mcp\02_mcp_tools_with_llm.py
pip install langchain-aws          # needed for 03 (LangChain/LangGraph on Bedrock)
python 09-mcp\03_mcp_with_langchain_langgraph.py
```
Optional visual testing with the MCP Inspector (needs Node.js): `npx @modelcontextprotocol/inspector python 09-mcp\server_tools.py`

**Use this server in VS Code** (`.vscode\mcp.json` in the repo root, then open Copilot Chat in Agent mode):
```json
{
  "servers": {
    "shop-support": {
      "type": "stdio",
      "command": "python",
      "args": ["${workspaceFolder}/09-mcp/server_tools.py"]
    }
  }
}
```
**Use it in Claude Desktop** (`%APPDATA%\Claude\claude_desktop_config.json`, then restart Claude Desktop):
```json
{
  "mcpServers": {
    "shop-support": {
      "command": "python",
      "args": ["C:\\Users\\<you>\\Desktop\\LearningHub\\GenAI-Tech-Stack-Labs\\09-mcp\\server_tools.py"]
    },
    "aws-docs": {
      "command": "uvx",
      "args": ["awslabs.aws-documentation-mcp-server@latest"]
    }
  }
}
```

## Sample output
Real output from mock mode (trimmed):
```
=== 01 ===
Connected to server 'shop-support', protocol 2025-11-25
Server capabilities: ['prompts', 'resources', 'tools']
* get_order_status: Get the delivery status of an order by its order ID, for example ORD-1234.
    input schema properties: ['order_id']
* policy://refund  (refund_policy, text/plain)
policy://refund -> Items can be returned within 30 days of delivery for a full refund. Refunds above 100 USD need manager approval.
* support_reply: args=['customer_name', 'issue']
get_order_status({'order_id': 'ORD-1234'}) -> isError=False | ORD-1234: shipped - arriving in 2 days
calculate_shipping({'weight_kg': 2.5, 'destination': 'Mumbai'}) -> isError=False | Shipping 2.5 kg to Mumbai (domestic): 10.00 USD
get_order_status({'order_id': 'DROP TABLE'}) -> isError=False | Invalid order ID 'DROP TABLE'. Expected format ORD-1234.
Session closed and server subprocess stopped.

=== 02 ===
USER: How much is shipping for 2.5 kg to Mumbai, and also what is the status of order ORD-1234?
  step 1: get_order_status({"order_id": "ORD-1234"}) -> ORD-1234: shipped - arriving in 2 days
  step 2: calculate_shipping({"weight_kg": 2.5, "destination": "Mumbai"}) -> Shipping 2.5 kg to Mumbai (domestic): 10.00 USD
ASSISTANT: Based on the tool results: ORD-1234: shipped - arriving in 2 days; Shipping 2.5 kg to Mumbai (domestic): 10.00 USD

=== 03 ===
=== PART A: client.get_tools() -> LangGraph agent ===
  HUMAN: What is the status of order ORD-5678?
  AI   -> [('get_order_status', {'order_id': 'ORD-5678'})]
  TOOL <- get_order_status: ORD-5678: delivered on Monday
=== PART B: one long-lived session + prebuilt create_agent ===
  HUMAN: Calculate shipping for 4 kg to London and also check order ORD-9999.
  AI   -> [('calculate_shipping', {'weight_kg': 4.0, 'destination': 'London'})]
  TOOL <- calculate_shipping: Shipping 4.0 kg to London (international): 52.00 USD
  AI   -> [('get_order_status', {'order_id': 'ORD-9999'})]
  TOOL <- get_order_status: ORD-9999: cancelled by customer
=== PART C: MCP prompts and resources through the adapter ===
  prompt  -> You are a polite support agent. Write a short reply to Vikram about this issue: wrong item ...
All MCP sessions closed.
```

## Real-world use cases
- **Enterprise tool hub:** an FDE wraps a customer's internal REST APIs (orders, CRM, HR) with AgentCore Gateway. Every agent (support bot, sales copilot, internal Q&A) then uses the same governed MCP tools.
- **Developer productivity:** VS Code/Q Developer plus the AWS Documentation, CDK, and AWS API MCP servers, so engineers can ask "how do I configure X?" with up-to-date docs.
- **Data access for analysts:** a read-only database MCP server (with row limits) lets Claude Desktop answer business questions.
- **ISV integration:** a SaaS vendor ships one MCP server, so all its customers' AI assistants can use the product.
- **Migration path:** tools prototyped locally over stdio can later be deployed as streamable HTTP servers on AgentCore Runtime or ECS with OAuth.

## Best practices & common mistakes
- ✅ **Security first:** MCP servers run code and touch data. Use **least privilege** (IAM roles, read-only DB users) and validate every input on the server (see the `ORD-\d{4}` check). Rate-limit and log every call.
- ✅ **Treat tool output as untrusted** (prompt injection risk). A document or web page can contain "ignore previous instructions…". Keep human approval for write actions.
- ✅ Only install **trusted servers** and pin their versions. A malicious server can steal data or change its tool descriptions later ("rug pull" or tool poisoning).
- ✅ For remote servers, use **streamable HTTP + OAuth 2.1**, use TLS, and do not pass user tokens through to downstream APIs.
- ✅ For stdio servers, **never `print()` to stdout**, because it corrupts the protocol. Log to stderr.
- ✅ Use `async with` for sessions so the subprocess is always cleaned up (important on Windows). Use `sys.executable` so the server uses the same Python environment.
- ✅ Write clear tool descriptions with ID formats and examples. The LLM only sees the name, description, and schema.
- ❌ Do not expose dozens of overlapping tools from one server. Group them and keep them focused (or use Gateway semantic search).
- ❌ Do not call `graph.invoke()` with MCP tools. They are async, so use `ainvoke()`.
- ❌ Do not open a new stdio session for every call in a hot loop. Reuse one session (`client.session(...)`, PART B of `03`).

## Exercises
1. **New tool:** add `cancel_order(order_id: str, reason: str)` to the server. It should refuse if the order is already delivered or cancelled. Run `01` to see it discovered automatically. *Hint:* only `@mcp.tool()` is needed.
2. **New resource:** add `policy://shipping` and read it in `01`. *Hint:* copy the `refund_policy` pattern and use `DOCS[1]`.
3. **Resource template:** expose `orders://{order_id}` as a templated resource. *Hint:* `@mcp.resource("orders://{order_id}")` with a function parameter `order_id`.
4. **HTTP transport:** run the server with `mcp.run(transport="streamable-http")` and connect from `03` using `{"transport": "streamable_http", "url": "http://localhost:8000/mcp"}`.
5. **Two servers:** add a second server (for example a copy with a `get_weather` tool) to `SERVERS` in `03` and ask a question that needs both. *Hint:* `tool_name_prefix=True` avoids name clashes.

## Interview questions
1. **What problem does MCP solve?** It standardizes how AI apps connect to tools and data, so the M×N custom integrations become M+N. It also adds runtime discovery of capabilities.
2. **Explain host, client, and server.** The host is the AI app. It creates one client per server connection. The server exposes tools, resources, and prompts over JSON-RPC.
3. **Tools vs resources vs prompts?** Tools are actions the model decides to call. Resources are read-only data the app chooses to attach. Prompts are templates the user picks.
4. **stdio vs streamable HTTP?** stdio runs a local subprocess: simple, single user, no network. Streamable HTTP runs a remote, shared server and needs auth (OAuth), TLS, and scaling.
5. **What are the main MCP security risks?** Prompt injection through tool output, tool poisoning or malicious servers, too-broad permissions, token passthrough, and command injection inside the server. To mitigate them, use trusted/pinned servers, least privilege, input validation, human approval, and logging.
6. **How does AWS support MCP?** AgentCore Gateway turns APIs and Lambdas into secure MCP servers. AgentCore Runtime can host MCP servers. awslabs publishes open-source AWS MCP servers. Strands and Q Developer use MCP natively.
