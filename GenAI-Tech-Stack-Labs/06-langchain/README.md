# 06 — LangChain
Build LLM apps from standard, swappable building blocks — models, prompts, parsers, tools, retrievers — connected with LCEL pipes.

## What is it?
**LangChain** is an open-source Python/JS framework that gives one common interface to many LLM providers and tools.
You write `prompt | model | parser` once, and switch from Amazon Bedrock to OpenAI or Ollama by changing configuration.

**Analogy:** LEGO for LLM apps. Every brick (prompt, model, retriever, parser) has the same "studs" (`invoke`, `batch`, `stream`), so bricks from different boxes (AWS, OpenAI, open-source) snap together.

### The LangChain ecosystem (1.x)
| Package | What it is | Use it for |
|---|---|---|
| `langchain-core` | Base interfaces: messages, `Runnable`, prompts, output parsers, tools, `Document`, `InMemoryVectorStore` | Always installed; everything builds on it |
| `langchain` | Higher-level pieces, e.g. `create_agent` (built on LangGraph) | Quick agents and common patterns |
| Integrations: `langchain-aws`, `langchain-openai`, `langchain-ollama`, ... | Provider packages: `ChatBedrockConverse`, `BedrockEmbeddings`, `AmazonKnowledgeBasesRetriever`, `ChatOpenAI`... | Talking to a specific provider |
| `langchain-text-splitters` | `RecursiveCharacterTextSplitter` and friends | Chunking documents |
| **LangGraph** | Stateful graphs: loops, branches, checkpoints/memory, human-in-the-loop | Agents and multi-step workflows (`08-langgraph`) |
| **LangSmith** | Hosted tracing, datasets, evaluation (SaaS) | Debugging and evals (alternatives on AWS: CloudWatch, X-Ray/OpenTelemetry, Bedrock Evaluations) |
| `langchain-mcp-adapters` | Use MCP server tools as LangChain tools | `09-mcp` |

## Why use it? / What problem does it solve?
- **Provider independence:** same code for Bedrock, OpenAI, Ollama — easy A/B tests and migrations.
- **Less glue code:** prompt templates, output parsing, structured output, tool schemas from Python functions, retrievers.
- **Composability:** small Runnables chained with `|` automatically get `batch`, `stream`, async and tracing.
- **Ecosystem:** hundreds of loaders, vector stores and tools; LangGraph for serious agents.

## When to use / when NOT to use
| Use LangChain when... | Prefer plain boto3 / SDK when... |
|---|---|
| You need several providers or may switch models | You only call Bedrock and want minimal dependencies (e.g. small Lambda) |
| You build RAG/agents with many parts (retrievers, tools, memory) | You need a brand-new Bedrock feature not yet in `langchain-aws` |
| You want structured output / tool calling with little code | You need full control and easy debugging of every request field |
| The team already uses LangGraph / LangSmith | Security review requires a small, audited dependency tree |
| Fast prototyping in a customer workshop | Very high-throughput, latency-critical paths where every layer counts |

Rule of thumb for an FDE: **prototype with LangChain/LangGraph, keep the core logic simple, and know the raw Bedrock `converse` request underneath** (see `common\llm.py`).

## Key concepts
| Concept | Meaning | AWS mapping |
|---|---|---|
| Chat model | `BaseChatModel` with `invoke/batch/stream` | `ChatBedrockConverse` (langchain-aws) → Bedrock **Converse API** |
| Messages | `SystemMessage`, `HumanMessage`, `AIMessage`, `ToolMessage` | Converse `system`, `user`/`assistant` roles, `toolUse`/`toolResult` blocks |
| Prompt template | `ChatPromptTemplate` with `{variables}`, `MessagesPlaceholder` | Bedrock **Prompt Management** stores versioned prompts |
| LCEL | `prompt \| model \| parser`, `RunnableParallel`, `RunnableLambda`, `RunnablePassthrough.assign` | — |
| Structured output | `with_structured_output(PydanticModel)` | Converse tool use with forced `toolChoice` |
| Tools | `@tool` functions, `bind_tools`, tool-call loop | Converse `toolConfig`; Bedrock Agents action groups; AgentCore Gateway |
| Embeddings / vector store / retriever | `get_lc_embeddings`, `InMemoryVectorStore`, `as_retriever()` | `BedrockEmbeddings` (Titan), OpenSearch / pgvector, `AmazonKnowledgeBasesRetriever` |
| Chat history | `InMemoryChatMessageHistory`, `RunnableWithMessageHistory` (deprecated → LangGraph checkpointers), `trim_messages` | DynamoDB chat history, **AgentCore Memory** |
| Tracing | callbacks / LangSmith | CloudWatch, X-Ray / OpenTelemetry, Bedrock invocation logging |

## How it works
```
                 LCEL chain (every box is a Runnable: invoke / batch / stream)
 input dict --> [RunnableLambda clean] --> [ChatPromptTemplate] --> [Chat model] --> [Parser] --> output
                                                                      |   ^
                                                    bind_tools(...)   |   |  ToolMessage(result)
                                                                      v   |
                                                                  your Python tools

 RAG chain:
 question --+--> retriever --> format_docs --> {context}
            +--> RunnablePassthrough ------> {question}  --> prompt --> model --> StrOutputParser
```

## Files in this lab
| Script | What it teaches |
|---|---|
| `01_models_and_messages.py` | `get_chat_model`, `invoke` with string / typed messages / tuples, `usage_metadata`, `batch` with `max_concurrency`, `stream` |
| `02_prompt_templates_and_lcel.py` | `ChatPromptTemplate`, `prompt \| model \| StrOutputParser`, `RunnableLambda`, `RunnablePassthrough.assign`, `RunnableParallel` |
| `03_structured_output.py` | `with_structured_output` with a Pydantic `TicketTriage` model, `Literal` enums, validators, routing, `include_raw=True` |
| `04_tools_and_tool_calling.py` | `@tool`, `bind_tools`, the manual tool-call loop with `ToolMessage`, error handling, max steps |
| `05_rag_with_langchain.py` | `Document`, text splitting (falls back to `common.chunk_text` because `langchain-text-splitters` is not installed), `InMemoryVectorStore`, retriever with score threshold, RAG chain with sources |
| `06_memory_and_chat_history.py` | Explicit history list, `RunnableWithMessageHistory` per session, `trim_messages`, long-term facts memory |

## How to run
From the repo root (`GenAI-Tech-Stack-Labs`):
```powershell
python 06-langchain\01_models_and_messages.py
python 06-langchain\02_prompt_templates_and_lcel.py
python 06-langchain\03_structured_output.py
python 06-langchain\04_tools_and_tool_calling.py
python 06-langchain\05_rag_with_langchain.py
python 06-langchain\06_memory_and_chat_history.py
```
Switch to real Bedrock (LangChain needs the AWS integration package first):
```powershell
pip install langchain-aws            # gives ChatBedrockConverse + BedrockEmbeddings
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
python 06-langchain\03_structured_output.py
```
Optional: `pip install langchain-text-splitters` to use the real `RecursiveCharacterTextSplitter` in lab 05.
OpenAI: `$env:GENAI_BACKEND="openai"; $env:OPENAI_API_KEY="..."` (uses `langchain-openai`, already installed).

## Sample output
Real output in mock mode (trimmed):
```text
======================================================================
06-langchain / 01 - Models and messages   [backend: mock]
======================================================================
[Step 2] invoke('What is an embedding?')
  type    : AIMessage
  content : An embedding is a list of numbers (a vector) that represents the meaning of text; similar meanings produce nearby vectors.
  usage   : {'input_tokens': 5, 'output_tokens': 30, 'total_tokens': 35}
[Step 4] batch() of 3 prompts in 2 ms
  Q: What is MCP?
  A: MCP (Model Context Protocol) is an open standard that lets AI apps connect to tools and data through reusable servers.

06-langchain / 02 - Prompt templates and LCEL   [backend: mock]
[Step 3] RunnableLambda + RunnablePassthrough.assign
  input : '   How long   do refunds to   UPI take?   '
  output: Refunds to UPI and wallets take 1 to 3 business days. Refunds to credit or debit cards take 5 to 7 business days.
[Step 4] RunnableParallel on one ticket
  summary   : The box was damaged and the phone screen is broken. I am very disappointed and want a replacement quickly.
  sentiment : {"sentiment": "negative"}
  length    : 161
[Step 5] Chain graph of qa_chain:
  RunnableLambda -> RunnableAssign -> ChatPromptTemplate -> MockChatModel -> StrOutputParser -> RunnableLambda

06-langchain / 03 - Structured output (ticket triage)   [backend: mock]
[Step 3] Routing table
  #  category   priority sentiment order     queue         human?
  1  delivery   low      negative  ORD-1234  Logistics     False
  2  billing    urgent   negative  ORD-5678  Finance-L1    True
  3  technical  low      neutral   None      Tech-Support  False
  4  delivery   low      positive  None      Logistics     False

06-langchain / 04 - Tools and tool calling   [backend: mock]
USER: Check order ORD-5678 and also tell me the weather in Mumbai.
   step 1: model asks for get_order_status({"order_id": "ORD-5678"})
           tool returned: Delivered on 2 Dec
   step 2: model asks for get_weather({"city": "Mumbai"})
           tool returned: 31C, humid
FINAL: Based on the tool results: Delivered on 2 Dec; 31C, humid
USER: Convert 10 GBP to JPY
   step 1: model asks for convert_currency({"amount": 10.0, "from_currency": "GBP", "to_currency": "JPY"})
           tool returned: ERROR: Unsupported pair GBP->JPY

06-langchain / 05 - RAG with LangChain   [backend: mock]
[Step 2] 21 chunks using common.chunk_text fallback (pip install langchain-text-splitters for the real one)
[Step 5] plain_retriever.invoke() -> 3 docs for 'dog in office' vs threshold retriever -> 0 docs
  Q: Is cosmetic surgery covered by health insurance?
  A: The group health insurance covers each employee for 5 lakh INR per year. Cosmetic surgery, dental treatment without hospitalisation, and spectacles are not covered.
  Q: Can I bring my dog to the office?
  A: I don't know based on the provided context.

06-langchain / 06 - Memory and chat history   [backend: mock]
[A] Explicit history list
  user: And what is a token?
        messages sent=6  input_tokens=92
[B] RunnableWithMessageHistory with two sessions
  session 'ravi' stores 4 messages: ['human', 'ai', 'human', 'ai']
  session 'priya' stores 2 messages: ['human', 'ai']
[C] Trim long history (keep system + last 4 messages)
  before: 13 messages -> after: 5 messages
  kept  : ['You are a tutor.', 'question 5', 'answer 5', 'question 6', 'answer 6']
[D] Long-term facts memory
  user: What is my name?
  ai  : The user's name is Ravi.
```

## Real-world use cases
- **Support ticket triage** (lab 03): classify, extract order IDs and route to queues in a retail or telecom contact centre (often with Amazon Connect).
- **Internal policy assistant** (lab 05): RAG over HR/IT policies; swap `InMemoryVectorStore` for `AmazonKnowledgeBasesRetriever`.
- **Order-status / operations copilots** (lab 04): tools that call internal APIs; later moved to LangGraph or Bedrock AgentCore for production.
- **Model bake-off for a customer:** the same chain run against Nova, Claude and Llama on Bedrock to compare quality, latency and cost.
- **Multi-user chat apps** (lab 06): per-session memory stored in DynamoDB, trimmed to control cost.

## Best practices & common mistakes
- ✅ Keep prompts in `ChatPromptTemplate`s (versioned, testable); use `<context>`/`<question>` tags for RAG.
- ✅ Use `with_structured_output` + Pydantic validators instead of parsing free text with regex.
- ✅ Cap tool loops (`max_steps`) and return tool errors to the model as `ToolMessage`s.
- ✅ Use `batch(..., config={"max_concurrency": N})` to respect Bedrock quotas; add retries/backoff.
- ✅ Pin package versions — LangChain moves fast (e.g. `RunnableWithMessageHistory` is deprecated in 1.x in favour of LangGraph persistence).
- ✅ Turn on tracing (LangSmith or OpenTelemetry → CloudWatch/X-Ray) from day one.
- ❌ Hiding everything behind deep abstractions you cannot debug — know the raw Converse request.
- ❌ Unbounded chat history (cost grows every turn, context limit errors).
- ❌ Letting tools change data (refunds, deletes) without validation, permissions and human approval.
- ❌ Importing from old paths (`langchain.chat_models`, `langchain.text_splitter`) — in 1.x use `langchain_core`, `langchain_aws`, `langchain_text_splitters`.

## Exercises
1. In `02`, add a third branch to the `RunnableParallel` that extracts the order id with a `RunnableLambda` + regex.
2. In `03`, add a `language: Literal["en", "hi", "te"]` field and a ticket in Hinglish. *Hint: test with a real model; the mock picks the first option.*
3. In `04`, add a `create_refund(order_id, amount)` tool that refuses amounts above 10,000 INR unless `approved=True`. *Hint: validate inside the tool, not in the prompt.*
4. In `05`, install `langchain-text-splitters` and compare chunk counts with the fallback splitter.
5. In `06`, replace the regex in `remember()` with `model.with_structured_output(UserFacts)`.

## Interview questions
1. **What is LCEL?** LangChain Expression Language: composing Runnables with `|`; every chain gets `invoke`, `batch`, `stream` and async automatically.
2. **How does `with_structured_output` work on Bedrock?** It converts the Pydantic schema to a tool, forces the model to call it via Converse tool use, then validates the arguments with Pydantic.
3. **LangChain vs LangGraph?** LangChain = components and linear chains; LangGraph = stateful graphs with loops, branching, checkpoints, and human-in-the-loop — the recommended base for agents.
4. **When would you NOT use LangChain?** Small single-provider services (e.g. a Lambda calling Bedrock Converse), strict dependency/security constraints, or when you need features not yet in the integration package.
5. **Who executes a tool call?** Your code. The model only returns the tool name and arguments; you run it and send the result back as a `ToolMessage` with the matching `tool_call_id`.
6. **How do you store chat memory for many users in production?** Per-session history in a durable store (DynamoDB/Redis or LangGraph checkpointer / AgentCore Memory), trimmed or summarised, keyed by an authenticated user/session id.
