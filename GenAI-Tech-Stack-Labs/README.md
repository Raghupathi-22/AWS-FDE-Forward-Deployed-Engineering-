# GenAI Tech Stack Labs: learn by running code

Runnable, explained sample code for the whole GenAI / AWS FDE stack:

**LLM → Prompting → Bedrock → Embeddings → RAG → LangChain → Agents → LangGraph → MCP → Evals → Guardrails → LLMOps → Fine-tuning**

Each module folder has:
- a **README.md** covering what it is, why and when to use it, how it works (diagram), how to run it, real sample output, real-world use cases, best practices, exercises and interview questions
- **numbered scripts** (`01_...py`, `02_...py`) that go from basic to advanced, with comments that explain *why*

> Theory lives in [../AWS-FDE/Phase-3-GenAI-on-AWS](../AWS-FDE/Phase-3-GenAI-on-AWS/). This folder is the **hands-on code** that goes with it.

---

## The big picture: how the pieces fit together

```
                         ┌──────────────── 12 LLMOps: tracing, cost, cache, retries, A/B ────────────────┐
                         │                                                                               │
 User ─► 11 Guardrails ─►│  02 Prompting ─► 01 LLM / 03 Bedrock (Converse API)                            │─► 11 Guardrails ─► User
        (input checks)   │         ▲                    ▲                                                 │   (output checks)
                         │         │ context            │ tool calls                                      │
                         │   05 RAG ◄── 04 Embeddings   07 Agents / 08 LangGraph ◄──► 09 MCP tool servers   │
                         │   (retrieve docs)  (vectors)   (decide + act in a loop)    (standard tool access)│
                         └───────────────────────────────────────────────────────────────────────────────┘
       06 LangChain = framework that wraps all of the above      10 Evals = measure quality of every change
       13 Fine-tuning = change the model itself when prompting + RAG are not enough
```

## Modules (follow in order)

| # | Module | You will learn | Why it matters |
|---|--------|----------------|----------------|
| 01 | [llm-basics](01-llm-basics/) | First call, temperature/top-p/max_tokens, tokens & cost, streaming, chat memory | The base of everything |
| 02 | [prompting](02-prompting/) | Zero vs few-shot, JSON output + validation, templates & chaining, XML/CoT, prompt-injection defense | Cheapest way to improve quality |
| 03 | [bedrock](03-bedrock/) | Converse & ConverseStream API, tool use, throttling/retries, InvokeModel vs Converse | AWS's managed LLM service, core FDE skill |
| 04 | [embeddings](04-embeddings/) | Vectors, similarity, semantic search, chunking, vector stores & metadata | Foundation of search & RAG |
| 05 | [rag](05-rag/) | Basic RAG, citations/refusal, hybrid BM25+vector, query rewriting, Bedrock Knowledge Bases, a production RAG class | #1 enterprise GenAI pattern |
| 06 | [langchain](06-langchain/) | Models, LCEL chains, structured output, tools, RAG chain, chat history | Most popular GenAI framework |
| 07 | [agents](07-agents/) | Tool calling, agent loop from scratch, support agent with approvals, memory, workflow vs agent | LLMs that take actions |
| 08 | [langgraph](08-langgraph/) | State graphs, routing, ReAct agent, checkpointer memory, human-in-the-loop, multi-agent supervisor | Production-grade agent orchestration |
| 09 | [mcp](09-mcp/) | Build an MCP server, MCP client, MCP + LLM loop, MCP + LangGraph | Standard way to plug tools into any AI app |
| 10 | [evals](10-evals/) | Golden datasets, metrics, LLM-as-judge, retrieval metrics, regression tests in CI, Bedrock evaluation | Proves your solution works (customers ask for this) |
| 11 | [guardrails](11-guardrails/) | PII redaction, denied topics, injection detection, grounding checks, Bedrock Guardrails API | Safety & compliance |
| 12 | [llmops](12-llmops/) | Tracing, cost per tenant, exact + semantic cache, retries/fallback/circuit breaker, prompt registry + A/B, mini production API | Running GenAI in production |
| 13 | [finetuning](13-finetuning/) | When to fine-tune, dataset prep (Bedrock format), validation, LoRA from scratch (numpy), Bedrock customization job, base vs tuned eval | Changing model behaviour |

---

## Setup (one time)

```powershell
cd C:\Users\rbanoth\Desktop\LearningHub\GenAI-Tech-Stack-Labs
pip install -r requirements.txt
python -m common.selftest          # checks everything works
```

## Choose your LLM backend

All labs use one shared layer ([common/](common/)), so you pick the model provider **once**:

| Backend | How to enable | Cost |
|---------|---------------|------|
| `mock` (default when nothing else is found) | nothing to do, works offline | free (rule-based fake model, good for learning the *code flow*) |
| `bedrock` ⭐ | `aws sso login --profile <p>`, then `$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<p>"` and enable model access in the Bedrock console | pay per token |
| `openai` | `$env:OPENAI_API_KEY="sk-..."` | pay per token |
| `ollama` | install [Ollama](https://ollama.com), `ollama pull llama3.2` and `ollama pull nomic-embed-text` | free, local |

`GENAI_BACKEND=auto` (the default) tries **bedrock → openai → ollama → mock** in that order.

Other settings (environment variables, or put them in a `.env` file in this folder):

| Variable | Default | Meaning |
|----------|---------|---------|
| `AWS_REGION` | `us-east-1` | Bedrock region |
| `BEDROCK_CHAT_MODEL` | `us.amazon.nova-lite-v1:0` | Any Converse-compatible model / inference profile ID, e.g. `us.anthropic.claude-3-5-haiku-20241022-v1:0` |
| `BEDROCK_EMBED_MODEL` | `amazon.titan-embed-text-v2:0` | Embedding model |
| `BEDROCK_KB_ID` | (none) | Knowledge Base ID for `05-rag\05_bedrock_knowledge_bases.py` |
| `BEDROCK_GUARDRAIL_ID` / `BEDROCK_GUARDRAIL_VERSION` | (none) / `DRAFT` | For `11-guardrails\04_bedrock_guardrails_api.py` |
| `OPENAI_CHAT_MODEL` / `OPENAI_EMBED_MODEL` | `gpt-4o-mini` / `text-embedding-3-small` | OpenAI models |
| `OLLAMA_CHAT_MODEL` / `OLLAMA_EMBED_MODEL` | `llama3.2` / `nomic-embed-text` | Ollama models |

> ⚠️ **Mock mode** shows you exactly how the code works, but the answers come from keyword rules, not intelligence.
> Switch to Bedrock (or Ollama for free) to see real model quality. The code does not change.
> Scripts that call AWS-only APIs (Knowledge Bases, Guardrails, fine-tuning jobs) print a **DRY-RUN** of the exact request when no credentials are available.

## Choose the model dynamically (no code change)

Every script accepts these, in this priority order (first one found wins):

| Way | Example |
|-----|---------|
| In code | `get_llm(model="claude-haiku")` or `get_chat_model(model="nova-pro")` |
| Command-line flag | `python 01-llm-basics\01_first_call.py --model claude-haiku` |
| Environment variable | `$env:GENAI_MODEL="us.amazon.nova-pro-v1:0"` |
| Default | `BEDROCK_CHAT_MODEL` (and the OpenAI / Ollama equivalents) |

- **Aliases:** `nova-micro`, `nova-lite`, `nova-pro`, `claude-haiku`, `claude-sonnet`. You can also pass any full model ID or inference profile ID. Edit `MODEL_ALIASES` in [common/config.py](common/config.py) to add your own.
- **Backend and model together:** `--model ollama:llama3.2` or `$env:GENAI_MODEL="bedrock:claude-sonnet"`. You can also use `--backend bedrock` on its own.
- **Compare models in one script:**
  ```python
  for name in ["nova-lite", "nova-pro", "claude-haiku"]:
      r = get_llm(backend="bedrock", model=name).chat([{"role": "user", "content": "Explain RAG in one line"}])
      print(name, r.latency_ms, r.cost_usd, r.text)
  ```
- The mock backend ignores the model name.

## Run

```powershell
python 01-llm-basics\01_first_call.py      # one script
python run_all.py                          # every script, pass/fail summary
python run_all.py 05-rag 08-langgraph      # selected modules
```

## How to study each module (about 1–2 days each)

1. Read the module **README** sections *What / Why / When*.
2. Run each script and read its output **next to the code**.
3. Change something (prompt, k, threshold, temperature, a tool) and predict the result before you run it again.
4. Do the **Exercises**, then answer the **Interview questions** aloud.
5. Re-run with `GENAI_BACKEND=bedrock` and compare real vs mock behaviour.

## Folder layout

```
GenAI-Tech-Stack-Labs/
├── common/            shared LLM / embeddings / LangChain adapters + mock model
├── 01-llm-basics/ … 13-finetuning/   each: README.md + NN_*.py (+ data/, output/)
├── requirements.txt
└── run_all.py
```
