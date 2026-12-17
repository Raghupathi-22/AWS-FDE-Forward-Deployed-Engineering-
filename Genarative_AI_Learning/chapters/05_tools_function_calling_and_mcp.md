# 05. Tool Use, Function Calling, and MCP

This chapter explains how LLMs interact with real systems. Tool use is what turns a language model into a useful application layer. MCP makes that tool layer portable and standardized.

## What You Must Understand
- Why tool use is necessary for real-time and business-logic-based tasks.
- How function calling works and how to design schemas.
- What MCP servers, clients, and resources are.
- How tool calls fit into production workflows safely.

## 5.1 Why Tool Use Matters
An LLM is strong at language, but it is not:
- a database
- a calculator
- a search engine
- a ticketing system
- a workflow engine

Tool use adds:
- fresh data access
- deterministic computation
- external actions
- better grounding
- traceable behavior

## 5.2 Function Calling Basics
Function calling lets the model choose a structured action instead of hallucinating an answer.

Good tool design rules:
- one tool should do one job
- tool input should be explicit and validated
- outputs should be structured
- failure modes should be predictable

Examples of useful tools:
- search_documents(query)
- get_order_status(order_id)
- calculate_tax(amount, rate)
- create_ticket(title, priority, description)

## 5.3 When to Use a Tool
Use a tool if the answer depends on:
- current or private data
- calculations
- an action in another system
- a controlled business rule

Do not use a tool if the model can answer safely and directly from context.

## 5.4 MCP Architecture
MCP typically has:
- Client: the app or IDE using the model
- Server: the provider of tools, prompts, and resources
- Transport: the protocol channel
- Resources: files, database records, documents, or API data

Why MCP is useful:
- standardized integrations
- reusable tool servers
- cleaner separation of concerns
- easier enterprise governance

## 5.5 MCP Flow
Typical flow:
1. Client asks the server what it offers.
2. Server exposes tools and resources.
3. Client sends a structured tool request.
4. Server executes the action.
5. Client uses the result in generation.

This is especially useful for IDE assistants, enterprise copilots, and internal knowledge systems.

## 5.6 Production Pattern
Most real systems use this sequence:
1. User sends request.
2. LLM classifies whether a tool is needed.
3. Tool runs with validation.
4. Output is optionally checked or normalized.
5. Final answer is generated.
6. Logs capture inputs, outputs, and timing.

## Worked Example
Simple calculator tool.

```python
def calculate_tax(amount, rate):
    return amount * rate

print(calculate_tax(1000, 0.18))
```

Real flow:
1. User asks for a tax estimate.
2. LLM decides calculation is needed.
3. Tool returns tax.
4. LLM explains the result in natural language.

## 5.7 How to Use in Real Projects
Use tool calling for:
- customer support status checks
- warehouse or inventory lookup
- CRM updates
- calendar scheduling
- enterprise search
- document creation or note-taking

For example, an HR assistant may use:
- a policy retrieval tool
- a leave balance tool
- a ticket creation tool

## 5.8 Hands-On Lab
Design a tiny MCP-style server with these tools:
- search_notes(query)
- add_note(title, body)

For each tool define:
- name
- input schema
- output schema
- validation rules
- permissions
- failure behavior

## 5.9 Safety and Reliability
Tool use must include:
- permission checks
- input validation
- output sanitization
- logging
- human approval for risky actions

Never let the model directly trigger sensitive actions without controls.

## 5.10 Common Pitfalls
- Writing business logic only in prompts.
- Returning unstructured tool output.
- Not handling tool failures.
- Letting the model call unsafe actions freely.

## 5.11 Interview Questions and Answers
Q1. Why is tool use important in GenAI?
A1. Because models alone cannot reliably access fresh data, perform calculations, or safely take actions in external systems.

Q2. What is MCP?
A2. MCP is a standard that lets clients discover and use tools, prompts, and resources exposed by a server in a structured way.

Q3. What should a good tool schema include?
A3. Clear inputs, clear outputs, validation rules, and error behavior.

## 5.12 Chapter Summary
Tool use turns GenAI from a text generator into a system component. MCP makes those tool integrations reusable, governable, and easier to scale across applications.
