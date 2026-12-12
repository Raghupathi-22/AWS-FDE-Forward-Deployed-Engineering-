# Module 3.7 — AI Agents Fundamentals

> Phase 3 · GenAI on AWS | Level: Beginner → Advanced | Est. time: 10 hours

---

## Why this matters for an FDE

Almost every enterprise customer today asks: *"Can we build an agent that does X for us?"*
X can be "answer HR questions and raise a ticket", "check an order and issue a refund", or
"read a claim PDF and update the claims system".

As a Forward Deployed Engineer (FDE), you are the person who:

- Decides **if** an agent is the right answer (often a simple workflow is better and cheaper).
- Builds the first working agent **in days, not months**, so the customer can see value.
- Makes the agent **safe** (it calls real systems with real money and real data).
- Explains to the customer's architects **how the loop works**, so they trust it.

If you only know how to call a framework (`agent.run()`), you will get stuck the first time
something breaks in front of the customer. In this module you will build an agent loop
**from scratch** with the Amazon Bedrock Converse API, and then learn the managed options
(Bedrock Agents, Strands Agents SDK, LangGraph) so you can choose wisely.

---

## Learning objectives

By the end of this module you will be able to:

- [ ] Explain in simple words what an AI agent is and how it differs from a chatbot and a workflow.
- [ ] Draw and explain the ReAct (Reason + Act) loop.
- [ ] Define tools for Bedrock using `toolConfig` → `toolSpec` → `inputSchema: {"json": ...}`.
- [ ] Write a complete agent loop in Python that handles `stopReason == "tool_use"` and returns `toolResult` blocks.
- [ ] Add short-term memory (conversation) and long-term memory (facts stored in DynamoDB / vector store).
- [ ] Explain planning strategies (plan-and-execute, reflection, max-step limits).
- [ ] Describe Amazon Bedrock Agents: action groups, Lambda, OpenAPI / function schemas, knowledge bases.
- [ ] Build a small agent with Strands Agents SDK and with LangGraph, and compare them.
- [ ] Decide when **not** to use an agent and use a deterministic workflow instead.

---

## Part 1 — Basics

### 1.1 What is an AI agent? (simple analogy)

Think of a **new intern** in an office.

- A **chatbot** is an intern who can only *talk*. You ask, they answer from memory.
- An **agent** is an intern who can *talk and use office tools*: open the CRM, check the
  calendar, send an email. They decide **which tool to use, in which order**, and they keep
  going until the job is done.
- A **workflow** is a fixed checklist: "Step 1 open CRM, Step 2 copy ID, Step 3 send email".
  No decisions, always the same order.

So an agent = **LLM (the brain) + tools (the hands) + a loop (keep working until done) + memory**.

```
        +-------------------------------------------+
        |                 AGENT                     |
        |                                           |
 User ->|  [ LLM brain ]  <---->  [ Memory ]        |-> Final answer
        |       |  ^                                |
        |       v  |                                |
        |  [ Tools: APIs, DB, search, code ]        |
        +-------------------------------------------+
```

| Concept | Chatbot | Workflow | Agent |
|---|---|---|---|
| Who decides the steps? | No steps | Developer (fixed) | LLM (dynamic) |
| Can call systems? | No | Yes | Yes |
| Predictable? | Medium | Very high | Lower |
| Cost per request | Low | Low | Medium–High (many LLM calls) |
| Good for | Q&A | Known repeatable process | Open-ended tasks with many paths |

### 1.2 The ReAct loop

ReAct = **Re**ason + **Act**. The model thinks, chooses an action (a tool), sees the result
(observation), and repeats.

```
   +---------+      +---------+      +-------------+
   | Reason  | ---> |  Act    | ---> | Observation |
   | (think) |      | (tool)  |      | (result)    |
   +---------+      +---------+      +-------------+
        ^                                   |
        |___________________________________|
                 repeat until done
                        |
                        v
                  Final Answer
```

Example trace for "What is the weather in Hyderabad in Fahrenheit?":

```
Thought: I need current weather. I have a get_weather tool.
Action: get_weather(city="Hyderabad")
Observation: {"temp_c": 31}
Thought: I must convert 31 C to F. I have a calculator tool.
Action: calculator(expression="31*9/5+32")
Observation: 87.8
Thought: I have the answer.
Final Answer: It is about 87.8 °F in Hyderabad.
```

In modern APIs (Bedrock Converse, OpenAI, Anthropic), you do **not** parse "Thought / Action"
text by hand. The model returns a **structured tool-use request** and you return a
**structured tool result**. This is called **tool use** or **function calling**.

### 1.3 How tool calling works with Bedrock Converse

The Converse API gives one common format for many models (Anthropic Claude, Amazon Nova,
Meta Llama, Mistral, Cohere — check the model support table in docs, not every model supports tools).

Flow:

```
 Your code                         Bedrock (model)
 ---------                         ---------------
 1. converse(messages, toolConfig) ---->
                                   <---- 2. stopReason = "tool_use"
                                            content: [{toolUse: {toolUseId, name, input}}]
 3. You run the tool locally
 4. converse(messages + toolResult) ---->
                                   <---- 5. stopReason = "end_turn"
                                            content: [{text: "final answer"}]
```

Important: **the model never runs your tool**. It only *asks* you to run it. Your code runs
it. This is good for security — you stay in control.

A tool definition (tool spec) looks like this:

```python
tool_config = {
    "tools": [
        {
            "toolSpec": {
                "name": "get_weather",
                "description": "Get the current weather for a city. Use for any weather question.",
                "inputSchema": {
                    "json": {                       # <- note: JSON Schema goes under "json"
                        "type": "object",
                        "properties": {
                            "city": {"type": "string", "description": "City name, e.g. Hyderabad"}
                        },
                        "required": ["city"],
                    }
                },
            }
        }
    ]
}
```

### 1.4 Your first tool call (single step)

Prerequisites: Python 3.11+, `pip install boto3`, AWS credentials configured, and model
access enabled in the Bedrock console for your Region.

```python
# first_tool_call.py
import json
import boto3

bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "us.anthropic.claude-3-5-haiku-20241022-v1:0"  # use an inference profile ID your account has access to

tool_config = {
    "tools": [{
        "toolSpec": {
            "name": "get_weather",
            "description": "Get current weather for a city.",
            "inputSchema": {"json": {
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"],
            }},
        }
    }]
}

messages = [{"role": "user", "content": [{"text": "Weather in Hyderabad?"}]}]

response = bedrock.converse(modelId=MODEL_ID, messages=messages, toolConfig=tool_config)

print("stopReason:", response["stopReason"])
print(json.dumps(response["output"]["message"], indent=2))
```

Sample output:

```
stopReason: tool_use
{
  "role": "assistant",
  "content": [
    {"text": "I'll check the weather for Hyderabad."},
    {"toolUse": {"toolUseId": "tooluse_8xQ...", "name": "get_weather", "input": {"city": "Hyderabad"}}}
  ]
}
```

The model stopped and is waiting for you. In the next part we complete the loop.

---

## Part 2 — Intermediate

### 2.1 Build a full agent loop from scratch

This is the most important code in this module. Read every comment.

```python
# agent_loop.py
"""
A minimal but production-shaped agent loop using Bedrock Converse tool use.
- Multiple tools
- Handles stopReason == "tool_use"
- Returns toolResult blocks (success and error)
- Max-step limit to avoid infinite loops
"""
import json
import logging
import boto3

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("agent")

bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "us.anthropic.claude-3-5-haiku-20241022-v1:0"
MAX_STEPS = 8

# ---------- 1. Real Python functions (the "hands") ----------
FAKE_ORDERS = {
    "ORD-1001": {"status": "DELIVERED", "amount_inr": 2499, "customer": "asha@example.com"},
    "ORD-1002": {"status": "IN_TRANSIT", "amount_inr": 899, "customer": "ravi@example.com"},
}

def get_order(order_id: str) -> dict:
    order = FAKE_ORDERS.get(order_id)
    if not order:
        raise ValueError(f"Order {order_id} not found")
    return {"order_id": order_id, **order}

def issue_refund(order_id: str, reason: str) -> dict:
    order = get_order(order_id)
    if order["status"] != "DELIVERED":
        raise ValueError("Refund allowed only for DELIVERED orders")
    return {"refund_id": "RF-" + order_id[-4:], "amount_inr": order["amount_inr"], "reason": reason}

TOOL_FUNCTIONS = {"get_order": get_order, "issue_refund": issue_refund}

# ---------- 2. Tool specs (what the model sees) ----------
TOOL_CONFIG = {
    "tools": [
        {"toolSpec": {
            "name": "get_order",
            "description": "Look up an order by ID. Returns status, amount and customer email.",
            "inputSchema": {"json": {
                "type": "object",
                "properties": {"order_id": {"type": "string", "description": "Format ORD-1234"}},
                "required": ["order_id"],
            }},
        }},
        {"toolSpec": {
            "name": "issue_refund",
            "description": "Issue a full refund. Only call AFTER get_order confirms status DELIVERED.",
            "inputSchema": {"json": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "reason": {"type": "string", "description": "Short reason from the customer"},
                },
                "required": ["order_id", "reason"],
            }},
        }},
    ]
}

SYSTEM = [{"text": (
    "You are a customer support agent for an Indian e-commerce company. "
    "Use tools to check facts. Never invent order data. "
    "If a tool returns an error, explain it politely to the user."
)}]

# ---------- 3. Run one tool safely ----------
def run_tool(tool_use: dict) -> dict:
    """Return a toolResult content block for one toolUse block."""
    name, tool_input, tool_use_id = tool_use["name"], tool_use["input"], tool_use["toolUseId"]
    log.info(f"  -> calling {name}({tool_input})")
    try:
        fn = TOOL_FUNCTIONS[name]
        result = fn(**tool_input)
        return {"toolResult": {
            "toolUseId": tool_use_id,
            "content": [{"json": result}],
        }}
    except Exception as e:  # send error back to the model, don't crash
        return {"toolResult": {
            "toolUseId": tool_use_id,
            "content": [{"text": f"ERROR: {e}"}],
            "status": "error",
        }}

# ---------- 4. The loop ----------
def run_agent(user_text: str, messages: list | None = None) -> tuple[str, list]:
    messages = messages or []
    messages.append({"role": "user", "content": [{"text": user_text}]})

    for step in range(1, MAX_STEPS + 1):
        resp = bedrock.converse(
            modelId=MODEL_ID,
            system=SYSTEM,
            messages=messages,
            toolConfig=TOOL_CONFIG,
            inferenceConfig={"maxTokens": 1024, "temperature": 0},
        )
        assistant_msg = resp["output"]["message"]
        messages.append(assistant_msg)          # ALWAYS append the assistant turn
        stop = resp["stopReason"]
        log.info(f"step {step}: stopReason={stop}, tokens={resp['usage']['totalTokens']}")

        if stop == "tool_use":
            # The model may ask for several tools in one turn -> answer ALL of them
            tool_results = [run_tool(block["toolUse"])
                            for block in assistant_msg["content"] if "toolUse" in block]
            messages.append({"role": "user", "content": tool_results})
            continue

        if stop in ("end_turn", "stop_sequence"):
            text = "".join(b.get("text", "") for b in assistant_msg["content"])
            return text, messages

        if stop == "max_tokens":
            return "Sorry, the answer was too long. Please narrow your question.", messages

        if stop in ("guardrail_intervened", "content_filtered"):
            return "Sorry, I cannot help with that request.", messages

        raise RuntimeError(f"Unexpected stopReason: {stop}")

    return "Sorry, I could not finish this task in the allowed steps.", messages


if __name__ == "__main__":
    answer, history = run_agent("Hi, my order ORD-1001 arrived broken. Please refund it.")
    print("\nFINAL:", answer)
```

Sample output:

```
step 1: stopReason=tool_use, tokens=812
  -> calling get_order({'order_id': 'ORD-1001'})
step 2: stopReason=tool_use, tokens=1033
  -> calling issue_refund({'order_id': 'ORD-1001', 'reason': 'Item arrived broken'})
step 3: stopReason=end_turn, tokens=1201

FINAL: I'm sorry your item arrived broken. I have issued a full refund of ₹2,499
(refund ID RF-1001). It should reflect in 5–7 working days.
```

Key rules you must remember:

| Rule | Why |
|---|---|
| Append the full assistant message (with `toolUse`) before the tool results | The model needs to see its own request; otherwise Bedrock returns a validation error. |
| Tool results go in a **user** role message | That is how Converse expects them. |
| `toolUseId` in the result must match the request | Links result to request when there are many parallel calls. |
| Return **every** requested tool result in the same message | Missing results cause a validation error. |
| Use `"status": "error"` for failures | The model can recover (retry, ask user) instead of you crashing. |
| Always have `MAX_STEPS` | Prevents infinite loops and runaway cost. |

### 2.2 Writing good tool descriptions

The model chooses tools **only from the name, description and schema**. Bad descriptions =
wrong tool calls.

| Bad | Good |
|---|---|
| `name: "func1"` | `name: "get_order"` |
| `description: "gets data"` | `description: "Look up an order by ID (format ORD-1234). Returns status, amount, email. Use before any refund."` |
| `order_id: {"type": "string"}` | `order_id: {"type": "string", "pattern": "^ORD-[0-9]{4}$"}` |
| 40 tools in one agent | 5–15 focused tools; split into sub-agents if more |

Tip: you can force the model to use a tool with `toolChoice`:

```python
TOOL_CONFIG["toolChoice"] = {"auto": {}}                     # default: model decides
TOOL_CONFIG["toolChoice"] = {"any": {}}                      # must call some tool
TOOL_CONFIG["toolChoice"] = {"tool": {"name": "get_order"}}  # must call this tool
```

`any` / `tool` choice is supported only by some models (e.g. Anthropic Claude, Amazon Nova) —
check the Converse supported-features table. Forcing a specific tool is a great trick for
**structured output extraction** (the "tool" is really a JSON schema you want filled).

### 2.3 Memory: short-term and long-term

```
+--------------------------------------------------------------+
|                         MEMORY                               |
|                                                              |
|  Short-term (working)          Long-term (persistent)        |
|  - the messages list           - user preferences            |
|  - lives for one session       - past tickets / summaries    |
|  - stored in RAM / DynamoDB    - stored in DynamoDB / vector |
|  - limited by context window   - retrieved when relevant     |
+--------------------------------------------------------------+
```

**Short-term memory** is simply the `messages` list. Problem: it grows. Long conversations
exceed the context window and cost more per call. Strategies:

| Strategy | How | Trade-off |
|---|---|---|
| Sliding window | Keep last N turns | Forgets early facts |
| Summarise | Every K turns, ask LLM to summarise old turns into one message | Extra LLM call; small info loss |
| Trim tool outputs | Replace large old tool results with a short note | Model can't re-read details |

Careful: when you trim, never cut between a `toolUse` and its `toolResult`; keep pairs together.

Storing session memory in DynamoDB:

```python
# session_store.py
import json, time, boto3

table = boto3.resource("dynamodb").Table("agent-sessions")  # PK: session_id (S)

def load_messages(session_id: str) -> list:
    item = table.get_item(Key={"session_id": session_id}).get("Item")
    return json.loads(item["messages"]) if item else []

def save_messages(session_id: str, messages: list, ttl_hours: int = 24) -> None:
    table.put_item(Item={
        "session_id": session_id,
        "messages": json.dumps(messages, default=str),
        "expires_at": int(time.time()) + ttl_hours * 3600,  # enable DynamoDB TTL on this attribute
    })
```

Note: DynamoDB items have a 400 KB limit. For long sessions, store messages as separate
items (`PK=session_id, SK=turn_number`) or put large payloads in S3.

**Long-term memory** = facts that survive across sessions ("Asha prefers Hindi",
"Customer is on Enterprise plan"). Simple pattern:

1. At end of session, ask the LLM: *"Extract durable facts about the user as JSON list."*
2. Store them (DynamoDB for exact lookups, or a vector store for semantic search).
3. At start of next session, load relevant facts into the system prompt.

Managed options exist: **Amazon Bedrock AgentCore Memory** (short- and long-term memory
service, covered in Module 3.8) and Bedrock Agents' built-in session summary memory.

### 2.4 Planning

Small tasks: the ReAct loop is enough. Bigger tasks need **planning**.

| Pattern | Idea | When to use |
|---|---|---|
| ReAct | Think one step at a time | Most tasks, ≤ 5–8 tool calls |
| Plan-and-Execute | First make a full plan (list of steps), then execute each | Long tasks, reports, migrations |
| Reflection / Self-critique | After draft answer, ask model "check your work against requirements" | Quality matters more than latency |
| Human approval of plan | Show plan to user before executing | Risky actions (payments, deletes) |

Plan-and-execute sketch:

```python
PLAN_PROMPT = """Break the user's goal into at most 5 numbered steps.
Each step must be doable with these tools: {tools}.
Return JSON: {{"steps": ["...", "..."]}}"""

def plan(goal: str, tool_names: list[str]) -> list[str]:
    resp = bedrock.converse(
        modelId=MODEL_ID,
        messages=[{"role": "user", "content": [{"text": PLAN_PROMPT.format(tools=tool_names) + "\n\nGoal: " + goal}]}],
        inferenceConfig={"temperature": 0},
    )
    text = resp["output"]["message"]["content"][0]["text"]
    return json.loads(text[text.find("{"): text.rfind("}") + 1])["steps"]

# then: for each step -> run_agent(step, shared_messages)
```

### 2.5 Amazon Bedrock Agents (managed)

**Bedrock Agents** is a fully managed service: you configure the agent in the console / API,
and AWS runs the ReAct loop for you.

```
            +---------------------------- Bedrock Agent ----------------------------+
 User  -->  | Instructions (system prompt) + Foundation model                        |
 (InvokeAgent)                                                                       |
            |   Orchestration loop (managed ReAct)                                  |
            |        |                       |                         |            |
            |   Action Group A          Action Group B            Knowledge Base   |
            |   (OpenAPI schema)        (function details)        (RAG over S3)    |
            |        |                       |                         |            |
            +--------|-----------------------|-------------------------|------------+
                     v                       v                         v
                  Lambda fn              Return of control       Vector store
                  (your code)            (your app runs it)      (OpenSearch, Aurora, S3 Vectors...)
```

Key parts:

| Component | What it is |
|---|---|
| **Instructions** | The system prompt describing the agent's job. |
| **Action group** | A set of actions (tools). Defined by an **OpenAPI schema** or simpler **function details**. |
| **Action executor** | A **Lambda function** that runs the action, *or* **Return of Control** (the agent returns the call to your app and your app runs it). |
| **Knowledge base** | Bedrock Knowledge Base attached for RAG. Agent decides when to search it. |
| **Alias / version** | Immutable versions; alias points to a version for safe deployment. |
| **Memory** | Optional session summary memory across sessions. |
| **Guardrail** | Optional Bedrock Guardrail attached to the agent. |
| **Code interpreter** | Optional built-in action to run Python in a sandbox. |

Lambda handler for a **function-details** action group (simplified; check docs for the full event):

```python
# lambda_function.py — action group executor
import json

def lambda_handler(event, context):
    action_group = event["actionGroup"]
    function = event["function"]
    params = {p["name"]: p["value"] for p in event.get("parameters", [])}

    if function == "get_order":
        body = {"order_id": params["order_id"], "status": "DELIVERED", "amount_inr": 2499}
    else:
        body = {"error": f"unknown function {function}"}

    return {
        "messageVersion": "1.0",
        "response": {
            "actionGroup": action_group,
            "function": function,
            "functionResponse": {
                "responseBody": {"TEXT": {"body": json.dumps(body)}}
            },
        },
    }
```

Invoking the agent from your app (`bedrock-agent-runtime`):

```python
import uuid, boto3

client = boto3.client("bedrock-agent-runtime", region_name="us-east-1")

resp = client.invoke_agent(
    agentId="AGENT_ID",
    agentAliasId="ALIAS_ID",
    sessionId=str(uuid.uuid4()),      # reuse same ID to continue a conversation
    inputText="What is the status of ORD-1001?",
    enableTrace=True,                 # see the reasoning steps
)

answer = ""
for event in resp["completion"]:      # response is an event stream
    if "chunk" in event:
        answer += event["chunk"]["bytes"].decode("utf-8")
    elif "trace" in event:
        pass  # inspect event["trace"] for orchestration steps when debugging
print(answer)
```

Sample output: `Your order ORD-1001 has been delivered. The amount was ₹2,499.`

Don't forget: the Lambda needs a **resource-based policy** allowing `bedrock.amazonaws.com`
to invoke it (with `SourceArn` = the agent ARN), and the agent needs a service role.

---

## Part 3 — Advanced / Production

### 3.1 Agent frameworks — the landscape

| Option | Type | Strengths | Watch-outs |
|---|---|---|---|
| **Hand-written Converse loop** | Code | Full control, no dependencies, easy to debug | You build memory, tracing, retries yourself |
| **Amazon Bedrock Agents** | Managed service | No servers, console config, built-in KB, guardrails, versions | Less control over prompts/loop; latency; harder local testing |
| **Strands Agents SDK** | Open-source Python SDK (by AWS) | Model-driven, very little code, native Bedrock, MCP support, deploys to Lambda/ECS/AgentCore | Newer; API evolves — pin versions |
| **LangChain / LangGraph** | Open-source | Huge ecosystem, LangGraph gives explicit state graphs, checkpoints, human-in-loop | More abstraction layers; version churn |
| **Amazon Bedrock AgentCore** | Managed runtime + services | Run *any* framework securely at scale (Runtime, Memory, Gateway, Identity, Observability) | See Module 3.8 |

### 3.2 Strands Agents SDK example

Strands is an open-source SDK from AWS. The idea: *give the model a prompt and tools; let the
model drive the loop.* Install: `pip install strands-agents strands-agents-tools`.

```python
# strands_agent.py  (concept-level example — check the Strands docs for the latest API)
from strands import Agent, tool
from strands.models import BedrockModel

@tool
def get_order(order_id: str) -> dict:
    """Look up an order by ID (format ORD-1234). Returns status and amount."""
    return {"order_id": order_id, "status": "DELIVERED", "amount_inr": 2499}

model = BedrockModel(model_id="us.anthropic.claude-3-5-haiku-20241022-v1:0", temperature=0)

agent = Agent(
    model=model,
    tools=[get_order],
    system_prompt="You are a helpful support agent. Always check facts with tools.",
)

result = agent("What's the status of ORD-1001?")
print(result)
```

Notice: the `@tool` decorator builds the tool spec from the **function signature and docstring**.
That is why good docstrings matter. Under the hood Strands calls Bedrock Converse with
`toolConfig` — exactly what you wrote by hand in Part 2.

### 3.3 LangGraph example

LangGraph models an agent as a **graph of nodes with shared state**. It is great when you want
explicit control (e.g. "after tool X always go to node Y", or "pause for human approval").
Install: `pip install langgraph langchain-aws`.

```python
# langgraph_agent.py  (verify imports against current LangGraph docs)
from langchain_aws import ChatBedrockConverse
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

@tool
def get_order(order_id: str) -> dict:
    """Look up an order by ID (format ORD-1234)."""
    return {"order_id": order_id, "status": "DELIVERED", "amount_inr": 2499}

llm = ChatBedrockConverse(model="us.anthropic.claude-3-5-haiku-20241022-v1:0",
                          region_name="us-east-1", temperature=0)

agent = create_react_agent(llm, tools=[get_order])
out = agent.invoke({"messages": [("user", "Status of ORD-1001?")]})
print(out["messages"][-1].content)
```

A custom graph (conceptual):

```
     START
       |
       v
  +---------+   tool calls?   +--------+
  |  model  | --------------> | tools  |
  +---------+                 +--------+
       |  ^                        |
       |  |________________________|
       | no tool calls
       v
   [ approval? ] --yes--> human_review --> END
       |
       no
       v
      END
```

### 3.4 When NOT to use an agent (workflows vs agents)

This is a key FDE skill. Customers love the word "agent". Your job is to pick the
**simplest thing that works**.

```
             Is the sequence of steps known in advance?
                     /                     \
                   YES                      NO
                   /                          \
     Use a WORKFLOW                Does the task need tools / systems?
  (Step Functions, code,                /               \
   prompt chaining)                    NO               YES
                                       /                   \
                           Plain LLM call / RAG       Is the risk of a wrong
                                                      action acceptable / reversible?
                                                         /             \
                                                       YES              NO
                                                       /                  \
                                                 AGENT            AGENT + human approval
                                                                  or constrained workflow
```

| Use a workflow when... | Use an agent when... |
|---|---|
| Steps are the same every time (e.g. "extract fields from invoice → validate → store") | Path depends on what you discover (e.g. troubleshooting) |
| You need strict audit and compliance | Flexibility matters more than strict order |
| Latency budget is tight (< 2 s) | User can wait a few seconds |
| Cost must be predictable | Cost variance is acceptable |

Common workflow patterns using LLMs (no agent loop needed):

- **Prompt chaining**: call 1 output → call 2 input.
- **Routing**: classify the request, then send to a specialised prompt.
- **Parallelisation**: run several prompts at once, merge results.
- **Orchestration with AWS Step Functions**: deterministic steps with Bedrock calls inside
  (Step Functions has a native Bedrock `InvokeModel` integration).

A good rule: *Start with a workflow. Add agentic decisions only where the workflow keeps
breaking because of too many branches.*

### 3.5 Production hardening checklist

| Area | What to do |
|---|---|
| Loop safety | `MAX_STEPS`, total token budget, wall-clock timeout |
| Tool safety | Validate inputs again in code (never trust the model's JSON); least-privilege IAM per tool |
| Risky actions | Human-in-the-loop confirmation for payments, deletes, emails to customers |
| Idempotency | Refund/create tools accept an idempotency key so retries don't double-charge |
| Observability | Log every step: stopReason, tool name, input, latency, tokens (Module 3.11) |
| Errors | Return tool errors as `status: "error"`; retry Bedrock throttling with backoff |
| Evaluation | Golden set of tasks with expected tool sequence (Module 3.9) |
| Guardrails | Bedrock Guardrails on input/output; treat tool outputs as untrusted (Module 3.10) |

Validating tool input with Pydantic before running:

```python
from pydantic import BaseModel, Field, ValidationError

class RefundInput(BaseModel):
    order_id: str = Field(pattern=r"^ORD-\d{4}$")
    reason: str = Field(min_length=3, max_length=200)

def safe_issue_refund(**kwargs):
    try:
        args = RefundInput(**kwargs)
    except ValidationError as e:
        raise ValueError(f"Invalid input: {e.errors()[0]['msg']}")
    return issue_refund(args.order_id, args.reason)
```

### 3.6 Streaming agent responses

For chat UIs, use `converse_stream`. Tool-use input arrives as **partial JSON chunks**
in `contentBlockDelta.delta.toolUse.input` — you must concatenate them and `json.loads` at
`contentBlockStop`.

```python
def stream_once(messages):
    resp = bedrock.converse_stream(modelId=MODEL_ID, messages=messages, toolConfig=TOOL_CONFIG)
    content, current, stop_reason = [], None, None
    for ev in resp["stream"]:
        if "contentBlockStart" in ev and "toolUse" in ev["contentBlockStart"]["start"]:
            tu = ev["contentBlockStart"]["start"]["toolUse"]
            current = {"toolUse": {"toolUseId": tu["toolUseId"], "name": tu["name"], "input": ""}}
        elif "contentBlockDelta" in ev:
            d = ev["contentBlockDelta"]["delta"]
            if "text" in d:
                print(d["text"], end="", flush=True)
                if current is None:
                    current = {"text": ""}
                current["text"] += d["text"]
            elif "toolUse" in d:
                current["toolUse"]["input"] += d["toolUse"]["input"]
        elif "contentBlockStop" in ev and current:
            if "toolUse" in current:
                current["toolUse"]["input"] = json.loads(current["toolUse"]["input"] or "{}")
            content.append(current)
            current = None
        elif "messageStop" in ev:
            stop_reason = ev["messageStop"]["stopReason"]
    return {"role": "assistant", "content": content}, stop_reason
```

---

## Real-world FDE scenario

**Customer:** A large Indian telecom company. 40,000 support chats per day.
**Ask:** "Build an AI agent that handles plan changes, bill disputes and SIM replacement."

**Discovery (week 1)**

- You map the top intents from chat logs: 45% "check bill", 25% "change plan",
  10% "SIM replacement", 20% everything else.
- "Check bill" and "change plan" have **fixed steps** → you propose **workflows** (router +
  prompt chain), not a full agent.
- Bill disputes vary a lot (roaming, VAS charges, late fees) → this is where an **agent** helps.

**Design decisions**

| Decision | Choice | Trade-off |
|---|---|---|
| Framework | Strands Agents SDK on AgentCore Runtime for dispute agent; Step Functions for plan change | Two technologies, but each fits its job |
| Model | Claude Haiku-class for router; Sonnet-class for dispute agent | Router cheap & fast; dispute needs better reasoning |
| Tools | `get_bill`, `get_usage`, `list_vas`, `create_credit_note` (max ₹500 auto) | Credits > ₹500 need human approval |
| Memory | Session in DynamoDB (24h TTL); long-term: "customer language preference" | Privacy review needed for long-term memory |
| Safety | Guardrails (PII), tool input validation, IAM role per tool Lambda | Slightly more latency (~200 ms) |

**Outcome after 6 weeks pilot**: 62% of disputes resolved without human; average 3.1 tool
calls per conversation; cost ≈ ₹2.4 per resolved chat vs ₹45 for a human agent. A bug where the
agent called `create_credit_note` twice on retry was found in evaluation → fixed with
idempotency keys.

**Lesson:** the win came from *not* making everything an agent.

---

## Common mistakes & how to avoid them

| Mistake | What happens | How to avoid |
|---|---|---|
| Not appending the assistant `toolUse` message before `toolResult` | `ValidationException` from Bedrock | Always `messages.append(assistant_msg)` first |
| Handling only the first `toolUse` block | Validation error / missing results when model calls tools in parallel | Loop over all content blocks with `toolUse` |
| No max-step limit | Infinite loop, big bill | `MAX_STEPS` + token budget |
| Raising exceptions from tools | Agent crashes | Return `toolResult` with `status: "error"` |
| Vague tool descriptions | Wrong tool chosen | Describe when to use, input format, output |
| Too many tools (30+) | Confused model, higher tokens | Group into sub-agents or route first |
| Trusting tool input from the model | Injection / bad data reaches systems | Validate with Pydantic + server-side checks |
| Using an agent for a fixed process | Slow, costly, unpredictable | Use workflow / Step Functions |
| Trimming memory between toolUse and toolResult | Validation errors | Trim in whole turn pairs |
| Lambda missing resource policy for Bedrock Agents | "Access denied" in trace | Add `lambda:InvokeFunction` permission for `bedrock.amazonaws.com` |

---

## Best practices / strategies

- **Start from a hand-written loop** when learning or debugging; you'll understand every framework after that.
- **Tool design = API design.** Small, clear, single-purpose tools with strict schemas.
- **Make tools return compact JSON.** Don't return 5 MB of raw data; summarise or paginate.
- **Temperature 0** for agents that call business systems.
- **Log the full trace** (every step) — it's your best debugging tool and your evaluation data.
- **Put business rules in code, not only in the prompt.** "Refund only if delivered" must be enforced in the tool.
- **Human-in-the-loop for irreversible actions.**
- **Pin framework versions** (Strands, LangGraph change fast).
- **Measure**: task success rate, avg steps, avg tokens, p95 latency, cost per task.
- **Show the customer the trace** in demos — it builds trust ("see, it checked the order first").

---

## Hands-on labs

> Cost note: all labs use Haiku-class models; each run costs a few US cents. Delete Lambda,
> DynamoDB tables and Bedrock Agents after the labs.

### Lab 1 — Calculator + unit-converter agent (Easy)

Build a Converse agent loop with two tools: `calculate(expression)` and `convert(value, from_unit, to_unit)` (support C/F and km/miles).

**Acceptance criteria**
- "What is 31 C in F plus 10?" uses both tools and returns 97.8.
- Unknown unit → tool returns `status: "error"` and the model explains politely.
- Loop stops at max 6 steps.

<details><summary>Solution</summary>

```python
import ast, operator as op

OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.USub: op.neg}

def calculate(expression: str) -> dict:
    def ev(node):
        if isinstance(node, ast.Constant): return node.value
        if isinstance(node, ast.BinOp): return OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp): return OPS[type(node.op)](ev(node.operand))
        raise ValueError("unsupported expression")
    return {"result": ev(ast.parse(expression, mode="eval").body)}   # safe, no eval()

def convert(value: float, from_unit: str, to_unit: str) -> dict:
    table = {("C", "F"): lambda v: v * 9 / 5 + 32, ("F", "C"): lambda v: (v - 32) * 5 / 9,
             ("km", "miles"): lambda v: v * 0.621371, ("miles", "km"): lambda v: v / 0.621371}
    fn = table.get((from_unit, to_unit))
    if not fn:
        raise ValueError(f"cannot convert {from_unit} to {to_unit}")
    return {"result": round(fn(value), 3)}

TOOL_FUNCTIONS = {"calculate": calculate, "convert": convert}
# Tool specs: same shape as Part 2; 'value' is {"type": "number"},
# from_unit/to_unit use {"type": "string", "enum": ["C","F","km","miles"]}.
# Reuse run_tool() and run_agent() from agent_loop.py with MAX_STEPS = 6.
```
</details>

### Lab 2 — Persistent sessions in DynamoDB (Medium)

Extend the support agent so conversations survive restarts using a DynamoDB table with TTL.

**Acceptance criteria**
- Run 1: "Check ORD-1002". Run 2 (new process, same session ID): "Can I get a refund for it?" → agent knows "it" = ORD-1002 and explains refund is not allowed (IN_TRANSIT).
- Items expire after 24h (TTL attribute set).

<details><summary>Solution</summary>

```bash
aws dynamodb create-table --table-name agent-sessions \
  --attribute-definitions AttributeName=session_id,AttributeType=S \
  --key-schema AttributeName=session_id,KeyType=HASH --billing-mode PAY_PER_REQUEST
aws dynamodb update-time-to-live --table-name agent-sessions \
  --time-to-live-specification "Enabled=true,AttributeName=expires_at"
```

```python
import sys
from session_store import load_messages, save_messages
from agent_loop import run_agent

session_id, text = sys.argv[1], sys.argv[2]
history = load_messages(session_id)
answer, history = run_agent(text, history)
save_messages(session_id, history)
print(answer)
# python chat.py s-123 "Check ORD-1002"
# python chat.py s-123 "Can I get a refund for it?"
```
</details>

### Lab 3 — Bedrock Agent with a Lambda action group (Medium)

Create a Bedrock Agent with one action group (`get_order`, function details) backed by Lambda.

**Acceptance criteria**
- `invoke_agent` returns correct status for ORD-1001.
- Trace (`enableTrace=True`) shows the action group invocation.
- Lambda has resource policy restricted to the agent ARN.

<details><summary>Solution</summary>

1. Create Lambda using the handler in section 2.5.
2. Console → Bedrock → Agents → Create. Choose a model, add instructions.
3. Add action group → "Define with function details" → function `get_order`, parameter `order_id` (string, required) → select your Lambda.
4. Add permission:
```bash
aws lambda add-permission --function-name order-tools \
  --statement-id bedrock-agent --action lambda:InvokeFunction \
  --principal bedrock.amazonaws.com \
  --source-arn arn:aws:bedrock:us-east-1:<ACCOUNT_ID>:agent/<AGENT_ID>
```
5. Prepare the agent, create an alias, and run the `invoke_agent` code from 2.5. Look for `orchestrationTrace.invocationInput.actionGroupInvocationInput` in the trace.
</details>

### Lab 4 — Same agent, three implementations (Hard)

Implement the order agent in (a) raw Converse, (b) Strands, (c) LangGraph. Run the same 10 test prompts through each.

**Acceptance criteria**
- A table comparing: lines of code, success on 10 prompts, avg latency, avg tokens.
- One paragraph recommendation for a customer.

<details><summary>Solution</summary>

Approach: write `tests.json` with 10 prompts and expected tool sequence. Write a `bench.py`
that imports each implementation's `ask(prompt) -> (answer, tools_called, tokens, latency)`
and prints a table. Typical findings: raw loop has the most code but the most control; Strands
is shortest; LangGraph is best when you need explicit branching and checkpoints. Token usage is
similar because all three use the same Converse tool-use under the hood — differences come
from system prompts the frameworks add.
</details>

### Lab 5 — Workflow vs agent (Medium)

Take the task "Extract name, PAN number and amount from an invoice text, validate PAN format, store in DynamoDB". Implement it once as an agent and once as a 3-step workflow.

**Acceptance criteria**
- Workflow version: 1 LLM call (forced tool for extraction), deterministic validation in Python.
- Write down cost and latency difference.

<details><summary>Solution</summary>

Workflow: `toolChoice={"tool": {"name": "record_invoice"}}` with a schema `{name, pan, amount}`
→ read `toolUse.input` as structured output → validate PAN with regex `^[A-Z]{5}[0-9]{4}[A-Z]$`
→ `put_item`. One model call, ~1 s. The agent version usually makes 2–4 calls and is 3–4×
slower with no quality gain. Conclusion: fixed process → workflow.
</details>

---

## Interview questions

<details><summary>1. What is the difference between an agent and a workflow? When would you choose each?</summary>

A workflow has steps defined by the developer; an agent lets the LLM decide steps and tools at
runtime. Choose a workflow when steps are known, auditability, latency and cost predictability
matter. Choose an agent when the path depends on information discovered during the task and
the branching is too large to code by hand. Often the best design is a workflow with a small
agentic step inside.
</details>

<details><summary>2. Walk me through Bedrock Converse tool use end to end.</summary>

Send `messages` with `toolConfig` (list of `toolSpec` with name, description,
`inputSchema.json`). If the model wants a tool, the response has `stopReason: "tool_use"` and
content blocks with `toolUse {toolUseId, name, input}`. Append that assistant message, run each
tool in your code, then send a user message with `toolResult {toolUseId, content:[{json}|{text}],
status?}` for every request. Repeat until `stopReason` is `end_turn`. The model never executes
tools itself.
</details>

<details><summary>3. How do you stop an agent from looping forever or costing too much?</summary>

Max step count, total token budget, wall-clock timeout, detect repeated identical tool calls,
use cheaper models for simple steps, cache tool results, and alert on cost per session.
</details>

<details><summary>4. Explain short-term vs long-term memory and how you'd implement both on AWS.</summary>

Short-term = conversation messages for the current session; store in DynamoDB with TTL (or
AgentCore Memory), trim/summarise to fit the context window. Long-term = durable facts or
summaries across sessions; extract with an LLM, store in DynamoDB or a vector store, retrieve
relevant ones at session start. Consider privacy, consent and deletion (right to be forgotten).
</details>

<details><summary>5. What are action groups in Bedrock Agents, and Lambda vs Return of Control?</summary>

An action group is a set of actions defined by OpenAPI schema or function details. With a Lambda
executor, Bedrock calls your Lambda directly. With Return of Control, the agent returns the action
and parameters to your application, which executes it — useful when the action must run in the
client's environment or needs user confirmation.
</details>

<details><summary>6. A tool call fails because the backend API is down. What should the agent do?</summary>

The tool wrapper should retry transient errors with backoff, then return a `toolResult` with
`status: "error"` and a clear message. The model can then inform the user or try an alternative.
Never crash the loop or hide the failure; log it with a trace ID.
</details>

<details><summary>7. How do you choose between Strands, LangGraph, and Bedrock Agents?</summary>

Bedrock Agents: fully managed, console-friendly, built-in KB/guardrail integration, less control.
Strands: minimal code, model-driven, AWS-native, good with MCP and AgentCore. LangGraph:
explicit state machine, checkpoints, human-in-the-loop, large ecosystem. Choose by team skills,
control needed, and hosting (AgentCore can run any of them).
</details>

<details><summary>8. How do you make an agent's write actions safe?</summary>

Least-privilege IAM per tool, server-side input validation, business rules in code, limits
(e.g. refund ≤ ₹500), idempotency keys, human approval for irreversible actions, audit logs, and
guardrails against prompt injection from tool outputs.
</details>

---

## Self-check

1. In Converse, which role carries `toolResult` blocks, and what must come right before it?
2. What does `"inputSchema": {"json": {...}}` contain?
3. Name three stop reasons and what your loop should do for each.
4. Give two strategies to keep short-term memory within the context window.
5. Give one task where you would refuse to build an agent and explain why.

<details><summary>Answers</summary>

1. `user` role; the assistant message containing the matching `toolUse` blocks.
2. A JSON Schema object describing the tool's input parameters.
3. `tool_use` → run tools, send results, loop; `end_turn` → return answer; `max_tokens` → handle truncation (continue or ask to narrow).
4. Sliding window; summarisation of older turns (also trimming old tool outputs).
5. E.g. fixed invoice extraction pipeline — steps are known, a workflow is cheaper, faster and auditable.
</details>

---

## Further reading

- Amazon Bedrock — Converse API: https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html
- Amazon Bedrock — Tool use (function calling): https://docs.aws.amazon.com/bedrock/latest/userguide/tool-use.html
- Supported models and model features for Converse: https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference-supported-models-features.html
- Amazon Bedrock Agents: https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html
- Bedrock Agents — Lambda for action groups: https://docs.aws.amazon.com/bedrock/latest/userguide/agents-lambda.html
- Bedrock Agents — Return of control: https://docs.aws.amazon.com/bedrock/latest/userguide/agents-returncontrol.html
- Strands Agents SDK documentation: https://strandsagents.com/
- AWS Step Functions — Bedrock integration: https://docs.aws.amazon.com/step-functions/latest/dg/connect-bedrock.html
- LangGraph documentation: https://langchain-ai.github.io/langgraph/
