# 07 — AI Agents (framework-free)
Build tool-calling agents from scratch with plain Python, so you understand exactly what Bedrock Agents, Strands, and LangGraph do for you behind the scenes.

## What is it?
An **AI agent** is an LLM working in a **loop**. In each step it decides on an action (call a tool), looks at the result, and decides again. It stops when the goal is done.

**Analogy:** a new support executive with a phone and a manual. The executive (LLM) cannot open the warehouse system, but can *ask* a colleague (your code) to look up an order. After getting the answer, the executive decides what to do next. Your code is the colleague who actually does the work, and your code also controls what the executive is allowed to do.

```
plain LLM     : question -> answer                      (knows only its training data)
tool calling  : question -> "call get_weather(Paris)" -> your code runs it -> answer
agent         : the tool calling above, repeated in a loop until the task is done
```

## Why use it? / What problem does it solve?
- LLMs cannot see **live data** (order status, stock, weather) or take **actions** (refunds, tickets). Tools give them both.
- Real requests have many steps ("check status **and** refund **and** email"). An agent can plan and chain the tools by itself.
- You write each tool **one time**, and the model decides when to use it. You do not need a big if/else tree for every possible request.

## When to use / when NOT to use
| Use an agent when… | Do NOT use an agent when… |
|---|---|
| The steps depend on what tools return | The steps are always the same → write a **workflow** (see `05`) |
| Requests are open-ended (support, research, ops) | You need hard latency/cost limits per request |
| Many tools exist and the model must pick | One LLM call + a prompt already solves it |
| Some variation in the path is OK | Every action must be 100% deterministic for audit |

## Key concepts
| Concept | Meaning | AWS mapping |
|---|---|---|
| Tool / function schema | name + description + JSON Schema of the args | Bedrock Converse `toolConfig.tools[].toolSpec` |
| Tool call | Model output asking for a tool with arguments | Converse `toolUse` block, `stopReason="tool_use"` |
| Tool result | Your code's output, sent back with the same id | Converse `toolResult` block (in a `user` message) |
| ReAct loop | Think → Act → Observe, repeat | Bedrock Agents orchestration, Strands agent loop |
| `max_steps` | Guard against infinite loops / runaway cost | Agents "max iterations"; LangGraph `recursion_limit` |
| Short-term memory | Messages of the current conversation | AgentCore Memory (short-term events) |
| Long-term memory | Facts kept across sessions (profile, preferences) | AgentCore Memory (long-term strategies), DynamoDB |
| Human-in-the-loop | A person approves risky actions | Bedrock Agents "return of control", Step Functions task token |
| Guardrails | Filters on input/output | Amazon Bedrock Guardrails |

**AWS agent options (concept level):**
- **Amazon Bedrock Agents**: fully managed. You configure instructions, **action groups** (Lambda functions + OpenAPI/function schema) and Knowledge Bases in the console or API, and AWS runs the ReAct loop for you. Low code, but less control.
- **Strands Agents SDK** (open source, from AWS): a Python SDK where you write `Agent(model=..., tools=[...])` and add tools with the `@tool` decorator. It uses Bedrock by default, is model-driven, and supports MCP tools. Its tool registry works like the one in `02`.
- **Amazon Bedrock AgentCore**: the platform for running *any* agent framework (Strands, LangGraph, CrewAI, your own loop) in production. It includes **Runtime** (serverless hosting with session isolation), **Memory**, **Gateway** (turns APIs/Lambdas into MCP tools), **Identity** (OAuth and credentials), **Observability** (traces), and built-in tools such as Code Interpreter and Browser.

## How it works
```
                 +--------------------------------------------+
 user question ->|  messages = [user]                         |
                 |  loop step = 1..max_steps:                 |
                 |    resp = llm.chat(messages, tools)  THINK |
                 |    if no tool_calls: return resp.text      |
                 |    for call in resp.tool_calls:      ACT   |
                 |        try:   result = TOOLS[name](**args) |
                 |        except: result = "ERROR: ..."       |
                 |        messages += tool result   OBSERVE   |
                 +--------------------------------------------+
                        |                    ^
                        v                    |
                 your Python tools  (APIs, DBs, policy checks, human approval)
```

## Files in this lab
| Script | What it teaches |
|---|---|
| `01_tool_calling_basics.py` | JSON-schema tool, one full round trip (tool call → run → result → answer), exact Bedrock Converse payload |
| `02_agent_loop_from_scratch.py` | ReAct loop with `max_steps`, tool registry auto-built from Python functions (`inspect` + docstrings), tool errors fed back, trace printing |
| `03_customer_support_agent.py` | Realistic agent: order status, refund with **policy limit + human approval**, FAQ search (vector store), escalation; 5 scripted customers |
| `04_agent_memory.py` | Short-term memory (sliding window + running summary) and long-term memory (`data/user_profiles.json`) injected into the system prompt |
| `05_workflow_vs_agent.py` | Same refund task as a deterministic workflow vs an autonomous agent; compares LLM calls, tokens, and cost |
| `data/faq.json` | FAQ articles used by `03` |
| `data/user_profiles.json` | Created by `04` (long-term memory store) |

## How to run
From the repo root (`GenAI-Tech-Stack-Labs`):
```powershell
python 07-agents\01_tool_calling_basics.py
python 07-agents\02_agent_loop_from_scratch.py
python 07-agents\03_customer_support_agent.py
python 07-agents\04_agent_memory.py
python 07-agents\05_workflow_vs_agent.py
```
Switch to real models on Amazon Bedrock:
```powershell
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
python 07-agents\03_customer_support_agent.py
```
(These scripts use only `common.llm`, so they do not need `langchain-aws`. The LangChain/LangGraph labs on Bedrock need `pip install langchain-aws`.)

## Sample output
Real output from mock mode (trimmed):
```
=== 01 ===
--- STEP 2: Model response ---
stop_reason: tool_use | tool_calls: [{'id': 'call_7681f455', 'name': 'get_weather', 'args': {'city': 'Paris', 'unit': 'celsius'}}]
--- STEP 3: We execute the tool ---
get_weather({'city': 'Paris', 'unit': 'celsius'}) -> 'Paris: 18 degrees celsius, partly cloudy'
--- STEP 4: Model writes the final answer using the tool result ---
Assistant: Based on the tool results: Paris: 18 degrees celsius, partly cloudy

=== 02 ===
USER: What is the weather in Tokyo and also calculate 25 * 4 + 10
  [step 1] ACT   : calculate({'expression': '25 * 4 + 10'})
  [step 1] OBSERVE: 110
  [step 2] ACT   : get_weather({'city': 'Tokyo'})
  [step 2] OBSERVE: Tokyo: 22C and sunny
  [step 3] ANSWER: model needs no more tools | tokens in/out: 162/33
FINAL: Based on the tool results: 110; Tokyo: 22C and sunny
USER: What is the weather in Atlantis?
  [step 1] OBSERVE: ERROR: ValueError: unknown city 'Atlantis'
FINAL: Stopped: reached max_steps=1 without a final answer.      <- demo 3

=== 03 ===
  CUSTOMER: I need a refund of 250 for order ORD-1003 because it is the wrong size.
    tool -> process_refund({'order_id': 'ORD-1003', 'amount': 250.0, 'reason': '...'})
      >> HUMAN APPROVAL needed: refund 250.0 for ORD-1003 -> manager says APPROVE
    result <- Refund of 250.0 for ORD-1003 approved and issued (...)
  CUSTOMER: What is your return policy for opened electronics?
    tool -> search_faq({'query': 'What is your return policy for opened electronics?'})
    result <- [FAQ-1] Return policy: ... Opened electronics can be returned within 15 days with a 10 percent restocking fee.
#  tools used                                    tokens
1  get_order_status                                 223
2  process_refund                                   260
3  process_refund                                   267
4  search_faq                                       285
5  escalate_to_human                                256

=== 04 ===
  USER : Thanks. Is it still late?
    (raw messages in window: 6, summary notes: 1)
  AGENT: Earlier in this chat: User said: My order ORD-7788 is late.
=== SESSION 2 (Friday) - new agent object, short-term memory is EMPTY ===
<context>
User fact: Please remember: my name is Ravi Kumar and I only eat vegetarian food.
</context>
  USER : Please suggest dinner food for me.
  AGENT: User fact: Please remember: my name is Ravi Kumar and I only eat vegetarian food.

=== 05 ===
design     LLM calls  in tok out tok   est. cost (Nova Lite)
workflow           2     132      20              $0.0000127
agent              4     233      67              $0.0000301
At 1 million emails/month: workflow ~$12.72 vs agent ~$30.06 (Nova Lite prices)
```
With the mock, final answers look like "Based on the tool results: …". A real model (Nova or Claude on Bedrock) writes a natural reply, such as "Hi Ravi! Since you are vegetarian, how about paneer tikka?"

## Real-world use cases
- **E-commerce/telecom support** (like `03`): check orders, issue refunds within policy, and escalate angry customers to a person. FDEs often build this as a pilot on Bedrock with Lambda tools.
- **IT ops copilot**: read CloudWatch alarms, query logs, and open a Jira ticket. Restart actions need human approval.
- **Insurance claims intake**: pull policy details, check coverage rules, and draft a decision for a human adjuster.
- **Sales assistant**: check CRM data and inventory, then create a quote (a write action with approval).
- **Workflow + small agent** (like `05`): banks often keep the main process as a deterministic workflow and use an agent for one fuzzy step only.

## Best practices & common mistakes
- ✅ **Tool descriptions are prompts.** Say clearly *when* to use the tool and give an example of the ID format.
- ✅ **Enforce business rules in code** (refund limit, auth, and so on) inside the tool. Do not rely only on the system prompt, because prompts can be ignored or bypassed with prompt injection.
- ✅ Always set **`max_steps`**, timeouts, and a budget. Log every step (trace) to help with debugging and audit.
- ✅ **Validate tool arguments** (`03` checks the amount and order total, and `02` checks the calculator characters). Never `eval` untrusted text.
- ✅ Send tool **errors back to the model** as text. Do not crash. The model can retry or explain the problem.
- ✅ Keep tools **small and few** (fewer than 10–20 per agent). Too many similar tools confuse the model.
- ✅ When you trim memory, trim **whole turns**. A `toolUse` without its `toolResult` causes a Bedrock validation error.
- ❌ Do not give the agent destructive tools without human approval or idempotency keys.
- ❌ Do not put secrets or PII into long-term memory without consent and a retention policy.
- ❌ Do not use an agent when a fixed workflow is enough. Agents cost about 2× or more tokens (see `05`).

## Exercises
1. **New tool:** in `02`, add `convert_currency(amount: float, from_currency: str, to_currency: str)`. *Hint:* the registry builds its schema automatically. Try "convert 100 USD to INR and also calculate 5 * 5".
2. **Reject path:** in `03`, add a customer who asks for a refund of 180 on a new order, and make the manager reject it (`MANAGER_DECISIONS`). *Hint:* add the order to `ORDERS` first.
3. **Parallel tool calls:** change `02` to print how many tool calls arrive in one model turn. Run it on Bedrock (Claude/Nova can return several `toolUse` blocks at once).
4. **LLM summary memory:** in `04`, replace the clipped notes in `trim()` with `llm.ask("Summarise in one line: ...")`. *Hint:* compare token counts before and after the change.
5. **Guarded agent:** in `05`, make `process_refund` refuse unless `check_refund_eligibility` was already called for that order. *Hint:* store eligible orders in a `set`.

## Interview questions
1. **What is the difference between tool calling and an agent?** Tool calling is one request → tool call → result round trip. An agent repeats that in a loop and decides the next step on its own until the goal is reached.
2. **Who executes the tool: the model or your code?** Your code always runs it. The model only outputs the tool name and arguments, so you must validate them and enforce permissions.
3. **How do you stop an agent from looping forever or overspending?** Use `max_steps`/recursion limits, token and cost budgets, timeouts, and stop conditions. Also give clear tool errors so the model does not retry blindly.
4. **Where do you enforce a refund limit, and why?** In the tool code or an approval step, not only in the prompt. Prompts can be ignored or bypassed by prompt injection, but code cannot.
5. **Bedrock Agents vs Strands vs AgentCore?** Bedrock Agents is a managed, configured agent (action groups and KBs). Strands is an open-source SDK where you write the agent in code. AgentCore is the runtime and services layer (Runtime, Memory, Gateway, Identity, Observability) that hosts any framework in production.
6. **When would you choose a workflow over an agent?** When the steps are known and fixed, and you need audit, predictable latency/cost, or easy testing. Use an agent for open-ended tasks where the path depends on the data.
