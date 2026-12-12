# Module 2.1 — Cloud & AWS Fundamentals

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 8 hours

## Why this matters for an FDE

On day one with a new customer, you will be asked simple-sounding questions: "Which Region should we use for our Indian customer data?", "Who is responsible for patching the database?", "Why did our bill jump last month?", "How do we give 40 developers access without sharing the root password?". A Forward Deployed Engineer must answer these quickly and correctly, because every GenAI or cloud project sits on top of these basics. If the account setup, Region choice or billing guardrails are wrong, the whole project inherits the problem — sometimes as a security incident, sometimes as a surprise USD 20,000 bill.

## Learning objectives

- [ ] Explain IaaS, PaaS, SaaS and public/private/hybrid cloud with examples
- [ ] Describe Regions, Availability Zones, Local Zones and edge locations, and pick a Region for a workload
- [ ] Explain the shared responsibility model for EC2, RDS, Lambda and Amazon Bedrock
- [ ] Name the 6 pillars of the AWS Well-Architected Framework and apply them in a design review
- [ ] Create and secure an AWS account (root MFA, no root access keys, admin via IAM Identity Center)
- [ ] Set up AWS Budgets and billing alarms
- [ ] Install and configure the AWS CLI v2, named profiles and SSO login
- [ ] Use boto3 sessions, clients, resources, paginators and waiters correctly
- [ ] Explain AWS Organizations, OUs, SCPs and a basic multi-account landing zone

---

## Part 1 — Basics

### 1.1 What is "the cloud"?

Analogy: owning a generator vs. using the electricity grid. With on-premises servers you buy the generator (hardware), maintain it, and pay even when you do not use it. With the cloud you plug into the grid and pay per unit consumed.

Key properties (NIST definition, simplified):

| Property | Meaning | AWS example |
|---|---|---|
| On-demand self-service | You create resources yourself, no ticket to IT | `aws ec2 run-instances` |
| Broad network access | Reachable over the network/API | HTTPS APIs, console |
| Resource pooling | Many customers share physical hardware securely | Nitro hypervisor |
| Rapid elasticity | Scale up/down in minutes | Auto Scaling, Lambda |
| Measured service | Pay for what you use | Per-second EC2 billing |

### 1.2 Service models

```
            You manage                     AWS manages
IaaS  (EC2)   : App, Data, Runtime, OS    | Virtualization, Servers, Network, DC
PaaS  (Elastic Beanstalk, RDS): App, Data | Runtime, OS, patching, hardware
SaaS  (Amazon Q Business, WorkMail): just your data & config | everything else
Serverless (Lambda, DynamoDB, Bedrock): your code/data | servers, scaling, OS
```

Analogy for food: IaaS = rent a kitchen; PaaS = order a meal kit; SaaS = eat at a restaurant.

### 1.3 Deployment models

| Model | Description | Typical customer |
|---|---|---|
| Public cloud | Everything on AWS | Start-ups, digital-native companies |
| Private cloud | Own data center with cloud-like automation | Defence, some governments |
| Hybrid | On-prem + AWS connected (VPN/Direct Connect) | Banks, hospitals, telecoms (very common for FDE work) |
| Multi-cloud | AWS + another provider | Large enterprises after acquisitions |

### 1.4 AWS global infrastructure

```
 Region (e.g. ap-south-1 Mumbai)
 ┌───────────────────────────────────────────────┐
 │  AZ ap-south-1a    AZ ap-south-1b   AZ ap-south-1c
 │  ┌──────────┐      ┌──────────┐     ┌──────────┐
 │  │ 1+ data  │<---->│ 1+ data  │<--->│ 1+ data  │   low-latency,
 │  │ centers  │      │ centers  │     │ centers  │   redundant fibre
 │  └──────────┘      └──────────┘     └──────────┘
 └───────────────────────────────────────────────┘
          ▲
          │ AWS backbone
          ▼
 Edge locations / CloudFront PoPs (hundreds worldwide, many in India)
```

- **Region**: a geographic area (e.g. `ap-south-1` Mumbai, `ap-south-2` Hyderabad, `us-east-1` N. Virginia). Regions are isolated from each other. Data does not leave a Region unless you move it.
- **Availability Zone (AZ)**: one or more physically separate data centers inside a Region, with independent power and networking. Design for at least 2 AZs (3 for important production).
- **Local Zones**: small extensions of a Region close to big cities (e.g. Delhi, Kolkata) for single-digit-millisecond latency.
- **Wavelength Zones**: AWS compute inside telecom 5G networks.
- **Edge locations**: used by CloudFront (CDN), Route 53 (DNS), and AWS Global Accelerator.
- **Outposts**: AWS racks installed in the customer's own data center.

Important: AZ names like `ap-south-1a` are mapped differently per account. Use **AZ IDs** (e.g. `aps1-az1`) when coordinating across accounts.

```bash
aws ec2 describe-availability-zones --region ap-south-1 \
  --query "AvailabilityZones[].{Name:ZoneName,Id:ZoneId}" --output table
```

### 1.5 How to choose a Region

Check in this order:
1. **Compliance / data residency** — e.g. RBI guidelines for Indian payment data, India's DPDP Act, GDPR for EU users. Often decides the Region alone.
2. **Latency** to end users.
3. **Service availability** — not every service or Bedrock model is in every Region. Check the "AWS Services by Region" page and the Bedrock model support table.
4. **Price** — the same instance can cost differently between Regions (`us-east-1` is often cheapest).

FDE tip: for GenAI projects, the model you need (for example a specific Anthropic Claude or Amazon Nova model) may be available only in some Regions or only through **cross-Region inference profiles**. Confirm this in the first week.

### 1.6 The shared responsibility model

AWS is responsible for security **OF** the cloud; you are responsible for security **IN** the cloud.

| Layer | EC2 (IaaS) | RDS (managed) | Lambda (serverless) | Bedrock (managed AI) |
|---|---|---|---|---|
| Physical DC, hardware, network | AWS | AWS | AWS | AWS |
| Hypervisor / host OS | AWS | AWS | AWS | AWS |
| Guest OS patching | **You** | AWS | AWS | AWS |
| Database engine patching | You | AWS (you choose window) | n/a | n/a |
| Network config (SG, NACL) | You | You | You (if in VPC) | You (VPC endpoints) |
| IAM, who can call APIs | You | You | You | You |
| Data encryption choice & keys | You | You | You | You |
| Your application code | You | You | You | You (prompts, guardrails) |
| Data you send / store | You | You | You | You |

Rule of thumb: **the more managed the service, the less you patch — but IAM, data and configuration are always yours.**

### 1.7 The AWS Well-Architected Framework (6 pillars)

| Pillar | Key question | Example practice |
|---|---|---|
| Operational Excellence | Can we run and improve it? | IaC, runbooks, small reversible changes |
| Security | Are data and systems protected? | Least privilege, encryption, traceability (CloudTrail) |
| Reliability | Does it recover from failure? | Multi-AZ, backups, tested restore, quotas |
| Performance Efficiency | Do we use resources well? | Right instance type, caching, serverless |
| Cost Optimization | Are we avoiding waste? | Tagging, Savings Plans, rightsizing, budgets |
| Sustainability | Are we minimizing environmental impact? | Graviton, high utilization, efficient Regions |

There are also **Lenses** (e.g. Generative AI Lens, Serverless Lens, Financial Services Lens) and a free **Well-Architected Tool** in the console to record reviews.

### 1.8 Creating and securing a new account (first 30 minutes)

1. Sign up at aws.amazon.com with a **group email** (e.g. `aws-root-prod@company.com`), not a personal one.
2. Enable **MFA on the root user** (hardware key or authenticator app). Since 2024 AWS enforces MFA for root users in many account types — do it anyway.
3. **Never create root access keys.** If they exist, delete them.
4. Set alternate contacts (billing, operations, security).
5. Enable **IAM Identity Center** and create an admin user for daily work (covered in Module 2.2). Alternatively, in a single sandbox account, create one IAM admin user with MFA.
6. Turn on **AWS Budgets** alerts and **Cost Anomaly Detection**.
7. Make sure **CloudTrail** is recording (Event history is on by default for 90 days; create a trail to keep logs in S3 longer).
8. Enable **IAM Access Analyzer** and **GuardDuty** for production accounts.

Tasks that **only** root can do (so keep root safe but usable): change account settings like the support plan, close the account, restore IAM admin permissions if locked out, some billing settings.

### 1.9 Free tier and cost warnings

- Since **15 July 2025**, new AWS accounts get a credit-based Free Tier: up to USD 200 in credits and a choice of a "free plan" (no charges, account closes after 6 months or when credits are used) or a "paid plan". Older accounts keep the legacy 12-month free tier. Always check the current Free Tier page.
- Things that commonly create surprise bills for learners: **NAT Gateways** (~USD 0.045+/hour + data), **idle EC2/RDS**, **Elastic IPs and public IPv4 addresses** (charged since Feb 2024, ~USD 0.005/hour each), **EBS snapshots**, **OpenSearch domains**, **SageMaker endpoints**, **large Bedrock usage**.
- Delete resources after every lab.

---

## Part 2 — Intermediate

### 2.1 Billing alarms and AWS Budgets

AWS Budgets is the recommended way. It can alert on actual and *forecasted* spend.

```bash
# Create a USD 10/month cost budget with an email alert at 80% actual spend
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

aws budgets create-budget --account-id "$ACCOUNT_ID" \
  --budget '{
    "BudgetName": "monthly-10-usd",
    "BudgetLimit": {"Amount": "10", "Unit": "USD"},
    "TimeUnit": "MONTHLY",
    "BudgetType": "COST"
  }' \
  --notifications-with-subscribers '[{
    "Notification": {
      "NotificationType": "ACTUAL",
      "ComparisonOperator": "GREATER_THAN",
      "Threshold": 80,
      "ThresholdType": "PERCENTAGE"
    },
    "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "you@example.com"}]
  }]'
```

Classic CloudWatch billing alarm (metric `EstimatedCharges` exists only in `us-east-1`, and you must first enable "Receive Billing Alerts" in Billing preferences):

```bash
aws cloudwatch put-metric-alarm --region us-east-1 \
  --alarm-name billing-over-20-usd \
  --namespace AWS/Billing --metric-name EstimatedCharges \
  --dimensions Name=Currency,Value=USD \
  --statistic Maximum --period 21600 --evaluation-periods 1 \
  --threshold 20 --comparison-operator GreaterThanThreshold \
  --alarm-actions arn:aws:sns:us-east-1:123456789012:billing-alerts
```

Also enable **Cost Anomaly Detection** (free) — it uses ML to spot unusual spend per service.

### 2.2 Installing the AWS CLI v2

```bash
# Windows (PowerShell, as admin)
msiexec.exe /i https://awscli.amazonaws.com/AWSCLIV2.msi

# macOS
curl "https://awscli.amazonaws.com/AWSCLIV2.pkg" -o AWSCLIV2.pkg && sudo installer -pkg AWSCLIV2.pkg -target /

# Linux x86_64
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
unzip awscliv2.zip && sudo ./aws/install

aws --version   # aws-cli/2.x ...
```

### 2.3 Credentials, config files and named profiles

Files:
- `~/.aws/config` (Windows: `%USERPROFILE%\.aws\config`) — Regions, output, SSO and role settings
- `~/.aws/credentials` — long-term access keys (avoid for humans; prefer SSO)

Recommended: **IAM Identity Center (SSO) profiles** — short-lived credentials, no keys on disk.

```bash
aws configure sso
# SSO session name: mycompany
# SSO start URL: https://d-1234567890.awsapps.com/start
# SSO region: ap-south-1
# Then choose account + permission set; profile name e.g. dev-admin
```

Resulting `~/.aws/config`:

```ini
[sso-session mycompany]
sso_start_url = https://d-1234567890.awsapps.com/start
sso_region = ap-south-1
sso_registration_scopes = sso:account:access

[profile dev-admin]
sso_session = mycompany
sso_account_id = 111111111111
sso_role_name = AdministratorAccess
region = ap-south-1
output = json

[profile prod-readonly]
sso_session = mycompany
sso_account_id = 222222222222
sso_role_name = ReadOnlyAccess
region = ap-south-1

# Assume a role in a customer account using dev-admin as the source
[profile customer-deploy]
role_arn = arn:aws:iam::333333333333:role/FDEDeployRole
source_profile = dev-admin
external_id = acme-2026
region = ap-south-1
```

Usage:

```bash
aws sso login --sso-session mycompany
aws sts get-caller-identity --profile dev-admin
export AWS_PROFILE=dev-admin          # Linux/macOS
$env:AWS_PROFILE = "dev-admin"        # PowerShell
```

**Credential resolution order** (CLI and SDKs, simplified):
1. Command-line options (`--profile`, `--region`)
2. Environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_PROFILE`)
3. Web identity token (e.g. EKS IRSA, GitHub OIDC)
4. Shared credentials / config file (SSO, assume-role, keys)
5. Container credentials (ECS task role)
6. EC2 instance profile (IMDS)

Debug tip: if the wrong identity is used, always run `aws sts get-caller-identity` first and check for stale environment variables.

### 2.4 Useful CLI skills

```bash
# Filter output with JMESPath --query
aws ec2 describe-instances \
  --query "Reservations[].Instances[].{Id:InstanceId,State:State.Name,Type:InstanceType}" \
  --output table

# Server-side filter (faster) + client-side query
aws ec2 describe-instances --filters "Name=instance-state-name,Values=running" \
  --query "Reservations[].Instances[].InstanceId" --output text

# Pagination control
aws s3api list-objects-v2 --bucket my-bucket --max-items 100

# Generate a skeleton for complex input
aws ec2 run-instances --generate-cli-skeleton > run.json

# Dry-run permission check (EC2)
aws ec2 run-instances --dry-run --image-id ami-123 --instance-type t3.micro
```

### 2.5 boto3 (AWS SDK for Python)

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows   (source .venv/bin/activate on Linux/macOS)
pip install boto3
```

Core concepts:

| Concept | What it is | When to use |
|---|---|---|
| `Session` | Holds credentials + Region + profile | Always create one explicitly in real apps |
| `client` | Low-level, 1:1 with API operations | Default choice; all new features |
| `resource` | Higher-level object API | Only for older services (S3, EC2, DynamoDB); AWS has frozen new features |
| Paginator | Iterates through multi-page results | Any `List*`/`Describe*` call |
| Waiter | Polls until a state is reached | Waiting for instance running, table active |

```python
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

session = boto3.Session(profile_name="dev-admin", region_name="ap-south-1")

# Retries + timeouts: always set these in production
cfg = Config(
    retries={"max_attempts": 10, "mode": "adaptive"},
    connect_timeout=5,
    read_timeout=60,
)
sts = session.client("sts", config=cfg)
print(sts.get_caller_identity()["Arn"])

# Paginator: list ALL buckets' objects safely
s3 = session.client("s3", config=cfg)
paginator = s3.get_paginator("list_objects_v2")
total = 0
for page in paginator.paginate(Bucket="my-bucket", Prefix="logs/"):
    total += len(page.get("Contents", []))
print("objects:", total)

# Error handling: check the error code, not the message text
try:
    s3.head_bucket(Bucket="bucket-that-does-not-exist-12345")
except ClientError as e:
    code = e.response["Error"]["Code"]
    if code in ("404", "NoSuchBucket"):
        print("Bucket not found")
    elif code in ("403", "AccessDenied"):
        print("No permission")
    else:
        raise

# Waiter
ec2 = session.client("ec2")
# ec2.get_waiter("instance_running").wait(InstanceIds=["i-0123456789abcdef0"])
```

Rules:
- Create clients **once** and reuse (e.g. at module level in Lambda). Clients are thread-safe; `Session` and `resource` objects are not shared safely across threads.
- Never hard-code keys in code. Let the default credential chain work.
- Pin `boto3` versions in `requirements.txt` for reproducible deployments.

### 2.6 Tagging strategy

Tags = key/value labels used for cost allocation, automation and access control (ABAC).

Minimum tag set to propose to customers:

| Tag key | Example |
|---|---|
| `Project` | `genai-claims-assistant` |
| `Environment` | `dev` / `staging` / `prod` |
| `Owner` | `team-ml@bank.com` |
| `CostCenter` | `CC-4521` |
| `DataClassification` | `confidential` |

Activate tags as **cost allocation tags** in the Billing console so they appear in Cost Explorer. Enforce with **Tag Policies** (Organizations) and SCPs.

---

## Part 3 — Advanced / Production

### 3.1 Why multiple accounts?

An AWS account is the strongest **isolation boundary**: separate IAM, separate quotas, separate bills, and a small "blast radius". One account per environment per workload is the common pattern.

### 3.2 AWS Organizations

```
                    Management account (billing only, no workloads)
                               │
                         Root (OU tree)
        ┌──────────────┬──────────────┬───────────────┬──────────────┐
     Security OU    Infrastructure OU  Workloads OU    Sandbox OU    Suspended OU
     ├ Log Archive   ├ Network (TGW)   ├ Prod OU       ├ dev-alice
     └ Audit/Sec     └ Shared Svcs     │  ├ app1-prod  └ dev-bob
       Tooling                         │  └ genai-prod
                                       └ NonProd OU
                                          ├ app1-dev
                                          └ genai-dev
```

Features:
- **Consolidated billing** — one bill, volume discounts and Savings Plans shared.
- **OUs** — group accounts, attach policies to the group.
- **Policies**: Service Control Policies (SCPs, max permissions), Resource Control Policies (RCPs, max permissions on resources, launched Nov 2024), Tag policies, Backup policies, AI services opt-out policies, Declarative policies (e.g. block public AMI sharing).
- **Delegated administrator** — let a security account run GuardDuty/Security Hub/Config for the org.

Create an account with the CLI (from the management account):

```bash
aws organizations create-account \
  --email genai-dev@company.com \
  --account-name "genai-dev"
aws organizations list-accounts --query "Accounts[].{Name:Name,Id:Id,Status:Status}" --output table
```

Example SCP — deny leaving the org and restrict Regions (keep global services working):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyLeaveOrg",
      "Effect": "Deny",
      "Action": "organizations:LeaveOrganization",
      "Resource": "*"
    },
    {
      "Sid": "DenyOutsideIndiaRegions",
      "Effect": "Deny",
      "NotAction": [
        "iam:*", "organizations:*", "sts:*", "support:*", "budgets:*",
        "cloudfront:*", "route53:*", "waf:*", "ce:*", "health:*",
        "account:*", "sso:*", "kms:*", "bedrock:*"
      ],
      "Resource": "*",
      "Condition": {
        "StringNotEquals": {
          "aws:RequestedRegion": ["ap-south-1", "ap-south-2"]
        }
      }
    }
  ]
}
```

Note: `bedrock:*` and `kms:*` are excluded here because **cross-Region inference profiles** may route requests to other Regions. Discuss this with the customer's compliance team: if data must stay in India, use only in-Region models and remove these exemptions.

### 3.3 AWS Control Tower (landing zone)

Control Tower automates a best-practice multi-account setup:
- Creates Log Archive and Audit accounts
- Sets up IAM Identity Center
- Applies **controls** (preventive = SCP, detective = AWS Config rules, proactive = CloudFormation hooks)
- **Account Factory** to vend new accounts (also via Account Factory for Terraform, AFT)

FDE reality: many enterprise customers already have Control Tower or a custom landing zone. Your job is usually to **fit into it** (request an account, respect SCPs) rather than redesign it. Ask early: "Which OU will our workload account be in, and what SCPs apply?"

### 3.4 Centralized logging and security baseline

| Service | Purpose | Org-wide setup |
|---|---|---|
| CloudTrail (org trail) | Every API call | Trail in management account, logs to Log Archive S3 |
| AWS Config | Resource configuration history + rules | Aggregator in Audit account |
| GuardDuty | Threat detection | Delegated admin in Audit account |
| Security Hub | Findings dashboard + standards (CIS, FSBP) | Delegated admin |
| IAM Access Analyzer | Find external/unused access | Org-level analyzer |
| AWS Backup | Central backup policies | Backup policies in Organizations |

### 3.5 Service quotas

Every account has quotas (limits), e.g. vCPU for On-Demand instances, Lambda concurrent executions (default 1,000 per Region), Bedrock tokens-per-minute per model.

```bash
aws service-quotas list-service-quotas --service-code lambda \
  --query "Quotas[].{Name:QuotaName,Value:Value}" --output table

aws service-quotas request-service-quota-increase \
  --service-code ec2 --quota-code L-1216C47A --desired-value 256
```

FDE tip: **request quota increases in week one**, especially for GPU instances and Bedrock throughput. Approvals can take days.

### 3.6 Support plans

| Plan | Use case |
|---|---|
| Basic | Free; billing support and docs only |
| Developer | Learning/testing, business-hours email |
| Business | Production workloads, 24/7, <1h response for production down |
| Enterprise On-Ramp / Enterprise | Mission-critical, TAM, faster responses |

Always check which plan the customer has before promising "we will open a P1 ticket".

### 3.7 Infrastructure as Code preview (CDK)

Everything in this phase should eventually be code. Minimal CDK (Python) app:

```bash
npm install -g aws-cdk
mkdir hello-cdk && cd hello-cdk
cdk init app --language python
.venv\Scripts\activate   # or source .venv/bin/activate
pip install -r requirements.txt
cdk bootstrap aws://111111111111/ap-south-1
```

```python
# hello_cdk/hello_cdk_stack.py
from aws_cdk import Stack, Tags, RemovalPolicy, aws_s3 as s3
from constructs import Construct

class HelloCdkStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        bucket = s3.Bucket(
            self, "DataBucket",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )
        Tags.of(self).add("Project", "learning")
        Tags.of(self).add("Environment", "dev")
```

```bash
cdk diff && cdk deploy
cdk destroy   # cleanup
```

---

## Real-world FDE scenario

**Customer:** A mid-size Indian private bank wants a GenAI assistant that summarizes loan documents for credit officers.

**Situation in week 1:** The bank has one AWS account used by three teams, with 15 IAM users sharing an `admin` group, root access keys created in 2019, and no budgets. The CISO says customer data must stay in India.

**Decisions and trade-offs:**

1. **Region**: `ap-south-1` (Mumbai) primary, `ap-south-2` (Hyderabad) for DR. Trade-off: the newest Bedrock models appeared first in US Regions. The FDE checked the Bedrock model availability page, found a suitable Claude model available in-Region in Mumbai, and documented that cross-Region inference profiles must **not** be used, to meet data residency. An SCP was written without the `bedrock:*` exemption.
2. **Accounts**: Instead of redesigning everything, the FDE proposed AWS Control Tower with OUs: Security, Infrastructure, Workloads/NonProd, Workloads/Prod. The GenAI project got `genai-dev` and `genai-prod` accounts. The old shared account was left in a "Legacy" OU to migrate later — avoiding a risky big-bang migration.
3. **Access**: IAM Identity Center connected to the bank's Microsoft Entra ID. Root access keys deleted, root MFA hardware keys stored in a safe.
4. **Cost**: Budgets per account with forecasted alerts to the project owner; mandatory `CostCenter` tag through Tag Policies.
5. **Well-Architected review**: run with the Generative AI Lens before go-live. High-risk items found: no tested restore for the vector store; no prompt/response logging policy. Both fixed before launch.

**Result:** The security team signed off in 3 weeks instead of the usual 3 months, because the foundation followed AWS-recommended patterns they could audit.

## Common mistakes & how to avoid them

| Mistake | Impact | How to avoid |
|---|---|---|
| Using root user for daily work | Total compromise if leaked | MFA on root, no root keys, use Identity Center |
| Access keys committed to Git | Crypto-mining bills within hours | Use SSO/roles; enable secret scanning; rotate immediately if leaked |
| No budget alerts | Surprise bills | Budgets + Cost Anomaly Detection on day 1 |
| Forgetting a NAT Gateway / idle instance after a lab | USD 30-100+/month | Cleanup checklist, `cdk destroy`, Budgets |
| Using `ap-south-1a` names across accounts | Resources land in different physical AZs | Use AZ IDs (`aps1-az1`) |
| Assuming every service/model is in every Region | Redesign late in the project | Check Region availability in week 1 |
| All workloads in one account | Large blast radius, messy billing | Multi-account with Organizations |
| Wrong profile/Region in the CLI | Resources created in wrong account | `aws sts get-caller-identity`; set `region` in each profile |
| New boto3 client per request | Slow, throttling | Create clients once and reuse |
| Not reading SCPs before deploying | Mysterious AccessDenied | Ask for SCPs/guardrails at kickoff |

## Best practices / strategies

- **Security**: Root MFA + no root keys; humans via Identity Center; workloads via roles; org-wide CloudTrail; GuardDuty everywhere.
- **Cost**: Tag everything from day 1; turn on Cost Explorer and Budgets; use Graviton (ARM) where possible (~20% cheaper); Savings Plans once usage is stable; delete idle resources; watch public IPv4 charges.
- **Reliability**: Minimum 2 AZs, 3 for critical systems; know service quotas; plan DR Region based on residency rules.
- **Operations**: Everything as code (CDK/Terraform/CloudFormation). Console only for learning and read-only debugging.
- **Customer work**: In the first meeting ask: Region constraints? Existing landing zone? Identity provider? Support plan? Budget owner? Compliance frameworks (RBI, HIPAA, PCI DSS, ISO 27001)?
- **CLI hygiene**: one named profile per account/role; put the account name in your shell prompt; never `export` long-term keys.
- **SDK**: always configure retries and timeouts; reuse clients; use paginators.

## Hands-on labs

### Lab 1 (Easy) — Secure a new account

**Tasks**
1. Enable MFA on the root user.
2. Confirm no root access keys exist (IAM console → Security credentials).
3. Create a monthly USD 5 cost budget with alerts at 80% actual and 100% forecasted.
4. Enable Cost Anomaly Detection.

**Acceptance criteria**: IAM dashboard shows "Root user has MFA"; budget exists with two notifications.

**Cleanup**: Keep the budget. Budgets that only send alerts are free; only action-enabled budgets beyond the first two are charged (check the current Budgets pricing page).

<details><summary>Solution</summary>

```bash
aws iam get-account-summary --query "SummaryMap.{RootMFA:AccountMFAEnabled,RootKeys:AccountAccessKeysPresent}"
# Expect RootMFA=1, RootKeys=0

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
aws budgets create-budget --account-id "$ACCOUNT_ID" \
  --budget '{"BudgetName":"lab-5usd","BudgetLimit":{"Amount":"5","Unit":"USD"},"TimeUnit":"MONTHLY","BudgetType":"COST"}' \
  --notifications-with-subscribers '[
   {"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":80,"ThresholdType":"PERCENTAGE"},
    "Subscribers":[{"SubscriptionType":"EMAIL","Address":"you@example.com"}]},
   {"Notification":{"NotificationType":"FORECASTED","ComparisonOperator":"GREATER_THAN","Threshold":100,"ThresholdType":"PERCENTAGE"},
    "Subscribers":[{"SubscriptionType":"EMAIL","Address":"you@example.com"}]}]'
aws budgets describe-budgets --account-id "$ACCOUNT_ID" --query "Budgets[].BudgetName"
```
MFA must be enabled in the console (Account menu → Security credentials → Assign MFA device). Cost Anomaly Detection: Billing console → Cost Anomaly Detection → create a monitor "AWS services" with a daily email summary.
</details>

### Lab 2 (Easy) — CLI profiles

**Tasks**
1. Install AWS CLI v2.
2. Configure two profiles: `lab-mumbai` (Region `ap-south-1`) and `lab-virginia` (`us-east-1`).
3. List AZ names and AZ IDs in both Regions using `--query`.

**Acceptance criteria**: `aws sts get-caller-identity --profile lab-mumbai` works; a table with ZoneName and ZoneId prints for both.

**Cleanup**: None (no resources created).

<details><summary>Solution</summary>

```bash
aws configure sso            # creates lab-mumbai (or use aws configure for an IAM user in a sandbox)
aws configure set region us-east-1 --profile lab-virginia
# copy the sso_* lines from lab-mumbai into [profile lab-virginia] in ~/.aws/config

for p in lab-mumbai lab-virginia; do
  aws ec2 describe-availability-zones --profile $p \
    --query "AvailabilityZones[].{Name:ZoneName,Id:ZoneId}" --output table
done
```
</details>

### Lab 3 (Medium) — boto3 inventory script

**Task**: Write `inventory.py` that, for every enabled Region, counts running EC2 instances and lists S3 buckets (S3 is global but buckets have a Region). Use paginators, retries config, and handle `ClientError` for Regions not enabled.

**Acceptance criteria**: Prints `region: N running instances` for each Region and a list of `bucket -> region`.

**Cleanup**: None.

<details><summary>Solution</summary>

```python
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

cfg = Config(retries={"max_attempts": 5, "mode": "standard"})
session = boto3.Session()

ec2_global = session.client("ec2", region_name="us-east-1", config=cfg)
regions = [r["RegionName"] for r in ec2_global.describe_regions(
    Filters=[{"Name": "opt-in-status", "Values": ["opt-in-not-required", "opted-in"]}]
)["Regions"]]

for region in sorted(regions):
    ec2 = session.client("ec2", region_name=region, config=cfg)
    count = 0
    try:
        pages = ec2.get_paginator("describe_instances").paginate(
            Filters=[{"Name": "instance-state-name", "Values": ["running"]}]
        )
        for page in pages:
            for r in page["Reservations"]:
                count += len(r["Instances"])
        print(f"{region}: {count} running instances")
    except ClientError as e:
        print(f"{region}: skipped ({e.response['Error']['Code']})")

s3 = session.client("s3", config=cfg)
for b in s3.list_buckets()["Buckets"]:
    loc = s3.get_bucket_location(Bucket=b["Name"])["LocationConstraint"] or "us-east-1"
    print(f"{b['Name']} -> {loc}")
```
</details>

### Lab 4 (Hard) — Mini multi-account setup

**Tasks** (use a personal sandbox only)
1. Create an Organization from your account.
2. Create OUs `Sandbox` and `Workloads`.
3. Create one member account in `Sandbox`.
4. Attach an SCP to `Sandbox` that denies all actions outside `ap-south-1` (with global-service exemptions) and denies `ec2:RunInstances` for any instance type other than `t3.micro`/`t4g.micro`.
5. Access the member account via `OrganizationAccountAccessRole` and verify a `t3.large` launch fails.

**Acceptance criteria**: `RunInstances --dry-run` with `t3.large` returns an explicit deny; `t3.micro` dry-run returns `DryRunOperation`.

**Cleanup**: Detach/delete SCP; close the member account (`aws organizations close-account`) — closed accounts stay in SUSPENDED state for 90 days.

<details><summary>Solution</summary>

```bash
aws organizations create-organization --feature-set ALL
ROOT=$(aws organizations list-roots --query "Roots[0].Id" --output text)
aws organizations enable-policy-type --root-id $ROOT --policy-type SERVICE_CONTROL_POLICY
SANDBOX=$(aws organizations create-organizational-unit --parent-id $ROOT --name Sandbox --query "OrganizationalUnit.Id" --output text)
aws organizations create-organizational-unit --parent-id $ROOT --name Workloads
aws organizations create-account --email you+sandbox1@example.com --account-name sandbox1
# wait, then move it:
# aws organizations move-account --account-id <ID> --source-parent-id $ROOT --destination-parent-id $SANDBOX
```

`scp.json`:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {"Sid": "RegionLock", "Effect": "Deny",
     "NotAction": ["iam:*","organizations:*","sts:*","support:*","budgets:*","ce:*","cloudfront:*","route53:*","health:*","account:*"],
     "Resource": "*",
     "Condition": {"StringNotEquals": {"aws:RequestedRegion": ["ap-south-1"]}}},
    {"Sid": "SmallInstancesOnly", "Effect": "Deny",
     "Action": "ec2:RunInstances",
     "Resource": "arn:aws:ec2:*:*:instance/*",
     "Condition": {"StringNotEquals": {"ec2:InstanceType": ["t3.micro","t4g.micro"]}}}
  ]
}
```
```bash
POL=$(aws organizations create-policy --name sandbox-guardrails --type SERVICE_CONTROL_POLICY \
  --description "lab" --content file://scp.json --query "Policy.PolicySummary.Id" --output text)
aws organizations attach-policy --policy-id $POL --target-id $SANDBOX
```
In `~/.aws/config`:
```ini
[profile sandbox1]
role_arn = arn:aws:iam::<MEMBER_ID>:role/OrganizationAccountAccessRole
source_profile = default
region = ap-south-1
```
```bash
AMI=$(aws ssm get-parameter --profile sandbox1 --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 --query Parameter.Value --output text)
aws ec2 run-instances --profile sandbox1 --dry-run --image-id $AMI --instance-type t3.large   # UnauthorizedOperation (explicit deny)
aws ec2 run-instances --profile sandbox1 --dry-run --image-id $AMI --instance-type t3.micro   # DryRunOperation
```
</details>

## Interview questions

<details><summary>1. Explain the difference between a Region and an Availability Zone. How many AZs should a production workload use?</summary>

A Region is a separate geographic area with its own set of AZs; Regions are isolated and data stays in a Region unless you move it. An AZ is one or more physically separate data centers in a Region with independent power, cooling and networking, connected with low-latency links. Production should use at least 2 AZs; critical systems 3, so losing one AZ still leaves quorum/capacity. Multi-Region is for DR or global latency, and adds cost and complexity.
</details>

<details><summary>2. Under the shared responsibility model, who patches the OS for EC2, RDS and Lambda?</summary>

EC2: the customer (use SSM Patch Manager). RDS: AWS patches OS and engine, but the customer chooses the maintenance window and major version upgrades. Lambda: AWS patches OS and managed runtime; the customer must update their dependencies and move off deprecated runtimes. In all cases the customer owns IAM, data, encryption choices and network configuration.
</details>

<details><summary>3. Name the six Well-Architected pillars and give one practice for each.</summary>

Operational Excellence (IaC, runbooks), Security (least privilege, encryption), Reliability (multi-AZ, tested backups), Performance Efficiency (right-sizing, caching), Cost Optimization (tagging, Savings Plans), Sustainability (Graviton, high utilization). Mention lenses (e.g. Generative AI Lens) and the WA Tool.
</details>

<details><summary>4. A developer says "my script works on my laptop but uses the wrong account in CI". How do you debug?</summary>

Run `aws sts get-caller-identity` in both places. Check credential chain order: env vars override profiles, so CI may have stale `AWS_ACCESS_KEY_ID`. Check `AWS_PROFILE`/`AWS_REGION`. In CI, prefer OIDC federation (e.g. GitHub Actions → `AssumeRoleWithWebIdentity`) instead of stored keys, so the role is explicit.
</details>

<details><summary>5. Why use multiple AWS accounts? How do you govern them?</summary>

Accounts are the strongest isolation boundary: blast radius, separate quotas, clear billing, simpler IAM. Govern with AWS Organizations (OUs, SCPs, RCPs, tag policies), Control Tower for landing zone and controls, IAM Identity Center for access, org-wide CloudTrail/Config/GuardDuty/Security Hub with delegated admin in a security account.
</details>

<details><summary>6. What does an SCP do and not do?</summary>

An SCP sets the maximum permissions for principals in member accounts; it never grants permissions. An IAM policy must still allow the action. SCPs do not affect the management account, and do not restrict service-linked roles. A Deny in an SCP cannot be overridden by any IAM policy in the account.
</details>

<details><summary>7. How do you prevent a surprise bill for a customer PoC?</summary>

Separate PoC account; Budgets with forecasted alerts to an owner; Cost Anomaly Detection; SCPs limiting instance types/Regions; tagging; scheduled shutdown of dev resources; avoid NAT Gateways or always-on endpoints when not needed; daily review of Cost Explorer; documented cleanup with `cdk destroy`.
</details>

<details><summary>8. boto3 client vs resource — which do you use and why?</summary>

Client by default: complete API coverage, thread-safe, supports paginators and waiters. Resources are a higher-level OO interface only for a few older services, and AWS has stated no new features will be added to them. Create clients once and reuse; configure retries (`standard` or `adaptive`) and timeouts.
</details>

<details><summary>9. How would you choose a Region for a GenAI app for Indian hospitals?</summary>

First data residency (DPDP Act, hospital policies) → Indian Regions (Mumbai/Hyderabad). Then check that the required Bedrock models, OpenSearch Serverless, etc. are available there and whether in-Region inference is possible without cross-Region profiles. Then latency and cost. Document the decision and enforce it with SCPs.
</details>

## Self-check

1. What is the difference between an AZ name and an AZ ID, and when does it matter?
2. Which three actions should you do in the first 10 minutes of a new account?
3. In the credential chain, which wins: an environment variable or `~/.aws/credentials`?
4. Which Well-Architected pillar covers "tested restore of backups"?
5. Does an SCP allowing `s3:*` give a user permission to read S3? Why or why not?

<details><summary>Answers</summary>

1. Names are randomized per account; IDs are the same physical AZ everywhere. It matters when sharing subnets or coordinating latency-sensitive resources across accounts.
2. Root MFA, delete/avoid root keys, create budgets (plus create an admin identity via Identity Center).
3. Environment variables.
4. Reliability.
5. No — SCPs never grant; an identity or resource policy must also allow it.
</details>

## Further reading

- AWS Global Infrastructure — https://aws.amazon.com/about-aws/global-infrastructure/
- Shared Responsibility Model — https://aws.amazon.com/compliance/shared-responsibility-model/
- AWS Well-Architected Framework — https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
- Generative AI Lens — https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html
- AWS Free Tier — https://aws.amazon.com/free/
- AWS Budgets — https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html
- AWS CLI v2 User Guide — https://docs.aws.amazon.com/cli/latest/userguide/cli-chap-welcome.html
- Configure IAM Identity Center for the CLI — https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html
- Boto3 documentation — https://boto3.amazonaws.com/v1/documentation/api/latest/index.html
- AWS Organizations User Guide — https://docs.aws.amazon.com/organizations/latest/userguide/orgs_introduction.html
- Organizing your AWS environment using multiple accounts — https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/organizing-your-aws-environment.html
- AWS Control Tower — https://docs.aws.amazon.com/controltower/latest/userguide/what-is-control-tower.html
- Root user best practices — https://docs.aws.amazon.com/IAM/latest/UserGuide/root-user-best-practices.html
