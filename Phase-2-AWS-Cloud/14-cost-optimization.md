# Module 2.14 — Cost Optimization & FinOps on AWS (including GenAI cost)

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 12 hours

## Why this matters for an FDE

The first question a CFO asks after a successful GenAI pilot is: **"What will this cost us at full scale?"** The second is: **"Why was last month's bill 3× the estimate?"** A brilliant solution that costs more than the business value it creates will be switched off. As an FDE you must estimate costs *before* building, design for cost (right model, caching, right compute), put guardrails in place (budgets, tags, anomaly alerts), and explain cost in business terms — **cost per document, cost per conversation, cost per claim** — not "GB-seconds". In India especially, customers are very cost-sensitive; a clear, honest cost model often wins the deal.

## Learning objectives

- [ ] Explain AWS pricing models: on-demand, Savings Plans, Reserved Instances, Spot, free tier
- [ ] Use Cost Explorer, Budgets, Cost Anomaly Detection, Cost Optimization Hub, Compute Optimizer
- [ ] Design and enforce a tagging strategy for cost allocation
- [ ] Rightsize compute and storage; choose S3 storage classes and lifecycle rules
- [ ] Calculate Lambda vs Fargate costs for a given workload
- [ ] Estimate and optimise GenAI cost: tokens, model choice, prompt caching, batch, provisioned throughput
- [ ] Find hidden costs: NAT Gateway, data transfer, logs, idle resources, vector stores
- [ ] Produce a written cost estimate and lead a FinOps conversation with a customer

---

## Part 1 — Basics

### 1.1 How AWS charges you (analogy)

AWS is like electricity: you pay for what you use, metered. But there are many meters, and some keep running even when you're not "using" anything (like a fridge). The fridges of AWS: NAT Gateways, load balancers, idle databases, provisioned capacity, vector store minimum capacity, log storage.

Main cost drivers:

| Driver | Examples |
|---|---|
| **Compute** time | EC2 hours, Fargate vCPU/GB-hours, Lambda GB-seconds |
| **Storage** | S3 GB-month, EBS GB-month, snapshots, log storage |
| **Requests / operations** | S3 PUT/GET, DynamoDB read/write units, API Gateway requests, SQS requests |
| **Data transfer** | Internet egress, cross-AZ, cross-region, NAT data processing |
| **Per-hour "always-on" resources** | NAT Gateway, ALB, interface VPC endpoints, OpenSearch, RDS, provisioned throughput |
| **Tokens** (GenAI) | Input and output tokens per model, embeddings, guardrail text units |

### 1.2 Pricing models

| Model | Discount vs on-demand | Commitment | Flexibility | Best for |
|---|---|---|---|---|
| **On-demand** | 0% | None | Full | New/unpredictable workloads, PoCs |
| **Compute Savings Plans** | Up to ~66% | $/hour for 1 or 3 years | Any EC2 family/region/OS, **Fargate, Lambda** | Steady baseline compute |
| **EC2 Instance Savings Plans** | Up to ~72% | $/hour, 1/3 yrs | One instance family in one region | Very stable EC2 fleets |
| **Reserved Instances** | Up to ~72% | 1/3 yrs | Specific attributes | RDS, ElastiCache, OpenSearch, Redshift (Savings Plans don't cover these) |
| **Spot Instances / Fargate Spot** | Up to ~90% (EC2), ~70% (Fargate) | None | Can be interrupted (2-min notice) | Batch, CI, queue workers, stateless, fault-tolerant |
| **SageMaker Savings Plans** | Up to ~64% | 1/3 yrs | SageMaker ML instances | Self-hosted models on SageMaker |
| **Bedrock Provisioned Throughput** | Depends | Hourly (no-commit) or 1/6-month term | Per model unit | Custom/fine-tuned models, guaranteed throughput |

> Payment options for Savings Plans / RIs: **No upfront, Partial upfront, All upfront** — more upfront = more discount.

> Rule: **Commit only to the baseline you are sure about** (e.g. 60–80% of steady usage); cover the rest with on-demand and Spot.

### 1.3 The cost tools map

```
          ┌─────────────────── AWS Billing and Cost Management ────────────────────┐
 PLAN     │ Pricing Calculator (estimates)  ·  Free Tier usage tracking            │
 SEE      │ Cost Explorer (graphs, filters, forecasts) · Data Exports / CUR 2.0     │
          │ (detailed line items → S3 → Athena/QuickSight) · Cost Categories        │
 CONTROL  │ Budgets (+ Budget actions) · Cost Anomaly Detection · SCPs              │
 OPTIMISE │ Cost Optimization Hub · Compute Optimizer · Trusted Advisor ·           │
          │ Savings Plans recommendations · S3 Storage Lens                         │
          └────────────────────────────────────────────────────────────────────────┘
```

### 1.4 First steps in a new account (do these on day 1)

```bash
# 1. A monthly budget with email alerts at 80% actual and 100% forecasted
aws budgets create-budget --account-id $ACCOUNT \
  --budget '{"BudgetName":"monthly-total","BudgetLimit":{"Amount":"200","Unit":"USD"},
             "TimeUnit":"MONTHLY","BudgetType":"COST"}' \
  --notifications-with-subscribers '[
    {"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":80,"ThresholdType":"PERCENTAGE"},
     "Subscribers":[{"SubscriptionType":"EMAIL","Address":"you@example.com"}]},
    {"Notification":{"NotificationType":"FORECASTED","ComparisonOperator":"GREATER_THAN","Threshold":100,"ThresholdType":"PERCENTAGE"},
     "Subscribers":[{"SubscriptionType":"EMAIL","Address":"you@example.com"}]}]'

# 2. Cost anomaly detection across services
aws ce create-anomaly-monitor --anomaly-monitor '{"MonitorName":"services","MonitorType":"DIMENSIONAL","MonitorDimension":"SERVICE"}'
# then create-anomaly-subscription with the monitor ARN, threshold (e.g. $50 impact) and email/SNS
```

Also: enable **Cost Explorer** (it takes ~24 h to populate), enable **Cost Optimization Hub** and **Compute Optimizer** (opt-in), and activate your **cost allocation tags**.

### 1.5 Cost Explorer from Python

```python
import boto3, datetime as dt
ce = boto3.client("ce", region_name="us-east-1")   # Cost Explorer API endpoint is us-east-1

end = dt.date.today().replace(day=1)
start = (end - dt.timedelta(days=1)).replace(day=1)
resp = ce.get_cost_and_usage(
    TimePeriod={"Start": start.isoformat(), "End": end.isoformat()},
    Granularity="MONTHLY",
    Metrics=["UnblendedCost"],
    GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
)
rows = [(g["Keys"][0], float(g["Metrics"]["UnblendedCost"]["Amount"]))
        for g in resp["ResultsByTime"][0]["Groups"]]
for svc, amt in sorted(rows, key=lambda r: -r[1])[:10]:
    print(f"{svc:<45} ${amt:,.2f}")
```

> Each Cost Explorer API request costs $0.01 — fine for daily reports, don't call it in a tight loop.

### 1.6 Tagging for cost allocation

Without tags, the bill says "Lambda: $4,000". With tags it says "Project docs-ai, env prod, team claims: $3,100".

Recommended minimum tag set:

| Tag key | Example | Why |
|---|---|---|
| `project` | `docs-ai` | Which product |
| `env` | `dev` / `stage` / `prod` | Separate PoC/test from prod |
| `owner` | `team-claims` | Who to ask |
| `cost-center` | `CC-4410` | Chargeback to finance |
| `data-classification` | `confidential` | Security (not cost, but same discipline) |

Apply everywhere via IaC (`cdk.Tags.of(app).add(...)`, Terraform `default_tags`), enforce with **Tag Policies** (AWS Organizations) and SCPs/Config rules, and **activate** them as cost allocation tags in Billing (only activated tags appear in Cost Explorer, and only from activation onward).

GenAI tip: Bedrock on-demand model invocations don't carry your resource tags directly. To allocate token costs per team/app, use **application inference profiles** (you create them with tags, and call the model through the profile ARN) — then Bedrock usage shows up by tag. Also emit token metrics per tenant/feature from your app (Module 2.12).

---

## Part 2 — Intermediate

### 2.1 Rightsizing compute

Most workloads are over-provisioned "just in case". Steps:
1. Measure: CPU, memory (needs CloudWatch agent on EC2; Container Insights for ECS), p95 not average.
2. Use **Compute Optimizer** recommendations (EC2, ASG, EBS, Lambda memory, ECS on Fargate task sizes, RDS).
3. Change in non-prod first; load-test; then prod.
4. Switch to **Graviton** (ARM) — typically ~20% cheaper and often faster for Python/Java/Node workloads.
5. Schedule non-prod to **stop at night/weekends** (Instance Scheduler, scheduled scaling to 0) — saves ~65% of non-prod compute.

**Lambda memory tuning**: Lambda CPU scales with memory. More memory can be *cheaper* if the function finishes faster. Use the open-source **AWS Lambda Power Tuning** (Step Functions) to test 128 MB → 3 GB and pick the best cost/speed point.

### 2.2 Storage: S3 classes and lifecycle

Approximate us-east-1 prices per GB-month (check your region — ap-south-1 is slightly different):

| Class | ~$/GB-month | Retrieval | Min duration | Use for |
|---|---|---|---|---|
| S3 Standard | 0.023 | Free, ms | — | Hot data |
| S3 Intelligent-Tiering | 0.023 → 0.0125 → 0.004 (auto) + small monitoring fee per object | Free, ms (for frequent/infrequent/archive-instant tiers) | — | **Unknown or changing access patterns — best default for most data lakes** |
| S3 Standard-IA | 0.0125 | Per-GB fee, ms | 30 days, 128 KB min billable size | Accessed ~monthly |
| S3 One Zone-IA | 0.01 | Per-GB fee | 30 days | Re-creatable data |
| S3 Glacier Instant Retrieval | 0.004 | Higher per-GB fee, ms | 90 days | Quarterly access, needs fast |
| S3 Glacier Flexible Retrieval | 0.0036 | Minutes–hours | 90 days | Backups |
| S3 Glacier Deep Archive | 0.00099 | 12–48 hours | 180 days | Compliance archives (7–10 years) |
| S3 Express One Zone | Higher storage, cheaper requests | Single-digit ms | — | Very high request-rate, latency-sensitive (ML training, caching) |

Lifecycle policy example for a document pipeline (CDK):

```python
s3.Bucket(self, "Docs",
    lifecycle_rules=[
        s3.LifecycleRule(id="raw-to-archive", prefix="raw/",
            transitions=[
                s3.Transition(storage_class=s3.StorageClass.INTELLIGENT_TIERING, transition_after=Duration.days(0)),
                s3.Transition(storage_class=s3.StorageClass.DEEP_ARCHIVE, transition_after=Duration.days(365)),
            ],
            expiration=Duration.days(365 * 8)),                     # retention agreed with compliance
        s3.LifecycleRule(id="tmp-cleanup", prefix="tmp/", expiration=Duration.days(7)),
        s3.LifecycleRule(id="old-versions", noncurrent_version_expiration=Duration.days(30)),
        s3.LifecycleRule(id="abort-mpu", abort_incomplete_multipart_upload_after=Duration.days(7)),
    ])
```

Storage traps:
- **Many tiny objects** in IA/Glacier: per-object overhead and minimum sizes make them *more* expensive. Batch small files (e.g. zip/Parquet) before archiving.
- **Versioning without noncurrent expiration** silently doubles storage.
- **Incomplete multipart uploads** are invisible in listings but billed.
- **EBS snapshots and unattached volumes** accumulate; gp2 → **gp3** saves ~20% with better baseline performance.
- **CloudWatch Logs** with "never expire" (see Module 2.12).

### 2.3 Data transfer — the hidden bill

```
                         Internet egress: ~$0.09/GB (us-east-1, first 10 TB; ap-south-1 is higher)
                                ▲
 ┌──────────── Region ──────────┼─────────────────────────────────┐
 │  AZ-a ◄────── $0.01/GB each direction ──────► AZ-b            │
 │   │                                                             │
 │   └─► NAT Gateway: ~$0.045/hour + ~$0.045/GB processed ──► internet / AWS public endpoints
 │   └─► Gateway endpoint (S3, DynamoDB): FREE                     │
 │   └─► Interface endpoint: ~$0.01/hour/AZ + ~$0.01/GB            │
 └───────────────────────────────────────────────────────────────┘
       Cross-region transfer: ~$0.02/GB (varies)
```

Practical rules:
- **Always add S3 and DynamoDB gateway endpoints** — free, and stops NAT charges for S3 traffic (big for document pipelines and ECR image layers).
- Pulling large container images through NAT on every scale-out costs money — use ECR VPC endpoints or keep images small.
- CloudFront egress is often cheaper than direct S3/ALB egress, and the first 1 TB/month is free.
- Chatty microservices across AZs add up; for high-volume internal traffic, consider AZ-aware routing.

### 2.4 Lambda vs container cost math

**Formulas** (approximate us-east-1 list prices — always recheck):
- Lambda (x86): `requests × $0.20/1M  +  requests × duration_s × memory_GB × $0.0000166667`; ARM ≈ 20% cheaper per GB-s.
- Fargate (x86, Linux): `tasks × hours × (vCPU × $0.04048 + GB × $0.004445)`; ARM ≈ 20% cheaper.
- ALB: ~$0.0225/hour + LCU charges (~$0.008/LCU-hour). API Gateway HTTP API: ~$1.00 per million requests; REST API: ~$3.50 per million.

**Worked example A — low traffic internal tool** (1 request/second average, 300 ms, 512 MB):

| | Lambda + HTTP API | Fargate (2 × 0.5 vCPU/1 GB for HA) + ALB |
|---|---|---|
| Requests/month | 2.59 M | 2.59 M |
| Compute | 2.59M × 0.3 s × 0.5 GB = 388,800 GB-s × $0.0000166667 = **$6.48** | 2 × 730 h × (0.5×0.04048 + 1×0.004445) = 2 × 730 × 0.024685 = **$36.04** |
| Requests | 2.59 × $0.20 = **$0.52** | — |
| Front door | HTTP API 2.59 × $1.00 = **$2.59** | ALB ~$16.43 + LCU ~$6 = **~$22** |
| **Total** | **≈ $9.60/month** | **≈ $58/month** |

**Worked example B — busy API** (50 requests/second average, 300 ms, 512 MB; mostly waiting on I/O):

| | Lambda + HTTP API | Fargate (4 × 1 vCPU/2 GB) + ALB |
|---|---|---|
| Requests/month | 50 × 86,400 × 30 = 129.6 M | 129.6 M |
| Compute | 129.6M × 0.3 × 0.5 = 19.44M GB-s × $0.0000166667 = **$324** | 4 × 730 × (1×0.04048 + 2×0.004445) = 4 × 730 × 0.04937 = **$144** |
| Requests | 129.6 × $0.20 = **$25.92** | — |
| Front door | HTTP API 129.6 × $1.00 = **$129.60** | ALB $16.43 + LCU ~$40 = **~$56** |
| **Total** | **≈ $480/month** | **≈ $200/month** |

Takeaways:
- Low or spiky traffic → **Lambda** wins (no idle cost).
- Steady, high traffic → **containers** usually win, especially for I/O-bound work where one task can serve many concurrent requests (Lambda bills every concurrent request's waiting time separately).
- But include **people cost**: Lambda needs less ops. And note that in GenAI apps, **model tokens usually dwarf compute** (see 2.5).
- Savings Plans apply to both Lambda and Fargate (Compute SP).

### 2.5 GenAI cost fundamentals

**Tokens**: models charge per 1,000 or 1 million tokens, separately for **input** (prompt) and **output** (completion). Output tokens usually cost **4–5×** more than input. Rough rule for English: 1 token ≈ 0.75 words; Indian languages in many tokenizers use **more tokens per word** (sometimes 2–4×) — measure with real samples!

Illustrative on-demand prices per **1M tokens** (us-east-1 list prices at time of writing — **always check the Bedrock pricing page**; prices differ by region and change often):

| Model (example) | Input $/1M | Output $/1M | Typical use |
|---|---|---|---|
| Amazon Nova Micro | ~0.035 | ~0.14 | Classification, routing, simple extraction |
| Amazon Nova Lite | ~0.06 | ~0.24 | Multimodal, summarisation at scale |
| Claude 3 Haiku | ~0.25 | ~1.25 | Fast general tasks |
| Amazon Nova Pro | ~0.80 | ~3.20 | Stronger reasoning, multimodal |
| Claude Sonnet-class models | ~3.00 | ~15.00 | Complex reasoning, coding, agents |
| Titan Text Embeddings V2 | ~0.02 | — | Embeddings |

The same workload can differ in cost by **50–100×** depending on model choice.

**Cost formula per request:**

```
cost = input_tokens/1e6 × input_price + output_tokens/1e6 × output_price
     (+ embeddings + reranking + guardrails + retrieval infra + compute)
```

Python estimator (use real `usage` numbers from Bedrock responses):

```python
from dataclasses import dataclass

@dataclass
class ModelPrice:
    input_per_m: float
    output_per_m: float
    cache_read_per_m: float | None = None   # if prompt caching is supported

PRICES = {   # illustrative — load real prices from config, not code
    "nova-micro": ModelPrice(0.035, 0.14),
    "haiku": ModelPrice(0.25, 1.25),
    "sonnet": ModelPrice(3.00, 15.00, cache_read_per_m=0.30),
}

def monthly_llm_cost(model: str, requests: int, in_tok: int, out_tok: int,
                     cached_tok: int = 0, cache_hit_rate: float = 0.0) -> float:
    p = PRICES[model]
    uncached = in_tok - cached_tok * cache_hit_rate
    cost_in = requests * uncached / 1e6 * p.input_per_m
    if p.cache_read_per_m and cached_tok:
        cost_in += requests * cached_tok * cache_hit_rate / 1e6 * p.cache_read_per_m
    cost_out = requests * out_tok / 1e6 * p.output_per_m
    return round(cost_in + cost_out, 2)

for m in PRICES:
    print(m, monthly_llm_cost(m, requests=440_000, in_tok=3_000, out_tok=400))
# nova-micro ≈ 70.84 ; haiku ≈ 550.0 ; sonnet ≈ 6600.0
```

(Cache writes have their own price — usually somewhat higher than normal input — ignored here for simplicity.)

### 2.6 GenAI cost levers (biggest first)

| Lever | Typical saving | How |
|---|---|---|
| **Right model for each step** | 10–50× | Small model for classification/routing/extraction; large only for hard reasoning. Bedrock **Intelligent Prompt Routing** can route between models in a family automatically. |
| **Fewer input tokens** | 30–70% | Retrieve fewer, better chunks (reranking); trim chat history (summarise old turns); shorter system prompts; remove unused tool definitions |
| **Cap output tokens** | 20–50% | `maxTokens`, "answer in ≤ 5 bullets", structured JSON output |
| **Prompt caching** | Up to ~90% on cached input, lower latency | Put the **static prefix** (system prompt, tools, few-shot, long doc) first and mark a cache checkpoint; cache TTL is short (minutes), works when the same prefix is reused frequently and is above the model's minimum cacheable length |
| **Response/semantic caching** | 20–60% for repetitive FAQs | Cache answers for identical/similar questions (ElastiCache/MemoryDB/DynamoDB) — careful with personalised or permission-sensitive answers |
| **Batch inference** | ~50% vs on-demand | Bedrock batch jobs (JSONL in S3) for non-real-time work: nightly document classification, backfills |
| **Lower-priority service tiers** | Varies | Where available, Bedrock offers tiers trading latency for price (e.g. a "Flex" tier) — check current docs/models |
| **Distillation / fine-tuning a smaller model** | Big at scale | Teach a small model the task; requires eval rigour |
| **Provisioned Throughput** | Not usually a saving for base models | Needed for custom models and guaranteed capacity; only cheaper at very high, steady utilisation — do the math |

Prompt caching with the Converse API (supported models only):

```python
resp = bedrock.converse(
    modelId=MODEL_ID,
    system=[
        {"text": LONG_STATIC_SYSTEM_PROMPT_AND_POLICIES},   # e.g. 3,000 tokens, identical every call
        {"cachePoint": {"type": "default"}},               # cache everything above this point
    ],
    messages=[{"role": "user", "content": [{"text": user_question}]}],
    inferenceConfig={"maxTokens": 400},
)
u = resp["usage"]
print(u.get("cacheReadInputTokens"), u.get("cacheWriteInputTokens"), u["inputTokens"], u["outputTokens"])
```

### 2.7 Hidden GenAI infrastructure costs

| Item | Trap | Mitigation |
|---|---|---|
| Vector store (e.g. OpenSearch Serverless for Knowledge Bases) | Minimum OCU capacity billed 24×7 even with zero queries (hundreds of $/month per collection with redundancy) | Share collections across dev KBs; disable redundancy in dev; consider Aurora PostgreSQL pgvector, or S3 Vectors for low-QPS/large, cost-sensitive use cases (check current availability and limits) |
| Re-embedding the whole corpus on every change | Embedding cost and ingestion time | Incremental sync; only changed docs |
| Logging full prompts/responses | CloudWatch Logs ingestion $$ | Sample, S3 for invocation logs, retention |
| Agents with many loops | Each step = full prompt + tools again | Limit iterations, smaller model for planning steps, cache |
| Guardrails | Charged per text units processed | Apply to the parts that need it; tune policies |
| Evaluation/LLM-as-judge in CI | Hidden dev cost | Small smoke sets on PRs, full evals nightly |
| GPU endpoints (self-hosted models) | Idle GPU = $$$ | Use serverless/managed models unless volume justifies; scale to zero for dev |

---

## Part 3 — Advanced / Production

### 3.1 Worked estimate 1 — Internal RAG assistant

**Assumptions** (always write these down and get the customer to confirm):
- 2,000 employees, 10 questions/working day, 22 working days → **440,000 questions/month**
- Per question: 500 system + 2,000 retrieved context + 500 history/question = **3,000 input tokens**, **400 output tokens**
- 50,000 documents × ~5,000 tokens for initial ingestion; 5% change per month
- Region pricing approximated with us-east-1 list prices; 1 USD ≈ ₹85 (check current rate)

| Component | Calculation | Haiku-class | Sonnet-class |
|---|---|---|---|
| LLM input | 440k × 3,000 = 1.32B tokens | 1,320 × $0.25 = $330 | 1,320 × $3 = $3,960 |
| LLM output | 440k × 400 = 176M tokens | 176 × $1.25 = $220 | 176 × $15 = $2,640 |
| Query embeddings | 440k × 50 tokens = 22M | $0.44 | $0.44 |
| Ingestion embeddings (initial, one-time) | 250M tokens × $0.02/M | $5 one-time | $5 one-time |
| Monthly re-ingestion | 5% × 250M = 12.5M | $0.25 | $0.25 |
| Vector store | e.g. OpenSearch Serverless prod collection (estimate) | ~$350 | ~$350 |
| API compute (Fargate 2–4 tasks + ALB) | | ~$120 | ~$120 |
| Observability (logs, metrics, traces) | | ~$60 | ~$60 |
| Guardrails, WAF, misc | | ~$50 | ~$50 |
| **Monthly total** | | **≈ $1,130 (≈ ₹96,000)** | **≈ $7,180 (≈ ₹6.1 lakh)** |
| **Cost per question** | | **≈ $0.0026 (≈ ₹0.22)** | **≈ $0.016 (≈ ₹1.4)** |

Optimisation scenario (Sonnet-class, because evals showed Haiku wasn't accurate enough for 30% of questions):
- Route: 70% simple questions → Haiku-class, 30% complex → Sonnet-class.
- Prompt caching: static 500-token system prompt is too small to benefit alone; with 2,000 tokens of policies + few-shot examples moved into a cached prefix, cache hit rate 80%.
- Retrieval: rerank and send 1,200 instead of 2,000 context tokens.

Result: LLM cost drops from ~$6,600 to roughly ~$2,000–2,300 — same quality on the eval set. **This is the conversation that wins customer trust.**

### 3.2 Worked estimate 2 — Document processing pipeline (cost per page)

Workload: 100,000 pages/month (20,000 documents × 5 pages), extract fields from invoices.

| Step | Pricing basis (illustrative) | Monthly |
|---|---|---|
| Textract `DetectDocumentText` (OCR only) | ~$1.50 / 1,000 pages | $150 |
| *Alternative*: Textract `AnalyzeDocument` Forms + Tables | ~$65 / 1,000 pages | *$6,500* |
| LLM field extraction (Nova Lite-class): 800 in + 300 out tokens/page | 80M × $0.06 + 30M × $0.24 | $4.80 + $7.20 = $12 |
| Step Functions Standard: 20 transitions/doc | 400k × $0.025/1k | $10 |
| Lambda (glue), SQS, EventBridge | | ~$5 |
| S3 storage (50 GB, Intelligent-Tiering) + requests | | ~$3 |
| DynamoDB on-demand (results) | | ~$5 |
| CloudWatch | | ~$20 |
| **Total (OCR + LLM path)** | | **≈ $205/month → ≈ $0.002 per page (≈ ₹0.17)** |

Insight to share with the customer: "Using OCR + a small LLM to extract fields is **~30× cheaper** than Textract Forms+Tables for this document type, with similar accuracy on our 500-document test set. For complex tables, we'll route only those pages to `AnalyzeDocument` Tables." (Also consider Bedrock Data Automation for document workflows — price per page, compare.) Always validate accuracy before choosing on price.

### 3.3 Provisioned Throughput vs on-demand — break-even thinking

```
on-demand monthly cost  = tokens_per_month × price_per_token
provisioned cost        = model_units × hourly_price × 730 (or term price)
break-even utilisation  = provisioned cost / (on-demand cost at 100% of PT capacity)
```

If your traffic uses a provisioned model unit only 30% of the time (office hours), on-demand is usually cheaper. Provisioned throughput makes sense for: custom/fine-tuned models (required for many), strict latency/throughput guarantees, or very high steady usage. **Always ask: what's the utilisation?**

### 3.4 Savings Plans strategy

1. Look at 30–60 days of steady usage (Cost Explorer → Savings Plans → Recommendations).
2. Commit to the **floor** (the lowest hourly spend you always have), not the average.
3. Prefer **Compute Savings Plans** for flexibility (covers EC2, Fargate, Lambda across regions/families).
4. Buy in **tranches** (e.g. quarterly) rather than one big commitment — usage changes as you optimise.
5. Track **utilisation** (are you using what you committed?) and **coverage** (how much of eligible spend is covered?). Target: utilisation ~100%, coverage 60–80%.
6. Don't buy commitments for a workload you're about to rightsize or move to Spot.

### 3.5 Spot done right

- Diversify instance types (10+ types across families/sizes) and AZs; use `price-capacity-optimized` allocation.
- Handle interruption: EventBridge "EC2 Spot Instance Interruption Warning" / ECS task draining; checkpoint long jobs.
- Ideal: CI runners, batch embedding jobs, queue workers, EKS node groups via **Karpenter** mixing Spot and on-demand.
- Avoid for: single-instance databases, stateful services without replication.

### 3.6 Governance and FinOps practice

**FinOps** = finance + engineering + business working together on cloud spend. FinOps Foundation phases: **Inform → Optimize → Operate**.

| Phase | What you set up |
|---|---|
| Inform | Tags, cost allocation, dashboards per team/product, unit cost metrics, showback reports |
| Optimize | Rightsizing, commitments, Spot, storage lifecycle, model routing, caching |
| Operate | Budgets & anomaly alerts, monthly cost reviews, cost in architecture reviews, policies (SCPs, tag policies) |

Unit economics (the language business understands):

```
cost per claim processed    = (pipeline infra + tokens + OCR) / claims processed
cost per conversation       = (LLM + retrieval + compute share) / conversations
gross margin impact         = price per unit − cost per unit
```

Publish unit cost metrics to CloudWatch (from app usage + daily Cost Explorer/CUR data) and put them on the main dashboard next to latency and errors.

**Guardrails that prevent bill shock**:
- Budgets per account/project with **Budget actions** (e.g. apply an SCP denying new expensive resources in sandbox accounts when budget exceeded).
- SCPs denying large GPU instance families in sandbox accounts.
- Per-user/per-tenant token quotas in the app (store counters in DynamoDB/ElastiCache).
- `maxTokens` on every call; WAF rate limits.
- Anomaly detection on token metrics (Module 2.12) and Cost Anomaly Detection.
- Auto-cleanup of sandbox resources (e.g. nightly Lambda deleting untagged resources, or AWS Nuke in sandbox accounts).

### 3.7 Data Exports (CUR 2.0) + Athena for deep analysis

For detailed analysis (per resource, per hour, per tag), set up **Data Exports** (CUR 2.0) to S3 in Parquet and query with Athena (or the **Cost and Usage Dashboards** via QuickSight / CUDOS).

```sql
-- Top Bedrock usage types last month by application inference profile tag
SELECT line_item_usage_type,
       resource_tags['user_project'] AS project,
       SUM(line_item_unblended_cost) AS cost
FROM cur2
WHERE product['product_name'] = 'Amazon Bedrock'
  AND billing_period = '2026-01'
GROUP BY 1, 2
ORDER BY cost DESC
LIMIT 20;
```

(Exact column names depend on your export configuration — inspect the table schema first.)

---

## Real-world FDE scenario

**Customer**: An Indian edtech company ("PadhaiPlus") built a GenAI doubt-solving tutor for 1.5 million students (Hindi + English). Pilot cost was fine; after the national launch, the monthly AWS bill jumped from $8k to $95k. The CFO wants to shut it down.

**Your investigation (week 1)**:
1. Cost Explorer by service: Bedrock 78%, CloudWatch 9%, OpenSearch Serverless 6%, NAT Gateway 4%.
2. Token metrics by feature: the "explain step-by-step" feature used a Sonnet-class model with **8,000 input tokens per call** — full chat history (up to 40 turns) re-sent every time, plus 10 retrieved chunks.
3. Hindi questions averaged **2.6× more tokens** than English for the same content.
4. 22% of questions were near-duplicates ("What is photosynthesis?") across students.
5. CloudWatch: full prompts logged at INFO level, never-expire retention.
6. NAT: ECS tasks downloading a 2 GB model file from S3 via NAT on every scale-out (no S3 gateway endpoint!).

**Actions (weeks 2–4)**:

| Action | Saving |
|---|---|
| Routing: Nova Lite/Haiku-class for 75% of simple questions, Sonnet-class for complex maths/science (eval-verified) | ~55% of Bedrock |
| Summarise history after 6 turns; top-4 reranked chunks instead of 10 | ~35% of remaining input tokens |
| Prompt caching for the 2,500-token tutor persona + curriculum rules | ~20% of remaining input cost |
| Semantic cache for top FAQs per grade (ElastiCache, 24-h TTL, no personal data) | ~18% of requests served from cache |
| Logs: INFO without prompts, 14-day retention, prompts sampled 1% to S3 | ~85% of CloudWatch |
| S3 gateway endpoint; model baked into image | NAT data charges almost gone |
| Compute Savings Plan for the Fargate baseline | ~20% of compute |

**Result**: Monthly bill from $95k → ~$24k at higher traffic; cost per doubt from ₹4.10 → ₹0.95. Answer quality on the 600-question eval set: unchanged (slightly better for simple questions due to shorter, focused context). Per-student daily token quotas added to prevent abuse.

**Trade-offs discussed**: Semantic cache risks wrong answers for subtly different questions → strict similarity threshold and cache only for non-personalised FAQ-style questions. Routing adds a classification step (+150 ms) → acceptable.

---

## Common mistakes & how to avoid them

| Mistake | Impact | Fix |
|---|---|---|
| No budget or anomaly alert | Bill shock discovered at month end | Budgets + anomaly detection on day 1 |
| Tags not activated for cost allocation | Can't see cost per project | Activate tags in Billing; enforce with tag policies |
| Using the biggest model for everything | 10–50× higher LLM cost | Eval-driven model routing |
| Sending full chat history and too many chunks | Input token explosion | Summarise history, rerank, limit context |
| No `maxTokens` | Long, expensive outputs | Set limits; ask for concise formats |
| Forgetting NAT data processing | Surprise network bill | S3/DynamoDB gateway endpoints, ECR endpoints, review traffic |
| Leaving dev environments running 24×7 | Paying for idle | Schedules, scale to zero, ephemeral envs |
| Idle vector store collections per developer | Hundreds of $/month each | Shared dev collections, cheaper vector options for dev |
| Buying Savings Plans before optimising | Locked into waste | Optimise first, then commit to the floor |
| Estimating tokens from English only | Underestimate for Indian languages | Measure tokens with real multilingual samples |
| Ignoring per-request fees (S3 PUT, KMS calls) | Surprises at scale | Batch small objects; S3 bucket keys for SSE-KMS |
| Presenting cost without assumptions | Customer distrust when reality differs | Always list assumptions and ranges |

## Best practices / strategies

1. **Estimate before you build**: a 1-page cost model with assumptions, low/expected/high scenarios.
2. **Measure unit cost** (per document/conversation/user) from day 1 and show it on dashboards.
3. **Design for cost**: serverless for spiky, containers for steady; gateway endpoints; lifecycle policies; small models first.
4. **Eval-driven model choice** — never downgrade a model without an eval set proving quality holds.
5. **Tag everything, enforce with policy**, activate cost allocation tags.
6. **Non-prod hygiene**: schedules, TTL tags, auto-cleanup, smaller sizes.
7. **Commit to the floor, in tranches**, after optimisation.
8. **Make cost visible to engineers** — weekly cost report in the team channel; cost diffs in PRs (e.g. Infracost for Terraform).
9. **Review monthly with the customer**: trends, anomalies, next optimisations, upcoming commitments.
10. **Explain in rupees and business units** for Indian customers, and keep USD list prices + exchange rate assumptions explicit.

---

## Hands-on labs

> ⚠️ Most cost tools are free; Cost Explorer API calls cost $0.01 each; Bedrock calls cost a few cents. No long-running resources needed except where stated.

### Lab 1 (Easy) — Budgets, anomaly detection, and tags

**Tasks**: Create a $20 monthly budget with 50%/80%/100% (forecast) alerts. Create a cost anomaly monitor + subscription. Tag 3 resources with `project=fde-lab` and activate `project` as a cost allocation tag.

**Acceptance criteria**: Budget visible with 3 notifications; anomaly monitor active; tag shows as "Active" in Billing → Cost allocation tags (data appears in Cost Explorer within ~24 h).

**Cleanup**: Delete budget and anomaly monitor if not needed (both are free to keep — keep them!).

<details><summary>Solution</summary>

```bash
MON=$(aws ce create-anomaly-monitor --anomaly-monitor \
  '{"MonitorName":"svc-monitor","MonitorType":"DIMENSIONAL","MonitorDimension":"SERVICE"}' --query MonitorArn --output text)
aws ce create-anomaly-subscription --anomaly-subscription "{
  \"SubscriptionName\":\"daily-anomalies\",\"MonitorArnList\":[\"$MON\"],
  \"Subscribers\":[{\"Type\":\"EMAIL\",\"Address\":\"you@example.com\"}],
  \"Frequency\":\"DAILY\",
  \"ThresholdExpression\":{\"Dimensions\":{\"Key\":\"ANOMALY_TOTAL_IMPACT_ABSOLUTE\",\"MatchOptions\":[\"GREATER_THAN_OR_EQUAL\"],\"Values\":[\"10\"]}}}"

aws ce update-cost-allocation-tags-status --cost-allocation-tags-status TagKey=project,Status=Active
aws ce list-cost-allocation-tags --tag-keys project
```

A tag key only appears in the list after it has been used on a resource and billing data has been processed (can take up to 24 h).
</details>

### Lab 2 (Easy–Medium) — Weekly cost report script

**Tasks**: Write a Python script that prints last 7 days' cost by service and by `project` tag, highlights services whose cost grew > 30% vs the previous 7 days, and posts the result to an SNS topic.

**Acceptance criteria**: Script runs, produces both tables, and sends one SNS message.

**Cleanup**: Delete SNS topic.

<details><summary>Solution</summary>

```python
import boto3, datetime as dt
ce = boto3.client("ce", region_name="us-east-1")
sns = boto3.client("sns")

def cost_by(group_key, start, end, gtype="DIMENSION"):
    r = ce.get_cost_and_usage(TimePeriod={"Start": start, "End": end}, Granularity="DAILY",
        Metrics=["UnblendedCost"], GroupBy=[{"Type": gtype, "Key": group_key}])
    totals = {}
    for day in r["ResultsByTime"]:
        for g in day["Groups"]:
            totals[g["Keys"][0]] = totals.get(g["Keys"][0], 0) + float(g["Metrics"]["UnblendedCost"]["Amount"])
    return totals

today = dt.date.today()
cur = cost_by("SERVICE", str(today - dt.timedelta(7)), str(today))
prev = cost_by("SERVICE", str(today - dt.timedelta(14)), str(today - dt.timedelta(7)))
tags = cost_by("project", str(today - dt.timedelta(7)), str(today), gtype="TAG")

lines = ["Cost last 7 days by service:"]
for s, c in sorted(cur.items(), key=lambda x: -x[1])[:10]:
    p = prev.get(s, 0)
    flag = " ⚠️ +{:.0f}%".format((c - p) / p * 100) if p > 1 and c > p * 1.3 else ""
    lines.append(f"  {s:<40} ${c:8.2f}{flag}")
lines.append("By project tag:")
lines += [f"  {k or '(untagged)':<40} ${v:8.2f}" for k, v in sorted(tags.items(), key=lambda x: -x[1])]
report = "\n".join(lines)
print(report)
sns.publish(TopicArn="arn:aws:sns:ap-south-1:123456789012:cost-report", Subject="Weekly AWS cost", Message=report)
```

Tag group keys come back as `project$value` — strip the prefix for display. Schedule it weekly with EventBridge Scheduler + Lambda.
</details>

### Lab 3 (Medium) — Lambda vs Fargate calculator

**Tasks**: Write a function `compare(rps, duration_ms, memory_mb, task_vcpu, task_gb, tasks)` that returns monthly Lambda (+HTTP API) and Fargate (+ALB) costs using the formulas in 2.4. Find the break-even requests/second for a 300 ms, 512 MB API with a 2-task (0.5 vCPU/1 GB) Fargate service.

**Acceptance criteria**: Function reproduces worked examples A and B within ±10%; break-even rps printed.

**Cleanup**: none.

<details><summary>Solution</summary>

```python
H = 730
def lambda_cost(rps, dur_ms, mem_mb, gbs=0.0000166667, per_m=0.20, api_per_m=1.00):
    req = rps * 86400 * 30
    return req * dur_ms / 1000 * mem_mb / 1024 * gbs + req / 1e6 * (per_m + api_per_m)

def fargate_cost(vcpu, gb, tasks, alb_fixed=16.43, lcu=6.0):
    return tasks * H * (vcpu * 0.04048 + gb * 0.004445) + alb_fixed + lcu

def break_even(dur_ms=300, mem_mb=512, vcpu=0.5, gb=1, tasks=2):
    f = fargate_cost(vcpu, gb, tasks)
    rps = 0.1
    while lambda_cost(rps, dur_ms, mem_mb) < f:
        rps += 0.1
    return round(rps, 1), round(f, 2)

print(lambda_cost(1, 300, 512), fargate_cost(0.5, 1, 2))   # ≈ 9.6 vs ≈ 58.5
print(break_even())                                        # ≈ 6 rps
```

Break-even is around **6 requests/second** average for these assumptions (the fixed 2 small tasks can handle that load if I/O-bound). Real decisions also consider ALB LCU growth, task capacity limits, cold starts, and ops effort.
</details>

### Lab 4 (Medium–Hard) — Measure real token usage and the effect of prompt caching

**Tasks**: Call a Bedrock model that supports prompt caching 20 times with the same ~3,000-token system prompt and different short questions: first without a cache point, then with one. Record `usage` fields and compute cost per call with your estimator. Also measure token counts for the same question in English and Hindi.

**Acceptance criteria**: Table showing input tokens, cache read/write tokens, latency, and estimated cost for both runs; Hindi/English token ratio reported.

**Cleanup**: none (cost: a few cents to ~$0.50 depending on model).

<details><summary>Solution</summary>

```python
import time, boto3
brt = boto3.client("bedrock-runtime", region_name="us-east-1")
MODEL = "<a model/inference profile ID that supports prompt caching in your region>"
SYSTEM = "You are a tutor. " + ("Policy rule. " * 900)     # ~3k tokens of static text

def ask(q, cache):
    system = [{"text": SYSTEM}] + ([{"cachePoint": {"type": "default"}}] if cache else [])
    t = time.time()
    r = brt.converse(modelId=MODEL, system=system,
                     messages=[{"role": "user", "content": [{"text": q}]}],
                     inferenceConfig={"maxTokens": 100})
    u = r["usage"]
    return {"in": u["inputTokens"], "out": u["outputTokens"],
            "cache_read": u.get("cacheReadInputTokens", 0), "cache_write": u.get("cacheWriteInputTokens", 0),
            "ms": int((time.time() - t) * 1000)}

for cache in (False, True):
    rows = [ask(f"Question {i}: what is {i}+{i}?", cache) for i in range(20)]
    print("cache" if cache else "no-cache", rows[:3], "...")

en = ask("Explain photosynthesis in two sentences.", False)["in"]
hi = ask("प्रकाश संश्लेषण को दो वाक्यों में समझाइए।", False)["in"]
print("Hindi/English input token ratio (question part only is small; compare with longer texts):", hi, en)
```

Observe: first cached call shows `cache_write`, subsequent calls (within the TTL) show `cache_read` ≈ 3,000 and much smaller `inputTokens`. For a fair language comparison, use a long paragraph translated into both languages and measure with an empty/short system prompt.
</details>

### Lab 5 (Hard) — Full cost estimate for a customer proposal

**Tasks**: For this scenario, produce a 1–2 page cost estimate (Markdown or spreadsheet) with assumptions, low/expected/high scenarios, monthly and per-unit cost in USD and INR, and the top 5 optimisation levers:
> A logistics company wants a WhatsApp-based assistant for 50,000 truck drivers (Hindi, Marathi, Tamil, English) to answer questions about deliveries and payments. Expected 3 messages/driver/day, 30 days. Answers use RAG over 5,000 SOP documents and an API call to their delivery system. Must stay in India.

**Acceptance criteria**: Clear assumptions (tokens per language, models available in-region, vector store choice, compute), per-message cost, sensitivity analysis (what if usage is 3× higher?), and data-residency notes affecting model choice.

**Cleanup**: none.

<details><summary>Solution</summary>

Model answer outline:
- Volume: 50,000 × 3 × 30 = **4.5M messages/month**.
- Tokens: measured average 1,500 input (system 600 cached + 700 context + 200 question/history), 150 output; Indic languages ×2 multiplier applied to user/context portions → ~2,300 input, 250 output.
- Model: a small, fast model available **in ap-south-1** (in-region, no cross-region profile due to residency) for 85% of messages; larger model for 15% escalations.
- LLM cost example with a ~$0.06/$0.24 small model for 85% of messages: input 3.825M × 2,300 = 8.8B tokens → ~$528; output 3.825M × 250 = 956M → ~$230. Escalations (15% = 675k messages on a ~$0.80/$3.20 model): input 1.55B → ~$1,242; output 169M → ~$540. **LLM ≈ $2,540/month.** With caching of the 600-token prefix (only if above the model's minimum cacheable length) and a semantic cache for top FAQs (≈20% hit rate), expected ≈ $2,000.
- Retrieval: vector store (~$350 OpenSearch Serverless or ~$150 Aurora pgvector small) + embeddings (~$5).
- Compute: Lambda behind API Gateway for WhatsApp webhooks (spiky, 4.5M req/month → ~$30–60); delivery API calls via VPC.
- WhatsApp Business messaging fees (Meta, not AWS) — often **larger than AWS cost**; call it out explicitly.
- Observability/security ~$150.
- **Expected ≈ $2,500–3,000/month ≈ ₹2.1–2.6 lakh → ≈ $0.0006 ≈ ₹0.05 per message**; high scenario (3× usage, no caching) ≈ $8,000/month.
- Levers: model routing, caching, concise answers in local language, history trimming, batch nightly SOP processing, Savings Plan for baseline compute.

(Your numbers will differ — what matters is clear assumptions, current prices from the pricing pages, and scenario ranges.)
</details>

---

## Interview questions

<details><summary>1. A customer's GenAI bill tripled in a month. How do you investigate?</summary>

Cost Explorer by service/usage type/region and tag; check Bedrock token usage by model (CloudWatch `InputTokenCount`/`OutputTokenCount`, app metrics per feature/tenant); look for prompt growth (history, context), model changes, agent loops, abuse (WAF logs, per-user tokens), new features, logging volume, vector store or NAT changes. Then fix (limits, routing, caching), add anomaly alarms and budgets, and report unit costs.
</details>

<details><summary>2. Explain Savings Plans vs Reserved Instances vs Spot.</summary>

Savings Plans: commit $/hour for 1–3 years; Compute SP applies flexibly to EC2, Fargate and Lambda; EC2 Instance SP is cheaper but tied to a family/region. RIs: capacity-specific commitments, now mainly relevant for RDS, ElastiCache, OpenSearch, Redshift. Spot: spare capacity with up to ~90% discount but can be interrupted — for fault-tolerant workloads. Combine: commit to the floor, on-demand for peaks, Spot for flexible jobs.
</details>

<details><summary>3. When is Lambda cheaper than Fargate and vice versa?</summary>

Lambda is cheaper for low, spiky or unpredictable traffic because there's no idle cost. Fargate is usually cheaper for steady, high traffic, especially I/O-bound workloads where one task serves many concurrent requests (Lambda bills each concurrent request's duration). Include front-door costs (API Gateway vs ALB) and operational effort.
</details>

<details><summary>4. What are the main levers to reduce LLM cost without hurting quality?</summary>

Eval-driven model routing (small models for easy tasks), reducing input tokens (better retrieval/reranking, history summarisation, shorter prompts), capping output, prompt caching for static prefixes, response/semantic caching for repeated questions, batch inference for offline work, and distillation/fine-tuning a smaller model at scale. Validate each change with an evaluation set.
</details>

<details><summary>5. How does prompt caching work on Bedrock and when does it help?</summary>

You mark a cache checkpoint after a static prefix (system prompt, tools, documents). The first request writes the prefix to the cache; later requests with the identical prefix within the TTL read it at a large discount and with lower latency. It helps when a long prefix (above the model's minimum) is reused frequently; it doesn't help for short or constantly changing prompts. Check model support and cache pricing.
</details>

<details><summary>6. What hidden costs do you check in an AWS architecture review?</summary>

NAT Gateway hours and data processing, cross-AZ/cross-region data transfer, internet egress, idle load balancers and interface endpoints, always-on vector stores/databases, log ingestion and retention, high-cardinality custom metrics, unattached EBS volumes and old snapshots, S3 versioning/incomplete multipart uploads, KMS request volume, and dev environments running 24×7.
</details>

<details><summary>7. How do you allocate Bedrock costs to different teams or applications?</summary>

Use application inference profiles with cost allocation tags per team/app and invoke models through them; separate accounts per team/app when possible; emit per-tenant/feature token metrics from the app; and combine with CUR/Data Exports for showback/chargeback.
</details>

<details><summary>8. How would you present a cost estimate to a customer's CFO?</summary>

One page: business units (cost per conversation/document), monthly totals with low/expected/high scenarios, clear assumptions (volumes, tokens, models, prices date-stamped), main cost drivers, optimisation roadmap, guardrails (budgets, quotas, alerts), and comparison to the business value (e.g. hours saved × cost per hour). In INR for Indian customers, with exchange rate assumption.
</details>

## Self-check

1. Which Savings Plan type covers Lambda and Fargate?
2. Why can S3 Standard-IA be more expensive than Standard for small objects?
3. What is the approximate saving of Bedrock batch inference vs on-demand?
4. Why should you add an S3 gateway endpoint even if you don't care about privacy?
5. Name two metrics to express GenAI cost in business terms.

<details><summary>Answers</summary>

1. Compute Savings Plans.
2. 128 KB minimum billable object size and 30-day minimum storage duration, plus retrieval fees.
3. About 50% for supported models.
4. It's free and avoids NAT Gateway data processing charges for S3 traffic.
5. Cost per conversation/question, cost per document/page/claim (also cost per active user).
</details>

## Further reading

- AWS Pricing Calculator — https://calculator.aws/
- AWS Cost Management User Guide — https://docs.aws.amazon.com/cost-management/latest/userguide/what-is-costmanagement.html
- AWS Budgets — https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html
- Cost Anomaly Detection — https://docs.aws.amazon.com/cost-management/latest/userguide/manage-ad.html
- Cost allocation tags — https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-alloc-tags.html
- Savings Plans User Guide — https://docs.aws.amazon.com/savingsplans/latest/userguide/what-is-savings-plans.html
- AWS Compute Optimizer — https://docs.aws.amazon.com/compute-optimizer/latest/ug/what-is-compute-optimizer.html
- Data Exports (CUR 2.0) — https://docs.aws.amazon.com/cur/latest/userguide/what-is-data-exports.html
- Amazon S3 storage classes — https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html
- AWS Lambda pricing — https://aws.amazon.com/lambda/pricing/
- AWS Fargate pricing — https://aws.amazon.com/fargate/pricing/
- Amazon Bedrock pricing — https://aws.amazon.com/bedrock/pricing/
- Bedrock prompt caching — https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html
- Bedrock batch inference — https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html
- Bedrock application inference profiles — https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles.html
- Well-Architected Cost Optimization Pillar — https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/welcome.html
