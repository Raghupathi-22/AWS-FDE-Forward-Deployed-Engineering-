# Module 4.6 — Debugging in Customer Environments

> Phase 4 · FDE Skills | Est. time: 8 hours

---

## Why this matters

In your own AWS account, you are an admin, you have internet, and you can open any console page. In a customer's account, you may have:

- a read-only role, or a role that cannot see CloudTrail,
- no internet egress (so `pip install` fails),
- Service Control Policies (SCPs) that deny actions silently,
- a firewall/proxy that breaks TLS,
- a change approval board that needs 3 days to approve a security group change,
- screen-share access only — you watch someone else type.

Yet the customer expects you to find and fix the problem — fast. Debugging under these constraints is one of the most valuable FDE skills, and it is learned mostly through experience. This module compresses that experience.

---

## Learning objectives

After this module you will be able to:

1. Work effectively with limited permissions in locked-down accounts.
2. Apply a systematic debugging method instead of guessing.
3. Read CloudWatch logs, Logs Insights queries, X-Ray traces and CloudTrail events.
4. Diagnose network problems (VPC endpoints, DNS, security groups, proxies).
5. Diagnose IAM problems (identity policy, resource policy, SCP, permission boundary, KMS).
6. Handle Bedrock throttling, quota and model access issues.
7. Detect data quality problems that look like "model problems".
8. Pair remotely with customer engineers professionally.

---

## Part 1 — Basics: Working in locked-down accounts

### 1.1 Typical enterprise landing zone

```
 AWS Organization (customer)
 ├── Management account (you never see this)
 ├── Security OU: Log Archive, Audit (CloudTrail org trail, GuardDuty) — you may request read access
 ├── Infrastructure OU: Network (Transit Gateway, central egress, DNS), Shared Services
 └── Workloads OU
     ├── claims-dev     ← you get a role here (e.g., "FDEDeveloper"), maybe PowerUser minus IAM
     ├── claims-test
     └── claims-prod    ← usually read-only or none; changes via pipeline only
 SCPs applied at OU level: deny regions except ap-south-1, deny disabling CloudTrail,
 deny IAM user creation, require encryption, deny Bedrock models not on allow-list...
```

### 1.2 First-day access checklist

Ask for these before you need them:

| Need | Why |
|------|-----|
| Console + CLI access via SSO (`aws sso login`) | Speed |
| Read CloudWatch Logs, metrics, X-Ray | Debugging |
| Read CloudTrail event history (in workload account) | IAM / "who changed what" |
| IAM read (`iam:Get*`, `iam:List*`, `iam:SimulatePrincipalPolicy`) | Permission debugging |
| VPC read (`ec2:Describe*`), Reachability Analyzer | Network debugging |
| Service Quotas read | Throttling |
| Know who owns: network, IAM/landing zone, security, data | Escalation |
| Package mirror (CodeArtifact / Artifactory / Nexus) URL | No internet |
| Container registry approach (ECR pull-through cache?) | Images |

### 1.3 No internet? Common workarounds (all approved by customer)

| Problem | Approved options |
|---------|------------------|
| `pip install` fails | CodeArtifact or internal PyPI mirror (`pip config set global.index-url ...`); build wheels in CI and ship in Lambda layer/container |
| Docker base image pull fails | ECR pull-through cache; internal registry mirror |
| AWS API calls fail from Lambda/ECS in VPC | VPC interface endpoints per service; S3/DynamoDB gateway endpoints |
| Tokenizer/model files download at runtime (e.g., Hugging Face) | Bake into image or S3 + VPC endpoint |
| SSO/OIDC to external IdP from ALB | ALB needs outbound to IdP endpoints — usually via proxy/NAT allowed list |

> Never bypass controls (personal hotspot, copying data to your laptop, disabling proxies). It can end the engagement and your job.

---

## Part 2 — Basics: A systematic debugging method

### 2.1 The loop

```
  1. DEFINE      What exactly fails? For whom? Since when? Error text? Request ID?
       │
  2. REPRODUCE   Smallest reliable repro (one CLI call / one curl / one test)
       │
  3. LOCALISE    Which hop fails? Client → ALB → app → VPCE → service → data
       │         Use logs/traces at each hop; binary search the path
  4. HYPOTHESISE List 2-3 causes, ranked by likelihood × ease to check
       │
  5. TEST        One change / one check at a time; record results
       │
  6. FIX         Smallest safe fix, via pipeline if possible
       │
  7. PREVENT     Test, alarm, runbook, ADR — so it doesn't happen again
```

### 2.2 The questions that solve half of all problems

1. **What changed?** (deploy, config, IAM, SCP, network, data, model version, quota, AWS service event)
2. **Is it all requests or some?** (some → data-dependent, user-dependent, AZ-dependent, size-dependent)
3. **Did it ever work?** (never → config; used to → change)
4. **Is the error from AWS, our code, or a customer system?** (read the full error, including `RequestId`)

### 2.3 Keep a debugging log

In the incident channel or a doc, write timestamped notes:

```
10:42 Symptom: /ask returns 502 for ~30% requests since 10:15
10:47 ALB target 5xx; ECS tasks healthy; app logs show ReadTimeoutError to bedrock-runtime
10:52 Hypothesis A: Bedrock latency up (check InvocationLatency metric) → normal
10:58 Hypothesis B: one AZ VPCE ENI issue → errors only from tasks in subnet private-c
11:05 Found: SG on VPCE ENI updated at 10:12 by network pipeline (CloudTrail ModifyNetworkInterfaceAttribute); private-c CIDR missing
```

This prevents going in circles and makes the postmortem easy.

---

## Part 3 — Intermediate: Reading logs and traces

### 3.1 Structured logging (make your app debuggable)

```python
import json
import logging
import time
import uuid

logger = logging.getLogger("app")
logger.setLevel(logging.INFO)


def log(event: str, **fields):
    logger.info(json.dumps({"event": event, "ts": time.time(), **fields}))


def handle_ask(user_id: str, question: str, request_id: str | None = None):
    request_id = request_id or str(uuid.uuid4())
    t0 = time.perf_counter()
    log("ask.start", request_id=request_id, user_id=user_id, q_len=len(question))
    # ... retrieval ...
    log("retrieval.done", request_id=request_id, n_chunks=8, top_score=0.71,
        ms=round((time.perf_counter() - t0) * 1000))
    # ... model call ...
    log("model.done", request_id=request_id, model_id="anthropic.claude-...",
        prompt_version="qa_v7", input_tokens=5120, output_tokens=310,
        ms=round((time.perf_counter() - t0) * 1000))
```

Never log raw document text or PII unless agreed; log sizes, IDs and versions.

### 3.2 CloudWatch Logs Insights queries you will use weekly

```sql
-- Errors in the last hour, grouped
fields @timestamp, @message
| filter level = "ERROR" or @message like /Exception/
| stats count() by bin(5m)

-- Slowest requests with their stages
fields request_id, event, ms
| filter event = "model.done"
| sort ms desc
| limit 20

-- Token usage by prompt version (cost debugging)
fields prompt_version, input_tokens, output_tokens
| filter event = "model.done"
| stats sum(input_tokens) as in_tok, sum(output_tokens) as out_tok, count() as calls by prompt_version

-- Lambda timeouts
filter @message like /Task timed out/
| stats count() by bin(5m)

-- Lambda cold starts and memory
filter @type = "REPORT"
| stats avg(@duration), max(@duration), max(@maxMemoryUsed/1000/1000) as maxMB, sum(strcontains(@message, "Init Duration")) as coldStarts by bin(15m)
```

### 3.3 Tracing a request end to end

- Propagate a `request_id` from the API to every log line and downstream call (also pass it to Step Functions input, SQS message attributes).
- Enable X-Ray (or OpenTelemetry via ADOT) on API Gateway, Lambda, and in ECS apps; boto3 calls appear as subsegments (`bedrock-runtime`, `dynamodb`), so you see which hop is slow.
- For Bedrock, enable **model invocation logging** (to CloudWatch Logs and/or S3) to see the exact prompts/outputs (with masking as agreed).

### 3.4 CloudTrail: "who changed what?"

```bash
# Who modified security groups in the last day? (CloudTrail event history, management events, current region)
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=AuthorizeSecurityGroupIngress \
  --start-time "$(date -u -d '-1 day' +%Y-%m-%dT%H:%M:%SZ)" \
  --query 'Events[].{t:EventTime,u:Username,e:EventName}' --output table
```

Note: Data events (e.g., S3 object reads, Lambda invokes) are only in CloudTrail if a trail is configured for them; the customer's org trail usually goes to a central Log Archive account.

---

## Part 4 — Intermediate: Network issues

### 4.1 Symptom → likely cause

| Symptom | Likely cause |
|---------|--------------|
| `ConnectTimeoutError` / `Connect timeout on endpoint URL` | No route: missing VPC endpoint, SG blocks 443, NACL, no NAT, wrong subnet route table |
| `Could not resolve host` / `EndpointConnectionError` | DNS: VPC endpoint private DNS disabled; Route 53 Resolver rules; custom DNS server |
| `SSL: CERTIFICATE_VERIFY_FAILED` | Corporate TLS-inspecting proxy; need customer CA bundle (`AWS_CA_BUNDLE`, `REQUESTS_CA_BUNDLE`) |
| `AccessDenied` mentioning VPC endpoint policy | VPCE policy restricts actions/resources |
| Works in one subnet/AZ, not another | Route table or SG differs per subnet; VPCE not in that AZ |
| Intermittent timeouts | Partial misconfiguration per AZ, SNAT port exhaustion on NAT, proxy limits |

### 4.2 Step-by-step check for "Lambda in VPC can't reach Bedrock"

```
1. Which endpoint does the SDK call?  https://bedrock-runtime.<region>.amazonaws.com
2. Does an interface VPC endpoint exist for com.amazonaws.<region>.bedrock-runtime in this VPC?
   aws ec2 describe-vpc-endpoints --filters Name=vpc-id,Values=vpc-xxx \
     --query 'VpcEndpoints[].{svc:ServiceName,state:State,dns:PrivateDnsEnabled,subnets:SubnetIds}'
3. Private DNS enabled? If not, SDK resolves to public IPs → no route.
4. Endpoint in the same subnets/AZs as the Lambda ENIs?
5. Endpoint security group allows inbound 443 from Lambda's SG (or subnet CIDR)?
6. Lambda SG allows outbound 443?
7. Endpoint policy allows bedrock:InvokeModel (and InvokeModelWithResponseStream) for the model ARN?
8. Run VPC Reachability Analyzer from the Lambda ENI to the VPCE ENI on port 443.
```

A quick in-VPC test from a Lambda (or ECS exec):

```python
import socket, ssl

host = "bedrock-runtime.ap-south-1.amazonaws.com"
print("resolved:", socket.gethostbyname_ex(host))     # private IPs (10.x) => private DNS OK
s = socket.create_connection((host, 443), timeout=5)  # timeout => SG/route problem
ctx = ssl.create_default_context()
with ctx.wrap_socket(s, server_hostname=host) as tls:
    print("TLS OK:", tls.version())                   # cert error => proxy/CA issue
```

Do not forget other endpoints your code needs: `sts` (for assumed roles), `logs`, `secretsmanager`, `ssm`, `kms`, `bedrock-agent-runtime` (Knowledge Base retrieve), `s3` (gateway), `dynamodb` (gateway), `ecr.api`/`ecr.dkr` (container pulls).

---

## Part 5 — Advanced: IAM issues

### 5.1 How AWS evaluates permissions (simplified)

```
 Request → Explicit DENY anywhere? ──yes──▶ DENIED
              │ no
              ▼
   SCP allows? ── no ──▶ DENIED (implicit; message may say "explicit deny in a service control policy")
              │ yes
              ▼
   Resource policy allows (same account)? → may grant
   Identity policy allows? 
   Permission boundary allows? (must also allow)
   Session policy allows? (if any)
              │
   + Service-specific: KMS key policy must allow use of the key;
     S3 bucket policy; VPC endpoint policy; Bedrock model access granted
              ▼
           ALLOWED only if every applicable layer allows
```

### 5.2 Reading the error message

Modern AWS error messages often tell you **which policy type** denied:

```
User: arn:aws:sts::111122223333:assumed-role/claims-api-role/abc is not authorized to perform:
bedrock:InvokeModel on resource: arn:aws:bedrock:ap-south-1::foundation-model/anthropic.claude-...
with an explicit deny in a service control policy
```

| Phrase in message | Look at |
|-------------------|---------|
| "no identity-based policy allows" | Role's attached policies |
| "explicit deny in an identity-based policy" | A Deny statement on the role/group |
| "explicit deny in a service control policy" | SCP — ask landing zone team |
| "permissions boundary" | Role's boundary policy |
| "resource-based policy" | Bucket/key/queue policy |
| "VPC endpoint policy" | VPCE policy |
| KMS `AccessDeniedException` on S3 GetObject | KMS key policy / grants — S3 object encrypted with a CMK the role can't use |

### 5.3 Tools

```bash
# Who am I really? (catches "wrong profile" mistakes — very common)
aws sts get-caller-identity

# Simulate whether a role can call an action on a resource
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::111122223333:role/claims-api-role \
  --action-names bedrock:InvokeModel \
  --resource-arns "arn:aws:bedrock:ap-south-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0"
```

Note: the simulator does not evaluate everything (e.g., some SCP and resource-policy combinations), so confirm with a real call.

### 5.4 Bedrock-specific access gotchas

| Error / symptom | Cause |
|-----------------|-------|
| `AccessDeniedException: You don't have access to the model with the specified model ID` | Model access not enabled for this account/region, or a marketplace/subscription step missing |
| `ValidationException: Invocation of model ID ... with on-demand throughput isn't supported` | That model must be called through an **inference profile** ID/ARN (e.g., `apac.` / `us.` / `global.` prefix) |
| AccessDenied when using an inference profile | IAM must allow the inference profile ARN **and** the underlying foundation model ARNs in each destination region; SCP region-deny may block cross-region routing |
| Works in us-east-1, not ap-south-1 | Model not available in that region |
| KB retrieve AccessDenied | Missing `bedrock:Retrieve` on KB ARN, or KB service role can't read S3/KMS |

---

## Part 6 — Advanced: Bedrock throttling and quotas

### 6.1 Understand the limits

- Quotas are per account, per region, per model: **requests per minute (RPM)** and **tokens per minute (TPM)**; some quotas are adjustable via Service Quotas, others need support/account team.
- Large `max_tokens` values can count against TPM up front for some models — setting `maxTokens: 4096` "just in case" can burn quota even if the answer is 300 tokens. Set it realistically.
- Batch inference and provisioned throughput have separate limits.

### 6.2 Diagnose

```
CloudWatch → AWS/Bedrock metrics (dimension ModelId):
  Invocations, InvocationThrottles, InvocationClientErrors, InvocationServerErrors,
  InputTokenCount, OutputTokenCount, InvocationLatency
Compare tokens/min at peak to the quota in Service Quotas.
Look for: a batch job / backfill / retry storm coinciding with throttles.
```

### 6.3 Fix options (in order)

1. **Stop retry storms:** exponential backoff + jitter, bounded retries, adaptive retry mode; never retry in multiple layers at once (SDK + your loop + Step Functions + SQS) without thinking — they multiply.
2. **Smooth traffic:** SQS between producers and model callers; Lambda reserved concurrency to cap parallelism.
3. **Reduce tokens:** smaller context (fewer/shorter chunks), realistic `maxTokens`, prompt caching for repeated prefixes.
4. **Right-size model:** smaller model for simple steps.
5. **Increase capacity:** quota increase request; cross-region inference profiles (if residency allows); provisioned throughput for steady high volume.
6. **Batch inference** for offline jobs (cheaper and doesn't compete with online on-demand traffic the same way).

---

## Part 7 — Advanced: Data quality issues disguised as model issues

Rule: **When the AI gives a bad answer, check the data and retrieval before blaming the model.**

| Symptom | Real cause found in practice |
|---------|-----------------------------|
| "Model says it can't find info that's clearly in the PDF" | PDF is a scanned image → empty text → no chunks |
| Answer quotes an old policy | Old and new versions both indexed; no version metadata/filter |
| Tables answered wrongly | Table flattened into a text soup by the parser; use layout-aware parsing (Textract tables, advanced parsing in KB) |
| Answers in wrong language/garbled | Encoding issue (Windows-1252 vs UTF-8); Devanagari fonts extracted as junk |
| Random irrelevant answers | Chunks too small, headers/footers repeated in every chunk dominate similarity |
| Good in POC, bad in prod | Prod corpus 50× bigger, many near-duplicates; top-k filled by duplicates |
| Text-to-SQL wrong totals | Column semantics: `amount` stored in paise, not rupees |

### Retrieval debugging script

```python
import boto3

agent_rt = boto3.client("bedrock-agent-runtime", region_name="ap-south-1")


def show_retrieval(kb_id: str, query: str, k: int = 8):
    resp = agent_rt.retrieve(
        knowledgeBaseId=kb_id,
        retrievalQuery={"text": query},
        retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": k}},
    )
    for i, r in enumerate(resp["retrievalResults"], 1):
        src = r.get("location", {}).get("s3Location", {}).get("uri", "?")
        text = r["content"]["text"].replace("\n", " ")
        print(f"{i}. score={r.get('score', 0):.3f} src={src}\n   {text[:200]}...")


show_retrieval("KBID12345", "Is windshield damage covered under policy version 7?")
```

If the right chunk is not in the top-k, no prompt engineering will fix it — fix ingestion, chunking, metadata or query.

---

## Part 8 — Remote pairing etiquette

Often you can only watch a customer engineer's screen.

| Do | Don't |
|----|-------|
| Ask before you ask them to type: "Could we run one command to check the identity?" | Dictate quickly; take control without permission |
| Say exactly what to type; paste commands in chat | Spell long ARNs verbally |
| Explain why: "This tells us which role the Lambda uses" | Run commands they don't understand |
| Ask them to hide secrets/PII before sharing screen | Ask to see sensitive data you don't need |
| Summarise findings at the end, in writing | End the call with no notes |
| Respect their time: book 30–45 min slots, agenda | Keep them on a 3-hour call |
| Let them drive the fix — they own it after you leave | Fix silently and leave them confused |
| Say "I'm not sure — let's verify" | Bluff |

**Useful phrases:** "Can you scroll up a little?", "Could you zoom in, the text is small on my side?", "Let's pause — I want to make sure we don't change prod. Which account is this?"

---

## Real-world scenario

**Customer:** Insurance company. **Symptom:** After a Friday release, the claims pipeline (Step Functions → Lambda → Bedrock) fails for ~25% of claims with `AccessDeniedException` on `bedrock:InvokeModel`. Others succeed.

**Investigation (FDE log):**
1. *Define:* 25% fail, since Friday 18:00. Error mentions `explicit deny in a service control policy`.
2. *What changed?* App release changed model ID from a regional model ID to an `apac.` cross-region inference profile (to get higher throughput). Landing zone team also had an SCP denying all regions except ap-south-1.
3. *Why only 25%?* Cross-region inference routes requests to other APAC regions when capacity is needed. Requests routed to ap-south-1 succeed; requests routed elsewhere are blocked by the SCP's region-deny (which evaluates the destination region).
4. *Root cause:* Mismatch between the SCP region restriction and the cross-region inference profile.
5. *Fix (short-term):* Roll back to the in-region model ID via the SSM parameter (no redeploy). Failures stopped in 2 minutes.
6. *Fix (long-term):* Discussion with compliance: data residency requires processing in India → cross-region inference not allowed. Instead: quota increase for in-region model + SQS smoothing.
7. *Prevent:* Added an integration test in the test account (same SCPs as prod) that sends 50 requests through the inference profile; ADR documenting "no cross-region inference due to residency".

**Lessons:** Partial failures often mean routing/AZ/region differences. Test in an account with the same SCPs as prod. Model configuration is architecture — it needs review.

---

## Templates / checklists

### "Can't reach AWS service from VPC" checklist

- [ ] `aws sts get-caller-identity` from the same compute
- [ ] DNS resolves to private IPs
- [ ] VPCE exists, Available, in all subnets/AZs used
- [ ] VPCE SG inbound 443 from app SG; app SG outbound 443
- [ ] Route tables (for gateway endpoints: S3/DynamoDB route present)
- [ ] VPCE policy allows action/resource
- [ ] Proxy env vars (`HTTPS_PROXY`, `NO_PROXY` includes `.amazonaws.com`)?
- [ ] CA bundle for TLS inspection?

### "AccessDenied" checklist

- [ ] Exact principal ARN from the error (role/session)
- [ ] Exact action and resource ARN
- [ ] Which policy type is mentioned (SCP, boundary, identity, resource, VPCE)
- [ ] KMS key policy if encrypted resources involved
- [ ] Recent CloudTrail changes to role/policy
- [ ] Bedrock model access enabled in this region; inference profile ARNs allowed

### Information to collect before opening an AWS Support case

- Account ID, region, resource ARNs, timestamps (UTC), Request IDs, exact error text, what changed, business impact, steps already tried.

---

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Changing many things at once | One change per test; log it |
| Debugging in prod console by clicking | Reproduce in dev/test; fixes via pipeline |
| Assuming your CLI profile = the app's role | Check identity from the app's compute |
| Blaming the model first | Inspect retrieved chunks and source data |
| Ignoring Request IDs | Capture them; they help AWS Support |
| Infinite/multi-layer retries | Bound retries; one layer owns retry |
| Asking customer for full admin "to debug faster" | Ask for specific read permissions |
| No notes during long debugging | Timestamped log |

---

## Best practices / strategies

1. **Make the system debuggable by design:** request IDs, structured logs, prompt/model versions in logs, health endpoints that check dependencies.
2. **Have a "debug kit"**: saved Logs Insights queries, connectivity test Lambda, retrieval inspection script, IAM simulate commands.
3. **Mirror prod constraints in test** (same SCPs, same VPC endpoint setup).
4. **Know the owners** of network, IAM, data — and how to reach them during incidents.
5. **Feature flags / SSM parameters for quick mitigation** (model ID, fallback, pause pipeline).
6. **Write a field note** after every non-trivial bug.

---

## Exercises

**Exercise 1.** A Lambda in a private subnet times out calling `bedrock-runtime`. List the checks in order.

<details>
<summary>Sample answer</summary>

1. Confirm the error is a connect timeout (not model latency). 2. Check for an interface VPCE for bedrock-runtime in that VPC. 3. Private DNS enabled? Test DNS resolution → private IPs. 4. VPCE in the Lambda's subnets/AZs. 5. VPCE SG allows 443 from Lambda SG; Lambda SG egress 443. 6. VPCE policy. 7. Reachability Analyzer. 8. Also check STS/Logs endpoints if other calls hang.
</details>

**Exercise 2.** Error: `not authorized to perform: s3:GetObject ... because no identity-based policy allows the s3:GetObject action`. But the role has `s3:GetObject` on the bucket. What's wrong?

<details>
<summary>Sample answer</summary>

Likely the resource ARN in the policy is the bucket ARN (`arn:aws:s3:::bucket`) instead of objects (`arn:aws:s3:::bucket/*`). Or the wrong role is in use, or a condition (e.g., `aws:SourceVpce`) doesn't match. If the error were about KMS, the key policy would be the issue.
</details>

**Exercise 3.** RAG answers became worse after loading 10,000 new docs. The model and prompt are unchanged. Describe your investigation.

<details>
<summary>Sample answer</summary>

Take 20 failing questions; inspect retrieved chunks. Check: duplicates/near-duplicates crowding top-k; old versions without metadata filter; empty/scan docs; parser failures on new format; chunking changed; embeddings model changed accidentally. Compare recall@k on the eval set before/after. Fix data (dedupe, metadata, OCR), not prompt.
</details>

**Exercise 4.** Write a Logs Insights query to find the top 5 users by total input tokens today.

<details>
<summary>Sample answer</summary>

```
fields user_id, input_tokens
| filter event = "model.done"
| stats sum(input_tokens) as tokens by user_id
| sort tokens desc
| limit 5
```
(Set the time range to today in the console.)
</details>

---

## Interview questions

**Q1. Walk me through how you debug a production issue in a customer account where you have read-only access.**

<details>
<summary>Model answer</summary>

"I define the symptom precisely — error text, scope, start time — and ask what changed. Using read access I check dashboards, Logs Insights, X-Ray, and CloudTrail for changes. I localise the failing hop and form 2–3 hypotheses, testing them with reads or with a reproduction in the dev account. When I need a change, I write the exact change for the customer engineer, explain why, and they apply it via their pipeline or change process. I keep a timestamped log and afterwards add a test, alarm or runbook."
</details>

**Q2. How do you diagnose an AccessDenied error?**

<details>
<summary>Model answer</summary>

"Read the full message: principal, action, resource, and which policy type denied — SCP, boundary, identity, resource, or VPC endpoint policy. Verify the principal is what I think via get-caller-identity from the same compute. Check the resource ARN format, conditions, KMS key policies for encrypted resources, and recent CloudTrail changes. Use the policy simulator to check identity policies, then confirm with a real call. For SCPs, work with the landing zone team."
</details>

**Q3. Your app gets Bedrock ThrottlingException at peak. What do you do?**

<details>
<summary>Model answer</summary>

"Short term: make sure retries are bounded with backoff and jitter so we don't create a retry storm; queue non-urgent work; degrade gracefully. Then measure: tokens/min and requests/min at peak vs quota, and find spikes like batch jobs. Reduce tokens — smaller context, realistic max tokens, prompt caching, smaller models for simple steps. Then increase capacity: quota increase, cross-region inference if residency allows, or provisioned throughput for steady volume, and move offline work to batch inference."
</details>

**Q4. A customer says "the model is hallucinating". How do you investigate?**

<details>
<summary>Model answer</summary>

"Collect examples with request IDs. For each, look at the exact prompt and retrieved context from logs. Classify: retrieval failure (right content not retrieved), data problem (wrong/old/empty source), or generation problem (context was correct but answer wrong). Most cases are retrieval or data. Then fix the right layer and add those examples to the eval set."
</details>

**Q5. What are good practices when pairing remotely with a customer engineer?**

<details>
<summary>Model answer</summary>

"Agenda and time-box; confirm which account/environment we're in; paste commands in chat rather than dictating; explain why each step; avoid seeing secrets or PII; let them drive changes so they learn; write a summary with findings and next steps after the call."
</details>

---

## Further reading

- IAM policy evaluation logic: https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html
- Troubleshoot access denied: https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot_access-denied.html
- Bedrock VPC interface endpoints: https://docs.aws.amazon.com/bedrock/latest/userguide/vpc-interface-endpoints.html
- Bedrock cross-region inference: https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html
- CloudWatch Logs Insights query syntax: https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html
- VPC Reachability Analyzer: https://docs.aws.amazon.com/vpc/latest/reachability/what-is-reachability-analyzer.html
