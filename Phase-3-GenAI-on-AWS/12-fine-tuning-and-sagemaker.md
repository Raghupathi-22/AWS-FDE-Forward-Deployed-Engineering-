# Module 3.12 — Fine-Tuning, Model Customisation & Amazon SageMaker AI

> Phase 3 · GenAI on AWS | Level: Beginner → Advanced | Est. time: 12 hours

---

## Why this matters for an FDE

Customers often start with: *"We want to train our own model on our data."* Very often that is
**not** what they need. Fine-tuning is expensive, slow to iterate, and does **not** teach a model
fresh facts reliably. Most enterprise problems are solved by **good prompting + RAG + evals**.

But sometimes fine-tuning **is** the right answer:

- A specific output style or format the model keeps getting wrong.
- A narrow, high-volume task where a **small fine-tuned model** can replace a large expensive one (big cost and latency savings).
- Domain language (e.g. Indian legal Hindi-English mix, medical codes) that prompts can't fix.
- Data residency or licence needs that require **open-weight models** hosted in the customer's account.

As an FDE you must:

1. Guide the decision with a clear **decision tree** and evidence (evals).
2. Know the AWS options: **Bedrock custom models** (fine-tuning, continued pre-training, distillation, Custom Model Import) and **Amazon SageMaker AI** (training jobs, endpoints, JumpStart).
3. Know when a **managed product** like **Amazon Q Business** or **Amazon Q Developer** fits better than building anything.

---

## Learning objectives

- [ ] Use a decision tree to choose between prompting, RAG, fine-tuning, and managed products.
- [ ] Explain fine-tuning, continued pre-training and distillation in simple words.
- [ ] Prepare a JSONL training dataset and run a Bedrock model customisation job with boto3.
- [ ] Explain how to serve a Bedrock custom model (Provisioned Throughput / on-demand where supported) and Custom Model Import.
- [ ] Describe SageMaker AI building blocks: Studio/notebooks, training jobs, endpoints, JumpStart, HyperPod.
- [ ] Explain LoRA and QLoRA, and why they make fine-tuning cheaper.
- [ ] Deploy an open-weight model from SageMaker JumpStart and call the endpoint.
- [ ] Estimate cost of fine-tuning and hosting, and compare with API usage.
- [ ] Recommend Amazon Q Business / Q Developer when they fit the customer better.

---

## Part 1 — Basics

### 1.1 Three ways to "teach" a model — an analogy

Imagine a smart new employee (the base model):

| Method | Analogy | What changes | Speed to update |
|---|---|---|---|
| **Prompting** | Give them clear instructions each time | Nothing in the model | Seconds |
| **RAG** | Give them the right company documents to read before answering | Nothing in the model; context changes | Minutes (re-index docs) |
| **Fine-tuning** | Send them on a training course; they learn a skill/style permanently | Model weights | Hours–days per iteration |
| **Continued pre-training** | Let them read the whole company library for months | Model weights (broad domain knowledge) | Days, expensive |
| **Distillation** | An expert (big model) teaches a junior (small model) to do one job well | Small model weights | Hours–days |

Key insight: **fine-tuning teaches behaviour (how), RAG supplies knowledge (what)**.
If facts change weekly (prices, policies), use RAG. If the *way* of answering is wrong, consider
fine-tuning.

### 1.2 Decision tree

```
                        Start: model output is not good enough
                                       |
                 Have you written a clear prompt with examples (few-shot)
                 and measured it with an eval set?
                        /                         \
                      NO                          YES
                      |                             |
             Do that first (cheapest!)     Is the problem MISSING or CHANGING KNOWLEDGE
                                           (company docs, latest data)?
                                             /                      \
                                           YES                       NO
                                            |                         |
                                     Use RAG (Module 3.4-3.6)   Is it STYLE / FORMAT / narrow TASK
                                                                skill the prompt can't fix,
                                                                OR cost/latency at HIGH VOLUME?
                                                                   /                 \
                                                                 YES                  NO
                                                                  |                    |
                                              Do you have 500+ high-quality      Try a stronger model,
                                              labelled examples (or a strong     better prompt structure,
                                              teacher model to generate them)?   tools/agents
                                                    /             \
                                                  YES              NO
                                                   |                |
                                       Fine-tune / distill      Collect data first
                                       (Bedrock custom model    (log production, SME labels,
                                        or SageMaker + LoRA)     synthetic from teacher)

   At ANY point: is there a managed product that already does this?
   (Amazon Q Business for enterprise Q&A over docs, Q Developer for coding) -> consider it first.
```

### 1.3 Comparison table

| Factor | Prompting | RAG | Fine-tuning | Continued pre-training |
|---|---|---|---|---|
| Upfront cost | ~0 | Low–Medium | Medium–High | High |
| Data needed | A few examples | Documents | Hundreds–thousands of labelled pairs | Large unlabelled domain corpus |
| Adds new facts | No | ✅ Yes (best) | Poorly / unreliable | Somewhat |
| Changes style/format | Partly | No | ✅ Yes | Partly |
| Freshness | Instant | Re-index | Retrain | Retrain |
| Citations / explainability | n/a | ✅ Yes | No | No |
| Hosting | API | API + vector store | Often dedicated capacity | Dedicated capacity |
| Typical FDE use | Always first | Most enterprise Q&A | Format/style, narrow tasks, cost reduction | Rare; very specialised domains |

**Fine-tuning and RAG are not enemies.** A fine-tuned model can still use RAG.

### 1.4 Amazon Bedrock vs Amazon SageMaker AI

```
  More managed, less control                              More control, more ops
  <------------------------------------------------------------------------------>
  Amazon Q Business/   Bedrock (API models)   Bedrock custom    SageMaker AI     SageMaker
  Q Developer          + prompts + RAG        models / Custom   JumpStart        training jobs,
  (ready products)                            Model Import                       HyperPod, own containers
```

| | Amazon Bedrock | Amazon SageMaker AI |
|---|---|---|
| What | Serverless API access to foundation models; managed customisation | Full ML platform: notebooks, training, hosting, MLOps |
| Infra | None to manage | You choose instance types, scaling |
| Models | Curated providers (Amazon Nova, Anthropic, Meta, Mistral, Cohere, etc.) + imported models | Any model (open weights from Hugging Face, JumpStart catalog, your own) |
| Customisation | Fine-tuning, continued pre-training, distillation (for supported models) | Anything: full fine-tune, LoRA/QLoRA, RLHF/DPO, custom architectures |
| Best for | Most GenAI apps | Special models, full control, research-heavy teams |

(Note: Amazon SageMaker was renamed **Amazon SageMaker AI** in late 2024; the "next generation"
**Amazon SageMaker** brand now also includes Unified Studio for data + AI. You'll see both names.)

---

## Part 2 — Intermediate

### 2.1 Bedrock model customisation types

| Type | Input data | What it does | Example |
|---|---|---|---|
| **Fine-tuning** (supervised) | Labelled prompt → response pairs (JSONL) | Learns task/style | Classify support tickets into 40 company categories with exact label names |
| **Continued pre-training** | Unlabelled text (JSONL with `input`) | Adapts to domain vocabulary | Insurance policy wording corpus |
| **Distillation** | Prompts (and optionally responses); a **teacher** model generates responses | Transfers a big model's skill to a smaller **student** model | Sonnet-quality answers from a much cheaper, faster model for one use case |
| **Reinforcement fine-tuning** (newer, for some models) | Prompts + reward function/grader | Optimises behaviour against feedback | Check docs for current availability |
| **Custom Model Import** | Your own fine-tuned open-weight model files (e.g. Llama, Mistral, Qwen families) in S3 | Serve your model through Bedrock APIs, serverless | You fine-tuned Llama on SageMaker, now want Bedrock-style serving |

Supported base models differ per type and Region and change often — always check the
"Supported models and Regions for model customization" page.

### 2.2 Preparing training data

Data quality is **everything**. 500 clean, consistent examples beat 50,000 noisy ones.

The exact JSONL format depends on the base model:

```jsonl
{"prompt": "Classify the ticket: 'My salary slip for March is missing'", "completion": "PAYROLL_DOCUMENTS"}
{"prompt": "Classify the ticket: 'VPN keeps disconnecting'", "completion": "IT_NETWORK"}
```

Newer models (e.g. Amazon Nova, Anthropic Claude Haiku fine-tuning) use a **conversation
(messages) format** with `system` and `messages` fields, for example:

```jsonl
{"schemaVersion": "bedrock-conversation-2024", "system": [{"text": "You classify HR tickets."}], "messages": [{"role": "user", "content": [{"text": "My salary slip for March is missing"}]}, {"role": "assistant", "content": [{"text": "PAYROLL_DOCUMENTS"}]}]}
```

Check the docs page "Prepare your training datasets" for your chosen model.

Data preparation script with quality checks:

```python
# prepare_data.py
import json, random, collections

raw = [json.loads(l) for l in open("labelled_tickets.jsonl", encoding="utf-8")]
LABELS = {"PAYROLL_DOCUMENTS", "IT_NETWORK", "LEAVE", "REIMBURSEMENT", "OTHER"}

clean, seen = [], set()
for r in raw:
    text, label = r["text"].strip(), r["label"].strip().upper()
    if label not in LABELS:            # 1) remove unknown labels
        continue
    if len(text) < 5 or text in seen:  # 2) remove too-short and duplicate texts
        continue
    seen.add(text)
    clean.append({"prompt": f"Classify the ticket: '{text}'", "completion": label})

print("kept", len(clean), "of", len(raw))
print("label balance:", collections.Counter(r["completion"] for r in clean))

random.seed(42)
random.shuffle(clean)
split = int(0.9 * len(clean))
for name, rows in [("train.jsonl", clean[:split]), ("validation.jsonl", clean[split:])]:
    with open(name, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
```

Sample output:

```
kept 2841 of 3200
label balance: Counter({'IT_NETWORK': 802, 'LEAVE': 711, 'PAYROLL_DOCUMENTS': 590, 'REIMBURSEMENT': 512, 'OTHER': 226})
```

Data checklist:

| Check | Why |
|---|---|
| Remove PII or get approval to use it | Model can memorise and leak training data |
| Consistent labels/format | Inconsistent data = confused model |
| Balanced classes (or at least enough per class) | Avoid bias towards majority class |
| Hold-out **test** set never used in training | Honest evaluation |
| Represent real inputs (typos, Hinglish, short messages) | Model must handle reality |
| Licence / rights to use the data | Legal |

### 2.3 Run a Bedrock fine-tuning job with boto3

```python
# bedrock_finetune.py
import time
import boto3

bedrock = boto3.client("bedrock", region_name="us-east-1")

job = bedrock.create_model_customization_job(
    jobName="hr-ticket-classifier-ft-001",
    customModelName="hr-ticket-classifier-v1",
    roleArn="arn:aws:iam::123456789012:role/BedrockCustomizationRole",  # S3 read/write + trust bedrock.amazonaws.com
    baseModelIdentifier="amazon.titan-text-express-v1",   # choose a model that supports fine-tuning in your Region
    customizationType="FINE_TUNING",                       # or CONTINUED_PRE_TRAINING / DISTILLATION
    trainingDataConfig={"s3Uri": "s3://my-ft-bucket/data/train.jsonl"},
    validationDataConfig={"validators": [{"s3Uri": "s3://my-ft-bucket/data/validation.jsonl"}]},
    outputDataConfig={"s3Uri": "s3://my-ft-bucket/output/"},
    hyperParameters={                                       # names & valid ranges differ per base model — check docs
        "epochCount": "2",
        "batchSize": "1",
        "learningRate": "0.00001",
    },
    # vpcConfig / customModelKmsKeyId can be set for private networking and encryption
)
job_arn = job["jobArn"]
print("Started:", job_arn)

while True:
    status = bedrock.get_model_customization_job(jobIdentifier=job_arn)["status"]
    print(time.strftime("%H:%M:%S"), status)
    if status in ("Completed", "Failed", "Stopped"):
        break
    time.sleep(300)
```

Sample output:

```
Started: arn:aws:bedrock:us-east-1:123456789012:model-customization-job/amazon.titan-text-express-v1:0:8k/ab12cd34
10:15:02 InProgress
...
13:40:11 Completed
```

Training and validation **loss metrics** are written to the output S3 location. Look for:
validation loss going down and then flattening. If validation loss goes **up** while training loss
goes down → **overfitting** (reduce epochs, add data).

### 2.4 Using the custom model

After training, the custom model must be **deployed** for inference:

| Option | Notes |
|---|---|
| **Provisioned Throughput** | Buy model units (hourly; commitment options) and invoke using the provisioned model ARN. Historically required for most custom models. |
| **On-demand inference for custom models** | Available for some base models (e.g. certain Amazon Nova / Meta Llama customisations) via a custom model deployment — pay per token. Check docs for current support. |
| **Custom Model Import** | Imported models are served on-demand (billed per active model copy per time unit) — check pricing page |

```python
# Provisioned Throughput (example; it costs money per hour from creation — delete when done!)
pt = bedrock.create_provisioned_model_throughput(
    modelUnits=1,
    provisionedModelName="hr-classifier-pt",
    modelId="arn:aws:bedrock:us-east-1:123456789012:custom-model/...",   # your custom model ARN
)
pt_arn = pt["provisionedModelArn"]

rt = boto3.client("bedrock-runtime", region_name="us-east-1")
resp = rt.converse(
    modelId=pt_arn,                       # use the provisioned (or deployment) ARN as modelId
    messages=[{"role": "user", "content": [{"text": "Classify the ticket: 'Laptop charger not working'"}]}],
    inferenceConfig={"maxTokens": 10, "temperature": 0},
)
print(resp["output"]["message"]["content"][0]["text"])   # e.g. IT_HARDWARE / OTHER per your labels
```

### 2.5 Distillation in practice

```
          Prompts from production (e.g. 5,000 real HR questions)
                         |
                         v
  Teacher model (large, e.g. a Sonnet-class or Nova Premier) generates high-quality responses
                         |
                         v
  Student model (small, e.g. a Haiku-class / Nova Lite / Micro) is fine-tuned on those responses
                         |
                         v
  Evaluate student vs teacher on held-out eval set (Module 3.9)
                         |
          student >= 95% of teacher quality?  --yes--> deploy student (much cheaper, faster)
```

Bedrock Model Distillation automates the teacher-response generation and the student training
(`customizationType="DISTILLATION"` with a teacher model config — see docs for the exact
`customizationConfig` structure). It can also use your **invocation logs** as the prompt source.

### 2.6 LoRA and QLoRA (concepts)

Full fine-tuning updates **all** model weights (billions of numbers) → needs lots of GPU memory.

**LoRA (Low-Rank Adaptation)**: freeze the original weights; add small trainable matrices to some
layers. Only these small "adapter" weights are trained.

```
  Original weight matrix W (frozen, e.g. 4096 x 4096 = 16.7M params)
           +
  Low-rank update  B x A   where A: r x 4096, B: 4096 x r,   r = 8
           = 2 x 4096 x 8 = 65,536 trainable params  (~0.4% of W)

  Output = W·x + (B·A)·x * (alpha / r)
```

**QLoRA**: same as LoRA, but the frozen base model is loaded in **4-bit** precision → fits much
bigger models on one GPU (e.g. a 70B model on a single large GPU, or 7–8B models on a modest GPU).

| | Full fine-tune | LoRA | QLoRA |
|---|---|---|---|
| Trainable params | 100% | ~0.1–1% | ~0.1–1% |
| GPU memory | Very high | Medium | Low |
| Quality | Best (sometimes) | Close to full for most tasks | Slightly below LoRA, often fine |
| Output | Full model copy | Small adapter file (MBs) | Small adapter file |
| Multiple tasks | One model per task | Swap adapters on one base model | Same |

Important LoRA hyperparameters: `r` (rank, e.g. 8–64), `lora_alpha` (scaling, often 2×r),
`target_modules` (which layers, e.g. attention `q_proj`, `v_proj`), `lora_dropout`, learning rate,
epochs.

Minimal LoRA training script (runs inside a SageMaker training job or notebook with GPU;
uses Hugging Face `transformers` + `peft` + `trl`; versions change — pin them):

```python
# train_lora.py  (pip install "transformers" "peft" "trl" "datasets" "accelerate" "bitsandbytes")
import torch
from datasets import load_dataset
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import LoraConfig
from trl import SFTTrainer, SFTConfig

BASE = "meta-llama/Llama-3.2-3B-Instruct"     # gated model: accept licence on Hugging Face first

tok = AutoTokenizer.from_pretrained(BASE)
model = AutoModelForCausalLM.from_pretrained(
    BASE,
    quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16),  # QLoRA
    device_map="auto",
)

ds = load_dataset("json", data_files={"train": "train_chat.jsonl"})["train"]   # {"messages": [...]} rows

peft_cfg = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05,
                      target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], task_type="CAUSAL_LM")

trainer = SFTTrainer(
    model=model,
    train_dataset=ds,
    peft_config=peft_cfg,
    processing_class=tok,
    args=SFTConfig(output_dir="/opt/ml/model", num_train_epochs=2, per_device_train_batch_size=4,
                   gradient_accumulation_steps=4, learning_rate=2e-4, logging_steps=10, bf16=True),
)
trainer.train()
trainer.save_model("/opt/ml/model")    # SageMaker uploads /opt/ml/model to S3 at the end of the job
```

---

## Part 3 — Advanced / Production

### 3.1 SageMaker AI basics

| Building block | What it is | FDE use |
|---|---|---|
| **SageMaker Studio / notebooks** | Managed Jupyter environments (JupyterLab, Code Editor) | Experiments, data prep |
| **Training jobs** | Run a training script on managed instances; pay only while running; output to S3 | Fine-tuning runs, reproducible |
| **Managed Spot Training** | Use spare capacity, up to ~90% cheaper; must checkpoint | Cost saving for long jobs |
| **Endpoints (real-time)** | Hosted model behind HTTPS API with auto scaling | Serve open models |
| **Serverless / async inference, batch transform** | Other hosting modes | Spiky or offline workloads (check GPU support per mode) |
| **Inference components** | Pack multiple models on one endpoint with per-model resources | Cost efficiency for many models |
| **JumpStart** | Catalog of pre-trained models (Llama, Mistral, Falcon, Qwen, etc.) with one-click deploy & fine-tune | Fastest way to host open models |
| **HyperPod** | Resilient clusters for large-scale training (and inference) | Very large training; rare in FDE work |
| **Model Registry, Pipelines** | Versioning, approval workflow, CI/CD for models | Production MLOps |

### 3.2 Launch a training job with the SageMaker Python SDK

```python
# launch_training.py   (pip install sagemaker)  — run where you have an execution role
import sagemaker
from sagemaker.huggingface import HuggingFace

sess = sagemaker.Session()
role = sagemaker.get_execution_role()        # outside SageMaker, pass a role ARN string instead

estimator = HuggingFace(
    entry_point="train_lora.py",
    source_dir="src",                       # contains train_lora.py and requirements.txt
    instance_type="ml.g5.2xlarge",          # 1x A10G 24GB — fine for 3B-8B QLoRA
    instance_count=1,
    role=role,
    transformers_version="4.49",            # pick a supported DLC combination (see SDK docs)
    pytorch_version="2.5",
    py_version="py311",
    use_spot_instances=True,                # managed spot: cheaper
    max_run=4 * 3600,
    max_wait=6 * 3600,
    environment={"HF_TOKEN": "<from Secrets Manager in real projects>"},
)
estimator.fit({"train": "s3://my-ft-bucket/data/"})
print("Model artifacts:", estimator.model_data)
```

Sample output (end):

```
Training seconds: 2650
Billable seconds: 912
Managed Spot Training savings: 65.6%
Model artifacts: s3://sagemaker-us-east-1-123456789012/huggingface-pytorch-training-.../output/model.tar.gz
```

Next steps: deploy adapter + base model to an endpoint, **or** merge the adapter into the base model
and use **Bedrock Custom Model Import** for serverless serving (if the architecture is supported).

### 3.3 Deploy an open model with JumpStart

```python
# jumpstart_deploy.py
from sagemaker.jumpstart.model import JumpStartModel

model = JumpStartModel(model_id="meta-textgeneration-llama-3-1-8b-instruct")   # find IDs in JumpStart catalog
predictor = model.deploy(
    accept_eula=True,                 # Llama licence
    initial_instance_count=1,
    instance_type="ml.g5.2xlarge",
)

payload = {
    "inputs": "Explain GST in India in two sentences.",
    "parameters": {"max_new_tokens": 120, "temperature": 0.2},
}
print(predictor.predict(payload))

# IMPORTANT: endpoints bill per hour while running
# predictor.delete_model(); predictor.delete_endpoint()
```

Calling the endpoint from any app (e.g. Lambda) with boto3:

```python
import json, boto3
smr = boto3.client("sagemaker-runtime", region_name="us-east-1")
resp = smr.invoke_endpoint(
    EndpointName="meta-textgeneration-llama-3-1-8b-instruct-2026-12-10-...",
    ContentType="application/json",
    Body=json.dumps({"inputs": "Hello", "parameters": {"max_new_tokens": 50}}),
)
print(json.loads(resp["Body"].read()))
```

JumpStart LLM endpoints usually run on optimised containers (e.g. Large Model Inference (LMI) with
vLLM, or Hugging Face TGI). Payload formats differ by container — check the model card in JumpStart.
Some newer containers also accept an OpenAI-style messages API.

Remember: you can apply **Bedrock Guardrails** to SageMaker-hosted models using the
**ApplyGuardrail** API (Module 3.10). Also, some JumpStart/Marketplace models can be registered with
**Bedrock Marketplace** to use them through Bedrock APIs.

### 3.4 Cost considerations

Rough, illustrative thinking (always use the AWS Pricing Calculator for real numbers):

| Item | How it's billed | Cost driver |
|---|---|---|
| Bedrock fine-tuning | Per tokens processed in training (tokens × epochs) + monthly model storage | Dataset size × epochs |
| Bedrock custom model inference | Provisioned Throughput per model unit per hour (or on-demand per token for supported models) | Hours running |
| Custom Model Import | Per active model copy per time window + storage | Traffic pattern |
| SageMaker training | Instance-hours (spot discounts) | GPU type × hours |
| SageMaker real-time endpoint | Instance-hours, **24×7 unless scaled down** | GPU type × instances × hours |
| Data prep / labelling | People time (SMEs!) | Often the biggest hidden cost |

Break-even example (simplified):

```
Use case: classify 2,000,000 tickets/month, ~400 input + 5 output tokens each.

Option A: large API model on-demand
   tokens/month ≈ 2M × 405 ≈ 810M tokens  -> cost = 810M/1000 × price_per_1k_in (+ output)
Option B: fine-tuned small model
   + one-time training cost + monthly hosting (PT hours or per-token price of the small model)

Rule: compute both with current prices. Fine-tuning a SMALL model usually wins only at
HIGH, STEADY volume. At low volume, on-demand API + good prompt is cheaper and simpler.
```

Hidden costs to mention to customers:

- Re-training when the base model is deprecated or a better one arrives (every 6–12 months).
- Maintaining the data pipeline and eval set.
- GPU capacity availability for endpoints.
- Engineering time to operate SageMaker endpoints (patching containers, scaling, monitoring).

### 3.5 Evaluating fine-tuned models

Always compare against **strong baselines** on the **same held-out test set**:

| Candidate | Accuracy | p95 latency | Cost / 1k requests |
|---|---|---|---|
| Large model + few-shot prompt | 91% | 2.8 s | $$$ |
| Small model + few-shot prompt | 82% | 0.7 s | $ |
| Small model fine-tuned | 93% | 0.6 s | $ (+ hosting) |
| Small model distilled from large | 92% | 0.6 s | $ (+ hosting) |

Also check: no regression on **general behaviour** (safety refusals, other tasks — "catastrophic
forgetting"), and that it doesn't **leak training data** (memorised PII).

### 3.6 Amazon Q Business and Q Developer — when a product fits better

Sometimes the best "solution" is **not building**. An FDE who recommends a managed product when it
fits earns long-term trust.

**Amazon Q Business** — a managed GenAI assistant for employees, over company data.

| Feature | Detail |
|---|---|
| Data connectors | Many built-in (S3, SharePoint, Confluence, Salesforce, ServiceNow, Google Drive, Jira, etc.) |
| Access control | Respects document permissions (ACLs) from sources using identity integration (IAM Identity Center) |
| Actions / plugins | Create Jira tickets, ServiceNow incidents, custom plugins |
| Q Apps | Users create lightweight GenAI apps from conversations |
| Admin controls | Guardrails-like controls: blocked topics, response scope, global controls |
| Pricing | Per user per month subscription tiers (check pricing page) |

**Amazon Q Developer** — GenAI assistant for software development: code suggestions in IDEs, chat,
agentic coding tasks, code transformation (e.g. Java version upgrades, .NET porting), security
scans, AWS console help and CLI assistance.

Decision guide:

| Customer need | Recommend |
|---|---|
| "Employees should ask questions over SharePoint + Confluence with permissions respected, in weeks" | **Q Business** first; build custom only if gaps |
| "Customer-facing chatbot inside our mobile app with our brand and custom flows" | **Custom build** (Bedrock + KB + Guardrails) — Q Business is for employees |
| "Our developers want AI coding help and Java 8 → 17 upgrades" | **Q Developer** |
| "Highly custom agent integrating 30 internal systems with complex logic" | Custom (Bedrock/AgentCore + Strands) |
| "Need full control of prompts, models, evals and UX" | Custom |

Trade-offs: products are faster to deploy and include security and connectors, but give **less
control** over model choice, prompts, retrieval tuning and UX, and use per-user pricing (can be
expensive for large populations with low usage — or cheap for heavy users).

---

## Real-world FDE scenario

**Customer:** An Indian logistics company. 1.5 million customer emails/month (Hinglish, typos).
They want: (1) classify each email into 35 intents, (2) extract AWB (tracking) number, (3) draft a
reply. Their data science lead says: "Let's fine-tune Llama 70B on SageMaker."

**What you did**

1. **Evals first.** Built a 600-email labelled test set with their ops team.
2. **Baseline prompting** on Bedrock:
   - Large model, few-shot: intent accuracy 88%, cost too high for 1.5M/month, p95 2.5 s.
   - Small model, few-shot: 79% — confusion between similar intents ("delivery delayed" vs "delivery rescheduled").
3. **Analysis:** extraction of AWB numbers worked well with a regex + small model; the problem was
   **intent taxonomy specifics** (a style/label-boundary problem) — a good fit for fine-tuning.
   Reply drafting needed **current policies** → RAG, not fine-tuning.
4. **Decision:** Bedrock **distillation** — large model as teacher on 8,000 historical emails (labels
   reviewed by ops for 1,000 of them), small model as student, used only for classification.
5. **Result:** student accuracy 91% (better than the teacher's 88% after label review!), p95 0.5 s,
   classification cost down ~85%. Reply drafting stayed on a mid-size model + RAG + guardrails.

**Trade-offs discussed with the customer**

| Option | Why not chosen |
|---|---|
| Fine-tune Llama 70B on SageMaker | GPU endpoint 24×7 cost, ops burden, team lacks MLOps; no evidence 70B needed |
| Fine-tune for reply drafting | Policies change monthly → would need retraining; RAG is better |
| Q Business | Customer-facing email workflow, not employee Q&A |

Lesson: **the problem decided the tool**, not the hype.

---

## Common mistakes & how to avoid them

| Mistake | Impact | Fix |
|---|---|---|
| Fine-tuning to add knowledge (product catalogue, policies) | Hallucinations, stale facts, retraining cost | Use RAG for facts |
| Skipping prompt/RAG baseline | Can't prove fine-tuning helped | Baseline with evals first |
| Too little or noisy data | Model learns noise | Clean, consistent, 500+ examples; SME review |
| Test data leaked into training | Fake high accuracy | Strict split, dedupe across splits |
| Too many epochs | Overfitting | Watch validation loss; early stop |
| Forgetting hosting cost | Surprise bill (PT / endpoints run 24×7) | Calculate hosting before training; delete idle endpoints |
| PII in training data | Model may regurgitate it | Scrub/mask PII; approvals |
| Not planning for base model deprecation | Forced migration | Keep data + pipeline reproducible |
| Ignoring licences of open models | Legal risk | Check model licence (e.g. Llama acceptable use, commercial terms) |
| Building a custom employee Q&A bot when Q Business fits | Months of work for a commodity feature | Evaluate managed products first |

---

## Best practices / strategies

- **"Prompt → RAG → fine-tune"** in that order, each step justified by eval numbers.
- **Data is the product**: invest in labelling guidelines and SME review.
- **Start small**: small models + LoRA/distillation often beat huge models on narrow tasks.
- **Make training reproducible**: versioned data in S3, code in Git, hyperparameters logged, SageMaker Pipelines or IaC.
- **Use Spot + checkpoints** for SageMaker training.
- **Auto-scale or schedule** endpoints (scale to zero where supported, or shut down non-prod at night).
- **Security**: VPC mode for training jobs, KMS encryption for data and model artifacts, least-privilege roles.
- **Re-evaluate quarterly**: new base models may make your fine-tune unnecessary.
- **Offer managed products honestly** — the customer's outcome matters more than building.

---

## Hands-on labs

> Cost warning: fine-tuning and GPU endpoints are the most expensive labs in this phase.
> - Bedrock fine-tuning on a small dataset: a few US dollars, but **Provisioned Throughput costs per hour** — create it only if needed and delete immediately.
> - SageMaker `ml.g5.2xlarge` endpoint: roughly US$1–2/hour (check pricing) — **delete endpoints after testing**.
> - Use Spot for training jobs.

### Lab 1 — Decision tree practice (Easy, no cost)

For each scenario, choose prompting / RAG / fine-tune / distill / Q Business / Q Developer and justify
in 2 sentences:
(a) Answer employee questions from 20,000 SharePoint pages with permissions.
(b) Always output JSON in a strict schema for invoice extraction (current model fails 3% of the time).
(c) Classify 5M short SMS messages per month into 12 categories.
(d) Chatbot answering questions about daily changing product prices.
(e) Upgrade 200 Java 8 applications to Java 17.

<details><summary>Solution</summary>

(a) Q Business (connectors + ACLs) — custom RAG only if gaps. (b) Prompting first: use tool use /
forced `toolChoice` with a JSON schema + validation and retry; fine-tune only if still failing.
(c) Distillation or fine-tuning a small model — high steady volume, narrow task. (d) RAG (or tool call
to the price API) — facts change daily. (e) Q Developer code transformation.
</details>

### Lab 2 — Prepare and validate a fine-tuning dataset (Medium)

Create a 600-row ticket classification dataset (synthetic via an LLM + manual review of 100 rows).

**Acceptance criteria**
- `train.jsonl` / `validation.jsonl` / `test.jsonl` (80/10/10), no duplicates across splits.
- Label distribution printed; no class < 5%.
- Script validates every line is valid JSON with the required fields for your chosen base model.

<details><summary>Solution</summary>

Extend `prepare_data.py`: create three splits; check `set(train_texts) & set(test_texts) == set()`;
`json.loads` every line in a validation loop and assert required keys (`prompt`/`completion` or
`schemaVersion`/`messages`). Generate synthetic data with variety: typos, Hinglish, short/long
messages, and review a sample manually.
</details>

### Lab 3 — Bedrock fine-tuning vs prompting (Hard)

Fine-tune a supported small model on your dataset; compare with few-shot prompting on the test set.

**Acceptance criteria**
- Customisation job completes; you show training/validation loss from S3 metrics.
- Accuracy table: base + few-shot vs fine-tuned.
- All billable resources (Provisioned Throughput / deployments) deleted; screenshot of empty list.

<details><summary>Solution</summary>

Use `bedrock_finetune.py`. For inference, use the cheapest supported option (on-demand custom model
deployment if your base model supports it; otherwise 1 model unit PT with no commitment, test quickly,
then `delete_provisioned_model_throughput`). Evaluate with a loop over `test.jsonl` comparing exact
label match. Expect fine-tuned accuracy to exceed few-shot on label-boundary cases.
</details>

### Lab 4 — Deploy an open model with JumpStart and guard it (Medium)

Deploy a small instruct model (≤ 8B) from JumpStart, call it from Python, and apply a Bedrock guardrail
to its outputs with `ApplyGuardrail`.

**Acceptance criteria**
- Endpoint returns a response; latency measured for 10 calls.
- Output with a phone number gets masked by the guardrail.
- Endpoint deleted at the end.

<details><summary>Solution</summary>

Use `jumpstart_deploy.py`, then:
```python
out = predictor.predict({"inputs": "Write a sample contact line with a phone number.",
                         "parameters": {"max_new_tokens": 60}})
text = out[0]["generated_text"] if isinstance(out, list) else out.get("generated_text", str(out))
print(check(text, source="OUTPUT"))   # check() from Module 3.10
predictor.delete_model(); predictor.delete_endpoint()
```
Response format depends on the container — print the raw output first.
</details>

### Lab 5 — QLoRA training job on SageMaker (Hard)

Run `train_lora.py` as a SageMaker training job with Spot instances on a 1–3B model.

**Acceptance criteria**
- Job completes; adapter artifacts in S3; spot savings shown in logs.
- Short write-up: training time, cost, and next step (endpoint vs Custom Model Import after merging).

<details><summary>Solution</summary>

Use `launch_training.py` with `instance_type="ml.g5.2xlarge"`, `use_spot_instances=True`, and
checkpointing (`checkpoint_s3_uri`) for resilience. Store the HF token in Secrets Manager and read it
in the script. After training, merge the adapter (`model.merge_and_unload()` in PEFT) and save full
weights in Hugging Face format to S3 if you plan to use Bedrock Custom Model Import (check supported
architectures).
</details>

---

## Interview questions

<details><summary>1. A customer wants to fine-tune a model on their policy documents so the chatbot "knows" them. What do you advise?</summary>

Use RAG instead: facts change, RAG gives citations, no retraining, and access control per document.
Fine-tuning is for behaviour/style/format, not reliable knowledge injection. Run an eval to show RAG
quality; consider fine-tuning only for remaining style/format issues.
</details>

<details><summary>2. Explain fine-tuning vs continued pre-training vs distillation.</summary>

Fine-tuning: supervised labelled prompt-response pairs to teach a task/style. Continued pre-training:
unlabelled domain text to adapt vocabulary and domain knowledge. Distillation: a large teacher model
generates responses used to train a smaller student model to match its quality on a specific task,
reducing cost and latency.
</details>

<details><summary>3. What are LoRA and QLoRA and why do they matter?</summary>

LoRA freezes base weights and trains small low-rank adapter matrices — ~0.1–1% of parameters — so
training needs far less memory and produces small adapters that can be swapped. QLoRA additionally
loads the frozen base model in 4-bit, letting larger models be fine-tuned on smaller GPUs with
little quality loss.
</details>

<details><summary>4. How do you serve a Bedrock custom model, and what cost trap should you warn about?</summary>

Via Provisioned Throughput (hourly model units) or, for supported models, on-demand custom model
deployment; imported models via Custom Model Import. Trap: Provisioned Throughput and GPU endpoints
bill per hour whether used or not — calculate hosting costs before training and delete unused
capacity.
</details>

<details><summary>5. When would you choose SageMaker AI over Bedrock?</summary>

When you need models not available in Bedrock, full control over training (custom methods, RLHF/DPO,
architectures), specific inference containers or hardware, or the customer already has strong MLOps on
SageMaker. Bedrock is preferred for serverless simplicity and managed customisation of supported
models.
</details>

<details><summary>6. How would you evaluate whether a fine-tuned model is ready for production?</summary>

Held-out test set never seen in training; compare with prompt-only baselines on quality, latency and
cost; check general capabilities and safety for regressions; test for training-data leakage; run
shadow/canary in production; set up monitoring and a retraining plan.
</details>

<details><summary>7. When is Amazon Q Business a better choice than a custom RAG app?</summary>

Employee-facing Q&A across enterprise sources where built-in connectors, document-level permissions,
admin controls and fast deployment matter more than custom UX, model choice or deep retrieval tuning.
Not for customer-facing branded apps or highly custom workflows.
</details>

<details><summary>8. What data issues most often break fine-tuning projects?</summary>

Inconsistent labels, too few examples for some classes, train/test leakage, unrepresentative data
(clean text vs messy real inputs), PII in data, no labelling guidelines, and no SME review.
</details>

---

## Self-check

1. Which is better for daily-changing prices: RAG or fine-tuning? Why?
2. What does a rising validation loss with falling training loss mean?
3. Roughly what fraction of parameters does LoRA train?
4. Name two SageMaker features that reduce training/hosting cost.
5. Give one scenario for Q Developer and one for Q Business.

<details><summary>Answers</summary>

1. RAG — facts change often; no retraining needed and answers can cite sources.
2. Overfitting — reduce epochs, add/clean data, regularise.
3. Around 0.1–1% (only the low-rank adapter matrices).
4. Managed Spot Training; auto scaling / inference components / deleting idle endpoints (also serverless/async inference).
5. Q Developer: Java version upgrades or IDE coding help. Q Business: employee Q&A over SharePoint/Confluence with permissions.
</details>

---

## Further reading

- Bedrock model customisation: https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html
- Prepare datasets for customisation: https://docs.aws.amazon.com/bedrock/latest/userguide/model-customization-prepare.html
- Bedrock Model Distillation: https://docs.aws.amazon.com/bedrock/latest/userguide/model-distillation.html
- Bedrock Custom Model Import: https://docs.aws.amazon.com/bedrock/latest/userguide/model-customization-import-model.html
- Provisioned Throughput: https://docs.aws.amazon.com/bedrock/latest/userguide/prov-throughput.html
- Amazon SageMaker AI Developer Guide: https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html
- SageMaker JumpStart: https://docs.aws.amazon.com/sagemaker/latest/dg/studio-jumpstart.html
- SageMaker Managed Spot Training: https://docs.aws.amazon.com/sagemaker/latest/dg/model-managed-spot-training.html
- SageMaker Python SDK: https://sagemaker.readthedocs.io/
- Amazon Q Business: https://docs.aws.amazon.com/amazonq/latest/qbusiness-ug/what-is.html
- Amazon Q Developer: https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/what-is.html
- AWS Pricing Calculator: https://calculator.aws/
