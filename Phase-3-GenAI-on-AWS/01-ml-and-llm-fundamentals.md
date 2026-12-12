# Module 3.1 — ML and LLM Fundamentals

> Phase 3 · GenAI on AWS | Level: Beginner → Advanced | Est. time: 8 hours

---

## Why this matters for an FDE

As a Forward Deployed Engineer you sit in a room (or a call) with a customer's CTO, their security team, and their developers. They will ask questions like:

- "Why did the model give a different answer when I asked the same question twice?"
- "Why is our bill so high this month?"
- "Can we just fine-tune the model on our 10,000 PDFs?"
- "Why does it make up policy numbers that do not exist?"

You cannot answer these questions if the model is a "black box" to you. You do **not** need to be a research scientist. But you **do** need a clear mental model of:

1. What a Large Language Model (LLM) actually does (predict the next token).
2. What knobs you can turn (temperature, top-p, max tokens, context).
3. What the model cannot do (know private data, be 100% factual, have unlimited memory).
4. How to choose between models for **quality vs. latency vs. cost**.

This module gives you that foundation. Every later module (prompting, Bedrock, RAG, agents) builds on it.

---

## Learning objectives

By the end of this module you will be able to:

- [ ] Explain machine learning, training, and inference in plain English to a non-technical stakeholder.
- [ ] Describe how a neural network learns using weights, loss, and gradient descent (intuition only).
- [ ] Explain the transformer architecture and the idea of "attention" using an analogy.
- [ ] Count tokens approximately and explain why tokens drive both cost and limits.
- [ ] Explain the context window and what happens when you exceed it.
- [ ] Tune `temperature`, `top_p`, and `max_tokens` for different use cases.
- [ ] Explain what an embedding is and why it is useful for search.
- [ ] Compare pre-training, fine-tuning, instruction tuning, and RLHF.
- [ ] Compare model families on Amazon Bedrock: Claude, Llama, Mistral, Amazon Nova, Titan, Cohere.
- [ ] Explain hallucinations, why they happen, and at least four ways to reduce them.
- [ ] Do a back-of-the-envelope latency and cost estimate for a GenAI workload.

---

## Part 1 — Basics

### 1.1 What is Machine Learning (ML)?

**Traditional programming:** You write rules. The computer follows them.

```
Input data  +  Rules (your code)  ───►  Output
```

**Machine learning:** You give examples (inputs + correct outputs). The computer *finds* the rules itself.

```
Input data  +  Correct outputs (examples)  ───►  Learned rules ("model")
```

**Analogy — learning to spot a fake currency note.**
A bank teacher does not give a new cashier a 200-page rulebook. Instead, the cashier sees 1,000 real notes and 1,000 fake notes. After some time, the cashier "just knows". That "just knowing" is the model.

Three big types of ML:

| Type | What you give it | Example | FDE relevance |
|---|---|---|---|
| Supervised | Inputs + labels | Email → spam / not spam | Classic classifiers, fraud detection |
| Unsupervised | Inputs only | Group customers into segments | Clustering, anomaly detection |
| Self-supervised | Raw data; labels come from the data itself | Hide the next word, ask the model to guess it | **This is how LLMs are pre-trained** |

Two phases you must never confuse:

| Phase | What happens | Who pays | How often |
|---|---|---|---|
| **Training** | Model learns weights from data | Model provider (Anthropic, Meta, Amazon...) | Rarely, very expensive (millions of $) |
| **Inference** | Model uses learned weights to answer a new input | **You / the customer** (per token) | Every request |

On Amazon Bedrock, you almost always only do **inference**. That is why Bedrock pricing is "per 1,000 / per million tokens".

### 1.2 Neural networks — the intuition

A neural network is a big mathematical function with millions or billions of adjustable numbers called **weights** (also called **parameters**).

```
 Inputs          Hidden layers                 Output
 ┌───┐        ┌───┐      ┌───┐
 │x1 │──w──►  │ h │──w─► │ h │ ──w──►   ┌──────────┐
 │x2 │──w──►  │ h │──w─► │ h │ ──w──►   │ "spam"   │
 │x3 │──w──►  │ h │──w─► │ h │ ──w──►   │ 0.93     │
 └───┘        └───┘      └───┘          └──────────┘
```

How it learns (training loop):

1. **Forward pass:** give an input, compute a prediction.
2. **Loss:** measure how wrong the prediction is (a single number; lower is better).
3. **Backward pass (backpropagation):** compute how each weight contributed to the error.
4. **Gradient descent:** nudge every weight a tiny bit in the direction that reduces the error.
5. Repeat billions of times.

**Analogy:** You are blindfolded on a hill and want to reach the valley. You feel the slope with your foot and take a small step downhill. Repeat. The "slope" is the gradient; the "step size" is the learning rate.

When someone says "Llama 3.1 70B", the **70B** means **70 billion parameters**. More parameters usually means more capability, but also more memory, more latency, and more cost.

Here is a tiny runnable example — a "neural network" with one weight learning `y = 2x`:

```python
# tiny_gradient_descent.py  — Python 3.11+, no libraries needed
data = [(1, 2), (2, 4), (3, 6), (4, 8)]   # (x, y) pairs, true rule is y = 2x
w = 0.0                                    # start with a wrong weight
learning_rate = 0.01

for epoch in range(200):
    grad = 0.0
    for x, y in data:
        pred = w * x                       # forward pass
        error = pred - y                   # how wrong we are
        grad += 2 * error * x              # derivative of (pred - y)^2 w.r.t. w
    grad /= len(data)
    w -= learning_rate * grad              # gradient descent step
    if epoch % 50 == 0:
        print(f"epoch={epoch:3d}  w={w:.4f}")

print(f"final w = {w:.4f}")
```

Sample output:

```
epoch=  0  w=0.3000
epoch= 50  w=1.9995
epoch=100  w=2.0000
epoch=150  w=2.0000
final w = 2.0000
```

An LLM does exactly this idea, just with billions of weights and trillions of words.

### 1.3 What is a Large Language Model (LLM)?

An LLM is a neural network trained to do one thing: **predict the next token** given all previous tokens.

```
Input:  "The capital of India is"
Model:  next-token probabilities
           " New"     0.91
           " Delhi"   0.04
           " a"       0.02
           ...
Pick " New" → append → "The capital of India is New"
Repeat → " Delhi" → "." → <end>
```

This is called **autoregressive generation**: generate one token, add it to the input, generate the next. This is why:

- Long answers take longer (one token at a time).
- Output tokens cost more than input tokens (each requires a full model step).
- Streaming is possible (you can show tokens as they are produced).

> **Key insight for customers:** An LLM is not a database. It does not "look up" facts. It produces the most *plausible* continuation. Plausible is usually correct — but not always. That gap is called **hallucination**.

### 1.4 Tokens and tokenization

Models do not read characters or words. They read **tokens** — chunks of text from a fixed vocabulary (often 32k–200k entries).

```
Text:    "Bedrock is unbelievable!"
Tokens:  ["Bed", "rock", " is", " un", "believ", "able", "!"]
IDs:     [ 8466,  4115,   374,  653,  32898,   481,    0 ]
```

Rules of thumb for English (they vary per model/tokenizer):

| Unit | Approx tokens |
|---|---|
| 1 token | ~4 characters, ~0.75 words |
| 100 words | ~130 tokens |
| 1 page of A4 text (~500 words) | ~650–700 tokens |
| 100-page PDF | ~65,000–70,000 tokens |

**Important for Indian customers:** Hindi, Tamil, Telugu and other non-Latin scripts often use **2–4x more tokens** for the same meaning, because the tokenizer saw less of those languages. This directly increases cost and latency. Always measure with real data.

Why tokens matter:

1. **Cost** — Bedrock charges per input token and per output token.
2. **Limits** — every model has a maximum context window (in tokens).
3. **Latency** — more output tokens = more time.

You can see exact token counts from Bedrock. The Converse API returns `usage`:

```python
# count_tokens.py
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

resp = brt.converse(
    modelId="amazon.nova-lite-v1:0",   # check the Bedrock console for current IDs
    messages=[{"role": "user", "content": [{"text": "Say hello in Hindi and Tamil."}]}],
    inferenceConfig={"maxTokens": 100},
)
print(resp["output"]["message"]["content"][0]["text"])
print(resp["usage"])   # token counts used for billing
```

Sample output:

```
Hindi: नमस्ते (Namaste)
Tamil: வணக்கம் (Vanakkam)
{'inputTokens': 9, 'outputTokens': 24, 'totalTokens': 33}
```

A quick offline estimator (approximate; good for planning, not billing):

```python
def estimate_tokens(text: str) -> int:
    """Very rough English estimate: ~4 characters per token."""
    return max(1, len(text) // 4)

print(estimate_tokens("A typical insurance claim form has around 800 words." * 10))
# -> 130
```

### 1.5 Context window

The **context window** is the maximum number of tokens the model can "see" at once: system prompt + conversation history + retrieved documents + **the output it generates**.

```
┌────────────────────── Context window (e.g. 200,000 tokens) ─────────────────────┐
│ System prompt │ Chat history │ Retrieved docs (RAG) │ User question │ Output ... │
└─────────────────────────────────────────────────────────────────────────────────┘
```

Typical sizes (check model cards — they change):

| Model family | Typical context window |
|---|---|
| Anthropic Claude 3.x / 4.x | 200K tokens (some newer versions offer more) |
| Amazon Nova Pro / Lite | 300K tokens |
| Amazon Nova Micro | 128K tokens |
| Meta Llama 3.1 / 3.2 / 3.3 | 128K tokens |
| Mistral Large 2 | 128K tokens |
| Cohere Command R / R+ | 128K tokens |

What happens if you exceed it? The API returns a `ValidationException` (input too long). The model does **not** silently drop text — your application must decide what to cut.

Important truths about long context:

- **Bigger is not free.** You pay for every input token on every call.
- **Lost in the middle.** Models often pay more attention to the beginning and end of long contexts. Facts buried in the middle can be missed.
- **Latency grows** with input size (time-to-first-token increases).
- The model has **no memory between API calls**. "Chat memory" is just your app re-sending the history each time.

### 1.6 Temperature, top-p, and max tokens

When the model picks the next token, it has a probability for every token in its vocabulary. **Sampling parameters** control how it picks.

| Parameter | What it does | Low value | High value |
|---|---|---|---|
| `temperature` (0–1 on most Bedrock models) | Sharpens or flattens the probabilities | Predictable, repetitive, "safe" | Creative, varied, more risk |
| `topP` (0–1) | Only sample from the smallest set of tokens whose probabilities add up to P | Few choices | Many choices |
| `maxTokens` | Hard cap on output length | Short / may cut off | Long / more cost |
| `stopSequences` | Stop when this text appears | — | — |

**Analogy — ordering food:**
- Temperature 0 → you always order your favourite dish.
- Temperature 1 → you sometimes try the special of the day.
- Top-p 0.9 → you only consider dishes that together make up 90% of what people order (ignore the weird ones).

```
Next-token probabilities for: "The claim was"

token        prob   temperature=0.2   temperature=1.0
" approved"  0.55   → ~0.90           → 0.55
" rejected"  0.30   → ~0.09           → 0.30
" pending"   0.10   → ~0.01           → 0.10
" purple"    0.05   → ~0.00           → 0.05
```

Recommended starting points:

| Use case | temperature | topP | Why |
|---|---|---|---|
| Data extraction, classification, JSON output | 0.0–0.2 | 0.9–1.0 | Want consistency |
| RAG Q&A over documents | 0.0–0.3 | 0.9 | Stay close to sources |
| Customer support replies | 0.3–0.5 | 0.9 | Natural but controlled |
| Marketing copy, brainstorming | 0.7–1.0 | 0.95 | Want variety |

> Tip: Change **either** temperature **or** top-p, not both at once. Anthropic recommends adjusting only one. Note that `temperature=0` reduces randomness but does **not** guarantee identical outputs every time.

Try it yourself:

```python
# temperature_demo.py
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"   # check console for current IDs

def ask(temp: float) -> str:
    resp = brt.converse(
        modelId=MODEL_ID,
        messages=[{"role": "user", "content": [{"text": "Give a one-line tagline for a telecom company in India."}]}],
        inferenceConfig={"temperature": temp, "maxTokens": 60},
    )
    return resp["output"]["message"]["content"][0]["text"].strip()

for t in (0.0, 1.0):
    print(f"--- temperature={t}")
    for _ in range(3):
        print(" ", ask(t))
```

Sample output:

```
--- temperature=0.0
  Connecting India, One Call at a Time.
  Connecting India, One Call at a Time.
  Connecting India, One Call at a Time.
--- temperature=1.0
  Stay Connected, Stay Ahead – Bharat's Network.
  Har Dil, Har Ghar, Connected.
  Your Voice, Our Network, One India.
```

---

## Part 2 — Intermediate

### 2.1 Transformers and attention — the intuition

Before 2017, language models read text one word at a time (RNNs, LSTMs) and forgot things over long sentences. The **transformer** (paper: *"Attention Is All You Need"*, 2017) changed that. Every modern LLM (Claude, Llama, Nova, Mistral) is a transformer.

**Core idea — self-attention:** When the model processes a word, it looks at *every other word* in the context and decides how much each one matters.

```
Sentence: "The bank approved the loan because it had enough collateral."

When processing "it", attention weights might look like:

   The   bank  approved  the  loan  because  it  had  enough  collateral
   0.01  0.08    0.03    0.01 0.72   0.02   --  0.02  0.03     0.08
                                ▲
                      "it" mostly refers to "loan"
```

**Analogy — a meeting room.** Every word is a person in a meeting. Each person asks a **question** (Query), everyone else holds up a **name card** describing what they know (Key), and each person also has **information** to share (Value). You listen most to the people whose name card best matches your question.

- **Query (Q):** "What am I looking for?"
- **Key (K):** "What do I contain?"
- **Value (V):** "Here is my information."
- Attention score = how well Q matches K → used to take a weighted mix of V.

A simplified transformer block:

```
           Input tokens
                │
        ┌───────▼────────┐
        │ Token embedding│  (+ position information)
        └───────┬────────┘
                │
   ┌────────────▼─────────────┐
   │  Multi-head self-attention│  ← many "attention heads" look for different patterns
   └────────────┬─────────────┘    (grammar, references, topic...)
                │
   ┌────────────▼─────────────┐
   │  Feed-forward network     │  ← "thinking" / storing knowledge
   └────────────┬─────────────┘
                │
        repeat N times (e.g. 32–120 layers)
                │
   ┌────────────▼─────────────┐
   │  Output: probability for  │
   │  every token in vocabulary│
   └──────────────────────────┘
```

Why this matters practically:

- Attention compares every token with every other token → cost grows roughly with the **square** of context length. This is why long inputs are slower and more expensive.
- Attention lets the model use information anywhere in the prompt — which is why putting documents in the prompt (RAG) works.
- **Decoder-only** transformers (GPT, Claude, Llama) generate text. **Encoder** models (like BERT, and many embedding models) produce vector representations for search and classification.

A tiny attention calculation with NumPy (for intuition only):

```python
# attention_toy.py  — pip install numpy
import numpy as np

np.random.seed(0)
tokens = ["the", "loan", "it"]
d = 4                                   # tiny embedding size
X = np.random.randn(3, d)               # 3 token vectors

Wq, Wk, Wv = (np.random.randn(d, d) for _ in range(3))
Q, K, V = X @ Wq, X @ Wk, X @ Wv

scores = Q @ K.T / np.sqrt(d)           # how much each token attends to each other token
weights = np.exp(scores) / np.exp(scores).sum(axis=1, keepdims=True)  # softmax
output = weights @ V                    # weighted mix of values

for tok, row in zip(tokens, weights):
    print(f"{tok:>5}: " + "  ".join(f"{w:.2f}" for w in row))
```

Sample output (random weights, so the numbers are not meaningful — the shape is the point):

```
  the: 0.21  0.49  0.30
 loan: 0.08  0.80  0.12
   it: 0.35  0.40  0.25
```

Each row sums to 1.0. A trained model learns `Wq`, `Wk`, `Wv` so that "it" puts high weight on "loan".

### 2.2 Embeddings

An **embedding** is a list of numbers (a vector) that represents the *meaning* of a piece of text (or an image). Texts with similar meaning have vectors that are close together.

```
"How do I reset my SIM PIN?"       → [0.12, -0.44, 0.91, ... 1024 numbers]
"I forgot my SIM card PIN"         → [0.10, -0.41, 0.88, ...]   ← very close
"What is the GST rate on gold?"    → [-0.73, 0.20, -0.05, ...]  ← far away
```

**Analogy:** A map of a city. Similar shops (all jewellery shops) are in the same street. Embeddings put similar meanings in the same "street" of a high-dimensional map.

You will use embeddings for semantic search, RAG, clustering, deduplication, and classification. Module 3.4 covers them deeply. Quick taste:

```python
# embed_taste.py
import boto3, json, math

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

def embed(text: str) -> list[float]:
    resp = brt.invoke_model(
        modelId="amazon.titan-embed-text-v2:0",
        body=json.dumps({"inputText": text, "dimensions": 512, "normalize": True}),
    )
    return json.loads(resp["body"].read())["embedding"]

def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))  # vectors are normalized, so dot = cosine

q = embed("How do I reset my SIM PIN?")
print(round(cosine(q, embed("I forgot my SIM card PIN")), 3))
print(round(cosine(q, embed("What is the GST rate on gold?")), 3))
```

Sample output:

```
0.781
0.092
```

### 2.3 How LLMs are built: pre-training, fine-tuning, RLHF

```
┌──────────────────┐   ┌───────────────────────┐   ┌──────────────────────┐   ┌───────────────┐
│ 1. Pre-training  │──►│ 2. Instruction tuning │──►│ 3. RLHF / RLAIF /    │──►│ Released model│
│ Trillions of     │   │ (supervised           │   │    preference tuning │   │ e.g. Claude,  │
│ tokens of text,  │   │  fine-tuning, SFT)    │   │ Humans rank answers; │   │ Llama-Instruct│
│ predict next     │   │ Q&A pairs, follow     │   │ model learns to be   │   │               │
│ token            │   │ instructions          │   │ helpful, harmless    │   │               │
└──────────────────┘   └───────────────────────┘   └──────────────────────┘   └───────────────┘
   "Base model"           "Instruct model"            "Aligned model"
   Knows language,        Follows instructions        Polite, refuses harmful
   facts, code            in chat format              requests, better style
```

| Stage | Data | Cost | Who does it | Can the customer do it on AWS? |
|---|---|---|---|---|
| Pre-training | Trillions of tokens | $10M–$100M+ | Model providers | Rarely (SageMaker HyperPod for very large orgs) |
| Continued pre-training | Large unlabeled domain text | High | Customer | Yes — Bedrock (selected models), SageMaker |
| Fine-tuning (SFT) | 100s–10,000s of labeled prompt/response pairs | Medium | Customer | Yes — Bedrock custom models, SageMaker |
| RLHF / DPO | Human preference pairs | Medium-High | Provider, sometimes customer | SageMaker (advanced) |
| Distillation | Teacher model outputs | Medium | Customer | Yes — Bedrock Model Distillation |

**FDE rule of thumb — try in this order:**

```
1. Prompt engineering   (hours, almost free)
2. RAG                  (days, adds knowledge)
3. Fine-tuning          (weeks, changes style/format/behaviour)
4. Continued pre-training / training from scratch (rarely justified)
```

**Fine-tuning teaches *behaviour/format*; RAG gives *knowledge*.** A very common customer mistake is "let's fine-tune on our PDFs so the model knows our policies". This is usually wrong: fine-tuning does not reliably store facts, the facts go stale, and you lose citations. Use RAG for knowledge.

### 2.4 Model families on Amazon Bedrock

Bedrock gives one API to many providers. Model lists change often — **always check the Bedrock console → Model catalog** for current models, regions, and IDs.

| Family | Provider | Strengths | Typical FDE use | Example model IDs (verify in console) |
|---|---|---|---|---|
| **Claude** (Haiku, Sonnet, Opus) | Anthropic | Strong reasoning, coding, long context, tool use, careful instruction following | Agents, complex extraction, RAG answers, code | `anthropic.claude-3-5-sonnet-20240620-v1:0`, `anthropic.claude-3-haiku-20240307-v1:0` |
| **Amazon Nova** (Micro, Lite, Pro, Premier) | Amazon | Very good price/performance, multimodal (Lite/Pro), fast | High-volume summarization, classification, multimodal docs | `amazon.nova-micro-v1:0`, `amazon.nova-lite-v1:0`, `amazon.nova-pro-v1:0` |
| **Amazon Titan** | Amazon | Embeddings, image generation | Embeddings for RAG | `amazon.titan-embed-text-v2:0` |
| **Llama** (3.x, 4) | Meta | Open weights, can be fine-tuned, self-hosted elsewhere too | Customers wanting open models, portability | `meta.llama3-1-70b-instruct-v1:0` |
| **Mistral** (Large, Small, Mixtral) | Mistral AI | Efficient, good multilingual (European languages) | Cost-sensitive workloads | `mistral.mistral-large-2407-v1:0` |
| **Cohere** (Command R/R+, Embed, Rerank) | Cohere | RAG-oriented, multilingual embeddings, reranking | Embeddings + reranking in search | `cohere.command-r-plus-v1:0`, `cohere.embed-multilingual-v3` |

Many newer models are only callable through **cross-region inference profiles** whose IDs start with a geography prefix, e.g. `us.anthropic.claude-3-5-sonnet-20240620-v1:0` or `apac.amazon.nova-pro-v1:0`. You will learn these in Module 3.3.

How to choose (decision table):

| Requirement | Lean towards |
|---|---|
| Hardest reasoning, multi-step agents, code | Claude Sonnet / Opus class |
| Very high volume, simple tasks, lowest cost | Nova Micro / Nova Lite / Claude Haiku |
| Images, scanned documents, charts as input | Claude 3.x+ (vision), Nova Lite / Pro |
| "We must be able to run the same model outside AWS" | Llama, Mistral (open weights) |
| Multilingual embeddings (Hindi, Tamil...) | Cohere Embed Multilingual, Titan Embed v2 (multilingual) |
| Re-ranking search results | Cohere Rerank, Amazon Rerank |

> **Never pick a model by reputation alone.** Build a small evaluation set (30–100 real examples from the customer), run 2–3 candidate models, and compare quality, latency, and cost. Module 3.10+ covers evaluation in depth.

### 2.5 Hallucinations

A **hallucination** is a confident answer that is false or not supported by the given sources.

Why it happens:

1. The model predicts *plausible* tokens, not *verified* facts.
2. It has no access to private or recent data (knowledge cutoff).
3. The prompt is vague, or asks something the model cannot know.
4. Training rewarded confident-sounding answers.
5. Long contexts — relevant facts are "lost in the middle".

Example:

```
User:  What is the claim settlement ratio of SuperSecure Insurance for FY2024?
Model: SuperSecure Insurance had a claim settlement ratio of 97.8% in FY2024.
       ← invented number; the company may not even exist
```

How to reduce hallucinations (you will apply all of these in later modules):

| Technique | How it helps | Module |
|---|---|---|
| RAG (ground answers in retrieved documents) | Model answers from real text | 3.5, 3.6 |
| "If the answer is not in the context, say *I don't know*" | Gives the model permission to refuse | 3.2 |
| Ask for citations / quotes | Forces grounding; easy to verify | 3.2, 3.5 |
| Lower temperature | Less random sampling | 3.1 |
| Structured output + validation | Catch impossible values in code | 3.2 |
| Bedrock Guardrails contextual grounding check | Automatically blocks ungrounded answers | Later module |
| Human-in-the-loop for high-risk decisions | Safety net | All |

> You can reduce hallucinations a lot, but you cannot make them **zero**. Always design the system so that a wrong answer is caught or has limited impact (for example, a human approves every claim rejection).

---

## Part 3 — Advanced / Production

### 3.1 Latency: what makes a call slow?

Two numbers matter:

- **TTFT — Time To First Token:** time until the first output token arrives. Driven by input size, model size, queueing.
- **Output speed (tokens/second):** how fast the rest arrives. Driven by model size and load.

```
Total latency ≈ network + TTFT + (output_tokens / tokens_per_second)

Example: TTFT 0.6s, 400 output tokens at 80 tok/s
         ≈ 0.6 + 5.0 = ~5.6 seconds
```

Levers to reduce latency:

| Lever | Effect |
|---|---|
| Smaller model (Haiku / Nova Micro / Lite) | Faster TTFT and higher tokens/s |
| Fewer output tokens (ask for concise answers, set `maxTokens`) | Biggest win for total time |
| Fewer input tokens (trim history, retrieve fewer chunks) | Lower TTFT |
| **Streaming** (`converse_stream`) | Same total time, but user sees text immediately — feels much faster |
| Prompt caching | Lower TTFT and cost for repeated long prefixes |
| Latency-optimized inference (selected models/regions) | Faster, at a higher price |
| Run independent calls in parallel | Lower wall-clock time |

Measure latency yourself — the Converse API returns `metrics.latencyMs`:

```python
# latency_compare.py
import time
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
PROMPT = "Summarize in 3 bullet points: Customer called about a dropped call issue in Pune for 3 days."

for model_id in ["amazon.nova-micro-v1:0", "anthropic.claude-3-haiku-20240307-v1:0",
                 "anthropic.claude-3-5-sonnet-20240620-v1:0"]:
    start = time.perf_counter()
    resp = brt.converse(
        modelId=model_id,
        messages=[{"role": "user", "content": [{"text": PROMPT}]}],
        inferenceConfig={"maxTokens": 200, "temperature": 0},
    )
    wall = time.perf_counter() - start
    u = resp["usage"]
    print(f"{model_id:45s} server={resp['metrics']['latencyMs']:5d}ms "
          f"wall={wall*1000:6.0f}ms in={u['inputTokens']} out={u['outputTokens']}")
```

Sample output (your numbers will differ):

```
amazon.nova-micro-v1:0                        server=  512ms wall=   640ms in=27 out=48
anthropic.claude-3-haiku-20240307-v1:0        server=  930ms wall=  1050ms in=31 out=55
anthropic.claude-3-5-sonnet-20240620-v1:0     server= 2410ms wall=  2530ms in=31 out=61
```

### 3.2 Cost: the back-of-the-envelope formula

```
Monthly cost = requests/month × ( input_tokens × input_price + output_tokens × output_price )
```

Prices are per **1 million tokens** (illustrative on-demand list prices in us-east-1 at the time of writing — **always check the Bedrock pricing page**):

| Model | Input $/1M | Output $/1M |
|---|---|---|
| Amazon Nova Micro | ~0.035 | ~0.14 |
| Amazon Nova Lite | ~0.06 | ~0.24 |
| Amazon Nova Pro | ~0.80 | ~3.20 |
| Claude 3 Haiku | ~0.25 | ~1.25 |
| Claude 3.5 Sonnet | ~3.00 | ~15.00 |
| Titan Text Embeddings V2 | ~0.02 | — |

A cost calculator you can reuse in customer conversations:

```python
# cost_estimator.py
PRICES = {  # USD per 1M tokens — illustrative, verify on the pricing page
    "nova-micro": (0.035, 0.14),
    "nova-lite": (0.06, 0.24),
    "nova-pro": (0.80, 3.20),
    "claude-3-haiku": (0.25, 1.25),
    "claude-3.5-sonnet": (3.00, 15.00),
}

def monthly_cost(model: str, requests_per_day: int, in_tok: int, out_tok: int) -> float:
    p_in, p_out = PRICES[model]
    per_request = (in_tok * p_in + out_tok * p_out) / 1_000_000
    return per_request * requests_per_day * 30

# Telecom support bot: 50,000 chats/day, RAG prompt 3,000 tokens in, 300 out
for m in PRICES:
    print(f"{m:18s} ${monthly_cost(m, 50_000, 3_000, 300):>10,.0f} / month")
```

Sample output:

```
nova-micro         $       221 / month
nova-lite          $       378 / month
nova-pro           $     5,040 / month
claude-3-haiku     $     1,688 / month
claude-3.5-sonnet  $    20,250 / month
```

Observations you should share with the customer:

- Input tokens dominate in RAG (3,000 in vs 300 out). Reducing retrieved chunks from 10 to 5 can cut cost almost in half.
- A **model router** (cheap model for easy questions, strong model for hard ones) often saves 50–80%.
- Prompt caching, batch inference (~50% cheaper for offline jobs), and provisioned throughput change the economics — Module 3.3.

### 3.3 The quality–latency–cost triangle

```
                  Quality
                    ▲
                   / \
                  /   \     You can usually optimize two.
                 /     \    The third pays the price.
                /       \
       Latency ◄─────────► Cost
```

Patterns FDEs use to "cheat" the triangle:

| Pattern | Description |
|---|---|
| **Cascade / router** | Try a small model; escalate to a big model if confidence is low or task is complex |
| **Task decomposition** | Split work: cheap model for classification/extraction, big model only for final reasoning |
| **Caching** | Cache full responses for repeated questions (e.g. ElastiCache), use prompt caching for repeated prefixes |
| **Batch offline work** | Nightly summarization via batch inference instead of real-time |
| **Distillation / fine-tuning a small model** | Teach a small model to copy a big model on a narrow task |

### 3.4 Determinism, reproducibility, and versioning

Production systems need repeatable behaviour. Things that change outputs:

- Model version (always pin the full model ID with version, e.g. `...-20240620-v1:0`, never "latest").
- Prompt text (version your prompts — Module 3.2).
- Sampling parameters.
- Retrieved context (index changes over time).
- Model provider updates and **model deprecation** — Bedrock publishes model lifecycle dates (Active → Legacy → End-of-life). Track them and plan migrations.

Log every request with: `model_id`, `prompt_version`, `inference_config`, `input_tokens`, `output_tokens`, `latency_ms`, `stop_reason`. This is how you debug "it worked yesterday".

### 3.5 Know the `stopReason`

Every Converse response has a `stopReason`. Always check it in production code:

| stopReason | Meaning | What to do |
|---|---|---|
| `end_turn` | Model finished naturally | Normal |
| `max_tokens` | Hit your `maxTokens` limit — answer is **cut off** | Increase limit or ask for shorter output; JSON may be broken |
| `stop_sequence` | Hit one of your stop sequences | Normal if expected |
| `tool_use` | Model wants to call a tool | Run the tool, send result back (Module 3.3) |
| `guardrail_intervened` | A Bedrock Guardrail blocked content | Show safe message |
| `content_filtered` | Provider content filter blocked output | Show safe message, log |

```python
resp = brt.converse(modelId=MODEL_ID, messages=msgs, inferenceConfig={"maxTokens": 300})
if resp["stopReason"] == "max_tokens":
    # The answer is truncated. Do not parse it as complete JSON!
    raise RuntimeError("Output truncated; increase maxTokens or shorten the task")
```

---

## Real-world FDE scenario

**Customer:** A mid-size Indian health insurer, "Arogya Shield". 40,000 claims per month. Each claim has a hospital discharge summary (2–10 pages, often scanned, sometimes partly in Hindi/Marathi).

**Ask from the business:** "Use GenAI to read discharge summaries and auto-approve claims. We want to fine-tune a model on 5 years of past claims so it learns our rules."

**What the FDE did:**

1. **Reframed the problem.** Auto-*approval* is high-risk. Agreed instead on *"extract key fields + flag policy issues + draft a recommendation for a human adjuster"*. Hallucinations are inevitable; a human stays in the loop for every rejection.
2. **Pushed back on fine-tuning.** Policy rules change every year and must be cited. Fine-tuning would bake in stale rules without citations. Chose **prompting + RAG over policy documents** first. Fine-tuning is kept as a later option for output *format* only if needed.
3. **Measured tokens on real data.** Average summary = 4,200 tokens in English; Hindi/Marathi summaries averaged 2.3x more tokens. This changed the cost model by ~30%.
4. **Ran a model bake-off** on 80 labeled claims:

| Model | Field accuracy | Avg latency | Est. monthly cost |
|---|---|---|---|
| Nova Lite | 89% | 1.8s | ~$60 |
| Claude 3 Haiku | 91% | 2.1s | ~$250 |
| Claude 3.5 Sonnet | 96% | 6.5s | ~$2,900 |

5. **Decision:** A **cascade**. Nova Lite extracts fields from every claim (temperature 0, JSON output). If any required field is missing or a confidence check fails (~15% of claims), escalate to Claude 3.5 Sonnet. Blended accuracy 95%, cost ~$500/month, latency fine because processing is asynchronous (SQS + Lambda), not real time.
6. **Production hygiene:** pinned model IDs, logged `stopReason` and token usage per claim, alerts when `max_tokens` truncations rose above 1%.

**Trade-off accepted:** Slightly lower accuracy than "Sonnet for everything", in exchange for ~6x lower cost. The business accepted because humans review all flagged claims anyway.

---

## Common mistakes & how to avoid them

| Mistake | Why it hurts | How to avoid |
|---|---|---|
| Treating the LLM as a database of facts | Hallucinated policy numbers, prices, dates | Use RAG; ask for citations; validate in code |
| "Let's fine-tune on our documents" as the first step | Expensive, stale facts, no citations | Prompting → RAG → fine-tune only for behaviour/format |
| Estimating cost with words instead of tokens | Budget surprises (esp. Indian languages) | Measure `usage` on real samples |
| Ignoring output tokens in cost estimate | Output is 4–5x pricier per token | Cap `maxTokens`; ask for concise output |
| Setting temperature high for extraction | Inconsistent JSON / values | temperature 0–0.2 for structured tasks |
| Tuning temperature and top-p together | Hard to reason about effects | Change one at a time |
| Stuffing the whole context window "because it fits" | High cost, latency, lost-in-the-middle | Retrieve only relevant chunks |
| Not checking `stopReason` | Truncated JSON breaks parsers silently | Always check for `max_tokens` |
| Using unpinned / "latest" model versions | Behaviour changes without warning | Pin full model IDs; track lifecycle dates |
| Choosing a model by hype | Overpaying or under-performing | Small eval set + bake-off |
| Assuming the model remembers past calls | Broken chat experience | Your app must send history each call |

---

## Best practices / strategies

1. **Start with the biggest reasonable model to prove quality, then optimize down.** It is easier to prove value first and cut cost second.
2. **Build an eval set on day one** — even 30 real examples with expected answers. It turns opinions into numbers.
3. **Think in tokens, always.** Ask: how many input tokens, how many output tokens, how many requests per day?
4. **Design for hallucination.** Assume some answers will be wrong. Add citations, validation, and human review where impact is high.
5. **Stream user-facing responses.** Perceived latency matters more than total latency.
6. **Use the cheapest model that passes the eval.** Re-test when new models launch — the price/performance curve moves every few months.
7. **Log everything that affects output:** model ID, prompt version, parameters, token usage, latency, stop reason.
8. **Explain in business language.** "Each answer costs about ₹0.15 and takes 2 seconds" lands better than "3,000 input tokens at $0.80 per million".
9. **Know your region.** Not every model is in every region (e.g. `ap-south-1` Mumbai). Data residency requirements may force a choice; cross-region inference profiles may help but move data across regions within a geography — confirm with the customer's compliance team.

---

## Hands-on labs

> **Prerequisites:** AWS account, AWS CLI configured, Python 3.11+, `pip install boto3 numpy`. Make sure the models you use are available/enabled in your region (Bedrock console → Model access / Model catalog). **Cost:** all labs together should cost well under $1 if you follow them as written.

### Lab 1 (Easy) — Token counting across languages

**Goal:** Measure how many tokens the same sentence costs in English, Hindi, and Tamil.

**Acceptance criteria:**
- Script prints input token counts for 3 languages using the Converse API `usage` field.
- You write one sentence explaining the cost impact.

<details><summary>Solution</summary>

```python
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "amazon.nova-micro-v1:0"

texts = {
    "English": "Please share your policy number and the date of hospital admission.",
    "Hindi": "कृपया अपनी पॉलिसी संख्या और अस्पताल में भर्ती होने की तारीख साझा करें।",
    "Tamil": "உங்கள் பாலிசி எண் மற்றும் மருத்துவமனையில் சேர்ந்த தேதியைப் பகிரவும்.",
}

for lang, text in texts.items():
    resp = brt.converse(
        modelId=MODEL_ID,
        messages=[{"role": "user", "content": [{"text": text}]}],
        inferenceConfig={"maxTokens": 1},   # we only care about input tokens
    )
    print(f"{lang:8s} chars={len(text):3d} inputTokens={resp['usage']['inputTokens']}")
```

Expected pattern: Hindi and Tamil use noticeably more tokens than English for the same meaning. Conclusion: budget 2–3x tokens for Indic-language workloads and verify with real data.
</details>

### Lab 2 (Easy) — Temperature experiment

**Goal:** Show the effect of temperature on consistency.

**Acceptance criteria:**
- Run the same prompt 5 times at temperature 0 and 5 times at 1.0.
- Print how many *unique* answers you got at each temperature.

<details><summary>Solution</summary>

```python
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

def ask(temp):
    r = brt.converse(
        modelId="anthropic.claude-3-haiku-20240307-v1:0",
        messages=[{"role": "user", "content": [{"text": "Suggest a name for a UPI payments app. Reply with the name only."}]}],
        inferenceConfig={"temperature": temp, "maxTokens": 20},
    )
    return r["output"]["message"]["content"][0]["text"].strip()

for t in (0.0, 1.0):
    answers = [ask(t) for _ in range(5)]
    print(f"temperature={t}: unique={len(set(answers))} -> {answers}")
```

Expected: temperature 0 gives 1 (maybe 2) unique answers; temperature 1.0 gives 3–5.
</details>

### Lab 3 (Medium) — Model bake-off with cost and latency

**Goal:** Compare three models on 5 prompts for latency, tokens, and estimated cost.

**Acceptance criteria:**
- Table output with model, avg latency (ms), avg input/output tokens, estimated cost per 1,000 requests.
- Handles errors (e.g. model not enabled) without crashing.

<details><summary>Solution</summary>

```python
import boto3
from botocore.exceptions import ClientError
from statistics import mean

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODELS = {
    "amazon.nova-micro-v1:0": (0.035, 0.14),
    "amazon.nova-lite-v1:0": (0.06, 0.24),
    "anthropic.claude-3-haiku-20240307-v1:0": (0.25, 1.25),
}
PROMPTS = [
    "Classify the sentiment of: 'My broadband has been down for 2 days!'",
    "Extract the city from: 'I am calling from Hyderabad about my bill.'",
    "Summarize in one line: Customer wants to port number from another operator.",
    "Translate to Hindi: 'Your recharge was successful.'",
    "Is this a complaint or a query? 'What are the roaming charges in Dubai?'",
]

for model_id, (p_in, p_out) in MODELS.items():
    lat, tin, tout = [], [], []
    try:
        for p in PROMPTS:
            r = brt.converse(modelId=model_id,
                             messages=[{"role": "user", "content": [{"text": p}]}],
                             inferenceConfig={"maxTokens": 100, "temperature": 0})
            lat.append(r["metrics"]["latencyMs"])
            tin.append(r["usage"]["inputTokens"])
            tout.append(r["usage"]["outputTokens"])
    except ClientError as e:
        print(f"{model_id}: skipped ({e.response['Error']['Code']})")
        continue
    cost_per_1k = 1000 * (mean(tin) * p_in + mean(tout) * p_out) / 1_000_000
    print(f"{model_id:42s} {mean(lat):7.0f}ms in={mean(tin):5.1f} out={mean(tout):5.1f} ${cost_per_1k:.4f}/1k req")
```
</details>

### Lab 4 (Medium) — Detect truncation with `stopReason`

**Goal:** Deliberately cause truncation and handle it.

**Acceptance criteria:**
- Request a 10-item JSON list with `maxTokens=40`.
- Code detects `stopReason == "max_tokens"` and retries with a higher limit.
- Final output parses as valid JSON.

<details><summary>Solution</summary>

```python
import json
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
PROMPT = ('Return ONLY a JSON array of 10 objects with keys "city" and "state" '
          'for large Indian cities. No other text.')

def call(max_tokens):
    return brt.converse(modelId="anthropic.claude-3-haiku-20240307-v1:0",
                        messages=[{"role": "user", "content": [{"text": PROMPT}]}],
                        inferenceConfig={"maxTokens": max_tokens, "temperature": 0})

limit = 40
while True:
    r = call(limit)
    print(f"maxTokens={limit} stopReason={r['stopReason']}")
    if r["stopReason"] != "max_tokens":
        break
    limit *= 4

data = json.loads(r["output"]["message"]["content"][0]["text"])
print(len(data), "items, first:", data[0])
```
</details>

### Lab 5 (Hard) — Cost model for a customer proposal

**Goal:** Build a one-page cost estimate for a telecom support assistant: 20,000 chats/day, 4 turns per chat, each turn re-sends history (grows by ~250 tokens per turn), RAG adds 2,000 tokens per turn, output ~200 tokens.

**Acceptance criteria:**
- Python function computes total monthly input and output tokens accounting for growing history.
- Compare two models and a "router" (70% cheap, 30% strong).
- Write 3 bullet recommendations.

<details><summary>Solution</summary>

```python
def chat_tokens(turns=4, rag=2000, per_turn_growth=250, system=500, out=200):
    total_in = total_out = 0
    history = 0
    for _ in range(turns):
        total_in += system + rag + history + 50     # 50 = user question
        total_out += out
        history += per_turn_growth
    return total_in, total_out

PRICES = {"nova-lite": (0.06, 0.24), "claude-3.5-sonnet": (3.0, 15.0)}
chats_month = 20_000 * 30
tin, tout = chat_tokens()
print(f"per chat: in={tin} out={tout}")

costs = {}
for m, (pi, po) in PRICES.items():
    costs[m] = chats_month * (tin * pi + tout * po) / 1e6
    print(f"{m:18s} ${costs[m]:,.0f}/month")

router = 0.7 * costs["nova-lite"] + 0.3 * costs["claude-3.5-sonnet"]
print(f"router 70/30       ${router:,.0f}/month")
```

Recommendations: (1) summarize history after 2 turns instead of re-sending it; (2) retrieve fewer, better chunks (reranking) to shrink the 2,000-token RAG block; (3) use a router and prompt caching for the fixed system prompt.
</details>

---

## Interview questions

<details><summary>1. Explain how an LLM generates text to a non-technical business leader.</summary>

An LLM has read a huge amount of text and learned patterns of language. When you ask a question, it writes the answer one small piece (a "token") at a time, each time choosing the piece that most plausibly comes next. It is like a very well-read autocomplete. Because it chooses *plausible* text rather than looking up verified facts, it can sometimes sound confident and be wrong — so for business facts we connect it to the company's own documents (RAG) and ask it to cite sources.
</details>

<details><summary>2. What is a token and why should a customer care?</summary>

A token is a chunk of text (roughly 4 English characters). Models read and write tokens. Customers care because (1) pricing is per input and output token, (2) context window limits are in tokens, and (3) latency grows with output tokens. Non-English languages, especially Indic scripts, often need 2–3x more tokens, which affects cost estimates.
</details>

<details><summary>3. What is the difference between temperature and top-p? What would you set for invoice extraction?</summary>

Temperature reshapes the probability distribution (low = sharper, more deterministic; high = flatter, more random). Top-p restricts sampling to the smallest set of tokens whose cumulative probability reaches p. For invoice extraction I would use temperature 0 (or close), leave top-p at default, request JSON output, and validate it in code. Adjust one parameter at a time.
</details>

<details><summary>4. Explain attention in a transformer using an analogy.</summary>

Each word is like a person in a meeting. Each person has a question (query), a name card (key), and information (value). To understand itself, a word compares its question with everyone's name card, listens most to the best matches, and combines their information. That lets "it" in "the bank approved the loan because it..." connect to "loan". Practically, attention lets the model use information anywhere in the context, but its cost grows with context length.
</details>

<details><summary>5. A customer wants to fine-tune a model on their 20,000 policy documents so it can answer questions. What do you recommend?</summary>

Recommend RAG instead of (or before) fine-tuning. Fine-tuning is good for teaching behaviour, tone, or output format, but it does not reliably memorize facts, cannot cite sources, and must be redone every time documents change. RAG retrieves the relevant policy text at query time, supports citations and access control, and updates when documents update. Fine-tuning can be added later if the format or domain language still needs improvement, ideally on a smaller model to reduce cost.
</details>

<details><summary>6. What causes hallucinations and how do you mitigate them in production?</summary>

Causes: next-token prediction optimizes plausibility, not truth; missing knowledge (private/recent data); vague prompts; lost-in-the-middle in long contexts. Mitigations: RAG with good retrieval, instructions to answer only from context and say "I don't know", citations, low temperature, structured output with validation, Bedrock Guardrails contextual grounding checks, evaluation sets, and human review for high-impact decisions.
</details>

<details><summary>7. How would you reduce the cost of a RAG chatbot by 50% without hurting quality much?</summary>

Measure token breakdown first. Then: retrieve fewer but better chunks (add reranking), summarize or truncate chat history, use prompt caching for long fixed system prompts, route simple questions to a smaller model (Nova Lite/Haiku) and only hard ones to a large model, cap output length, and cache answers for frequent questions. Validate each change against an evaluation set.
</details>

<details><summary>8. What is the context window and what happens if you exceed it?</summary>

It is the maximum number of tokens the model can process in one request — including system prompt, history, documents, and the generated output. If the input is too large, Bedrock returns a validation error; the app must trim, summarize, or retrieve less. Even within the limit, very long contexts increase cost and latency and can cause the model to miss information in the middle.
</details>

<details><summary>9. Compare pre-training, fine-tuning and RLHF.</summary>

Pre-training: learn general language and knowledge by predicting the next token over trillions of tokens; extremely expensive; done by providers. Fine-tuning (SFT): train an existing model on labeled prompt/response pairs to follow instructions or a domain format; moderate cost; customers can do this on Bedrock or SageMaker. RLHF: humans rank outputs and the model is optimized to prefer better-ranked answers, improving helpfulness and safety; mostly done by providers.
</details>

---

## Self-check

1. A prompt is 1,800 words of English. Roughly how many tokens is it? *(≈2,400 tokens)*
2. Why does an output token cost more than an input token? *(Each output token requires a separate sequential generation step; input tokens are processed in parallel.)*
3. You need consistent JSON from a model. Which two settings/checks matter most? *(Low temperature; check `stopReason` is not `max_tokens`, then validate JSON.)*
4. Name two reasons a model might hallucinate even when you give it the right document. *(Lost in the middle / too much context; prompt does not instruct to rely only on context; high temperature.)*
5. Which is better for teaching a model "our company's tone of voice": RAG or fine-tuning? *(Fine-tuning or few-shot prompting — it is behaviour/style, not knowledge.)*

---

## Further reading

- Amazon Bedrock User Guide — What is Amazon Bedrock: https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html
- Supported foundation models in Amazon Bedrock: https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html
- Inference parameters for foundation models: https://docs.aws.amazon.com/bedrock/latest/userguide/model-parameters.html
- Amazon Bedrock pricing: https://aws.amazon.com/bedrock/pricing/
- Amazon Nova user guide: https://docs.aws.amazon.com/nova/latest/userguide/what-is-nova.html
- Anthropic — Models overview: https://docs.anthropic.com/en/docs/about-claude/models
- Anthropic — Reducing hallucinations: https://docs.anthropic.com/en/docs/test-and-evaluate/strengthen-guardrails/reduce-hallucinations
- "Attention Is All You Need" (Vaswani et al., 2017): https://arxiv.org/abs/1706.03762
- "Lost in the Middle: How Language Models Use Long Contexts": https://arxiv.org/abs/2307.03172
- AWS Generative AI on AWS overview: https://aws.amazon.com/generative-ai/
