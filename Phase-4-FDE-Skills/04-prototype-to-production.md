# Module 4.4 — Prototype to Production

> Phase 4 · FDE Skills | Est. time: 8 hours

---

## Why this matters

Industry surveys and practitioner experience agree: **most GenAI proofs of concept never reach production.** The reasons are rarely "the model was not smart enough". They are: no owner, no budget for run cost, security review failed, accuracy was never measured, the POC was built in a way that could not scale, or the customer team could not operate it.

The FDE's core value is crossing this gap. This module gives you the path, the checklists and the habits to take a POC to a production system that the customer runs without you.

---

## Learning objectives

After this module you will be able to:

1. Explain the POC → pilot → production path and the exit criteria for each stage.
2. Build "production-shaped" POCs from day one.
3. Run a production readiness review (PRR) with a complete checklist.
4. Prepare for and pass a customer security review.
5. Plan and run a load test for a GenAI workload (including Bedrock quotas).
6. Write runbooks and execute a clean handover with training.
7. Diagnose why POCs die and apply countermeasures.

---

## Part 1 — Basics: The path

### 1.1 Stages and exit criteria

```
  POC (4-8 wks)              PILOT (4-8 wks)              PRODUCTION (ongoing)
  ─────────────              ───────────────              ────────────────────
  Question: CAN it work?     Question: DOES it work        Question: Is it RELIABLE,
                             for real users?               SAFE, AFFORDABLE at scale?
  5-20 users / SMEs          20-100 real users             All target users
  Sample data (real)         Live data, limited scope      Full data
  Dev account                Staging/pilot account         Prod account
  Eval set v1                Eval + user feedback          Eval in CI + monitoring
  Exit: tech metrics met     Exit: business KPI moved,     Exit (to BAU): handover
        + sponsor go            adoption, security ok          complete, SLOs met
```

| Stage | Exit criteria (examples) |
|-------|--------------------------|
| POC | Eval targets met; cost per unit estimated; no security blockers identified; sponsor approves pilot budget |
| Pilot | Business KPI improvement measured on pilot group; ≥ 60% weekly active pilot users; security review passed; PRR started |
| Production | PRR passed; load test 2× peak passed; runbooks + on-call; customer team trained and owns code |

### 1.2 "Production-shaped" POC — do these from day 1

| Practice | Effort in POC | Saves later |
|----------|---------------|-------------|
| IaC (CDK/Terraform), no console clicks | +1–2 days | Weeks of re-building |
| Customer's account + VPC from week 1–2 | Access pain early | Avoids "works in our account" surprise |
| Config via env/SSM Parameter Store, no hard-coded ARNs | Hours | Multi-env deploys |
| Structured JSON logs with request IDs | Hours | Debugging in pilot |
| Eval harness in repo | 2–3 days | Every later change is measurable |
| Least-privilege IAM | Hours | Security review |
| Prompts in version-controlled files | Minutes | Traceability |
| Cost tagging (`project`, `env`, `owner`) | Minutes | Cost reports |

---

## Part 2 — Intermediate: Production readiness review (PRR)

### 2.1 PRR checklist

Use this as a real gate. Each item: Owner, Status (✅/⚠️/❌), Evidence link.

**Architecture & reliability**
- [ ] Multi-AZ for all stateful components (Aurora, ECS tasks spread, etc.)
- [ ] Timeouts set on every external call (Bedrock, Textract, customer APIs)
- [ ] Retries with exponential backoff + jitter; idempotency for retried writes
- [ ] Dead-letter queues (DLQ) on async paths; alarm on DLQ depth
- [ ] Graceful degradation: what does the user see if Bedrock is throttled/unavailable?
- [ ] Bedrock quotas (RPM/TPM) checked vs 2× peak; increase requested or provisioned throughput evaluated
- [ ] Backups and restore tested (Aurora snapshot restore, DynamoDB PITR)
- [ ] DR approach documented (RTO/RPO agreed)

**Security**
- [ ] Security review sign-off
- [ ] IAM least privilege; no `*` on actions/resources for app roles
- [ ] Secrets in Secrets Manager; rotation where possible
- [ ] Encryption at rest (KMS) & in transit (TLS 1.2+)
- [ ] VPC endpoints; no unexpected internet egress
- [ ] Guardrails configured; prompt injection tests passed
- [ ] Logging excludes/masks sensitive data as agreed
- [ ] Pen test / vulnerability scan (ECR image scanning, dependency scan)

**Quality (GenAI-specific)**
- [ ] Eval suite passes gates; runs in CI on prompt/model/config change
- [ ] Model version pinned (no silent upgrades)
- [ ] Prompt versions tracked; logs include prompt version + model ID
- [ ] User feedback capture (👍/👎 + comment)
- [ ] Online monitoring: groundedness sample, refusal rate, empty retrieval rate
- [ ] Human-in-the-loop path for low-confidence outputs

**Observability**
- [ ] Dashboards: traffic, errors, latency p50/p95/p99, tokens, cost, throttles
- [ ] Alarms with clear thresholds → on-call channel
- [ ] Every alarm has a runbook link
- [ ] Distributed tracing (X-Ray / OpenTelemetry) across API → retrieval → model

**Cost**
- [ ] Cost per unit measured in pilot; monthly forecast at full volume
- [ ] AWS Budgets alerts at 50/80/100%
- [ ] Token limits per request (max_tokens) and per user/day where relevant

**Operations & ownership**
- [ ] Runbooks reviewed by the on-call team
- [ ] On-call rota (customer) set up; escalation to AWS support documented
- [ ] CI/CD pipeline with approvals for prod
- [ ] Rollback tested (app + prompt + model config)
- [ ] Ownership matrix signed (RACI)
- [ ] Training completed; customer engineers have deployed a change themselves

### 2.2 RACI example (after handover)

| Activity | Customer platform team | Customer app team | Business owner | AWS FDE |
|----------|----------------------|-------------------|----------------|---------|
| Infra changes (CDK) | R/A | C | I | C (first 4 weeks) |
| Prompt changes | C | R/A | C | C |
| Eval set updates | I | R | A (SMEs) | C |
| On-call incidents | R/A | R | I | Escalation only |
| Model upgrades | C | R/A | I | C |
| Cost monitoring | R | I | A | I |

R = Responsible, A = Accountable, C = Consulted, I = Informed.

---

## Part 3 — Intermediate: Security review

### 3.1 What security teams usually ask (prepare answers in writing)

| Question | Prepare |
|----------|---------|
| Where does data go? | Data-flow diagram with every storage & processing step |
| Does AWS/model provider train on our data? | Bedrock documentation on data privacy; models run in AWS-controlled environment; prompts/outputs not used to train base models; not shared with model providers |
| Where are prompts and outputs logged? Retention? | Invocation logging config, S3 bucket, KMS, retention |
| Who can access the system & data? | IAM roles, SSO groups, break-glass process |
| Network exposure? | Internal ALB, VPC endpoints, security groups, no public endpoints |
| What if the model outputs something harmful or wrong? | Guardrails, human-in-loop, citations, evals, feedback loop |
| Prompt injection? | Input delimiting, tool permission design, output validation, tests |
| Third-party libraries? | SBOM, dependency scanning, pinned versions |
| Compliance mapping | E.g., RBI/IRDAI/SEBI guidelines, DPDP Act, ISO 27001 controls, HIPAA if relevant |

### 3.2 Threat model (STRIDE-lite for GenAI)

| Threat | Example | Mitigation |
|--------|---------|------------|
| Spoofing | Attacker uses stolen session | SSO + MFA, short sessions |
| Tampering | Malicious content in uploaded doc instructs model | Delimit untrusted content; no high-privilege tools; output checks |
| Repudiation | User denies asking a question | Audit logs with user ID |
| Information disclosure | Model reveals docs user shouldn't see | Retrieval filtered by user permissions **before** model call |
| Denial of service | Huge docs / prompt flooding burns quota | Input size limits, per-user rate limits, WAF |
| Elevation of privilege | Agent tool performs refund beyond limit | Tool-side authorization checks; limits; human approval |

### 3.3 Tip: Pre-wire

Send the data-flow diagram and a 2-page security summary **2 weeks** before the formal review. Ask the reviewer: "What would block approval?" Fix those first.

---

## Part 4 — Advanced: Load testing GenAI workloads

### 4.1 What's different about GenAI load

- Latency is dominated by model generation time (seconds), and depends on **output tokens**.
- Limits are often **Bedrock quotas** (requests per minute, tokens per minute per model per region), not your compute.
- Cost scales with tokens — a load test costs real money. Budget it.

### 4.2 Plan

1. **Model the traffic:** peak users, questions/user/hour, avg input & output tokens.
   - Example: 300 users × 10 questions/hour at peak = 3,000 req/h = 50 req/min.
   - Tokens: 6,000 input + 400 output per request → 300k input TPM + 20k output TPM.
2. **Compare with quotas** (Service Quotas console → Amazon Bedrock). Request increases early — they can take days.
3. **Test at 1×, 2×, and a spike (5× for 2 min).**
4. **Measure:** p50/p95/p99, error rate, `ThrottlingException` count, ECS CPU/memory, DB connections, cost.
5. **Use a mock mode** for infra-only tests (stub Bedrock with fixed latency) to save cost, then a smaller real test.

### 4.3 Locust example

```python
# locustfile.py  — run: locust -f locustfile.py --host https://assistant.internal.example.com
import random
from locust import HttpUser, task, between

QUESTIONS = [
    "Is windshield damage covered under policy version 7?",
    "What is the compulsory deductible for a private car?",
    "Summarise the surveyor's assessment for this claim.",
]


class AdjusterUser(HttpUser):
    wait_time = between(20, 60)  # think time between questions

    def on_start(self):
        # In a real test, fetch a test token from a dedicated test identity.
        self.headers = {"Authorization": f"Bearer {self.environment.parsed_options.token}"}

    @task
    def ask(self):
        payload = {"claim_id": f"LOADTEST-{random.randint(1, 500)}",
                   "question": random.choice(QUESTIONS)}
        with self.client.post("/v1/ask", json=payload, headers=self.headers,
                              timeout=30, catch_response=True) as resp:
            if resp.status_code == 429:
                resp.failure("throttled")
            elif resp.status_code != 200:
                resp.failure(f"status {resp.status_code}")


from locust import events

@events.init_command_line_parser.add_listener
def _(parser):
    parser.add_argument("--token", default="", help="Test bearer token")
```

### 4.4 Handling throttling properly in the app

```python
import random
import time

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

# Adaptive retry mode adds client-side rate limiting on throttles.
bedrock = boto3.client(
    "bedrock-runtime",
    config=Config(retries={"max_attempts": 6, "mode": "adaptive"},
                  read_timeout=60, connect_timeout=5),
)


def converse_with_fallback(messages, primary_model, fallback_model, max_tokens=800):
    for model_id in (primary_model, fallback_model):
        try:
            return bedrock.converse(
                modelId=model_id,
                messages=messages,
                inferenceConfig={"maxTokens": max_tokens, "temperature": 0.1},
            )
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code in ("ThrottlingException", "ServiceUnavailableException"):
                time.sleep(random.uniform(0.2, 1.0))  # brief jitter before fallback
                continue
            raise
    raise RuntimeError("All models throttled; return friendly 'try again' to user")
```

> Only use a fallback model if it is **evaluated** for the task and the residency rules allow it.

---

## Part 5 — Advanced: Runbooks, handover and training

### 5.1 Runbook template

```markdown
# Runbook: High Bedrock throttling (alarm: assistant-bedrock-throttles-high)

**Severity:** SEV-3 (SEV-2 if user error rate > 10% for 15 min)
**Owner:** Claims Assistant on-call (customer platform team)

## Symptoms
- Alarm: ThrottlingException count > 20 in 5 min
- Users see "Assistant is busy, please retry"

## Dashboards
- CloudWatch dashboard: ClaimsAssistant-Prod → "Bedrock" widget
- Bedrock metrics: Invocations, InvocationThrottles, InputTokenCount by ModelId

## Diagnosis
1. Is traffic higher than normal? (Requests widget vs last week same hour)
2. Is one user/client generating most calls? Logs Insights query:
   fields user_id | stats count() by user_id | sort count() desc | limit 10
3. Is the pipeline backfilling (bulk reprocessing)? Check Step Functions executions running.
4. Check Service Quotas for model's TPM/RPM; check AWS Health Dashboard.

## Mitigation
- If backfill: pause by setting SSM param /claims-assistant/prod/pipeline_paused = true
- If single abusive client: lower per-user limit (SSM /rate_limit_per_min) or block in WAF
- If organic peak: enable fallback model flag (SSM /fallback_enabled = true) — approved fallback only
- If quota: raise quota request (link), notify business owner of degraded mode

## Escalation
- After 30 min unresolved: page app lead (Sneha); open AWS Support case (Business/Enterprise), severity "Production system impaired"

## After
- Post incident note in #claims-assistant-ops; create postmortem if SEV-2+
```

### 5.2 Handover plan (4 weeks)

| Week | Customer team | FDE |
|------|--------------|-----|
| 1 | Watches: architecture walk-through, code tour, deploys to dev with FDE | Leads; records sessions |
| 2 | Does with help: makes a small change (e.g., new field) end to end through CI/CD | Pairs, reviews |
| 3 | Does alone: handles on-call shadow; updates eval set; prompt change | Shadow; answers questions |
| 4 | Owns: primary on-call; runs game day | Available for escalation only |

**Handover is done when:** the customer team has shipped a production change and handled an alarm without the FDE.

### 5.3 Training checklist

- [ ] Architecture walk-through (recorded, 60 min)
- [ ] Code tour: repo layout, where prompts live, how evals run
- [ ] "How to change a prompt safely" (branch → eval → PR → deploy)
- [ ] "How to upgrade a model" (new model ID → eval comparison → canary)
- [ ] Runbook drills / game day (inject throttling, break a VPC endpoint in staging)
- [ ] Cost dashboard walk-through
- [ ] End-user training for business users: what it can/can't do, how to give feedback
- [ ] FAQ document

### 5.4 Game day example

In staging, the FDE removes the `bedrock-runtime` VPC endpoint's security group ingress rule. The on-call engineer must detect (alarm on 5xx + connection timeouts), diagnose (VPC Reachability Analyzer / logs show `ConnectTimeoutError` to `bedrock-runtime.ap-south-1.amazonaws.com`), and fix using the runbook. Debrief: what was hard to find? Update runbook.

---

## Part 6 — Why POCs die (and how to prevent it)

| Cause of death | Symptom | Prevention |
|---------------|---------|------------|
| No business owner | "Cool demo" emails, no follow-up | Named sponsor + KPI in SOW-lite |
| No production budget | Finance surprised by run cost | Cost per unit in POC; forecast in readout |
| Security blocks late | Review starts week before go-live | Security in week 1; pre-wire |
| Built on toy data | Accuracy collapses on real docs | Real data from day 1; profiling |
| Not measured | "Feels good" vs "feels bad" debates | Eval set + baseline |
| Not production-shaped | Rewrite needed; momentum lost | IaC, customer account, logs from day 1 |
| No one to run it | FDE leaves; system rots | Champion + handover plan from start |
| Workflow not integrated | Users must open another tool | Embed in existing tools (CRM, claims UI, Teams) |
| Scope too broad | Nothing done well | One use case |
| Expectation of perfection | First wrong answer kills trust | Set accuracy expectations; human-in-loop |
| Champion leaves | Project orphaned | Multiple stakeholders; documented decisions |

---

## Real-world scenario

**Customer:** Indian pharma company. **POC:** RAG assistant over 12,000 SOPs and regulatory documents for quality assurance (QA) staff. POC result: 89% accuracy, great demo. CIO excited.

**Pilot blockers found in week 1 of pilot:**
1. QA documents are controlled under GxP rules; any system that shows them must be **validated** (computer system validation). Nobody had asked.
2. The POC used OpenSearch Serverless in the FDE's account; the customer's landing zone did not allow it yet (service not on the approved list).
3. No one on the customer side could read the LangChain-heavy code.

**What the FDE did:**
- Met the QA validation lead; agreed to classify the assistant as "non-GxP reference tool" with a disclaimer and always linking to the controlled source document — the assistant never replaces the official SOP. This needed a written risk assessment (2 weeks).
- Moved to Bedrock KB with Aurora pgvector (Aurora was approved), re-ran evals: 90%.
- Simplified code to plain boto3 + FastAPI; paired with 2 customer engineers for 3 weeks.

**Outcome:** Production 4 months after POC instead of the hoped 6 weeks, but it reached production and 600 QA staff use it. **Lesson:** compliance + approved services + owner skills should be checked in discovery.

---

## Templates / checklists

### Go-live checklist (day of)

- [ ] Change request approved (CAB) with rollback plan
- [ ] Deploy via pipeline (no manual changes)
- [ ] Smoke tests pass (5 golden questions, 2 documents processed)
- [ ] Dashboards open; alarms enabled (not muted)
- [ ] On-call person named and available
- [ ] Comms sent to users (what's new, how to get help, feedback button)
- [ ] Hypercare: FDE + customer engineer watch metrics for first 2–4 hours
- [ ] Day-1 report: usage, errors, feedback

### Pilot readout template

```markdown
# Pilot readout — <Use case> — <Date>
1. Results vs success criteria (table: metric, baseline, target, actual)
2. User feedback (quotes, satisfaction score, top 3 complaints)
3. Quality (eval results, error categories with examples)
4. Cost (per unit, monthly forecast at full scale)
5. Risks & mitigations for production
6. Production plan & timeline
7. Decision requested: Go / Go with conditions / No-go
```

---

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Treating POC code as throwaway → full rewrite | Production-shaped from day 1 |
| Load testing without checking Bedrock quotas | Calculate TPM/RPM; request increases early |
| Runbooks written by FDE, never tested by on-call | Game day; on-call edits runbook |
| Handover = one 2-hour meeting | 4-week graduated plan |
| Unpinned model versions / auto-updated prompts | Pin model IDs; versioned prompts |
| No fallback UX for AI failure | Friendly degraded mode; core process continues |
| Forgetting end-user training | Short videos, FAQ, "what it can't do" |
| Hypercare skipped | Watch first hours/days closely |

---

## Best practices / strategies

1. **Define "production" with the customer** — it means different things (24/7 vs business hours).
2. **Make the customer team deploy early.** By week 3 of the pilot, they should push a change.
3. **Pin everything:** model IDs, prompt versions, library versions, KB config.
4. **Canary releases** for prompt/model changes (e.g., 10% traffic with feature flags), compare metrics.
5. **Instrument feedback**; review thumbs-down weekly with SMEs; add to eval set.
6. **Keep a "known limitations" doc** honest and visible.
7. **Celebrate go-live with the customer team** — ownership grows when people feel proud.

---

## Exercises

**Exercise 1.** Calculate Bedrock TPM requirement: 500 users at peak, each asks 6 questions/hour; each request 4,000 input + 500 output tokens. Plan for 2× peak.

<details>
<summary>Sample answer</summary>

Requests/hour = 3,000 → 50 RPM. Input TPM = 50 × 4,000 = 200,000; output TPM = 50 × 500 = 25,000. At 2× peak: 100 RPM, 400k input TPM, 50k output TPM. Compare against account quotas for that model and region (check whether quota counts input+output together or applies a token burndown rate for output tokens — read the quota definition), and request increases before load testing.
</details>

**Exercise 2.** Write 5 smoke tests for go-live of a RAG assistant.

<details>
<summary>Sample answer</summary>

1. Health endpoint returns 200 with dependency checks (DynamoDB, KB reachable). 2. Golden question with known answer returns expected fact and a valid citation. 3. Question outside scope returns refusal/"not found" message. 4. A user without access to document X cannot get content from X. 5. Feedback POST is stored and visible in logs/dashboard.
</details>

**Exercise 3.** The customer asks, "Why do we need a 4-week handover? Just give us the code." Respond.

<details>
<summary>Sample answer</summary>

"You'll get the code from day 1 — it's already in your repo. The handover is about your team being confident running it: changing prompts safely, upgrading models with evals, and handling alarms at 2 AM. Most production AI systems that fail after go-live fail because the operating team wasn't ready. The plan is graduated, so your engineers spend maybe 30% of their time, and by week 4 they'll have shipped a change and handled an incident themselves. We can compress it to 2 weeks if your team already knows ECS and CDK well."
</details>

**Exercise 4.** List 6 reasons a POC might die and one prevention each.

<details>
<summary>Sample answer</summary>

See the table in Part 6. E.g., no sponsor → named sponsor in SOW-lite; toy data → real data; late security → week-1 meeting; no budget → cost forecast; no owner → champion + handover; not integrated in workflow → embed in existing tool.
</details>

---

## Interview questions

**Q1. How do you take a GenAI POC to production?**

<details>
<summary>Model answer</summary>

"I start production-shaped: real data, customer account, IaC, logs, evals from day 1. After POC success criteria are met, I run a pilot with real users to measure the business KPI and adoption, while starting security review and a production readiness review. Production hardening covers reliability — timeouts, retries, DLQs, quotas — security, observability with alarms and runbooks, cost controls, and evals in CI with pinned models and prompts. Then a graduated handover until the customer team ships a change and handles an incident alone."
</details>

**Q2. What's different about load testing an LLM application?**

<details>
<summary>Model answer</summary>

"The bottleneck is usually model quotas — tokens and requests per minute — and latency driven by output tokens, not CPU. Tests cost real money because of tokens. So I model traffic in tokens, compare to quotas, request increases early, run infra tests with a mocked model, then a smaller real test at 1×, 2× and a spike, watching throttles, p95, and cost. I also verify backoff and degraded-mode behaviour."
</details>

**Q3. Why do most GenAI POCs not reach production?**

<details>
<summary>Model answer</summary>

"Mostly non-technical reasons: no business owner or KPI, no budget for run costs, security and compliance engaged too late, built on toy data in a sandbox, not measured, not integrated into users' workflow, and no team to operate it. I address each from the start of the engagement."
</details>

**Q4. What goes into a good runbook?**

<details>
<summary>Model answer</summary>

"Trigger/alarm name, severity, symptoms, links to dashboards, step-by-step diagnosis with exact queries and commands, mitigations with exact switches (feature flags, SSM params), escalation path and timing, and after-incident steps. It must be tested in a game day by the people who will use it."
</details>

**Q5. How do you safely change a prompt in production?**

<details>
<summary>Model answer</summary>

"Prompt is a versioned file. Change on a branch, run the eval suite in CI and compare to the baseline — accuracy, groundedness, refusal rate, latency, tokens. Peer review. Deploy behind a feature flag or canary to a small percentage, monitor online metrics and feedback, then roll out. Logs carry the prompt version so we can attribute issues. Rollback is a config switch."
</details>

---

## Further reading

- Bedrock quotas: https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html
- Bedrock data protection: https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html
- Bedrock model invocation logging: https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html
- AWS Well-Architected Operational Excellence Pillar: https://docs.aws.amazon.com/wellarchitected/latest/operational-excellence-pillar/welcome.html
- Boto3 retries: https://boto3.amazonaws.com/v1/documentation/api/latest/guide/retries.html
