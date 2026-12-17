# Chapter 05 Advanced Guide: Function Calling, Tooling, and MCP

## Why This Chapter Matters
This chapter is where GenAI becomes useful in enterprise systems by integrating APIs, databases, and workflows.

## Advanced Tooling Concepts
- Tool schema design with strict typing.
- Deterministic post-processing of tool output.
- Tool selection policies.
- Tool call retries and timeout controls.

## MCP in Real Systems
MCP enables standardized tool/resource exposure.

Roles:
- MCP client: orchestrates model and tools.
- MCP server: exposes tools/resources.
- Transport: communication mechanism.

## Real-Time Project Usage
Project: IT support assistant.

Tools:
- get_ticket_status(ticket_id)
- create_ticket(summary, priority)
- search_knowledge(query)

Flow:
1. Model classifies intent.
2. Chooses tool.
3. Executes tool with validated arguments.
4. Returns grounded final response.

## Code Pattern
```python
def get_ticket_status(ticket_id: str) -> dict:
    return {"ticket_id": ticket_id, "status": "In Progress"}

print(get_ticket_status("INC-1024"))
```

## Failure Modes
- No permission boundaries for tool calls.
- Free-text tool outputs.
- Prompt injection through tool results.

## Interview Q&A
Q1: Why tool calling reduces hallucination?
A1: The model can fetch authoritative external data instead of inventing details.

Q2: What is MCP advantage over ad-hoc integrations?
A2: Standardized discovery and invocation of tools/resources across clients.

Q3: What should be logged for tool calls?
A3: Inputs, outputs, latency, failures, and user/session context.
