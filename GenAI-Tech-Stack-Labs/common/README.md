# common/ — shared building blocks

Every lab imports from here, so the lab code stays short and focused on the concept being taught.

| File | What it gives you |
|------|-------------------|
| `config.py` | Reads `.env` / environment: backend, model IDs, region, prices |
| `llm.py` | `get_llm()` → one `chat()` / `stream()` / `ask()` API for **Bedrock (Converse API), OpenAI, Ollama, Mock** |
| `embeddings.py` | `get_embedder()`, `cosine()`, `SimpleVectorStore`, `chunk_text()` |
| `lc_models.py` | `get_chat_model()` / `get_lc_embeddings()` → real LangChain objects for LangChain/LangGraph labs |
| `mock_llm.py` | Offline rule-based "LLM" so everything runs with no cloud account |
| `selftest.py` | `python -m common.selftest` checks your setup |

## The neutral message format

```python
{"role": "user", "content": "text"}
{"role": "assistant", "content": "", "tool_calls": [{"id": "call_1", "name": "get_weather", "args": {"city": "Paris"}}]}
{"role": "tool", "tool_call_id": "call_1", "content": "18C sunny"}
```
`llm.py` converts this to the Bedrock Converse format (`toolUse` / `toolResult` blocks) or to the OpenAI format for you.
Read `BedrockLLM._to_converse()` to see the real Bedrock request shape.

## Tool format

```python
{"name": "get_weather", "description": "Get current weather for a city",
 "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}
```

## How the mock model behaves (important when running offline)

The mock is **not intelligent**. It follows keyword rules, but it is deterministic and free:

1. **Tools given** → it picks the tool whose name and description best match the user text, then fills arguments:
   IDs like `ORD-123`, cities after "in/for/at", math expressions, 3-letter currency codes, numbers, and `enum` options.
   After a tool result, it calls another matching tool if the question contains "and/also/then". Otherwise it answers
   `Based on the tool results: ...`.
2. **JSON requested** (prompt contains "JSON" and an example `{...}` object) → it returns JSON with the same keys.
   `"a|b|c"` string values are treated as options, `sentiment` is detected from words, and a numeric `score` is a 1–5 overlap
   score between `<answer>` and `<context>`/`<reference>`/`<expected>`.
3. **`<context>...</context>` or `Context:`** → it returns the 1–2 context sentences that best match the question, or
   "I don't know based on the provided context."
4. Text containing **"summar"** → it returns sentences from the longest paragraph.
5. Otherwise → a short built-in definition (RAG, embedding, token, agent, MCP...) or a generic reply.
   `temperature > 0` adds randomness.

Mock embeddings hash keywords (with a few synonyms such as money→refund and vacation→leave) plus character trigrams.

**When you have Bedrock access**, run `aws sso login --profile <p>` and set `GENAI_BACKEND=bedrock` and `AWS_PROFILE=<p>`.
The same scripts then call real models.
