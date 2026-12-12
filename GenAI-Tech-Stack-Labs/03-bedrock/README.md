# 03 — Amazon Bedrock
Call foundation models on AWS with raw boto3: Converse, streaming, tool use, error handling and InvokeModel — plus the access, pricing and networking knowledge every FDE needs.

## What is it?
**Amazon Bedrock** is a fully managed AWS service that gives you API access to many foundation models (Amazon Nova, Anthropic Claude, Meta Llama, Mistral, Cohere, Titan embeddings…) with no servers to run. Your data stays in your AWS account's region and is not used to train the models.

**Analogy:** Bedrock is like a power socket in the wall. You do not build a power plant (GPU cluster); you plug in, pay for what you use, and choose the "provider" (model) behind the socket by changing one `modelId`.

## Why use it? / What problem does it solve?
- **No infrastructure:** serverless, pay per token, scales automatically.
- **Choice:** many models behind one API (Converse) — easy to switch or fall back.
- **Enterprise ready:** IAM, VPC endpoints (PrivateLink), CloudTrail, CloudWatch, KMS, Guardrails, compliance (HIPAA eligible, SOC, ISO).
- **Building blocks:** Knowledge Bases (RAG), Agents, Guardrails, Prompt Management, Flows, batch inference, fine-tuning.

## When to use / when NOT to use
| Use Bedrock when… | Consider something else when… |
|---|---|
| Customer is on AWS and needs data to stay in their account/region | You need a model not offered on Bedrock (→ SageMaker JumpStart / self-host) |
| You want managed, serverless pay-per-token inference | Very high steady volume where self-hosting on GPUs is cheaper (→ SageMaker, EKS) |
| You need IAM, VPC endpoints, CloudTrail audit, Guardrails | You need full control of weights/serving stack |
| You want to swap models easily (Converse API) | Fully offline / air-gapped edge device |

## Key concepts
| Concept | What it means | Where in AWS |
|---|---|---|
| `bedrock-runtime` client | Data plane: `converse`, `converse_stream`, `invoke_model` | boto3 `client("bedrock-runtime")` |
| `bedrock` client | Control plane: list models, guardrails, provisioned throughput, batch jobs | boto3 `client("bedrock")` |
| Converse API | One request shape for all chat models, built-in tool use | `converse(modelId, messages, system, inferenceConfig, toolConfig)` |
| InvokeModel | Native per-model JSON body; needed for embeddings/image models | `invoke_model(modelId, body)` |
| Model access | Account must be allowed to use a model; Anthropic needs a one-time use-case form; admins can restrict via IAM/SCP | Bedrock console → Model catalog / Model access |
| Inference profile | ID like `us.amazon.nova-lite-v1:0` that routes across regions (cross-region inference) for more capacity; *application* inference profiles add cost tags | Bedrock console → Cross-region inference |
| On-demand | Pay per token, shared capacity, subject to quotas (RPM/TPM) | Default |
| Provisioned Throughput | Buy model units per hour (1- or 6-month term, or no-commit) for guaranteed throughput; required for most custom/fine-tuned models | `create_provisioned_model_throughput` |
| Batch inference | Submit a JSONL file in S3, results later; about 50% cheaper than on-demand | `create_model_invocation_job` |
| Prompt caching | Mark a reusable prefix with a `cachePoint` block; cached tokens cost much less and are faster | Converse `{"cachePoint": {"type": "default"}}` (supported Claude / Nova models) |
| Tool use | Model asks your code to run a function (`stopReason="tool_use"`) | Converse `toolConfig` |
| Quotas & throttling | Requests/tokens per minute per model per region | Service Quotas console |

## How it works
```
 Your app (Lambda / ECS / EC2 / laptop)
    │  boto3 + IAM credentials (role, SSO profile)
    │  Config(retries adaptive, timeouts)
    ▼
 VPC interface endpoint  com.amazonaws.<region>.bedrock-runtime   (optional, PrivateLink - no internet)
    ▼
 Amazon Bedrock (bedrock-runtime)
    ├─ IAM check: bedrock:InvokeModel on model / inference-profile ARN
    ├─ Guardrails (optional)
    ├─ inference profile "us.*" → routes to us-east-1 / us-east-2 / us-west-2
    ▼
 Foundation model (Nova / Claude / Llama ...)
    │
    ▼
 Response: output.message.content[] + stopReason + usage + metrics
 Logs: CloudTrail (API calls), CloudWatch metrics, optional model invocation logging to S3/CloudWatch
```
Tool-use loop (script 03):
```
 user question ─► converse(toolConfig) ─► stopReason=tool_use, toolUse{id,name,input}
                     ▲                                   │ your code runs the function
                     └──── user msg: toolResult{id} ◄────┘   (repeat, max N turns)
                                       ...  stopReason=end_turn ─► final answer
```

## Files in this lab
| Script | What it teaches |
|---|---|
| `01_converse_api.py` | Full Converse request/response anatomy; `list_foundation_models` (real mode); dry-run shows example response |
| `02_converse_stream.py` | `converse_stream` event handling: messageStart, contentBlockDelta, contentBlockStop, messageStop, metadata usage, TTFT |
| `03_tool_use.py` | `toolSpec` / `inputSchema.json`, `stopReason tool_use`, `toolResult` loop; prints exact Bedrock payload via `BedrockLLM._to_converse` (runs on mock too) |
| `04_error_handling_retries.py` | Retryable vs non-retryable errors, `Config(retries={"mode": "adaptive"})`, backoff with full jitter, fallback model chain (simulated flaky client) |
| `05_invoke_model_vs_converse.py` | Native InvokeModel bodies for Claude and Nova vs one Converse shape; comparison table; real call if credentials exist |

## How to run
From the repo root. Without credentials, scripts 01, 02 and 05 run in **DRY-RUN** mode (print payloads, exit 0); 03 and 04 always run.
```powershell
python 03-bedrock\01_converse_api.py
python 03-bedrock\02_converse_stream.py
python 03-bedrock\03_tool_use.py
python 03-bedrock\04_error_handling_retries.py
python 03-bedrock\05_invoke_model_vs_converse.py
```
Real Bedrock:
```powershell
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
$env:AWS_REGION="us-east-1"                          # optional
$env:BEDROCK_CHAT_MODEL="us.amazon.nova-lite-v1:0"   # optional
python 03-bedrock\01_converse_api.py
```
Check your access first: `aws bedrock list-foundation-models --region us-east-1 --profile <profile> --query "modelSummaries[].modelId"`

## Sample output
Real output in mock / dry-run mode (trimmed):
```
03.01 - Bedrock Converse API (raw boto3)   [backend: mock]
client.converse(**request) with request =
{
  "modelId": "us.amazon.nova-lite-v1:0",
  "system": [{"text": "You are an AWS solutions architect. Answer in 2 sentences."}],
  "messages": [{"role": "user", "content": [{"text": "When should I use Amazon Bedrock instead of SageMaker?"}]}],
  "inferenceConfig": {"maxTokens": 300, "temperature": 0.2}
}
DRY-RUN: no AWS credentials found - showing an EXAMPLE response shape
  "stopReason": "end_turn",
  "usage": {"inputTokens": 31, "outputTokens": 58, "totalTokens": 89},
  "metrics": {"latencyMs": 812}
```
```
03.02 - Bedrock ConverseStream events   [backend: mock]
[messageStart] role=assistant
[contentBlockDelta] Streaming shows words as soon as they are generated.
[contentBlockStop]
[messageStop] stopReason=end_turn
[metadata] usage={'inputTokens': 22, 'outputTokens': 9, 'totalTokens': 31} metrics={'latencyMs': 450}
event counts: {'messageStart': 1, 'contentBlockDelta': 9, 'contentBlockStop': 1, 'messageStop': 1, 'metadata': 1}
```
```
03.03 - Bedrock tool use   [backend: mock]
TURN 1: call the model
stopReason = tool_use
Model wants: get_order_status({'order_id': 'ORD-1234'})  id=call_515e649b
Tool result: {'status': 'out for delivery', 'eta': 'today 6pm'}
Bedrock 'messages' payload for the next request (last 2 messages):
[ {"role": "assistant", "content": [{"toolUse": {"toolUseId": "call_515e649b", "name": "get_order_status", "input": {"order_id": "ORD-1234"}}}]},
  {"role": "user", "content": [{"toolResult": {"toolUseId": "call_515e649b", "content": [{"text": "{\"status\": \"out for delivery\", ...}"}]}}]} ]
TURN 2: call the model
Model wants: get_weather({'city': 'Seattle'})  id=call_84886aa1
TURN 3: call the model
stopReason = end_turn
Final answer: Based on the tool results: {"status": "out for delivery", "eta": "today 6pm"}; {"city": "Seattle", "forecast": "light rain", "temp_c": 14}
```
```
03.04 - Error handling, retries and fallbacks   [backend: mock]
Config(retries={'max_attempts': 5, 'mode': 'adaptive'}, connect_timeout=5, read_timeout=120)
STEP 4: Fallback model chain
  trying us.anthropic.claude-3-7-sonnet-20250219-v1:0
    us.anthropic.claude-3-7-sonnet-20250219-v1:0: AccessDeniedException -> NOT retryable, give up on this model
  trying us.amazon.nova-pro-v1:0
    us.amazon.nova-pro-v1:0: ThrottlingException (attempt 1) -> retry in 0.033s
    us.amazon.nova-pro-v1:0: ThrottlingException -> out of retries
  trying us.amazon.nova-lite-v1:0
    us.amazon.nova-lite-v1:0: ServiceUnavailableException (attempt 1) -> retry in 0.018s
  SUCCESS with us.amazon.nova-lite-v1:0: Answer from us.amazon.nova-lite-v1:0
```
```
03.05 - InvokeModel vs Converse   [backend: mock]
                          InvokeModel                         Converse
  Request shape           different per model                 one shape for all
  Switch model            rewrite body + parser               change modelId
  Embeddings / images     YES (needed)                        no (chat models only)
DRY-RUN: no AWS credentials - payloads above are what would be sent
```

## Model access, IAM, networking and pricing (FDE checklist)
**IAM policy** (least privilege; Converse/ConverseStream are authorised with the InvokeModel actions). With a cross-region inference profile, allow the profile ARN **and** the foundation-model ARN in every region the profile can route to:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "InvokeNovaLite",
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
      "Resource": [
        "arn:aws:bedrock:us-east-1:123456789012:inference-profile/us.amazon.nova-lite-v1:0",
        "arn:aws:bedrock:*::foundation-model/amazon.nova-lite-v1:0"
      ]
    },
    {
      "Sid": "ListModels",
      "Effect": "Allow",
      "Action": ["bedrock:ListFoundationModels", "bedrock:GetFoundationModel"],
      "Resource": "*"
    }
  ]
}
```
- **Model access:** check the Bedrock console (Model catalog / Model access) for the region. Anthropic models need a one-time use-case form. Organisations can block models with SCPs or IAM conditions.
- **Inference profiles:** `us.` / `eu.` / `apac.` (and `global.` for some models) prefixes route across regions for higher throughput at the same price. Some newer models are **only** available through a profile — calling the plain model ID gives a `ValidationException`.
- **VPC endpoint:** create an interface endpoint for `com.amazonaws.<region>.bedrock-runtime` (and `bedrock` for control plane) so traffic stays on the AWS network; add an endpoint policy to limit which models can be called.
- **On-demand vs Provisioned vs Batch:** on-demand = pay per token (default, quotas apply); Provisioned Throughput = hourly model units for guaranteed capacity and custom models; Batch = JSONL in S3, ~50% cheaper, hours not seconds.
- **Prompt caching:** put long, stable content (system prompt, tool definitions, big documents) first and add a `cachePoint` block after it; cached input tokens are billed at a large discount and reduce latency. Only for supported models and above a minimum token size.
- **Pricing notes:** price = input tokens + output tokens (output costs 4–5× more); prices differ per model and region; cache reads/writes and batch have their own rates; Guardrails and Knowledge Bases are billed separately. Use application inference profiles + cost allocation tags to show cost per team/app. Always check the official Bedrock pricing page.
- **Observability:** enable model invocation logging (S3/CloudWatch Logs), watch CloudWatch metrics `Invocations`, `InvocationLatency`, `InvocationThrottles`, `InputTokenCount`, `OutputTokenCount`.

## Real-world use cases
- **Bank PoC in a locked-down account:** IAM policy for one model, VPC endpoint, no internet; you debug `AccessDeniedException` (model access + profile ARN) on day one.
- **Retail support bot with order lookup:** Converse tool use calls an internal order API (Lambda) — same code works with Nova and Claude.
- **Peak-season throttling:** adaptive retries + cross-region inference profile + fallback from Claude Sonnet to Nova Pro keeps the bot online.
- **Nightly document classification of 1M records:** batch inference at ~50% cost instead of on-demand calls.
- **Live chat UI:** `converse_stream` through API Gateway WebSocket for fast first tokens.

## Best practices & common mistakes
- ✅ Use **Converse** for chat models; InvokeModel only for embeddings, image models or model-specific features.
- ✅ Set `Config(retries={"mode": "adaptive"}, read_timeout=...)` on every client. ❌ Default 60 s read timeout on long generations.
- ✅ Retry only throttling / 5xx with jittered backoff. ❌ Retrying `ValidationException` or `AccessDeniedException`.
- ✅ Cap tool-use loops and validate tool inputs. ❌ Forgetting to send back the assistant `toolUse` message before the `toolResult`.
- ✅ Log `RequestId`, `modelId`, usage and `stopReason`. ❌ Hard-coding model IDs — read them from config/env.
- ❌ Using a plain model ID when the model needs an inference profile (`us.` prefix) → `ValidationException`.
- ❌ IAM policy with only the inference-profile ARN (cross-region calls also need the foundation-model ARNs).

## Exercises
1. In `01_converse_api.py`, add `"stopSequences": ["\n\n"]` and a second user/assistant turn. Look at `stopReason`. *(Hint: needs real credentials; in dry-run just inspect the payload.)*
2. In `02_converse_stream.py`, add handling for `toolUse` deltas (partial JSON strings) and join them. *(Hint: `delta["toolUse"]["input"]` arrives in pieces.)*
3. In `03_tool_use.py`, add a `cancel_order` tool that returns `{"error": "needs human approval"}` and force it with `tool_choice="cancel_order"`.
4. In `04_error_handling_retries.py`, add a circuit breaker: after 3 failures on a model, skip it for 60 seconds.
5. Add a `cachePoint` block after a long system prompt in the Converse request and compare `usage` (`cacheReadInputTokens`) on two real calls.

## Interview questions
1. **Converse vs InvokeModel?** Converse = one unified request/response shape and tool use for all chat models; InvokeModel = model-native body, needed for embeddings/image models and some newest features.
2. **What is a cross-region inference profile?** An ID (e.g. `us.amazon.nova-lite-v1:0`) that lets Bedrock route requests to several regions for more throughput/resilience at the same price; some models require it.
3. **How do you handle `ThrottlingException`?** Retry with exponential backoff + jitter (botocore adaptive mode), use inference profiles, request quota increases, add a fallback model, and use batch for offline work.
4. **On-demand vs Provisioned Throughput vs Batch?** On-demand: per-token, shared capacity; Provisioned: hourly model units for guaranteed capacity and custom models; Batch: async S3 JSONL jobs at ~50% lower cost.
5. **How do you keep Bedrock traffic private?** Interface VPC endpoint (PrivateLink) for `bedrock-runtime` with an endpoint policy, IAM least privilege, CloudTrail audit, KMS where applicable.
6. **Explain the tool-use loop.** Send `toolConfig`; model returns `stopReason=tool_use` with `toolUse{toolUseId,name,input}`; your code runs it and sends a user message with `toolResult{toolUseId}`; repeat until `end_turn`.
