# 08 — LangGraph
Build stateful agents and workflows as **graphs**: nodes, edges, routing, tools, memory, human approval, and multi-agent teams.

## What is it?
**LangGraph** is a library (from the LangChain team) where you draw your AI application as a **graph**:
- **State**: one shared dictionary that moves through the graph.
- **Nodes**: Python functions that read the state and return updates.
- **Edges**: fixed or conditional arrows that say which node runs next. Loops are allowed.

**Analogy:** a railway network. The train (state) carries passengers (data). Stations (nodes) do work. Signals (conditional edges) choose the next track. The control room (checkpointer) records where every train is, so a train can stop at a station, wait for a human signal, and continue later.

## Why use it? / What problem does it solve?
- The plain loop in `07-agents` is fine for a demo. Production needs **persistence**, **pause/resume**, **branching**, **retries**, **streaming**, and **multi-agent** flows. LangGraph gives you all of these.
- You **see** the control flow as a graph (Mermaid drawing), so it is easier to review with a customer.
- It works well for both styles: a deterministic **workflow** and an autonomous **agent**, and also a mix of the two.

**LangGraph vs LangChain vs plain loop**
| | Plain Python loop (`07`) | LangChain (`06`) | LangGraph (`08`) |
|---|---|---|---|
| Best for | learning, tiny agents | chains, RAG pipelines, model/tool interfaces | stateful agents and workflows with loops |
| Control flow | your `while` loop | linear pipes (LCEL) | explicit graph with cycles |
| Memory/persistence | you build it | basic | built-in checkpointers (`thread_id`) |
| Human-in-the-loop | you build it | no | `interrupt()` + `Command(resume=...)` |
| Multi-agent | hard | hard | natural (nodes = agents) |
Note: LangChain 1.x `create_agent` is itself built on LangGraph.

## When to use / when NOT to use
| Use LangGraph when… | Do NOT use it when… |
|---|---|
| The flow has branches, loops, or retries | It is one prompt → one answer |
| You need multi-turn memory per user/session | A simple RAG chain (LCEL) is enough |
| Humans must approve steps (refunds, deploys) | The team cannot add a framework dependency |
| You have several cooperating agents | A fully managed agent (Bedrock Agents) already fits |

## Key concepts
| Concept | API | Notes / AWS mapping |
|---|---|---|
| State | `class State(TypedDict)` | `Annotated[list, operator.add]` = reducer (append) |
| Messages state | `MessagesState` | `messages` with an `add_messages` reducer |
| Node | `builder.add_node("name", fn)` | fn returns **only changed keys** |
| Edge | `add_edge(A, B)`, `START`, `END` | |
| Conditional edge | `add_conditional_edges(node, router_fn, mapping)` | router returns the next node name |
| Compile / run | `compile()`, `invoke`, `stream`, `ainvoke` | `recursion_limit` = max steps |
| Tools | `ToolNode`, `tools_condition` | prebuilt: `langchain.agents.create_agent` (1.x) |
| Checkpointer | `InMemorySaver`, Postgres/Redis savers | AgentCore Memory, DynamoDB-backed savers |
| Thread | `{"configurable": {"thread_id": ...}}` | one conversation/session |
| Human-in-the-loop | `interrupt(payload)`, `Command(resume=...)` | like Step Functions *wait for task token* |
| Structured output | `model.with_structured_output(PydanticModel)` | Bedrock tool use under the hood |

**LangGraph Platform** (LangSmith Deployment) is LangChain's managed/self-hosted server for graphs. It gives you an API server, task queues, persistence, cron jobs, and LangGraph Studio for visual debugging.

**Deploying on AWS:**
- **Amazon Bedrock AgentCore Runtime**: wrap the graph with `BedrockAgentCoreApp` (`@app.entrypoint`), then deploy as a container. You get serverless hosting, session isolation, long-running sessions, and AgentCore Memory/Identity/Observability. This is the recommended path for agents.
- **Amazon ECS on Fargate / EKS**: run FastAPI + LangGraph in a container. Use a Postgres (RDS/Aurora) or Redis checkpointer for state.
- **AWS Lambda**: good for short, stateless graphs (under 15 minutes). Keep state in an external checkpointer (DynamoDB/RDS), because Lambda memory is not kept between calls.
- On all of these, the model is `ChatBedrockConverse` (`pip install langchain-aws`), with IAM roles instead of keys.

## How it works
```
 01  START -> clean_input -> call_llm -> format_answer -> END

 02  START -> classify --billing---------> billing   -> END
                       --technical_issue-> technical -> END
                       --general---------> general   -> END

 03  START -> agent --tool_calls--> tools --+
                ^                           |
                +---------------------------+
              agent --no tool_calls--> END

 05  START -> extract_request --amount<=100--> refund -> END
                              --amount>100---> human_approval --interrupt()--> (PAUSE, state saved)
                                               resume: Command(resume={...}) --approve--> refund
                                                                             --reject---> reject

 06  START -> supervisor <-> researcher | writer | reviewer ;  supervisor --FINISH--> END
```

## Files in this lab
| Script | What it teaches |
|---|---|
| `01_state_graph_basics.py` | TypedDict state, reducers, nodes, edges, START/END, compile, `invoke`, `stream`, `draw_mermaid()` |
| `02_conditional_routing.py` | LLM router with **structured output** (Pydantic `Literal`) + `add_conditional_edges` to billing/technical/general |
| `03_react_agent_with_tools.py` | Manual ReAct graph: `bind_tools` + `ToolNode` + `tools_condition`; the prebuilt `langchain.agents.create_agent` |
| `04_memory_checkpointer.py` | `InMemorySaver`, `thread_id`, multi-turn persistence, `get_state`, `get_state_history` (time travel) |
| `05_human_in_the_loop.py` | `interrupt()` before a sensitive refund, resume with `Command(resume=...)`: auto, approve, and reject cases |
| `06_multi_agent_supervisor.py` | Supervisor routing between researcher/writer/reviewer nodes, validated routing, revision loop guard |

## How to run
From the repo root:
```powershell
python 08-langgraph\01_state_graph_basics.py
python 08-langgraph\02_conditional_routing.py
python 08-langgraph\03_react_agent_with_tools.py
python 08-langgraph\04_memory_checkpointer.py
python 08-langgraph\05_human_in_the_loop.py
python 08-langgraph\06_multi_agent_supervisor.py
```
Switch to Bedrock (LangChain/LangGraph need the AWS integration package):
```powershell
pip install langchain-aws
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
python 08-langgraph\03_react_agent_with_tools.py
```
To see the graph picture, paste the printed Mermaid text into https://mermaid.live. `draw_ascii()` needs `pip install grandalf`.

## Sample output
Real output from mock mode (trimmed):
```
=== 01 ===
graph TD;
	__start__ --> clean_input;
	call_llm --> format_answer;
	clean_input --> call_llm;
	format_answer --> __end__;
Q: What is an embedding?
A: An embedding is a list of numbers (a vector) that represents the meaning of text; ...
  [clean_input] changed keys: ['clean_question', 'log']
  [call_llm] changed keys: ['answer', 'log']

=== 02 ===
TICKET: The app shows an error when I login, please fix it urgent!
  [classify] category=technical_issue urgent=True reason='The app shows an error when I login, please fix it urgent!'
  -> routed to 'technical': PRIORITY P1 - Tech team: please try resetting your password; a ticket is open.

=== 03 ===
  HUMAN: What is the weather in Paris and also calculate 12 * 7?
  AI   -> tool calls: [('calculate', {'expression': '12 * 7'})]
  TOOL <- calculate: 84
  AI   -> tool calls: [('get_weather', {'city': 'Paris'})]
  TOOL <- get_weather: 18C cloudy
  AI   : Based on the tool results: 84; 18C cloudy
Using langchain.agents.create_agent
Graph nodes of the prebuilt agent: ['__start__', 'model', 'tools', '__end__']

=== 04 ===
  [ravi] USER: What is a token?
  [ravi] messages stored in this thread: 6
  [priya] messages stored in this thread: 2
  checkpoint ...fb27c914 step= 7 messages=6 next=()
  checkpoint ...0bdd1260 step= 6 messages=5 next=('chatbot',)

=== 05 ===
=== case-2: Please refund 450 for ORD-2002, item never arrived.
  [extract_request] {'order_id': 'ORD-2002', 'amount': 450.0}
  >> PAUSED. Waiting for human. Payload shown to reviewer: {'question': 'Approve this refund?', 'order_id': 'ORD-2002', 'amount': 450.0}
  >> graph.get_state().next = ('human_approval',)
  >> Human answers: {'approve': True, 'note': 'courier confirmed loss'}
  [human_approval] resumed with decision: {'approve': True, 'note': 'courier confirmed loss'}
  RESULT: REFUND ISSUED: 450.0 for ORD-2002
=== case-3: ...  RESULT: REFUND REJECTED for ORD-2003: outside policy

=== 06 ===
  [supervisor] pending=['researcher', 'writer', 'reviewer'] -> next: researcher
  [researcher] notes: RAG reduces hallucinations by grounding answers in retrieved company documents. RAG answers can include citations, ...
  [supervisor] pending=['writer', 'reviewer'] -> next: writer
  [reviewer] score=5/5 -> APPROVED
  [supervisor] pending=[] -> next: FINISH
Trace: supervisor->researcher -> researcher -> supervisor->writer -> writer -> supervisor->reviewer -> reviewer -> supervisor->FINISH
```

## Real-world use cases
- **Ticket triage and routing** (`02`): classify emails/chats and send them to billing, tech, or sales queues. The answer generation can differ for each team.
- **Customer service agent with approvals** (`03` + `05`): look up orders and ask a manager in Slack before refunds above a limit.
- **Multi-session assistants** (`04`): a bank/telecom chatbot that remembers the conversation per customer `thread_id` across web and mobile.
- **Document generation teams** (`06`): researcher → writer → compliance reviewer for RFP answers, marketing copy, or incident reports.
- **FDE pattern:** prototype in LangGraph with `InMemorySaver`, then deploy to AgentCore Runtime with persistent memory and observability.

## Best practices & common mistakes
- ✅ Nodes should return **only the keys they change**. Use reducers (`operator.add`, `add_messages`) for lists.
- ✅ Always set `recursion_limit` (and revision counters such as `MAX_REVISIONS`) to stop endless loops.
- ✅ Use **structured output** for routing decisions, and **validate** the choice in code (`06`).
- ✅ Use a **persistent checkpointer** in production. `InMemorySaver` loses everything on restart.
- ✅ When the graph resumes after `interrupt()`, the node runs **again from the top**. Put side effects (emails, payments) **after** the `interrupt()` call, or in a separate node.
- ✅ Use `msg.text` (not `msg.content`) when you need a string. Bedrock/Claude can return a list of content blocks.
- ❌ Do not forget the `thread_id`. Without it, the checkpointer cannot find the conversation (and `interrupt` needs it).
- ❌ Do not use `invoke()` with async-only tools (MCP). Use `ainvoke()` instead.
- ❌ Do not put the whole history in every LLM call. Trim it (see `MAX_HISTORY` in `04`).

## Exercises
1. **Add a route:** in `02`, add a `sales` category ("I want to buy 50 licences"). *Hint:* update the `Literal`, the router mapping, and add a node.
2. **Streaming:** in `03`, use `graph.stream(..., stream_mode="updates")` to print each node as it runs.
3. **Name memory:** in `04`, ask "What is my name?" on Bedrock in thread `ravi`, then in thread `priya`. Explain the difference.
4. **interrupt_before:** in `05`, compile a second graph with `interrupt_before=["refund"]` and resume with `graph.invoke(None, config)`. Compare it with `interrupt()`.
5. **Force a revision:** in `06`, make the writer output a bad first draft (for example only the first sentence) and watch the reviewer send it back. *Hint:* check `revisions` in the writer.

## Interview questions
1. **Why LangGraph instead of a simple while loop?** It gives you persistence/checkpoints, pause/resume (human-in-the-loop), branching, streaming, retries, and a visible graph, all of which you need in production.
2. **What is a reducer in LangGraph state?** It is a function that merges a node's update into the existing value. For example, `operator.add` appends to a list instead of replacing it, and `add_messages` merges chat messages.
3. **How does memory work?** A checkpointer saves the state after each step under a `thread_id`. If you invoke again with the same `thread_id`, the graph continues from the saved state.
4. **How do you implement human approval?** Call `interrupt(payload)` in a node (this needs a checkpointer). The run pauses and the caller shows the payload to a person. Then resume with `Command(resume=answer)` on the same thread.
5. **Supervisor vs swarm multi-agent?** In a supervisor setup, one central router picks the next worker, which is easy to control and audit. In a swarm, agents hand off to each other directly, which is more flexible but harder to predict.
6. **How would you deploy a LangGraph agent on AWS?** Use AgentCore Runtime (container + `BedrockAgentCoreApp`) or ECS/Fargate behind an API. Keep persistent checkpoints in RDS/DynamoDB or AgentCore Memory, use Bedrock models via `ChatBedrockConverse`, use IAM roles, and send traces to CloudWatch.
