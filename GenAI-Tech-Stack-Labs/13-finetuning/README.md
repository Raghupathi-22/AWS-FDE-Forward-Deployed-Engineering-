# 13 — Fine-tuning (and Distillation)

Decide when fine-tuning is the right tool, prepare and validate a Bedrock training dataset, understand LoRA with numpy, submit Bedrock customization/distillation jobs, and prove the tuned model is better on a held-out set.

## What is it?

**Fine-tuning** means continuing to train an existing model on *your* labelled examples (input → ideal output) so it learns a behaviour: a tone, a format, a narrow task. **Distillation** is a special case: a big "teacher" model writes the answers, and a small "student" model is trained to copy them — cheaper and faster at inference.

Analogy: a new graduate (the base model) already knows English and general knowledge. Fine-tuning is the company's 2-week onboarding with real example tickets — after it, they reply in the company style without reading the 20-page guideline every time. RAG, instead, is giving them the policy binder to look up facts.

## Why use it? / What problem does it solve?

- A long few-shot prompt is expensive on **every** call; fine-tuning "bakes it in" → shorter prompts, smaller model, lower cost and latency.
- Strict **format/tone** (JSON schema, brand voice, medical note structure) that prompting cannot make consistent.
- A narrow, high-volume task (classification, extraction, routing) where a **small tuned model** matches a big model.
- Distillation: you already have a good big model but it is too slow/expensive at 10M requests/day.

## When to use / when NOT to use

| Fine-tune when... | Do NOT fine-tune when... |
|---|---|
| You need consistent style/format and prompting is not enough | You need the model to know **facts** that change → use RAG |
| You have 100s–1000s of high-quality, reviewed examples | You have 50 examples (use few-shot prompting) |
| High volume makes a small model + short prompt worth it | Low volume — the training + hosting cost will never pay back |
| You have an eval set to prove improvement | You cannot measure quality (you will not know if it got worse) |
| Distillation: a big model is good but too costly | You have not tried prompt engineering yet |

## Key concepts

| Concept | Meaning | AWS mapping |
|---|---|---|
| Supervised fine-tuning (SFT) | Train on input → ideal output pairs | Bedrock `create_model_customization_job(customizationType="FINE_TUNING")` |
| Continued pre-training | Train on unlabelled domain text | `CONTINUED_PRE_TRAINING` (selected models) |
| Distillation | Teacher answers → train student | `DISTILLATION` + `distillationConfig.teacherModelConfig` |
| Reinforcement fine-tuning | Train with a reward/grader function | `REINFORCEMENT_FINE_TUNING` (Lambda grader) |
| Conversation JSONL | `{"schemaVersion": "bedrock-conversation-2024", "system": [...], "messages": [...]}` | Nova and newer models |
| Prompt/completion JSONL | `{"prompt": ..., "completion": ...}` | Older text models (e.g. Titan Text) |
| Hyperparameters | epochs, batch size, learning rate, warm-up | `hyperParameters` (strings, model-specific) |
| LoRA / QLoRA | Train small low-rank adapters, freeze base weights | SageMaker AI (JumpStart, training jobs, HyperPod) |
| Hosting a custom model | Run the tuned model | Bedrock custom model on-demand deployment or Provisioned Throughput; SageMaker endpoints |
| Held-out evaluation | Compare base vs tuned on unseen data | Bedrock Evaluations (module 10) |

## How it works

```
 raw tickets ─► clean ─► drop bad/low-CSAT ─► PII scrub ─► dedupe ─► convert (Bedrock JSONL) ─► split train/val
      (02_prepare_dataset.py)                                                         │
                                                                         validate (03) │
                                                                                      ▼
  S3: train.jsonl, validation.jsonl ──► create_model_customization_job ──► IAM role (trust: bedrock.amazonaws.com)
                                               │  FINE_TUNING (base: Nova Micro)  or  DISTILLATION (teacher Nova Pro → student Nova Lite)
                                               ▼
                         poll get_model_customization_job ──► custom model ARN + loss metrics in S3
                                               ▼
                 on-demand custom model deployment  /  Provisioned Throughput ──► Converse API
                                               ▼
                    evaluate base vs tuned on HELD-OUT set (06) ──► ship only if better
```

LoRA in one line: `W_new = W_frozen + (alpha/r) · B·A`, where B is `d×r`, A is `r×d`, and `r` is tiny (e.g. 8).

## Files in this lab

| Script | What it teaches |
|---|---|
| `data\raw_support_tickets.jsonl` | 30 raw tickets with real-life problems: duplicates, PII, empty and very long rows, low CSAT |
| `data\heldout_eval.jsonl` | 8 unseen questions with reference replies and must-have keywords |
| `01_when_to_finetune.py` | Decision helper scoring prompting vs RAG vs fine-tuning vs distillation on 4 customer scenarios |
| `02_prepare_dataset.py` | Clean, filter, PII scrub, dedupe, Bedrock conversation + prompt/completion JSONL, train/val split, token stats |
| `03_validate_dataset.py` | Schema, role alternation, empty text, size checks; demo on a deliberately broken file |
| `04_lora_concepts_numpy.py` | LoRA from scratch: frozen W, train only A and B, parameter savings, rank sweep, merging |
| `05_bedrock_customization_job.py` | IAM trust/permission policies, fine-tuning + distillation job payloads, polling, deployment options, SageMaker JumpStart alternative (dry-run) |
| `06_evaluate_base_vs_finetuned.py` | Held-out comparison: token F1, keyword recall, style compliance, brevity, cost; leakage check |

## How to run

```powershell
# from the repo root
python 13-finetuning\01_when_to_finetune.py
python 13-finetuning\02_prepare_dataset.py
python 13-finetuning\03_validate_dataset.py
python 13-finetuning\04_lora_concepts_numpy.py
python 13-finetuning\05_bedrock_customization_job.py
python 13-finetuning\06_evaluate_base_vs_finetuned.py

# switch to real Bedrock
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
# to really submit the job in 05:
$env:FT_ROLE_ARN="arn:aws:iam::<acct>:role/<role>"; $env:FT_S3_BUCKET="<bucket>"
# to compare against your real tuned model in 06:
$env:FT_MODEL_ARN="<custom-model-deployment-or-provisioned-arn>"
```

## Sample output

Real output in mock mode (trimmed):

```
C. 10M/day ticket routing, Claude works but costly                               (01)
  Distillation: +8 | Prompt engineering: +3 | Fine-tuning: +2 | RAG: -1
  -> Recommendation: Distillation
       +4 a teacher already gives good answers -> distil it

[Step 2] Cleaning report                                                          (02)
  empty_reply : 1
  too_long    : 1
  low_csat    : 4
  duplicate   : 1
  pii_masked  : 3
  kept        : 23
  example after PII scrub: My refund shows completed but my bank has no money. Email me at [EMAIL]
[Step 3] Split: train=19  validation=4  (seed 42)

  train.jsonl                  records=19  valid=19  roles={'user': 19, 'assistant': 19} tokens/record max=144 -> PASS   (03)
  broken_example.jsonl         records=6   valid=1   roles={'user': 5, 'assistant': 4} tokens/record max=120 -> FAIL
     line 2: schemaVersion must be 'bedrock-conversation-2024'
     line 3: message 0: role 'assistant' but expected 'user' (roles must alternate)
     line 4: messages must be a list with at least 2 turns
     line 6: invalid JSON: Expecting value

[Step 2] Train a rank-4 LoRA adapter (only A and B change, W stays frozen)        (04)
    step    0  loss=1.17645
    step   10  loss=0.69343
    step   20  loss=0.03449
    step   80  loss=0.00010
  Final loss 0.00010 with 512 trainable params = 12.5% of full fine-tuning
  rank  trainable  % of full  final loss
     1        128       3.1%     0.37932
     2        256       6.2%     0.00010

[DRY-RUN] Need AWS credentials + FT_ROLE_ARN + FT_S3_BUCKET to submit. Nothing was sent to AWS.   (05)

  model                                 TokenF1  KwRecall  Style%  <=60w% avg in tok  $ per 1M req   (06)
  base (Nova Pro + 5-shot prompt)          0.06      0.00      0%    100%        283        300.20
  fine-tuned (Nova Micro, short)           0.50      0.38    100%    100%         44          6.72
  Tuned model wins on 8/8 items.
```

Note: in 06 the tuned model learned the **style** (100%) but recalled the key **fact** only 38% of the time — it sometimes answers with the closest-but-wrong reply. That is why fine-tuning is usually combined with RAG for facts.

## Real-world use cases

- **Insurance (claims notes → structured JSON)**: fine-tune Nova Micro on 5,000 reviewed examples; cut prompt length by 80% and cost by >10×.
- **Telecom ticket routing at 10M/day**: distil Claude/Nova Pro routing decisions into Nova Lite using invocation logs.
- **Brand voice for a retail chatbot**: SFT on top-rated agent replies (high CSAT) — combined with RAG for policy facts.
- **Regulated on-prem-style needs**: LoRA on an open model with SageMaker AI in the customer's VPC when they require weight ownership.
- **Code or SQL dialect**: fine-tune on internal query examples so the model writes the company's SQL style.

## Best practices & common mistakes

- ✅ Try prompting and RAG first; fine-tune only with a clear metric to beat.
- ✅ Curate: high-quality, reviewed, diverse examples; remove low-rated answers, duplicates and PII.
- ✅ Keep a **held-out** set and check for **leakage** (near-duplicates between train and test).
- ✅ Validate JSONL locally before upload; start with default hyperparameters; change one at a time.
- ✅ Watch training vs validation loss: validation going up = overfitting → fewer epochs / more data.
- ✅ Least-privilege IAM role with `aws:SourceAccount`/`aws:SourceArn` conditions; encrypt with KMS if required.
- ❌ Fine-tuning to teach facts that change (you will retrain forever).
- ❌ Training on raw production logs with customer PII.
- ❌ Comparing tuned vs base on the training set (always looks great).
- ❌ Forgetting hosting cost (Provisioned Throughput is billed per hour even when idle).

## Exercises

1. In `02_prepare_dataset.py`, change the CSAT filter to keep everything. How many rows are added? Why might that hurt? Hint: low-CSAT replies teach bad behaviour.
2. Add a multi-turn example (user → assistant → user → assistant) to the raw data and make 02 and 03 support it. Hint: `messages` just gets longer; roles must still alternate.
3. In `04_lora_concepts_numpy.py`, make `true_delta` rank 6. Which LoRA rank is now enough? Plot (print) loss vs rank.
4. In 06, add a "RAG + tuned" variant: put the relevant policy text in the prompt of the tuned model. Does keyword recall improve?
5. Write the distillation prompts file from 05 through the PII scrubber from 02 before writing it.

## Interview questions

1. **Fine-tuning vs RAG?** RAG gives the model fresh, citable facts at query time; fine-tuning changes behaviour (style, format, skill). Facts that change → RAG; consistent behaviour or cheaper small model → fine-tuning; often both.
2. **What is LoRA and why is it popular?** Freeze the base weights and train small low-rank matrices A and B (W + BA). Far fewer trainable parameters, less GPU memory, small adapters per task, can be merged for zero extra latency.
3. **What is model distillation?** A large teacher model generates answers for your prompts; a smaller student model is trained on them to get similar quality at lower cost/latency. Bedrock Model Distillation automates this.
4. **What data format does Bedrock fine-tuning use for Nova?** JSONL with `schemaVersion: "bedrock-conversation-2024"`, an optional `system` list, and `messages` alternating user/assistant, ending with the assistant.
5. **How do you know fine-tuning worked?** Compare base vs tuned on a held-out set with task metrics (correctness, format compliance, safety), check for leakage and overfitting (validation loss), and check cost/latency.
6. **How do you serve a Bedrock custom model?** On-demand custom model deployment (supported models) or Provisioned Throughput, then call it through the Converse API with the deployment/provisioned ARN.
