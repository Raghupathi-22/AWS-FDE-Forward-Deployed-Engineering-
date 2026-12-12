# 01 — LLM Basics
Make your first LLM calls and learn the numbers that matter: tokens, parameters, latency, cost and memory.

## What is it?
A **Large Language Model (LLM)** is a program that reads text and predicts the next small piece of text (a *token*), again and again, until the answer is done.

**Analogy:** think of a very well-read colleague who has finished your sentence millions of times. You give a *message* (the question), maybe a *job description* (the system prompt), and the colleague writes a reply — and charges you per word read and per word written.

## Why use it? / What problem does it solve?
- Understand, summarise, classify, extract and write text without hand-written rules.
- One model handles many tasks — you change the prompt, not the code.
- Before building RAG, agents or anything bigger, you must understand **one call**: what you send, what comes back, how long it takes and what it costs. Customers will ask "how much will this cost per month?" on day one.

## When to use / when NOT to use
| Use an LLM when… | Do NOT use an LLM when… |
|---|---|
| Input is messy natural language (emails, chats, documents) | A simple rule/regex/SQL query gives the exact answer |
| You need summarising, drafting, classifying, extracting | You need 100% exact, repeatable maths or accounting |
| Slight wording variation is acceptable | Hard real-time latency (< 50 ms) is required |
| Volume and cost fit the budget (see `03_tokens_context_cost.py`) | Data cannot leave a boundary and no approved model exists |

## Key concepts
| Concept | Meaning | AWS mapping |
|---|---|---|
| Token | ~4 English characters; unit of input, output and billing | Bedrock returns `usage.inputTokens / outputTokens` |
| System prompt | Role + rules for the whole conversation | Converse `system=[{"text": ...}]` |
| Messages | List of `user` / `assistant` turns | Converse `messages=[...]` |
| temperature / top_p | Randomness of token choice | Converse `inferenceConfig.temperature / topP` |
| max_tokens | Hard limit on output length | `inferenceConfig.maxTokens`, `stopReason="max_tokens"` |
| Context window | Max tokens per call (input + output) | Nova Lite 300K, Claude 3.x 200K |
| Latency / TTFT | Total time / time to first token | `metrics.latencyMs`, CloudWatch `InvocationLatency` |
| Streaming | Get the answer piece by piece | `ConverseStream` API |
| Memory | LLMs are stateless; you resend history | Store history in DynamoDB / ElastiCache |
| Cost | tokens × price per 1M | Bedrock pricing page, AWS Cost Explorer |

## How it works
```
 your code                                   LLM provider (Bedrock / OpenAI / mock)
 ─────────                                   ───────────────────────────────────────
 system prompt ─┐
 history       ─┼─► [ tokenizer ] ─► input tokens ─► model predicts next token ─┐
 user message  ─┘                                     ▲                         │
                                                      └──── repeat until stop ◄─┘
                                                            (end_turn / max_tokens)
 LLMResponse ◄── text + input_tokens + output_tokens + latency_ms + stop_reason
     │
     └─► cost_usd = in_tokens × in_price/1M + out_tokens × out_price/1M
```

## Files in this lab
| Script | What it teaches |
|---|---|
| `01_first_call.py` | One call, system prompt, reading tokens / latency / stop_reason / cost, `ask()` shortcut |
| `02_parameters.py` | Temperature maths (softmax), temp 0 vs 1 repeated runs, top_p, max_tokens truncation and `stop_reason` |
| `03_tokens_context_cost.py` | Toy tokenizer, chars/4 rule, context-window budget, price table, monthly cost projection |
| `04_streaming_and_chat_memory.py` | Streaming + TTFT, multi-turn history, sliding-window memory trimming |

## How to run
From the repo root (`GenAI-Tech-Stack-Labs`):
```powershell
python 01-llm-basics\01_first_call.py
python 01-llm-basics\02_parameters.py
python 01-llm-basics\03_tokens_context_cost.py
python 01-llm-basics\04_streaming_and_chat_memory.py
```
Switch to real Amazon Bedrock:
```powershell
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
python 01-llm-basics\01_first_call.py
```
(Other options: `$env:GENAI_BACKEND="openai"` with `OPENAI_API_KEY`, or `"ollama"` with a local Ollama.)

## Sample output
Real output in mock mode (trimmed):
```
======================================================================
01 - First LLM call   [backend: mock]
======================================================================
STEP 2: Same question WITH a system prompt
Answer       : A token is a small piece of text (about 4 characters in English). LLMs read, write and bill by tokens.
STEP 3: Read the metadata - this is what you monitor in production
input_tokens   : 32   (system + messages you sent)
output_tokens  : 26   (tokens the model wrote)
stop_reason    : end_turn   (end_turn = model finished normally)
STEP 4: What would this same call cost on real models?
us.amazon.nova-lite-v1:0                         $0.00000816 per call  -> $8.16 per 1M calls
us.anthropic.claude-3-7-sonnet-20250219-v1:0     $0.00048600 per call  -> $486.00 per 1M calls
```
```
02 - Inference parameters   [backend: mock]
temperature=0.2  refund=0.99  return=0.01  exchange=0.00  banana=0.00
temperature=2.0  refund=0.47  return=0.29  exchange=0.17  banana=0.06
>> temperature = 1.0
  run 1: Sure! A Large Language Model predicts the next token; ...
  run 2: Great question. A Large Language Model predicts the next token; ...
  distinct answers: 3 of 3
max_tokens=12
  stop_reason   : max_tokens
  text          : RAG (Retrieval-Augmented Generation) retrieves relevant documents and adds them
  WARNING: answer was cut off -> raise max_tokens or ask for a shorter answer
```
```
03 - Tokens, context window and cost   [backend: mock]
'Amazon Bedrock supports serverless inference.'
   toy tokens (13): ['Amaz', 'on', 'Bedr', 'ock', 'supp', 'orts', 'serv', 'erle', 'ss', 'infe', 'renc', 'e', '.']
  TOTAL                                      10,000 tokens  (7.8% of 128,000)
  Use case        : Retail support chatbot (RAG)
  LLM calls/month : 2,400,000
  us.amazon.nova-micro-v1:0                        $      294.00 / month
  us.amazon.nova-lite-v1:0                         $      504.00 / month
  us.anthropic.claude-3-7-sonnet-20250219-v1:0     $   27,000.00 / month
```
```
04 - Streaming and chat memory   [backend: mock]
Assistant: An AI agent is an LLM in a loop that decides which tools to call, ...
TTFT: 32 ms | total: 731 ms | chunks: 24
User     : What is my name?
  [sent 5 of 9 messages, input_tokens=81]
Notice: 'my name is Ravi' was trimmed away, so a real model would say it
does not know the name. Trade-off: small window = cheap but forgetful.
```

## Real-world use cases
- **Cost estimate for a pre-sales call:** a retailer wants a support bot; you use script 03's projection to show Nova Lite ≈ $500/month vs Claude Sonnet ≈ $27K/month for the same traffic.
- **Picking parameters:** a bank's document-extraction job uses `temperature=0` for repeatable results; a marketing team's copy generator uses `0.8`.
- **Chat UX:** a telecom chatbot streams replies so users see text in < 1 s, and trims history to keep cost flat on long chats.
- **Production monitoring:** log `input_tokens`, `output_tokens`, `latency_ms`, `stop_reason` per call into CloudWatch to spot cost spikes and truncated answers.

## Best practices & common mistakes
- ✅ Always log token usage and `stop_reason`. ❌ Showing a cut-off answer because you ignored `stop_reason == "max_tokens"`.
- ✅ Use `temperature` 0–0.3 for factual/structured tasks. ❌ Changing both `temperature` and `top_p` (some Claude models reject this).
- ✅ Budget the context window; send only relevant text. ❌ "The window is 200K, let's send everything" — slower, costlier, often worse.
- ✅ Estimate cost with real token counts from a pilot. ❌ Assuming 1 word = 1 token (Hindi/other scripts can use many more tokens).
- ✅ Remember LLMs are stateless — persist history yourself. ❌ Unbounded history that grows cost every turn.
- ✅ Prices change — confirm on the provider pricing page.

## Exercises
1. In `01_first_call.py`, change the system prompt to "Answer like a pirate". What changes? *(Hint: with the mock nothing changes — run with a real backend to see the effect.)*
2. In `02_parameters.py`, run temperature `0.5` and `1.5`. *(Hint: add them to the `for temp in [...]` list; edit the softmax list too.)*
3. In `03_tokens_context_cost.py`, model a use case of 5,000 PDF summaries/day with 8,000 input and 500 output tokens each. Which model costs < $100/month?
4. In `04_streaming_and_chat_memory.py`, set `MAX_TURNS = 10`. Is "Ravi" still in the window? *(Hint: also check `MAX_TOKENS`.)*
5. Add a "summary memory": when trimming, replace dropped turns with one message `"Summary of earlier chat: ..."` created by `llm.ask("Summarize ...")`.

## Interview questions
1. **What is a token and why does it matter?** A sub-word unit (~4 chars). Models have token limits and you are billed per input and output token.
2. **Difference between temperature and top_p?** Temperature reshapes the probability distribution (flatter = more random); top_p only samples from the smallest set of tokens whose probabilities sum to p. Tune one, not both.
3. **How do you detect a truncated answer?** Check `stopReason == "max_tokens"` (Bedrock) or `finish_reason == "length"` (OpenAI), then raise the limit or ask for shorter output.
4. **How does a chatbot "remember"?** The model is stateless; the app resends history each call, trimmed by window/token budget or summarised, and stored in e.g. DynamoDB.
5. **How do you estimate monthly cost?** calls/month × (avg input tokens × input price + avg output tokens × output price) / 1M; then apply levers: smaller model, caching, batch, shorter prompts.
6. **Why stream?** Lower perceived latency (time to first token); the total time is similar but users see progress immediately.
