# Module 3.3 — Amazon Bedrock

> Phase 3 · GenAI on AWS | Level: Beginner → Advanced | Est. time: 12 hours

---

## Why this matters for an FDE

Amazon Bedrock is the **center of gravity** for GenAI on AWS. Almost every FDE engagement — chatbots, document processing, RAG, agents — will call Bedrock. Customers choose it because:

- **One API, many models** (Anthropic Claude, Amazon Nova, Meta Llama, Mistral, Cohere, and more).
- **Data privacy:** prompts and outputs are not used to train the base models and are not shared with model providers; data stays within AWS and can stay inside your VPC network path via PrivateLink.
- **Enterprise controls:** IAM, CloudTrail, KMS, VPC endpoints, Guardrails, quotas.
- **Serverless:** no GPUs to manage.

As an FDE you must write production-grade Bedrock code from memory: Converse calls, streaming, tool use, retries on throttling, least-privilege IAM, private networking, and cost choices (on-demand vs batch vs provisioned). Customers' architects and security teams will test you on exactly these.

---

## Learning objectives

- [ ] Explain what Bedrock is and how its control plane and data plane clients differ.
- [ ] Enable / verify model access and find correct model IDs and inference profile IDs.
- [ ] Call models with `InvokeModel`, `Converse`, and `ConverseStream` using boto3.
- [ ] Implement multi-turn chat and multimodal (image/document) input with Converse.
- [ ] Implement a complete tool-use (function calling) loop with Converse.
- [ ] Choose inference parameters and pass model-specific fields.
- [ ] Use cross-region inference profiles and explain their data-residency implications.
- [ ] Compare on-demand, provisioned throughput, and batch inference.
- [ ] Use prompt caching and Bedrock Prompt Management.
- [ ] Handle throttling and quotas robustly.
- [ ] Write least-privilege IAM policies and configure VPC endpoints (PrivateLink) for Bedrock.
- [ ] Estimate Bedrock cost for a workload.

---

## Part 1 — Basics

### 1.1 What is Amazon Bedrock?

**Analogy — a food court.** Instead of building your own kitchen (GPUs, model servers, scaling), you walk into a food court (Bedrock). Many restaurants (model providers) serve food through the same counter (one API), you pay per plate (per token), and the building's security (IAM, VPC, encryption) applies to all of them.

```
                         ┌─────────────────────── Amazon Bedrock ────────────────────────┐
 Your app (Lambda,       │                                                               │
 ECS, EC2, SageMaker) ──►│  bedrock-runtime  ──►  Claude | Nova | Llama | Mistral | ...  │
   boto3                 │  (Converse, InvokeModel)                                      │
                         │                                                               │
                         │  bedrock-agent-runtime ──► Knowledge Bases, Agents, Flows     │
                         │  (Retrieve, RetrieveAndGenerate, InvokeAgent)                 │
                         │                                                               │
                         │  Guardrails · Prompt Management · Evaluations · Batch jobs    │
                         └───────────────────────────────────────────────────────────────┘
```

### 1.2 The boto3 clients (memorize this table)

| boto3 client | Plane | Used for |
|---|---|---|
| `bedrock` | Control | List models, inference profiles, provisioned throughput, batch jobs, guardrails, custom models |
| `bedrock-runtime` | Data | **`converse`, `converse_stream`, `invoke_model`, `invoke_model_with_response_stream`**, `apply_guardrail` |
| `bedrock-agent` | Control | Create Knowledge Bases, data sources, agents, prompts (Prompt Management), flows |
| `bedrock-agent-runtime` | Data | `retrieve`, `retrieve_and_generate`, `invoke_agent`, `rerank`, `invoke_flow` |

```bash
pip install --upgrade boto3   # Bedrock features ship often; use a recent boto3
```

### 1.3 Model access and finding model IDs

Model availability differs per region. Historically you had to request access per model in **Bedrock console → Model access**. AWS has since simplified this so that many serverless models are available by default, while some providers (e.g. Anthropic) may require a one-time use-case form, and AWS Marketplace-based models may need a subscription. **Always check the Bedrock console for your account and region.**

List models and inference profiles with code:

```python
# list_models.py
import boto3

bedrock = boto3.client("bedrock", region_name="us-east-1")

# Foundation models that support text output and on-demand use
for m in bedrock.list_foundation_models(byOutputModality="TEXT")["modelSummaries"]:
    if "ON_DEMAND" in m.get("inferenceTypesSupported", []):
        print(f"{m['modelId']:55s} {m['providerName']}")

print("\nSystem-defined inference profiles:")
for p in bedrock.list_inference_profiles(typeEquals="SYSTEM_DEFINED")["inferenceProfileSummaries"]:
    print(" ", p["inferenceProfileId"])
```

Sample output (shortened):

```
amazon.nova-micro-v1:0                                  Amazon
amazon.nova-lite-v1:0                                   Amazon
amazon.nova-pro-v1:0                                    Amazon
anthropic.claude-3-haiku-20240307-v1:0                  Anthropic
anthropic.claude-3-5-sonnet-20240620-v1:0               Anthropic
meta.llama3-1-70b-instruct-v1:0                         Meta
mistral.mistral-large-2402-v1:0                         Mistral AI

System-defined inference profiles:
  us.anthropic.claude-3-5-sonnet-20240620-v1:0
  us.anthropic.claude-3-haiku-20240307-v1:0
  us.amazon.nova-pro-v1:0
  us.meta.llama3-2-90b-instruct-v1:0
  ...
```

Model ID anatomy:

```
anthropic . claude-3-5-sonnet-20240620 - v1 : 0
 provider      model name + date        version
us . anthropic.claude-3-5-sonnet-20240620-v1:0
^^ geography prefix = cross-region inference profile (us, eu, apac, ...)
```

> Many newer models (for example recent Claude versions) can **only** be invoked through an inference profile ID such as `us.anthropic...` or `global.anthropic...`. If you get `ValidationException: Invocation of model ID ... with on-demand throughput isn't supported`, use the inference profile ID instead.

### 1.4 Your first call — the Converse API

**Converse** is the recommended API: one consistent request/response format for all text models. You switch models by changing `modelId` only.

```python
# hello_converse.py
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

response = brt.converse(
    modelId="anthropic.claude-3-5-sonnet-20240620-v1:0",   # check console for current IDs
    system=[{"text": "You are a concise assistant for an Indian bank."}],
    messages=[
        {"role": "user", "content": [{"text": "Explain UPI in two sentences."}]}
    ],
    inferenceConfig={"maxTokens": 200, "temperature": 0.3, "topP": 0.9},
)

print(response["output"]["message"]["content"][0]["text"])
print("stopReason:", response["stopReason"])
print("usage:", response["usage"])
print("latencyMs:", response["metrics"]["latencyMs"])
```

Sample output:

```
UPI (Unified Payments Interface) is a real-time payment system developed by NPCI that lets
you transfer money instantly between bank accounts using a mobile app and a virtual payment
address. It works 24x7 and links multiple bank accounts to a single app.
stopReason: end_turn
usage: {'inputTokens': 25, 'outputTokens': 58, 'totalTokens': 83}
latencyMs: 1630
```

Converse request structure:

```
converse(
  modelId          ← model ID, inference profile ID/ARN, provisioned model ARN, or prompt ARN
  system           ← [ {text: ...}, {cachePoint: ...}? ]
  messages         ← [ {role: "user"|"assistant", content: [ContentBlock, ...]}, ... ]
  inferenceConfig  ← {maxTokens, temperature, topP, stopSequences}
  toolConfig       ← {tools: [...], toolChoice: ...}            (optional)
  guardrailConfig  ← {guardrailIdentifier, guardrailVersion, trace} (optional)
  additionalModelRequestFields ← model-specific params, e.g. {"top_k": 50}   (optional)
  promptVariables  ← when modelId is a Prompt Management ARN    (optional)
)
```

ContentBlock types you will use: `text`, `image`, `document`, `toolUse`, `toolResult`, `cachePoint`, `guardContent` (and `video` for some Nova models).

Rules for `messages`:
- Must start with a `user` message.
- Roles should alternate `user` / `assistant`.
- To continue a conversation, append the assistant's reply (`response["output"]["message"]`) and then the next user message.

### 1.5 Multi-turn chat

The model has no memory. **You** keep the history and resend it.

```python
# chat_loop.py
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "amazon.nova-lite-v1:0"
system = [{"text": "You are a friendly telecom support assistant. Keep answers under 60 words."}]
history: list[dict] = []

def chat(user_text: str) -> str:
    history.append({"role": "user", "content": [{"text": user_text}]})
    resp = brt.converse(modelId=MODEL_ID, system=system, messages=history,
                        inferenceConfig={"maxTokens": 300, "temperature": 0.4})
    assistant_msg = resp["output"]["message"]
    history.append(assistant_msg)              # keep the full assistant message
    return assistant_msg["content"][0]["text"]

print(chat("My internet is slow in the evening."))
print(chat("I already restarted the router."))   # model sees the earlier turn
```

Production tip: history grows every turn (cost!). Keep the last N turns, or summarize older turns into a short "conversation summary" text. Store history in DynamoDB keyed by session ID.

### 1.6 InvokeModel — the native API

`InvokeModel` sends the **provider's native JSON body**. Each provider has a different format. Use it when you need a feature Converse does not expose, for embeddings, image generation, or legacy code.

```python
# invoke_model_claude.py
import json
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

body = {
    "anthropic_version": "bedrock-2023-05-31",   # required for Claude on Bedrock
    "max_tokens": 200,
    "temperature": 0.3,
    "system": "You are a concise assistant.",
    "messages": [{"role": "user", "content": [{"type": "text", "text": "What is NEFT?"}]}],
}

resp = brt.invoke_model(
    modelId="anthropic.claude-3-5-sonnet-20240620-v1:0",
    body=json.dumps(body),
    contentType="application/json",
    accept="application/json",
)
result = json.loads(resp["body"].read())
print(result["content"][0]["text"])
print(result["usage"])   # {'input_tokens': ..., 'output_tokens': ...}
```

The same call for Amazon Nova uses a different body:

```python
body = {
    "schemaVersion": "messages-v1",
    "system": [{"text": "You are a concise assistant."}],
    "messages": [{"role": "user", "content": [{"text": "What is NEFT?"}]}],
    "inferenceConfig": {"maxTokens": 200, "temperature": 0.3},
}
resp = brt.invoke_model(modelId="amazon.nova-lite-v1:0", body=json.dumps(body))
result = json.loads(resp["body"].read())
print(result["output"]["message"]["content"][0]["text"])
```

### 1.7 InvokeModel vs Converse vs ConverseStream

| | InvokeModel | Converse | ConverseStream |
|---|---|---|---|
| Request format | Provider-specific JSON | Unified | Unified |
| Switch models | Rewrite body + parsing | Change `modelId` | Change `modelId` |
| Streaming | `invoke_model_with_response_stream` | No | Yes |
| Tool use | Provider-specific | Unified `toolConfig` | Unified |
| Embeddings / image gen | **Yes** | No (text/chat models) | No |
| IAM action | `bedrock:InvokeModel` | `bedrock:InvokeModel` | `bedrock:InvokeModelWithResponseStream` |
| Recommended for | Embeddings, special features | **Most chat/text work** | **User-facing chat UIs** |

---

## Part 2 — Intermediate

### 2.1 Streaming with ConverseStream

Streaming sends tokens as they are generated. Total time is similar, but users see text in ~0.5s instead of waiting 5–10s.

```python
# converse_stream.py
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

response = brt.converse_stream(
    modelId="anthropic.claude-3-haiku-20240307-v1:0",
    messages=[{"role": "user", "content": [{"text": "Write 5 tips to reduce mobile data usage."}]}],
    inferenceConfig={"maxTokens": 400, "temperature": 0.5},
)

for event in response["stream"]:
    if "contentBlockDelta" in event:
        delta = event["contentBlockDelta"]["delta"]
        if "text" in delta:
            print(delta["text"], end="", flush=True)
    elif "messageStop" in event:
        print(f"\n\n[stopReason: {event['messageStop']['stopReason']}]")
    elif "metadata" in event:
        meta = event["metadata"]
        print(f"[usage: {meta['usage']}, latencyMs: {meta['metrics']['latencyMs']}]")
```

Stream event order:

```
messageStart        {role: "assistant"}
contentBlockStart   (for tool use blocks: toolUse id + name)
contentBlockDelta   {delta: {text: "..."}}  ← many of these
contentBlockDelta   {delta: {toolUse: {input: "<partial JSON string>"}}}  ← for tools
contentBlockStop
messageStop         {stopReason: "end_turn" | "tool_use" | "max_tokens" ...}
metadata            {usage: {...}, metrics: {latencyMs: ...}}
```

To deliver the stream to a browser: API Gateway WebSocket, Lambda response streaming (Function URLs), AppSync subscriptions, or an ECS/Fargate service with Server-Sent Events.

### 2.2 Multimodal input: images and documents

Models with vision (Claude 3+, Nova Lite/Pro) accept images; many models accept documents (PDF, DOCX, CSV, etc.) through the `document` block.

```python
# multimodal.py
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")

with open("discharge_summary_page1.png", "rb") as f:
    image_bytes = f.read()
with open("policy_terms.pdf", "rb") as f:
    pdf_bytes = f.read()

resp = brt.converse(
    modelId="anthropic.claude-3-5-sonnet-20240620-v1:0",
    messages=[{
        "role": "user",
        "content": [
            {"image": {"format": "png", "source": {"bytes": image_bytes}}},  # raw bytes, boto3 handles encoding
            {"document": {"format": "pdf", "name": "policy-terms", "source": {"bytes": pdf_bytes}}},
            {"text": "From the image, extract the diagnosis. Then say if the policy document covers it."},
        ],
    }],
    inferenceConfig={"maxTokens": 500, "temperature": 0},
)
print(resp["output"]["message"]["content"][0]["text"])
```

Notes:
- Pass **raw bytes** — do not base64-encode yourself when using boto3.
- Document `name` allows only certain characters (letters, numbers, spaces, hyphens, parentheses, square brackets) — avoid dots and underscores.
- Size and count limits exist per request (images and documents) — check the Converse docs.
- For large, scanned, or high-volume documents, use Amazon Textract or Bedrock Data Automation first (Module 3.5).

### 2.3 Inference parameters

| Converse `inferenceConfig` | Meaning | Typical |
|---|---|---|
| `maxTokens` | Max output tokens | Set explicitly; protects cost |
| `temperature` | Randomness | 0–0.3 for factual work |
| `topP` | Nucleus sampling | 0.9–1.0 |
| `stopSequences` | Stop when string generated | e.g. `["</answer>"]` |

Model-specific parameters go in `additionalModelRequestFields`, and you can ask for extra response fields with `additionalModelResponseFieldPaths`:

```python
resp = brt.converse(
    modelId="anthropic.claude-3-5-sonnet-20240620-v1:0",
    messages=[{"role": "user", "content": [{"text": "Name 3 Indian rivers."}]}],
    inferenceConfig={"maxTokens": 100, "temperature": 0.5},
    additionalModelRequestFields={"top_k": 50},                 # Anthropic-specific
    additionalModelResponseFieldPaths=["/stop_sequence"],
)
```

### 2.4 Tool use (function calling) with Converse

Tool use lets the model **ask your code to run a function** (look up an order, query a database, call an API). The model never runs code itself — it returns a structured request; your app executes it and sends back the result.

```
 ┌──────┐  1. question + tool definitions   ┌───────┐
 │ App  │ ─────────────────────────────────►│ Model │
 │      │  2. stopReason=tool_use           │       │
 │      │ ◄──────── toolUse{name, input} ───│       │
 │      │  3. app runs the function         └───────┘
 │      │  4. toolResult{toolUseId, content}   ┌───────┐
 │      │ ────────────────────────────────────►│ Model │
 │      │  5. final answer (end_turn)          │       │
 │      │ ◄────────────────────────────────────│       │
 └──────┘                                      └───────┘
```

Complete working example — telecom assistant with two tools:

```python
# tool_use_loop.py
import json
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "anthropic.claude-3-5-sonnet-20240620-v1:0"   # check console for current IDs

# ---- 1. Real functions (in production: DynamoDB, APIs, etc.) ----
def get_customer_plan(mobile_number: str) -> dict:
    fake_db = {"9876543210": {"plan": "Unlimited 599", "data_left_gb": 1.2, "validity_days": 9}}
    return fake_db.get(mobile_number, {"error": "customer not found"})

def check_network_outage(pincode: str) -> dict:
    outages = {"411001": "Fiber cut near Shivajinagar, ETA 6 PM"}
    return {"pincode": pincode, "outage": outages.get(pincode, "none")}

TOOL_FUNCTIONS = {"get_customer_plan": get_customer_plan, "check_network_outage": check_network_outage}

# ---- 2. Tool definitions (JSON Schema) ----
tool_config = {
    "tools": [
        {"toolSpec": {
            "name": "get_customer_plan",
            "description": "Get the customer's current mobile plan, remaining data and validity.",
            "inputSchema": {"json": {
                "type": "object",
                "properties": {"mobile_number": {"type": "string", "description": "10-digit Indian mobile number"}},
                "required": ["mobile_number"],
            }},
        }},
        {"toolSpec": {
            "name": "check_network_outage",
            "description": "Check if there is a known network outage for a 6-digit Indian PIN code.",
            "inputSchema": {"json": {
                "type": "object",
                "properties": {"pincode": {"type": "string"}},
                "required": ["pincode"],
            }},
        }},
    ],
    "toolChoice": {"auto": {}},   # model decides; alternatives: {"any": {}} or {"tool": {"name": ...}}
}

system = [{"text": "You are a telecom support assistant. Use tools to get facts. Be brief."}]
messages = [{"role": "user", "content": [{"text":
    "My number is 9876543210 and I'm in 411001. Internet is very slow. Why?"}]}]

# ---- 3. The agent loop ----
for step in range(5):                                   # hard limit to avoid infinite loops
    resp = brt.converse(modelId=MODEL_ID, system=system, messages=messages,
                        toolConfig=tool_config, inferenceConfig={"maxTokens": 800, "temperature": 0})
    output_msg = resp["output"]["message"]
    messages.append(output_msg)                         # always append the assistant turn

    if resp["stopReason"] != "tool_use":
        print("FINAL:", output_msg["content"][0]["text"])
        break

    tool_results = []
    for block in output_msg["content"]:
        if "toolUse" in block:
            tu = block["toolUse"]
            print(f"-> model calls {tu['name']}({tu['input']})")
            try:
                result = TOOL_FUNCTIONS[tu["name"]](**tu["input"])
                tool_results.append({"toolResult": {
                    "toolUseId": tu["toolUseId"], "content": [{"json": result}], "status": "success"}})
            except Exception as e:                       # tell the model about the error
                tool_results.append({"toolResult": {
                    "toolUseId": tu["toolUseId"], "content": [{"text": str(e)}], "status": "error"}})

    messages.append({"role": "user", "content": tool_results})   # results go back as a user turn
```

Sample output:

```
-> model calls get_customer_plan({'mobile_number': '9876543210'})
-> model calls check_network_outage({'pincode': '411001'})
FINAL: Two reasons: there's a fiber cut near Shivajinagar affecting 411001 (expected fix by
6 PM), and you have only 1.2 GB data left on your Unlimited 599 plan, which may be throttled.
Service should improve after 6 PM.
```

Key rules:
- Every `toolUse` must get a matching `toolResult` with the same `toolUseId`, all in the **next user message**.
- The model may request **several tools in one turn** (parallel tool calls) — handle all of them.
- Validate tool inputs (the model can produce bad arguments). **Authorize in the tool**, not in the prompt — e.g., check that the logged-in user owns that mobile number.
- Use `status: "error"` so the model can recover gracefully. (`status` is supported by Claude models; check for others.)
- Always cap the loop.

### 2.5 Cross-region inference profiles

A **cross-region inference profile** routes your request to one of several regions in a geography to get **more throughput** and resilience during peaks.

```
                     us.anthropic.claude-3-5-sonnet-20240620-v1:0
 Your app in ───────────────► Bedrock (us-east-1, source region)
 us-east-1                          │  routes to best region in "us" set
                    ┌───────────────┼────────────────┐
                    ▼               ▼                ▼
               us-east-1       us-east-2        us-west-2
```

| Fact | Detail |
|---|---|
| ID format | `<geo>.<model-id>` e.g. `us.`, `eu.`, `apac.`; some models offer `global.` profiles |
| Cost | Priced at the source region's on-demand price (no extra routing fee) — verify on pricing page |
| Data | Stays within the geography (except `global`); logs/data at rest stay in source region |
| IAM | Must allow the inference profile ARN **and** the underlying foundation model ARNs in destination regions |
| Use | Pass the profile ID as `modelId` in Converse/InvokeModel |

> **Data residency:** For Indian customers with data-localization requirements (e.g. RBI guidance for payments data), check carefully: an `apac.` profile may route to regions outside India. Discuss with the customer's compliance team before using any cross-region profile.

You can also create **application inference profiles** (`bedrock.create_inference_profile`) that wrap a model or system profile with **cost allocation tags** — useful to track cost per team or per customer tenant.

### 2.6 Handling throttling and quotas

Bedrock enforces per-account, per-region, per-model quotas such as **requests per minute (RPM)** and **tokens per minute (TPM)**. When exceeded you get `ThrottlingException` (HTTP 429). You may also see `ServiceUnavailableException` or `ModelNotReadyException` occasionally.

Layer 1 — configure botocore retries:

```python
# resilient_client.py
import boto3
from botocore.config import Config

config = Config(
    retries={"max_attempts": 8, "mode": "adaptive"},   # exponential backoff + client-side rate limiting
    read_timeout=300,                                   # long generations need longer timeouts
    connect_timeout=10,
)
brt = boto3.client("bedrock-runtime", region_name="us-east-1", config=config)
```

Layer 2 — application-level fallback:

```python
# fallback.py
import random
import time
from botocore.exceptions import ClientError

PRIMARY = "us.anthropic.claude-3-5-sonnet-20240620-v1:0"
FALLBACK = "us.amazon.nova-pro-v1:0"
RETRYABLE = {"ThrottlingException", "ServiceUnavailableException", "ModelNotReadyException",
             "InternalServerException"}

def converse_with_fallback(brt, messages, **kwargs):
    for model_id in (PRIMARY, FALLBACK):
        for attempt in range(4):
            try:
                return brt.converse(modelId=model_id, messages=messages, **kwargs)
            except ClientError as e:
                code = e.response["Error"]["Code"]
                if code not in RETRYABLE:
                    raise                                   # e.g. ValidationException: fix the request
                sleep = min(20, (2 ** attempt) + random.random())   # exponential backoff + jitter
                print(f"{model_id} {code}, retry in {sleep:.1f}s")
                time.sleep(sleep)
    raise RuntimeError("All models throttled")
```

Layer 3 — architecture:
- Put an **SQS queue** in front of non-interactive work and control concurrency (Lambda reserved concurrency / max batching).
- Use cross-region inference profiles for extra capacity.
- Request **quota increases** via Service Quotas console (plan weeks ahead for go-live).
- Use **batch inference** for offline workloads; **provisioned throughput** for guaranteed capacity.
- Monitor CloudWatch metrics in the `AWS/Bedrock` namespace: `Invocations`, `InvocationThrottles`, `InvocationLatency`, `InputTokenCount`, `OutputTokenCount`, `InvocationClientErrors`, `InvocationServerErrors`.

Check your quotas:

```python
sq = boto3.client("service-quotas", region_name="us-east-1")
paginator = sq.get_paginator("list_service_quotas")
for page in paginator.paginate(ServiceCode="bedrock"):
    for q in page["Quotas"]:
        if "Claude 3.5 Sonnet" in q["QuotaName"] and "On-demand" in q["QuotaName"]:
            print(f"{q['QuotaName']}: {q['Value']}")
```

---

## Part 3 — Advanced / Production

### 3.1 On-demand vs provisioned throughput vs batch inference

| Mode | How you pay | Best for | Watch out |
|---|---|---|---|
| **On-demand** | Per token | Most workloads, variable traffic, POCs | Shared quotas → throttling at peak |
| **Provisioned Throughput** | Per hour per **model unit**, with optional 1- or 6-month commitment | Guaranteed throughput; **required for some custom (fine-tuned) models** | Expensive; pay even when idle; capacity must be purchased |
| **Batch inference** | Per token at ~**50% discount** vs on-demand (for supported models) | Large offline jobs: summarize 1M claims overnight | Asynchronous (hours); JSONL in S3; minimum record counts per job |

Some newer options (availability varies by model and region): **latency-optimized inference** (faster responses at higher price), **service tiers** such as priority/flex for different price-latency trade-offs. Check the current Bedrock pricing page.

Decision flow:

```
Is the work interactive (user waiting)?
 ├─ No → Can it wait hours? ── Yes → BATCH INFERENCE (cheapest)
 │                          └─ No  → On-demand via SQS-controlled workers
 └─ Yes → Is traffic steady and high, with strict SLAs, or a custom model?
           ├─ Yes → PROVISIONED THROUGHPUT (compare cost carefully)
           └─ No  → ON-DEMAND (+ cross-region profile + retries)
```

**Batch inference example.** Input file (JSONL, one record per line, `modelInput` is the model's native InvokeModel body):

```json
{"recordId": "CLM-0001", "modelInput": {"anthropic_version": "bedrock-2023-05-31", "max_tokens": 300, "messages": [{"role": "user", "content": [{"type": "text", "text": "Summarize: Patient admitted with dengue..."}]}]}}
{"recordId": "CLM-0002", "modelInput": {"anthropic_version": "bedrock-2023-05-31", "max_tokens": 300, "messages": [{"role": "user", "content": [{"type": "text", "text": "Summarize: Road accident, fractured femur..."}]}]}}
```

```python
# batch_job.py
import boto3

bedrock = boto3.client("bedrock", region_name="us-east-1")

job = bedrock.create_model_invocation_job(
    jobName="claims-summary-2024-06-01",
    roleArn="arn:aws:iam::123456789012:role/BedrockBatchRole",  # role Bedrock assumes to read/write S3
    modelId="anthropic.claude-3-haiku-20240307-v1:0",
    inputDataConfig={"s3InputDataConfig": {"s3Uri": "s3://my-genai-bucket/batch/input/"}},
    outputDataConfig={"s3OutputDataConfig": {"s3Uri": "s3://my-genai-bucket/batch/output/"}},
    timeoutDurationInHours=24,
)
print(job["jobArn"])

status = bedrock.get_model_invocation_job(jobIdentifier=job["jobArn"])["status"]
print(status)   # Submitted → Validating → Scheduled → InProgress → Completed
```

Output files appear as `<input-file>.jsonl.out` with each record's `modelOutput` (or `error`) keyed by `recordId`. A `manifest.json.out` summarizes success/error counts and tokens.

**Provisioned throughput** (control plane):

```python
pt = bedrock.create_provisioned_model_throughput(
    provisionedModelName="claims-sonnet-pt",
    modelId="anthropic.claude-3-5-sonnet-20240620-v1:0",
    modelUnits=1,
    commitmentDuration="OneMonth",      # or "SixMonths"; omit for no-commitment (hourly, where supported)
)
# Then call converse(modelId=pt["provisionedModelArn"], ...)
```

> Provisioned throughput can cost thousands of dollars per month per model unit. Always get the customer's explicit approval and delete test resources.

### 3.2 Prompt caching

If many requests share a long, identical **prefix** (a 5,000-token system prompt, a policy document, few-shot examples), prompt caching lets Bedrock reuse the processed prefix. Benefits: lower latency (TTFT) and **cheaper cached input tokens** (cache reads are billed at a large discount; cache writes may cost slightly more than normal input on some models). Supported on selected Claude and Nova models — check the docs.

```
Request 1:  [ SYSTEM PROMPT 6,000 tok | cachePoint ] + question A   → cache WRITE
Request 2:  [ SYSTEM PROMPT 6,000 tok | cachePoint ] + question B   → cache READ (fast, cheap)
             ↑ must be byte-for-byte identical; cache lives for a few minutes after last use
```

```python
# prompt_caching.py
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "us.anthropic.claude-3-7-sonnet-20250219-v1:0"   # a model that supports caching; verify in docs

policy_text = open("health_policy_terms.txt", encoding="utf-8").read()   # long, static text

system = [
    {"text": "You answer questions about the health insurance policy below. Cite clause numbers."},
    {"text": f"<policy>\n{policy_text}\n</policy>"},
    {"cachePoint": {"type": "default"}},           # everything before this point is cached
]

for q in ["Is cataract surgery covered?", "What is the room rent limit?"]:
    r = brt.converse(modelId=MODEL_ID, system=system,
                     messages=[{"role": "user", "content": [{"text": q}]}],
                     inferenceConfig={"maxTokens": 300, "temperature": 0})
    u = r["usage"]
    print(q, "| in:", u["inputTokens"],
          "| cacheWrite:", u.get("cacheWriteInputTokens", 0),
          "| cacheRead:", u.get("cacheReadInputTokens", 0))
```

Sample output:

```
Is cataract surgery covered? | in: 14 | cacheWrite: 6120 | cacheRead: 0
What is the room rent limit? | in: 15 | cacheWrite: 0 | cacheRead: 6120
```

Rules: the cached prefix must meet a model-specific **minimum token count** (e.g. ~1,024 tokens for many Claude models); cache points can also be placed in `messages` and `tools`; the cache expires after a short idle period (minutes). Put **static content first, dynamic content last**.

### 3.3 Bedrock Prompt Management

Prompt Management stores prompts as managed resources with **variables** (`{{variable}}`), model and inference settings, and **immutable versions**. Non-developers can edit in the console; apps reference a version ARN.

```python
# prompt_management.py
import boto3

agent = boto3.client("bedrock-agent", region_name="us-east-1")
brt = boto3.client("bedrock-runtime", region_name="us-east-1")

prompt = agent.create_prompt(
    name="ticket-summary",
    description="Summarize telecom support tickets",
    variants=[{
        "name": "v1",
        "templateType": "TEXT",
        "modelId": "anthropic.claude-3-haiku-20240307-v1:0",
        "templateConfiguration": {"text": {
            "text": "Summarize this ticket in {{max_bullets}} bullets for a supervisor:\n<ticket>{{ticket}}</ticket>",
            "inputVariables": [{"name": "max_bullets"}, {"name": "ticket"}],
        }},
        "inferenceConfiguration": {"text": {"temperature": 0.2, "maxTokens": 300}},
    }],
    defaultVariant="v1",
)

version = agent.create_prompt_version(promptIdentifier=prompt["id"])
prompt_version_arn = version["arn"]       # e.g. arn:aws:bedrock:us-east-1:123:prompt/ABC123:1

# Call Converse using the prompt ARN as modelId and fill variables
resp = brt.converse(
    modelId=prompt_version_arn,
    promptVariables={
        "max_bullets": {"text": "3"},
        "ticket": {"text": "Customer in Kochi reports no 4G since Monday; tower maintenance found."},
    },
)
print(resp["output"]["message"]["content"][0]["text"])
```

When using a prompt ARN with Converse, the model and inference config come from the prompt; you cannot override them in the same request (some fields like `messages` are restricted — check docs). Benefits: central governance, version pinning, console testing, sharing between teams.

### 3.4 IAM for Bedrock (least privilege)

Bedrock data-plane actions:

| Action | Used by |
|---|---|
| `bedrock:InvokeModel` | `invoke_model`, `converse` |
| `bedrock:InvokeModelWithResponseStream` | `invoke_model_with_response_stream`, `converse_stream` |
| `bedrock:Retrieve`, `bedrock:RetrieveAndGenerate` | Knowledge Bases |
| `bedrock:ApplyGuardrail` | Guardrails (standalone or attached) |
| `bedrock:GetPrompt` | Prompt Management prompt ARN used in Converse |

Least-privilege policy for a Lambda that uses Claude 3.5 Sonnet via the US inference profile:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "InvokeViaInferenceProfile",
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
      "Resource": [
        "arn:aws:bedrock:us-east-1:123456789012:inference-profile/us.anthropic.claude-3-5-sonnet-20240620-v1:0",
        "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-5-sonnet-20240620-v1:0",
        "arn:aws:bedrock:us-east-2::foundation-model/anthropic.claude-3-5-sonnet-20240620-v1:0",
        "arn:aws:bedrock:us-west-2::foundation-model/anthropic.claude-3-5-sonnet-20240620-v1:0"
      ]
    },
    {
      "Sid": "UseGuardrail",
      "Effect": "Allow",
      "Action": "bedrock:ApplyGuardrail",
      "Resource": "arn:aws:bedrock:us-east-1:123456789012:guardrail/abcd1234efgh"
    }
  ]
}
```

Notes:
- Foundation model ARNs have **no account ID** (`arn:aws:bedrock:<region>::foundation-model/<id>`).
- Inference profiles need both the profile ARN and the foundation-model ARNs in each destination region.
- You can enforce guardrail usage with the condition key `bedrock:GuardrailIdentifier` on `InvokeModel`.
- Use **SCPs** in AWS Organizations to block unapproved models org-wide (e.g., deny `bedrock:InvokeModel` unless resource matches an allow-list).
- **CloudTrail** logs Bedrock API calls (management events by default; data events like `InvokeModel` can be configured). For full prompt/response logs, enable **model invocation logging** (to S3 and/or CloudWatch Logs) — treat these logs as sensitive data (PII!) and encrypt with KMS.

### 3.5 Private networking: VPC endpoints (AWS PrivateLink)

Banks and hospitals often require that traffic **never goes over the public internet**. Create **interface VPC endpoints**:

| Endpoint service name | For |
|---|---|
| `com.amazonaws.<region>.bedrock-runtime` | Converse / InvokeModel |
| `com.amazonaws.<region>.bedrock-agent-runtime` | Knowledge Bases, Agents runtime |
| `com.amazonaws.<region>.bedrock` | Control plane |
| `com.amazonaws.<region>.bedrock-agent` | KB/agent build-time APIs |

```
 ┌──────────────────── Customer VPC (private subnets, no NAT) ──────────────────────┐
 │  Lambda / ECS ──► Interface VPC endpoint (ENI, private IP) ── PrivateLink ──────►│──► Bedrock
 │                    Security group: allow 443 from app SG                           │
 │                    Private DNS enabled → bedrock-runtime.us-east-1.amazonaws.com    │
 │                    resolves to private IP                                          │
 └──────────────────────────────────────────────────────────────────────────────────┘
```

```bash
aws ec2 create-vpc-endpoint \
  --vpc-id vpc-0abc123 \
  --vpc-endpoint-type Interface \
  --service-name com.amazonaws.us-east-1.bedrock-runtime \
  --subnet-ids subnet-0aaa subnet-0bbb \
  --security-group-ids sg-0endpoint \
  --private-dns-enabled
```

Add an **endpoint policy** to restrict which principals/models can be used through the endpoint, and use the IAM condition `aws:SourceVpce` to deny calls that do not come through it:

```json
{
  "Effect": "Deny",
  "Action": "bedrock:*",
  "Resource": "*",
  "Condition": {"StringNotEquals": {"aws:SourceVpce": "vpce-0123456789abcdef0"}}
}
```

### 3.6 Pricing and cost control

Bedrock on-demand pricing = input tokens × input price + output tokens × output price (per model, per region). Other cost items: embeddings, Knowledge Base vector store (e.g., OpenSearch Serverless OCUs), Guardrails (per text unit), batch (discounted), provisioned throughput (hourly), model customization (training + storage + PT), and invocation logs storage.

Cost-control checklist:

| Control | How |
|---|---|
| Visibility | Application inference profiles with tags; CloudWatch token metrics; Cost Explorer by tag |
| Budgets | AWS Budgets alert at 50/80/100% |
| Per-request limits | Always set `maxTokens`; cap history and retrieved chunks |
| Right-size models | Router: small model first |
| Discounts | Batch (≈50%), prompt caching, provisioned throughput at high steady load |
| Abuse protection | Per-user rate limits (API Gateway usage plans), auth on every endpoint |

### 3.7 Production-ready Bedrock wrapper

```python
# bedrock_client.py — a small, reusable production wrapper
import json
import logging
import time
import uuid
import boto3
from botocore.config import Config

log = logging.getLogger("bedrock")
logging.basicConfig(level=logging.INFO, format="%(message)s")

_brt = boto3.client(
    "bedrock-runtime",
    region_name="us-east-1",
    config=Config(retries={"max_attempts": 6, "mode": "adaptive"}, read_timeout=300),
)

def ask(model_id: str, user_text: str, system: str | None = None, *,
        prompt_version: str = "unversioned", max_tokens: int = 800,
        temperature: float = 0.0, guardrail: tuple[str, str] | None = None) -> str:
    request_id = str(uuid.uuid4())
    kwargs = {
        "modelId": model_id,
        "messages": [{"role": "user", "content": [{"text": user_text}]}],
        "inferenceConfig": {"maxTokens": max_tokens, "temperature": temperature},
    }
    if system:
        kwargs["system"] = [{"text": system}]
    if guardrail:
        kwargs["guardrailConfig"] = {"guardrailIdentifier": guardrail[0], "guardrailVersion": guardrail[1]}

    start = time.perf_counter()
    resp = _brt.converse(**kwargs)
    elapsed_ms = int((time.perf_counter() - start) * 1000)

    log.info(json.dumps({                      # structured log → CloudWatch Logs Insights
        "request_id": request_id, "model_id": model_id, "prompt_version": prompt_version,
        "stop_reason": resp["stopReason"], "latency_ms": elapsed_ms, **resp["usage"],
    }))

    if resp["stopReason"] == "max_tokens":
        raise RuntimeError(f"{request_id}: output truncated")
    if resp["stopReason"] in ("guardrail_intervened", "content_filtered"):
        return "Sorry, I can't help with that request."
    return "".join(b.get("text", "") for b in resp["output"]["message"]["content"])

if __name__ == "__main__":
    print(ask("amazon.nova-lite-v1:0", "List 3 documents needed for a home loan in India.",
              prompt_version="homeloan-v1"))
```

---

## Real-world FDE scenario

**Customer:** A large private hospital chain in South India (12 hospitals). Goal: generate **discharge summary drafts** from doctors' notes, lab results, and medication charts. Doctors review and sign. Volume: ~3,000 discharges/day, peaking 10 AM–1 PM.

**Constraints from the CISO:**
1. No patient data on the public internet.
2. All data must stay in India where possible; any exception needs written approval.
3. Full audit trail of who generated what.

**FDE design and decisions:**

| Decision | Choice | Trade-off |
|---|---|---|
| Region | `ap-south-1` (Mumbai) for app, data, and Bedrock, using models available in-region | Fewer model choices than us-east-1; verified model availability before committing |
| Cross-region inference | Not used initially (`apac.` profile may route outside India); documented as a future option if compliance approves | Lower peak capacity → mitigated with queueing |
| API | Converse (+ ConverseStream for the doctor UI) | Easy model switching during evaluation |
| Model | Claude Sonnet-class for summaries (quality critical); Nova Lite for section classification | Higher cost for summaries, justified by clinical risk |
| Network | ECS Fargate in private subnets, interface endpoints for `bedrock-runtime`, S3 gateway endpoint, no NAT | Extra endpoint cost (~hourly per AZ) |
| Throughput | Peak-hour throttling seen in load test at 2x expected traffic → SQS buffer + adaptive retries + quota increase request filed 4 weeks before go-live | Some drafts take 30–60s longer at peak; acceptable for doctors |
| Cost | Prompt caching for the 4,000-token clinical style guide in the system prompt → ~35% lower input cost | Requires a caching-capable model and a static prefix |
| Audit | Model invocation logging to KMS-encrypted S3 bucket with 7-year retention; CloudTrail; doctor ID passed in request metadata and app logs | Logs contain PHI → strict bucket policies, access via break-glass role only |
| Prompt governance | Bedrock Prompt Management versions; clinical team approves each version | Slower prompt changes, but clinically safe |

**Outcome:** Doctors save ~12 minutes per discharge; every draft is human-approved; security review passed in one round because the FDE brought the architecture diagram, IAM policies, and endpoint policies to the first meeting.

---

## Common mistakes & how to avoid them

| Mistake | Symptom | Fix |
|---|---|---|
| Using a base model ID where only an inference profile is supported | `ValidationException ... on-demand throughput isn't supported` | Use `us.`/`eu.`/`apac.`/`global.` profile ID |
| IAM allows only the profile ARN | `AccessDeniedException` on cross-region calls | Also allow foundation-model ARNs in destination regions |
| Forgetting to append the assistant message in tool loops | `ValidationException` about tool results | Append `output.message`, then `toolResult` user message |
| Not handling multiple tool calls in one turn | Missing toolResult errors | Loop over all `toolUse` blocks |
| No retry/backoff | Failures at peak traffic | Adaptive retries + SQS + fallback model |
| Default read timeout with long outputs | `ReadTimeoutError` | Increase `read_timeout` (e.g. 300s) |
| Base64-encoding image bytes yourself in boto3 | Invalid image errors | Pass raw bytes |
| No `maxTokens` | Runaway costs, slow responses | Always set it |
| Provisioned throughput left running after test | Large surprise bill | Tag, alarm, delete; get approval first |
| Logging full prompts in plain CloudWatch | PII/PHI exposure | Invocation logging with KMS, restricted access, redaction |
| Assuming all models are in all regions | Deployment fails in `ap-south-1` | Check model catalog per region early |
| Using InvokeModel everywhere | Model switch = rewrite | Prefer Converse for chat/text |

---

## Best practices / strategies

1. **Converse by default**, InvokeModel only for embeddings/special features.
2. **Pin model versions** and track model lifecycle (Legacy/EOL dates); plan migrations.
3. **Centralize Bedrock access** in one small wrapper module: retries, logging, guardrails, cost tags.
4. **Design for throttling from day one:** queues, backoff, fallback models, quota requests well before launch.
5. **Least privilege IAM** — allow specific model/profile ARNs only; use SCPs for org-wide model allow-lists.
6. **Private by default** for regulated customers: VPC endpoints + endpoint policies + `aws:SourceVpce` conditions.
7. **Use the cheapest viable mode:** batch for offline, caching for repeated prefixes, router for mixed difficulty.
8. **Stream every user-facing response.**
9. **Tag everything** (application inference profiles, resources) for cost allocation per use case.
10. **Bring diagrams and policies** to security reviews — it builds trust faster than any slide.

---

## Hands-on labs

> **Prerequisites:** AWS account with Bedrock in `us-east-1` (or your region), Python 3.11+, `pip install -U boto3`. **Cost:** Labs 1–4 < $1. Lab 5 creates VPC endpoints (~$0.01/hour per AZ each) — delete afterwards. **Do not** buy provisioned throughput for practice.

### Lab 1 (Easy) — Same question, three models, one code path

**Acceptance criteria:**
- One function calls Converse; loop over 3 model IDs (e.g. Nova Micro, Nova Lite, Claude Haiku).
- Prints answer, tokens, and latency for each.
- Gracefully skips models you cannot access.

<details><summary>Solution</summary>

```python
import boto3
from botocore.exceptions import ClientError

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODELS = ["amazon.nova-micro-v1:0", "amazon.nova-lite-v1:0", "anthropic.claude-3-haiku-20240307-v1:0"]

for m in MODELS:
    try:
        r = brt.converse(modelId=m,
                         messages=[{"role": "user", "content": [{"text": "What is the difference between IMPS and NEFT? 2 lines."}]}],
                         inferenceConfig={"maxTokens": 150, "temperature": 0})
        print(f"## {m}\n{r['output']['message']['content'][0]['text']}\n{r['usage']} {r['metrics']}\n")
    except ClientError as e:
        print(f"## {m} skipped: {e.response['Error']['Code']} - {e.response['Error']['Message']}")
```
</details>

### Lab 2 (Easy) — Streaming CLI chatbot with memory

**Acceptance criteria:**
- Interactive loop (`input()`), streams tokens with `converse_stream`.
- Keeps conversation history; keeps only the last 6 messages.
- Prints token usage after each reply; `exit` quits.

<details><summary>Solution</summary>

```python
import boto3

brt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"
history = []

while (q := input("\nYou: ")).lower() != "exit":
    history.append({"role": "user", "content": [{"text": q}]})
    history = history[-6:]
    if history[0]["role"] != "user":          # history must start with a user message
        history = history[1:]
    resp = brt.converse_stream(modelId=MODEL_ID, messages=history,
                               system=[{"text": "You are a helpful assistant. Be brief."}],
                               inferenceConfig={"maxTokens": 400})
    answer = ""
    print("Bot: ", end="")
    for ev in resp["stream"]:
        if "contentBlockDelta" in ev and "text" in ev["contentBlockDelta"]["delta"]:
            chunk = ev["contentBlockDelta"]["delta"]["text"]
            answer += chunk
            print(chunk, end="", flush=True)
        elif "metadata" in ev:
            print(f"\n   [{ev['metadata']['usage']}]")
    history.append({"role": "assistant", "content": [{"text": answer}]})
```
</details>

### Lab 3 (Medium) — Tool-use agent for an insurance helpdesk

**Acceptance criteria:**
- Two tools: `get_claim_status(claim_id)` and `get_policy_details(policy_number)` backed by a Python dict.
- Loop handles multiple tool calls per turn and returns `status: "error"` for unknown IDs.
- Loop capped at 5 iterations. Test: "What's the status of claim CLM-778 and is my policy HP-2231 still active?"

<details><summary>Solution</summary>

Reuse the structure from section 2.4. Data:

```python
CLAIMS = {"CLM-778": {"status": "UNDER_REVIEW", "pending_docs": ["final hospital bill"]}}
POLICIES = {"HP-2231": {"active": True, "expiry": "2025-03-31", "sum_insured_inr": 500000}}

def get_claim_status(claim_id: str):
    if claim_id not in CLAIMS:
        raise ValueError(f"claim {claim_id} not found")
    return CLAIMS[claim_id]

def get_policy_details(policy_number: str):
    if policy_number not in POLICIES:
        raise ValueError(f"policy {policy_number} not found")
    return POLICIES[policy_number]
```

Define both `toolSpec`s with JSON schemas, run the loop, and in the `except` block return `{"toolResult": {"toolUseId": ..., "content": [{"text": str(e)}], "status": "error"}}`. Expected final answer mentions UNDER_REVIEW, the pending final bill, and policy active until 2025-03-31. Then test with "CLM-999" and verify the model explains it could not find the claim.
</details>

### Lab 4 (Medium) — Throttling-resilient batch of 200 calls

**Acceptance criteria:**
- Send 200 short classification requests using a `ThreadPoolExecutor(max_workers=20)`.
- Client configured with adaptive retries; count throttles observed via a custom wrapper.
- Report success count, total time, and total tokens. Zero unhandled exceptions.

<details><summary>Solution</summary>

```python
import time
from concurrent.futures import ThreadPoolExecutor
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

brt = boto3.client("bedrock-runtime", region_name="us-east-1",
                   config=Config(retries={"max_attempts": 10, "mode": "adaptive"}))
MODEL_ID = "amazon.nova-micro-v1:0"

def classify(i):
    try:
        r = brt.converse(modelId=MODEL_ID,
                         messages=[{"role": "user", "content": [{"text": f"Ticket #{i}: bill too high. Category (BILLING/NETWORK/OTHER)? One word."}]}],
                         inferenceConfig={"maxTokens": 5, "temperature": 0})
        return ("ok", r["usage"]["totalTokens"])
    except ClientError as e:
        return (e.response["Error"]["Code"], 0)

start = time.time()
with ThreadPoolExecutor(max_workers=20) as ex:
    results = list(ex.map(classify, range(200)))
ok = sum(1 for s, _ in results if s == "ok")
print(f"ok={ok}/200 time={time.time()-start:.1f}s tokens={sum(t for _, t in results)}")
print("errors:", {s for s, _ in results if s != "ok"})
```

To observe retries, enable `boto3.set_stream_logger("botocore.retryhandler")` or log CloudWatch `InvocationThrottles`.
</details>

### Lab 5 (Hard) — Private Bedrock access from a VPC + least-privilege IAM

**Acceptance criteria:**
- Create an interface VPC endpoint for `bedrock-runtime` with private DNS in a VPC with no internet/NAT.
- A Lambda in private subnets calls Converse successfully through the endpoint.
- Lambda role allows only `bedrock:InvokeModel` on one model ARN; calling a different model fails with `AccessDeniedException`.
- Endpoint deleted at the end (cost).

<details><summary>Solution</summary>

1. Create VPC endpoint (CLI in section 3.5), security group allowing inbound 443 from the Lambda's security group.
2. Lambda role policy:

```json
{"Version": "2012-10-17", "Statement": [{
  "Effect": "Allow", "Action": "bedrock:InvokeModel",
  "Resource": "arn:aws:bedrock:us-east-1::foundation-model/amazon.nova-lite-v1:0"}]}
```

plus `AWSLambdaVPCAccessExecutionRole` managed policy.

3. Lambda code:

```python
import boto3
brt = boto3.client("bedrock-runtime")

def handler(event, context):
    model = event.get("model", "amazon.nova-lite-v1:0")
    r = brt.converse(modelId=model, messages=[{"role": "user", "content": [{"text": "ping"}]}],
                     inferenceConfig={"maxTokens": 10})
    return r["output"]["message"]["content"][0]["text"]
```

4. Test with default model (works) and `{"model": "anthropic.claude-3-haiku-20240307-v1:0"}` (AccessDenied).
5. Optional: endpoint policy restricting to the same model. Cleanup: `aws ec2 delete-vpc-endpoints --vpc-endpoint-ids vpce-...`.
</details>

---

## Interview questions

<details><summary>1. Converse vs InvokeModel — when do you use which?</summary>

Converse provides a unified message format, tool use, system prompts, multimodal content blocks, guardrails, and usage metrics across text models — switching models means changing only `modelId`. ConverseStream adds streaming. InvokeModel uses each provider's native body; use it for embeddings, image generation, batch input format, or model features not exposed in Converse. For new chat/text apps, default to Converse.
</details>

<details><summary>2. Walk me through implementing tool use with Bedrock.</summary>

Define tools in `toolConfig` with name, description, and JSON Schema. Call Converse. If `stopReason == "tool_use"`, append the assistant message, execute each `toolUse` block (validate inputs, enforce authorization in the tool), and append one user message containing `toolResult` blocks with matching `toolUseId`s (status error on failures). Call Converse again; repeat until `end_turn`, with a max-iteration cap. Log each tool call.
</details>

<details><summary>3. Your application gets ThrottlingException at peak hours. What do you do?</summary>

Short term: adaptive retries with exponential backoff and jitter, queue non-interactive work (SQS) with controlled concurrency, fallback to another model. Medium term: cross-region inference profiles for more capacity (check residency), request quota increases, reduce tokens per request (TPM quota), cache responses and prompt prefixes. Long term: provisioned throughput if traffic is steady and SLA-critical; batch inference for offline workloads. Monitor `InvocationThrottles` in CloudWatch.
</details>

<details><summary>4. What is a cross-region inference profile and what are the compliance implications?</summary>

A profile ID such as `us.anthropic...` that lets Bedrock route requests across multiple regions in a geography for higher throughput. It is billed at the source region price. Data in transit may be processed in another region within the geography (or globally for `global` profiles), so customers with data residency requirements must approve it. IAM must permit the profile ARN and the foundation-model ARNs in destination regions.
</details>

<details><summary>5. Compare on-demand, provisioned throughput, and batch inference.</summary>

On-demand: pay per token, no commitment, subject to shared quotas — default choice. Provisioned throughput: buy model units per hour (optionally with 1/6-month commitment) for guaranteed throughput; needed for some custom models; costly if under-utilized. Batch: submit JSONL in S3, results asynchronously, about 50% cheaper — ideal for large offline jobs.
</details>

<details><summary>6. How do you keep Bedrock traffic private for a bank?</summary>

Interface VPC endpoints (PrivateLink) for bedrock-runtime (and bedrock-agent-runtime if using KBs) with private DNS; workloads in private subnets without NAT; security groups restricting 443; endpoint policies limiting principals/models; IAM policies with `aws:SourceVpce` conditions; KMS encryption for logs and KB data; CloudTrail and invocation logging for audit. Also confirm region/model availability for data residency.
</details>

<details><summary>7. How does prompt caching work and when does it help?</summary>

You place a cache checkpoint after a static prefix (system prompt, document, tools). The first request writes the processed prefix to a cache; later identical-prefix requests within the cache TTL read it, reducing latency and charging cached tokens at a discount. It helps when many requests share a long identical prefix — document Q&A, long system prompts, multi-turn chat. Prefix must meet the model's minimum size and be byte-identical; only supported on certain models.
</details>

<details><summary>8. Write the minimal IAM policy for a Lambda calling Converse and ConverseStream on one model.</summary>

Allow `bedrock:InvokeModel` and `bedrock:InvokeModelWithResponseStream` on `arn:aws:bedrock:<region>::foundation-model/<model-id>` (no account ID). If calling via an inference profile, include the profile ARN (with account ID) and the foundation model ARNs in every destination region. Add CloudWatch Logs permissions for the Lambda itself.
</details>

<details><summary>9. Why might the same code work in us-east-1 but fail in ap-south-1?</summary>

Model availability differs by region; some models are only available through inference profiles; quotas differ; the model may need access enablement in that region; inference profile prefixes differ (`apac.`). Check `list_foundation_models` and `list_inference_profiles` per region early in the project.
</details>

---

## Self-check

1. Which boto3 client and method do you call for streaming chat? *(`bedrock-runtime`, `converse_stream`.)*
2. In a tool-use loop, which role carries `toolResult` blocks? *(`user`.)*
3. What IAM action does `converse` require? *(`bedrock:InvokeModel`.)*
4. You must summarize 2 million old call transcripts by next week at the lowest cost. Which mode? *(Batch inference.)*
5. What is the VPC endpoint service name for Converse in Mumbai? *(`com.amazonaws.ap-south-1.bedrock-runtime`.)*

---

## Further reading

- Amazon Bedrock User Guide: https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html
- Converse API: https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html
- Tool use with Converse: https://docs.aws.amazon.com/bedrock/latest/userguide/tool-use.html
- Supported models and features for Converse: https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference-supported-models-features.html
- Cross-region inference: https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html
- Batch inference: https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html
- Provisioned Throughput: https://docs.aws.amazon.com/bedrock/latest/userguide/prov-throughput.html
- Prompt caching: https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html
- Prompt Management: https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-management.html
- Quotas: https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html
- Identity-based policy examples: https://docs.aws.amazon.com/bedrock/latest/userguide/security_iam_id-based-policy-examples.html
- Interface VPC endpoints for Bedrock: https://docs.aws.amazon.com/bedrock/latest/userguide/vpc-interface-endpoints.html
- Model invocation logging: https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html
- Model lifecycle: https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle.html
- Bedrock pricing: https://aws.amazon.com/bedrock/pricing/
- boto3 BedrockRuntime reference: https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock-runtime.html
