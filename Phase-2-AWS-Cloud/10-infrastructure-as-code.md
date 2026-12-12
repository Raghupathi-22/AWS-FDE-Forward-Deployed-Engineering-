# Module 2.10 — Infrastructure as Code (CloudFormation, AWS CDK, Terraform)

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 18 hours

## Why this matters for an FDE

As an FDE you build a solution in your sandbox, then you must recreate it **exactly** in the customer's dev, staging and production accounts — often in a different region, with different VPCs, under their security rules. Then you **hand it over** to the customer's team, who must run and change it after you leave. Clicking in the console cannot do this. Infrastructure as Code (IaC) makes your work repeatable, reviewable, testable and transferable. Customers will ask "Do you support Terraform? We are a Terraform shop." — you must be comfortable in **AWS CDK (Python)**, **CloudFormation** and **Terraform**, and know which to pick.

## Learning objectives

- [ ] Explain why IaC matters (repeatability, review, drift, disaster recovery)
- [ ] Read and write a CloudFormation template; use change sets and drift detection
- [ ] Build AWS CDK apps in Python with L1, L2 and L3 constructs
- [ ] Use stacks, environments, context, cross-stack references, and `cdk bootstrap`
- [ ] Run `cdk synth`, `cdk diff`, `cdk deploy`, and understand what happens behind them
- [ ] Unit-test CDK code with `aws_cdk.assertions` and enforce rules with cdk-nag/Aspects
- [ ] Write Terraform with providers, variables, outputs, modules, and remote state on S3
- [ ] Compare CDK vs Terraform vs SAM and choose based on customer context
- [ ] Structure an IaC repository for clean customer handover

---

## Part 1 — Basics

### 1.1 What is IaC? (analogy)

Building infrastructure by clicking in the console is like cooking without a recipe: it works once, but nobody can repeat it, and you forget what you changed. IaC is the **written recipe**: a text file in Git that describes the infrastructure. A tool reads it and creates exactly that.

| Without IaC ("ClickOps") | With IaC |
|---|---|
| "Who opened port 22?" — nobody knows | Every change is a Git commit with a reviewer |
| Prod differs from staging ("works in staging!") | Same code, different parameters |
| Recreating after a disaster takes days | `deploy` in a new region in minutes/hours |
| Handover = 40-page screenshot document | Handover = repository + README |

**Declarative vs imperative**: IaC tools are mostly **declarative** — you say *what* you want ("a bucket with versioning"), the tool works out *how* (create, update, or nothing). A Bash script with `aws s3api create-bucket` is imperative and breaks when run twice.

### 1.2 The tool landscape

```
           You write                         Engine that talks to AWS
 ┌──────────────────────────┐
 │ CloudFormation YAML/JSON │──────────────►  CloudFormation service
 │ SAM template (YAML)      │──(transform)─►  CloudFormation service
 │ AWS CDK (Python/TS/...)  │──(cdk synth)─►  CloudFormation template ─► CloudFormation
 │ Terraform HCL            │──────────────►  Terraform CLI + AWS provider ─► AWS APIs
 └──────────────────────────┘                (state stored in S3 by you)
```

### 1.3 CloudFormation template anatomy

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Description: Docs bucket and processing queue

Parameters:
  Env:
    Type: String
    AllowedValues: [dev, stage, prod]

Conditions:
  IsProd: !Equals [!Ref Env, prod]

Resources:
  DocsBucket:
    Type: AWS::S3::Bucket
    DeletionPolicy: Retain          # keep data if stack is deleted
    UpdateReplacePolicy: Retain
    Properties:
      BucketName: !Sub "acme-docs-${Env}-${AWS::AccountId}"
      VersioningConfiguration:
        Status: !If [IsProd, Enabled, Suspended]
      BucketEncryption:
        ServerSideEncryptionConfiguration:
          - ServerSideEncryptionByDefault: {SSEAlgorithm: aws:kms}
      PublicAccessBlockConfiguration:
        BlockPublicAcls: true
        BlockPublicPolicy: true
        IgnorePublicAcls: true
        RestrictPublicBuckets: true

  JobsQueue:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 360
      SqsManagedSseEnabled: true

Outputs:
  BucketName:
    Value: !Ref DocsBucket
    Export:
      Name: !Sub "${AWS::StackName}-BucketName"
  QueueUrl:
    Value: !Ref JobsQueue
```

Sections: `Parameters` (inputs), `Mappings` (lookup tables), `Conditions`, `Resources` (the only required one), `Outputs`. Intrinsic functions: `!Ref`, `!GetAtt`, `!Sub`, `!If`, `!Join`, `!ImportValue`, `!Select`, `!GetAZs`.

```bash
aws cloudformation deploy --template-file docs.yaml --stack-name docs-dev \
  --parameter-overrides Env=dev
aws cloudformation describe-stacks --stack-name docs-dev --query 'Stacks[0].Outputs'
```

Key CloudFormation behaviours:
- **Stack** = unit of deployment. If any resource fails, the stack **rolls back** automatically.
- **Change sets** = preview of what will change before you apply (`aws cloudformation deploy` creates and executes one; use `--no-execute-changeset` to only preview).
- **Replacement**: some property changes (e.g. bucket name, DynamoDB key schema) **replace** the resource → new resource, old one deleted → data loss unless you have `Retain`.
- **Drift detection**: find resources changed manually outside CloudFormation.

```bash
aws cloudformation detect-stack-drift --stack-name docs-dev
aws cloudformation describe-stack-resource-drifts --stack-name docs-dev \
  --stack-resource-drift-status-filters MODIFIED DELETED
```

### 1.4 AWS CDK in one picture

CDK lets you write infrastructure in a real programming language (Python here). It **synthesises** to CloudFormation.

```
 app.py (App)
   └── Stack "DocsStack-dev"           → one CloudFormation stack
         ├── Construct "Storage"        → your own grouping
         │     ├── s3.Bucket "Docs"     → L2 construct → AWS::S3::Bucket + BucketPolicy
         │     └── kms.Key "DocsKey"
         └── Construct "Processing"
               ├── sqs.Queue "Jobs"
               └── lambda.Function "Worker" → Function + Role + Policy + LogGroup ...
```

Setup:

```bash
npm install -g aws-cdk           # CLI is a Node.js tool
cdk --version
mkdir docs-infra && cd docs-infra
cdk init app --language python
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cdk bootstrap aws://123456789012/ap-south-1        # once per account+region
```

`cdk bootstrap` creates a `CDKToolkit` stack: an S3 bucket and ECR repo for assets (Lambda zips, Docker images) and IAM roles the CDK CLI assumes to deploy. In customer accounts, bootstrapping often needs approval from their cloud team — ask early. You can use `--trust <tooling-account>` for cross-account pipelines and `--cloudformation-execution-policies` to restrict what CDK deployments can do.

### 1.5 Your first CDK stack

```python
# docs_infra/docs_stack.py
from aws_cdk import Duration, RemovalPolicy, Stack, CfnOutput
from aws_cdk import aws_s3 as s3, aws_sqs as sqs
from constructs import Construct


class DocsStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, *, env_name: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        is_prod = env_name == "prod"

        bucket = s3.Bucket(
            self, "Docs",
            encryption=s3.BucketEncryption.KMS_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            versioned=is_prod,
            removal_policy=RemovalPolicy.RETAIN if is_prod else RemovalPolicy.DESTROY,
            auto_delete_objects=not is_prod,
            lifecycle_rules=[s3.LifecycleRule(
                transitions=[s3.Transition(storage_class=s3.StorageClass.INTELLIGENT_TIERING,
                                           transition_after=Duration.days(30))])],
        )

        queue = sqs.Queue(self, "Jobs", visibility_timeout=Duration.minutes(6), enforce_ssl=True)

        CfnOutput(self, "BucketName", value=bucket.bucket_name)
        CfnOutput(self, "QueueUrl", value=queue.queue_url)
```

```python
# app.py
import aws_cdk as cdk
from docs_infra.docs_stack import DocsStack

app = cdk.App()
DocsStack(app, "DocsStack-dev", env_name="dev",
          env=cdk.Environment(account="123456789012", region="ap-south-1"))
cdk.Tags.of(app).add("project", "docs-ai")
cdk.Tags.of(app).add("owner", "fde-team")
app.synth()
```

```bash
cdk synth                 # writes CloudFormation to cdk.out/ — read it!
cdk diff DocsStack-dev    # what will change (like terraform plan)
cdk deploy DocsStack-dev  # asks approval for IAM/security group changes
cdk destroy DocsStack-dev
```

> Notice: about 12 lines of Python produced a bucket, bucket policy (enforce SSL), a custom resource for auto-delete, and the queue. That is the power — and the danger — of L2 constructs. Always look at `cdk synth` output.

---

## Part 2 — Intermediate

### 2.1 Construct levels L1, L2, L3

| Level | Name | Example | What you get |
|---|---|---|---|
| **L1** | Cfn resources | `s3.CfnBucket` | 1:1 with CloudFormation. Every property, no defaults, no helpers. Auto-generated, so new AWS features appear here first. |
| **L2** | Curated constructs | `s3.Bucket` | Sensible secure defaults, helper methods (`bucket.grant_read(role)`, `queue.metric_...()`), creates related resources. |
| **L3** | Patterns | `ecs_patterns.ApplicationLoadBalancedFargateService` | Whole architectures (ALB + service + task def + roles + SGs). |

```python
# L1 — verbose, every detail explicit
s3.CfnBucket(self, "RawL1",
    bucket_encryption=s3.CfnBucket.BucketEncryptionProperty(
        server_side_encryption_configuration=[
            s3.CfnBucket.ServerSideEncryptionRuleProperty(
                server_side_encryption_by_default=s3.CfnBucket.ServerSideEncryptionByDefaultProperty(
                    sse_algorithm="aws:kms"))]))

# L2 — intent-based
bucket = s3.Bucket(self, "RawL2", encryption=s3.BucketEncryption.KMS_MANAGED)
bucket.grant_read(worker_fn)            # writes the IAM policy for you
```

**Escape hatches** — when an L2 does not expose a property you need:

```python
cfn_bucket: s3.CfnBucket = bucket.node.default_child
cfn_bucket.add_property_override("ObjectLockEnabled", True)
cfn_bucket.add_override("Metadata.Owner", "data-team")
```

### 2.2 Writing your own construct (reusable building block)

This is how you create a company-standard "secure processing queue" that every team reuses:

```python
# constructs_lib/processing_queue.py
from aws_cdk import Duration, aws_cloudwatch as cw, aws_sqs as sqs
from aws_cdk import aws_cloudwatch_actions as cw_actions, aws_sns as sns
from constructs import Construct


class ProcessingQueue(Construct):
    """SQS queue + DLQ + alarms with company defaults."""

    def __init__(self, scope: Construct, construct_id: str, *,
                 consumer_timeout: Duration, alarm_topic: sns.ITopic,
                 max_receive_count: int = 5) -> None:
        super().__init__(scope, construct_id)

        self.dlq = sqs.Queue(self, "Dlq", retention_period=Duration.days(14),
                             encryption=sqs.QueueEncryption.SQS_MANAGED, enforce_ssl=True)
        self.queue = sqs.Queue(
            self, "Queue",
            visibility_timeout=Duration.seconds(consumer_timeout.to_seconds() * 6),
            receive_message_wait_time=Duration.seconds(20),
            encryption=sqs.QueueEncryption.SQS_MANAGED, enforce_ssl=True,
            dead_letter_queue=sqs.DeadLetterQueue(queue=self.dlq, max_receive_count=max_receive_count),
        )

        alarm = cw.Alarm(
            self, "DlqAlarm",
            metric=self.dlq.metric_approximate_number_of_messages_visible(period=Duration.minutes(1)),
            threshold=0, evaluation_periods=1,
            comparison_operator=cw.ComparisonOperator.GREATER_THAN_THRESHOLD,
            treat_missing_data=cw.TreatMissingData.NOT_BREACHING,
        )
        alarm.add_alarm_action(cw_actions.SnsAction(alarm_topic))
```

Usage: `jobs = ProcessingQueue(self, "Jobs", consumer_timeout=Duration.minutes(1), alarm_topic=topic)`.

Good construct design:
- Accept **interfaces** (`sns.ITopic`, `iam.IRole`) so callers can pass imported or new resources.
- Expose useful attributes (`self.queue`, `self.dlq`).
- Secure by default, configurable where needed.
- Don't create stacks inside constructs.

### 2.3 Stacks, environments, and multi-account

```python
# app.py
import aws_cdk as cdk
from infra.network_stack import NetworkStack
from infra.app_stack import AppStack

app = cdk.App()
config = {
    "dev":   {"account": "111111111111", "region": "ap-south-1", "min_tasks": 1},
    "stage": {"account": "222222222222", "region": "ap-south-1", "min_tasks": 2},
    "prod":  {"account": "333333333333", "region": "ap-south-1", "min_tasks": 3},
}
for name, c in config.items():
    env = cdk.Environment(account=c["account"], region=c["region"])
    net = NetworkStack(app, f"Network-{name}", env=env)
    AppStack(app, f"App-{name}", env=env, vpc=net.vpc, min_tasks=c["min_tasks"],
             termination_protection=(name == "prod"))
app.synth()
```

- Passing `net.vpc` into `AppStack` creates a **cross-stack reference** (CloudFormation Export/ImportValue) automatically. Caution: you can't delete or change an exported value while another stack imports it ("deadly embrace"). For loosely-coupled stacks, prefer **SSM parameters** (`ssm.StringParameter.value_for_string_parameter`) or lookups.
- **Environment-agnostic** stacks (no `env`) can't use lookups like `ec2.Vpc.from_lookup`. For customer work, prefer explicit `env`.
- Lookups (`Vpc.from_lookup`) are cached in `cdk.context.json` — **commit this file** so synth is deterministic.

Context and CLI:

```bash
cdk deploy App-dev -c imageTag=3f9c2ab        # read via self.node.try_get_context("imageTag")
cdk deploy "App-*" --require-approval never   # in CI only, after diff review
cdk deploy App-dev --hotswap                  # dev only: fast Lambda/ECS code updates (bypasses CFN, causes drift)
cdk watch App-dev                             # dev only: auto-hotswap on file save
```

### 2.4 What `cdk deploy` does

```
 cdk deploy
   1. Runs your Python (app.py) → construct tree
   2. Synthesises CloudFormation templates + assets into cdk.out/
   3. Builds & uploads assets (zip to bootstrap S3, docker image to bootstrap ECR)
   4. Assumes bootstrap deploy role in target account
   5. Creates a CloudFormation change set and executes it
   6. Streams events; on failure CloudFormation rolls back
```

### 2.5 Testing CDK code

Unit tests with `aws_cdk.assertions` — fast, no AWS account needed:

```python
# tests/unit/test_docs_stack.py
import aws_cdk as cdk
from aws_cdk.assertions import Template, Match, Capture
from docs_infra.docs_stack import DocsStack


def make_template(env_name: str) -> Template:
    app = cdk.App()
    stack = DocsStack(app, "Test", env_name=env_name,
                      env=cdk.Environment(account="111111111111", region="ap-south-1"))
    return Template.from_stack(stack)


def test_bucket_is_encrypted_and_private():
    t = make_template("dev")
    t.has_resource_properties("AWS::S3::Bucket", {
        "BucketEncryption": Match.object_like({
            "ServerSideEncryptionConfiguration": Match.array_with([
                Match.object_like({"ServerSideEncryptionByDefault": {"SSEAlgorithm": "aws:kms"}})
            ])
        }),
        "PublicAccessBlockConfiguration": {
            "BlockPublicAcls": True, "BlockPublicPolicy": True,
            "IgnorePublicAcls": True, "RestrictPublicBuckets": True,
        },
    })


def test_prod_bucket_is_retained_and_versioned():
    t = make_template("prod")
    t.has_resource("AWS::S3::Bucket", {
        "DeletionPolicy": "Retain",
        "Properties": Match.object_like({"VersioningConfiguration": {"Status": "Enabled"}}),
    })


def test_queue_visibility_timeout():
    t = make_template("dev")
    t.resource_count_is("AWS::SQS::Queue", 1)
    timeout = Capture()
    t.has_resource_properties("AWS::SQS::Queue", {"VisibilityTimeout": timeout})
    assert timeout.as_number() == 360
```

```bash
pip install pytest
pytest -q
```

Other testing layers:

| Layer | Tool | Catches |
|---|---|---|
| Fine-grained assertions | `aws_cdk.assertions` | Wrong properties, missing encryption |
| Snapshot tests | Compare `template.to_json()` to stored JSON | Unexpected changes after CDK upgrades/refactors |
| Policy-as-code | **cdk-nag** (AwsSolutions, HIPAA, NIST packs), CloudFormation Guard, Checkov | Security/compliance violations |
| Integration tests | `@aws-cdk/integ-tests-alpha`, or deploy to an ephemeral account and run pytest | Things that only fail in real AWS |

cdk-nag with Aspects:

```python
from aws_cdk import Aspects
from cdk_nag import AwsSolutionsChecks, NagSuppressions

Aspects.of(app).add(AwsSolutionsChecks(verbose=True))

NagSuppressions.add_stack_suppressions(stack, [
    {"id": "AwsSolutions-S1", "reason": "Access logs handled by centralized CloudTrail data events"},
])
```

Write your own Aspect (e.g. enforce that every Lambda has a log retention or every bucket has a tag):

```python
import jsii
from aws_cdk import IAspect, Annotations, aws_s3 as s3

@jsii.implements(IAspect)
class BucketVersioningChecker:
    def visit(self, node) -> None:
        if isinstance(node, s3.CfnBucket):
            cfg = node.versioning_configuration
            if cfg is None or getattr(cfg, "status", None) != "Enabled":
                Annotations.of(node).add_warning("Bucket versioning is not enabled")
```

### 2.6 Terraform basics

Terraform (by HashiCorp, BSL license; OpenTofu is the open-source fork) uses HCL and talks directly to AWS APIs through the **AWS provider**. It keeps a **state file** that maps your code to real resource IDs.

```hcl
# versions.tf
terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
  backend "s3" {
    bucket       = "acme-tfstate-123456789012"
    key          = "docs-ai/dev/terraform.tfstate"
    region       = "ap-south-1"
    encrypt      = true
    use_lockfile = true    # S3 native state locking (Terraform 1.10+); DynamoDB locking is deprecated
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { project = "docs-ai", env = var.env, managed_by = "terraform" }
  }
}
```

```hcl
# variables.tf
variable "region" {
  type    = string
  default = "ap-south-1"
}

variable "env" {
  type = string
  validation {
    condition     = contains(["dev", "stage", "prod"], var.env)
    error_message = "env must be dev, stage or prod."
  }
}
```

```hcl
# main.tf
data "aws_caller_identity" "current" {}

resource "aws_s3_bucket" "docs" {
  bucket = "acme-docs-${var.env}-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket_public_access_block" "docs" {
  bucket                  = aws_s3_bucket.docs.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "docs" {
  bucket = aws_s3_bucket.docs.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "aws:kms" }
  }
}

resource "aws_sqs_queue" "dlq" {
  name                      = "doc-jobs-dlq-${var.env}"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
}

resource "aws_sqs_queue" "jobs" {
  name                       = "doc-jobs-${var.env}"
  visibility_timeout_seconds = 360
  receive_wait_time_seconds  = 20
  sqs_managed_sse_enabled    = true
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = 5
  })
}

# outputs.tf
output "bucket_name" { value = aws_s3_bucket.docs.bucket }
output "queue_url"   { value = aws_sqs_queue.jobs.url }
```

Workflow:

```bash
terraform init                         # download providers, configure backend
terraform fmt -recursive && terraform validate
terraform plan -var env=dev -out tf.plan   # preview (always read it!)
terraform apply tf.plan
terraform output queue_url
terraform destroy -var env=dev
```

> ⚠️ The state file contains **secrets and resource details in plain text**. Store it in an encrypted, versioned, access-restricted S3 bucket. Never commit `terraform.tfstate` to Git.

### 2.7 Terraform modules

```
modules/
  processing_queue/
    main.tf  variables.tf  outputs.tf
envs/
  dev/   main.tf  backend.tf  terraform.tfvars
  prod/  main.tf  backend.tf  terraform.tfvars
```

```hcl
# envs/dev/main.tf
module "jobs" {
  source             = "../../modules/processing_queue"
  name               = "doc-jobs-dev"
  consumer_timeout_s = 60
  alarm_topic_arn    = aws_sns_topic.alerts.arn
}

module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"   # public registry module
  version = "~> 6.0"
  name    = "docs-dev"
  cidr    = "10.10.0.0/16"
  azs             = ["ap-south-1a", "ap-south-1b"]
  private_subnets = ["10.10.0.0/20", "10.10.16.0/20"]
  public_subnets  = ["10.10.128.0/24", "10.10.129.0/24"]
  enable_nat_gateway = true
  single_nat_gateway = true
}
```

Always **pin module and provider versions**. Separate directories per environment (as above) are clearer for customers than Terraform **workspaces**, which share code and backend config and make it easy to apply to the wrong environment.

---

## Part 3 — Advanced / Production

### 3.1 Refactoring without destroying resources

The scariest IaC moment: you rename something and the tool wants to **delete and recreate** your production database.

**CDK**: a resource's CloudFormation logical ID comes from its construct path. Moving a construct into another construct changes the ID → replacement. Options:
- Keep the old ID: `cfn = construct.node.default_child; cfn.override_logical_id("DocsBucketABC123")`.
- Use `cdk refactor` (newer CDK feature built on CloudFormation stack refactoring) to move resources between logical IDs/stacks — check current docs, it is evolving.
- Always run `cdk diff` and look for `[-]`/`[+]` pairs or "replace" markers.

**Terraform**: use `moved` blocks and `import` blocks:

```hcl
moved {
  from = aws_sqs_queue.jobs
  to   = module.jobs.aws_sqs_queue.this
}

import {
  to = aws_s3_bucket.legacy
  id = "customer-legacy-bucket"        # adopt a bucket created by ClickOps
}
```

**CloudFormation**: resource import (`aws cloudformation create-change-set --change-set-type IMPORT`) and the IaC generator (scan existing resources and generate a template) help adopt ClickOps resources.

### 3.2 Protecting stateful resources

- `RemovalPolicy.RETAIN` / `DeletionPolicy: Retain` on databases, buckets, KMS keys, Cognito user pools.
- **Termination protection** on prod stacks.
- **Stack policies** to forbid replacing specific resources.
- Separate **stateful** stacks (data, network) from **stateless** stacks (compute) — redeploy compute freely.
- Terraform: `lifecycle { prevent_destroy = true }`.
- Turn on deletion protection at the service level too (RDS `deletion_protection`, DynamoDB `deletion_protection_enabled`).

### 3.3 CDK vs Terraform vs SAM vs CloudFormation

| Factor | CloudFormation | AWS CDK | Terraform | AWS SAM |
|---|---|---|---|---|
| Language | YAML/JSON | Python, TS, Java, C#, Go | HCL | YAML (CFN superset) |
| State | Managed by AWS | Managed by AWS (CFN) | Your state file (S3) | Managed by AWS (CFN) |
| Multi-cloud / SaaS | AWS (+ registry extensions) | AWS (via CFN) | Yes — 3,000+ providers (Datadog, GitHub, Snowflake...) | AWS only |
| Abstraction | Low | High (L2/L3, loops, classes) | Medium (modules) | Medium (serverless shortcuts) |
| Preview | Change sets | `cdk diff` | `terraform plan` (very detailed) | `sam deploy` change sets |
| Rollback on failure | Automatic | Automatic | No automatic rollback (partial apply) | Automatic |
| Testing | cfn-lint, Guard | Python unit tests, cdk-nag | `terraform test`, Checkov, tflint | Same as CFN + `sam local` |
| Local dev | — | `cdk watch` | — | `sam local invoke`, `sam local start-api` |
| Best for | Simple, customer mandates CFN, Service Catalog | Developer teams, complex AWS apps, reusable patterns | Platform teams, multi-cloud, existing TF estate | Pure serverless apps (Lambda, API GW) |

How an FDE decides:
1. **What does the customer already use?** This wins 80% of the time — they must own it after you leave.
2. Team skills: developers in Python → CDK is natural; ops/platform team → Terraform common.
3. Non-AWS resources involved (GitHub repos, Datadog monitors)? → Terraform (or CDK + separate tool).
4. Purely serverless small app → SAM is fine; CDK also works well.
5. Note: you can mix CDK + SAM CLI (`sam local invoke` against `cdk synth` output) for local Lambda testing.

### 3.4 Structuring IaC for customer handover

```
docs-ai-platform/
├── README.md                  # what this is, architecture diagram, how to deploy, owners
├── docs/
│   ├── architecture.md        # decisions (ADRs), diagrams
│   ├── runbook.md             # deploy, rollback, rotate secrets, DLQ redrive
│   └── cost.md                # expected monthly cost per env, main drivers
├── infra/                     # CDK app
│   ├── app.py
│   ├── config/
│   │   ├── dev.yaml           # account, region, sizes, feature flags
│   │   ├── stage.yaml
│   │   └── prod.yaml
│   ├── stacks/
│   │   ├── network_stack.py   # stateful, rarely changes
│   │   ├── data_stack.py      # stateful: buckets, tables, OpenSearch (RETAIN)
│   │   ├── app_stack.py       # stateless: ECS, Lambda, Step Functions
│   │   └── monitoring_stack.py
│   ├── constructs/            # reusable building blocks
│   └── tests/
│       ├── unit/
│       └── snapshot/
├── services/                  # application code (api/, workers/)
├── .github/workflows/         # CI: lint, test, synth, cdk-nag, diff, deploy
├── cdk.json
├── cdk.context.json           # committed
└── requirements.txt / requirements-dev.txt   # pinned versions
```

Handover checklist:
- [ ] No hard-coded account IDs/ARNs in stacks — all in config files.
- [ ] Every resource tagged (`project`, `env`, `owner`, `cost-center`, `data-classification`).
- [ ] Pinned CDK/Terraform/provider versions; documented upgrade process.
- [ ] CI pipeline deploys; no one deploys from laptops to prod.
- [ ] Customer engineers did at least one deployment and one rollback themselves (pairing session).
- [ ] Naming: let CloudFormation generate physical names where possible (avoids replacement conflicts); use explicit names only where humans need them.
- [ ] Bootstrap and IAM deploy roles documented, least-privilege.
- [ ] Removal policies reviewed with the customer for every stateful resource.

### 3.5 Advanced CDK features worth knowing

- **CDK Pipelines** (`aws_cdk.pipelines`) — self-mutating CodePipeline that deploys stages/waves across accounts.
- **Stages** (`cdk.Stage`) — group stacks into a deployable unit (dev/stage/prod).
- **Custom resources** (`custom_resources.AwsCustomResource`, Provider framework) — call any AWS API during deployment (e.g. enable a Bedrock setting, seed data). Use sparingly; they add failure modes.
- **`Fn`/tokens** — values like `bucket.bucket_name` are *tokens* resolved at deploy time; you can't use them in Python `if` statements at synth time.
- **Feature flags** in `cdk.json` change default behaviour — don't delete them blindly when upgrading.
- **Construct Hub** (constructs.dev) — community and AWS construct libraries (e.g. `cdk-nag`, Generative AI CDK Constructs for Bedrock Agents/Knowledge Bases).

### 3.6 Drift, ClickOps and break-glass

Customers *will* change things in the console during incidents. Strategy:
- Run **drift detection** on a schedule (CloudFormation) or `terraform plan -detailed-exitcode` nightly in CI (exit code 2 = drift).
- Use **SCPs** or permission boundaries so only the pipeline role can modify tagged IaC-managed resources in prod.
- Break-glass role for emergencies → afterwards, port the fix back into code within 24 h.

### 3.7 Cost & safety notes

- IaC itself is free (CloudFormation for AWS resources is free; Terraform CLI is free). HCP Terraform / Terraform Enterprise is paid.
- The risk is **creating expensive things by accident** in loops (`for i in range(10)` NAT gateways!). Add `cdk diff` review + cost checks (e.g. Infracost for Terraform) in PRs.
- `cdk destroy` / `terraform destroy` does not delete retained resources (buckets, log groups with RETAIN) — clean them manually after labs.

---

## Real-world FDE scenario

**Customer**: A hospital chain in India ("CarePlus") wants a GenAI discharge-summary assistant. Their platform team manages 40 AWS accounts with **Terraform** and AWS Control Tower. Their app developers know Python but not Terraform.

**Tension**: You prototyped everything in CDK (Bedrock Knowledge Base, Lambda, Step Functions, API Gateway). The platform team says, "Everything must be in Terraform for our audit trail."

**Options you presented**:

| Option | Pros | Cons |
|---|---|---|
| A. Rewrite all in Terraform | One tool, platform team owns it | 2-3 weeks extra; Bedrock/Step Functions L2 conveniences lost |
| B. Split: Terraform for foundation (VPC, KMS, IAM boundaries, accounts), CDK for app layer deployed via their pipeline | Each team uses its strength; app devs (Python) own app infra | Two tools; need contract between them (SSM parameters) |
| C. CDK for Terraform (CDKTF) | Python + Terraform state | Note: HashiCorp deprecated CDKTF (archived Dec 2025) — not a safe long-term choice |

**Decision**: Option B. Terraform creates the VPC, subnets, KMS keys, and writes their IDs into SSM Parameter Store (`/platform/network/vpc-id`). The CDK app reads them with `ssm.StringParameter.value_from_lookup` / `value_for_string_parameter`. cdk-nag with the **HIPAA Security** rules pack runs in CI; findings are suppressed only with written reasons. The CDK bootstrap was customised with a permissions boundary provided by the platform team, so CDK deployments can't create IAM roles that escape the boundary.

**Lesson**: Tool choice is about **ownership after handover**, not personal preference.

---

## Common mistakes & how to avoid them

| Mistake | Consequence | Prevention |
|---|---|---|
| Changing construct IDs / moving constructs carelessly | Resource replacement, data loss | Read `cdk diff`; `override_logical_id`; `moved` blocks in TF |
| No `RETAIN` on stateful resources | `destroy` deletes prod data | Retain + termination protection + deletion protection |
| Hard-coding account IDs/regions | Can't deploy to customer accounts | Config files per env; `env` parameters |
| Not committing `cdk.context.json` | Different synth results on CI vs laptop | Commit it; refresh deliberately (`cdk context --clear`) |
| Local Terraform state | Lost state, team conflicts | S3 backend with `use_lockfile`, versioning, encryption |
| Using `--hotswap` in prod | Drift between CFN and reality | Only dev |
| Huge single stack | Slow deploys, 500-resource limit, blast radius | Split by lifecycle (network/data/app/monitoring) |
| Cross-stack exports between frequently changing stacks | "Export in use" deadlock | SSM parameters or merge stacks |
| Unpinned provider/CDK versions | Surprise breaking changes | Pin versions; upgrade intentionally |
| Manual console fixes not backported | Next deploy reverts fix → repeat incident | Drift detection; backport policy |
| Secrets in templates/tfvars | Secrets in Git/state | Secrets Manager; generate secrets in-service; restrict state access |

## Best practices / strategies

1. **Read the synthesised output** (`cdk synth`, `terraform plan`) for every change — it's your code review of the real infrastructure.
2. **Small, frequent deployments** beat big-bang changes.
3. **Separate stacks by lifecycle and blast radius**, not by service type.
4. **Make environments config-driven** — the same code deploys dev/stage/prod.
5. **Policy as code in CI**: cdk-nag / Checkov / cfn-guard; fail the build on HIGH findings.
6. **Tag everything** via `Tags.of(app)` / `default_tags`.
7. **Use L2/L3 constructs**, but drop to L1 or escape hatches confidently when needed.
8. **Write your own constructs/modules** for repeated patterns; publish internally.
9. **Least-privilege deploy roles**; pipelines deploy prod, humans don't.
10. **Document decisions** (ADRs) — future maintainers need the *why*.
11. **Plan upgrades**: CDK minor versions monthly, Terraform provider majors with a test environment first.
12. **Practice disaster recovery**: deploy the whole thing into an empty account once before go-live.

---

## Hands-on labs

> ⚠️ All labs use cheap resources (S3, SQS, Lambda). Expected cost: < $0.50. Always destroy.

### Lab 1 (Easy) — CloudFormation with change sets and drift

**Tasks**: Deploy the template from 1.3 as `docs-dev`. Manually change the queue's visibility timeout in the console. Run drift detection. Then update the template (add `MessageRetentionPeriod: 1209600`) and preview with a change set before executing.

**Acceptance criteria**: Drift shows `MODIFIED` for the queue; the change set shows `Modify` (not `Replace`) for the queue.

**Cleanup**: `aws cloudformation delete-stack --stack-name docs-dev`, then delete the retained bucket manually.

<details><summary>Solution</summary>

```bash
aws cloudformation deploy --template-file docs.yaml --stack-name docs-dev --parameter-overrides Env=dev
QURL=$(aws cloudformation describe-stacks --stack-name docs-dev --query "Stacks[0].Outputs[?OutputKey=='QueueUrl'].OutputValue" --output text)
aws sqs set-queue-attributes --queue-url $QURL --attributes VisibilityTimeout=30

DRIFT_ID=$(aws cloudformation detect-stack-drift --stack-name docs-dev --query StackDriftDetectionId --output text)
aws cloudformation describe-stack-drift-detection-status --stack-drift-detection-id $DRIFT_ID
aws cloudformation describe-stack-resource-drifts --stack-name docs-dev

# edit template, then preview only
aws cloudformation deploy --template-file docs.yaml --stack-name docs-dev \
  --parameter-overrides Env=dev --no-execute-changeset
aws cloudformation list-change-sets --stack-name docs-dev
aws cloudformation describe-change-set --stack-name docs-dev --change-set-name <name> \
  --query 'Changes[].ResourceChange.{id:LogicalResourceId,action:Action,replace:Replacement}'
aws cloudformation execute-change-set --stack-name docs-dev --change-set-name <name>
```

Note: CloudFormation compares the **new template with the old template**, not with the real resource. Because the template's `VisibilityTimeout` (360) did not change, CloudFormation does not plan any change for it — you cannot rely on a normal deploy to fix drift. Fix drift deliberately (revert the manual change, or change the template value and back), then re-run drift detection to confirm `IN_SYNC`.

Cleanup: delete stack, then `aws s3 rb s3://acme-docs-dev-<account> --force`.
</details>

### Lab 2 (Easy–Medium) — CDK app with L1, L2, L3 and tests

**Tasks**: Create `DocsStack` (1.5). Add one L1 resource (`sqs.CfnQueue`) and compare its synth output to the L2 queue. Write the 3 unit tests from 2.5 and make them pass. Add a snapshot test.

**Acceptance criteria**: `pytest` passes; you can explain every resource in `cdk.out/DocsStack-dev.template.json`.

**Cleanup**: `cdk destroy` (if deployed).

<details><summary>Solution</summary>

Snapshot test:

```python
import json, pathlib
SNAP = pathlib.Path(__file__).parent / "snapshots" / "docs_dev.json"

def test_snapshot():
    template = make_template("dev").to_json()
    if not SNAP.exists():
        SNAP.parent.mkdir(exist_ok=True)
        SNAP.write_text(json.dumps(template, indent=2, sort_keys=True))
    assert template == json.loads(SNAP.read_text())
```

Asset hashes (Lambda code) change on every code edit, so many teams exclude asset parameters from snapshots or only snapshot specific resources. Update a snapshot intentionally by deleting the file and re-running.
</details>

### Lab 3 (Medium) — Build and publish a reusable construct with cdk-nag

**Tasks**: Implement `ProcessingQueue` (2.2). Use it twice in a stack. Add `AwsSolutionsChecks`; fix or suppress (with reasons) all findings. Write a test that asserts exactly 2 DLQ alarms exist.

**Acceptance criteria**: `cdk synth` produces no unsuppressed cdk-nag errors; test passes.

**Cleanup**: none if not deployed.

<details><summary>Solution</summary>

```python
def test_two_dlq_alarms():
    app = cdk.App()
    stack = cdk.Stack(app, "T")
    topic = sns.Topic(stack, "Alerts")
    ProcessingQueue(stack, "A", consumer_timeout=Duration.seconds(30), alarm_topic=topic)
    ProcessingQueue(stack, "B", consumer_timeout=Duration.seconds(30), alarm_topic=topic)
    t = Template.from_stack(stack)
    t.resource_count_is("AWS::CloudWatch::Alarm", 2)
    t.resource_count_is("AWS::SQS::Queue", 4)
```

Typical cdk-nag findings: `AwsSolutions-SQS3` (DLQ itself has no DLQ — suppress on the DLQ with reason "this is a DLQ"), `AwsSolutions-SNS2`/`SNS3` (SNS encryption and SSL — fix with `master_key` and `enforce_ssl=True` on the topic).

```python
NagSuppressions.add_resource_suppressions(q.dlq, [
    {"id": "AwsSolutions-SQS3", "reason": "This queue is the DLQ."}])
```
</details>

### Lab 4 (Medium–Hard) — Terraform with remote state and a module

**Tasks**: Create an S3 state bucket (versioned, encrypted, public access blocked). Write the Terraform from 2.6 with `use_lockfile = true`. Turn the SQS pair into a module and use `moved` blocks so `terraform plan` shows **no destroy**.

**Acceptance criteria**: State object exists in S3; a `.tflock` file appears during apply; after refactor, `plan` shows `0 to destroy`.

**Cleanup**: `terraform destroy`; empty and delete the state bucket last.

<details><summary>Solution</summary>

```bash
B=acme-tfstate-$ACCOUNT
aws s3api create-bucket --bucket $B --region ap-south-1 --create-bucket-configuration LocationConstraint=ap-south-1
aws s3api put-bucket-versioning --bucket $B --versioning-configuration Status=Enabled
aws s3api put-public-access-block --bucket $B --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
terraform init && terraform apply -var env=dev
```

Module `modules/processing_queue/main.tf` holds `aws_sqs_queue.dlq` and `aws_sqs_queue.this`. In root:

```hcl
module "jobs" {
  source = "./modules/processing_queue"
  name   = "doc-jobs-dev"
}
moved {
  from = aws_sqs_queue.jobs
  to   = module.jobs.aws_sqs_queue.this
}
moved {
  from = aws_sqs_queue.dlq
  to   = module.jobs.aws_sqs_queue.dlq
}
```

`terraform plan` → "2 to move, 0 to add, 0 to change, 0 to destroy" (provided names/attributes are identical).
</details>

### Lab 5 (Hard) — Multi-environment CDK app ready for handover

**Tasks**: Build the repo structure from 3.4 with `network`, `data`, `app` stacks for `dev` and `prod` (prod can target the same account for the lab but must use different names), YAML config per env, RETAIN on prod data, termination protection on prod, tags, cdk-nag, and a README with deploy/rollback steps.

**Acceptance criteria**: `cdk list` shows 6 stacks; `cdk synth` passes nag; unit tests prove prod differences (retain, versioning, min tasks); a colleague can deploy dev using only the README.

**Cleanup**: `cdk destroy --all` (disable termination protection first for prod stacks), delete retained buckets.

<details><summary>Solution</summary>

```python
# app.py
import pathlib, yaml, aws_cdk as cdk
from stacks.network_stack import NetworkStack
from stacks.data_stack import DataStack
from stacks.app_stack import AppStack

app = cdk.App()
for env_name in ["dev", "prod"]:
    cfg = yaml.safe_load(pathlib.Path(f"config/{env_name}.yaml").read_text())
    env = cdk.Environment(account=cfg["account"], region=cfg["region"])
    prot = env_name == "prod"
    net = NetworkStack(app, f"Net-{env_name}", env=env, cfg=cfg, termination_protection=prot)
    data = DataStack(app, f"Data-{env_name}", env=env, cfg=cfg, termination_protection=prot)
    app_stack = AppStack(app, f"App-{env_name}", env=env, cfg=cfg, vpc=net.vpc, bucket=data.bucket)
    for stack in (net, data, app_stack):
        for k, v in cfg.get("tags", {}).items():
            cdk.Tags.of(stack).add(k, v)
cdk.Tags.of(app).add("managed_by", "cdk")
app.synth()
```

Disable termination protection before destroy:
`aws cloudformation update-termination-protection --no-enable-termination-protection --stack-name Data-prod`.
</details>

---

## Interview questions

<details><summary>1. What are L1, L2 and L3 constructs? When do you use L1?</summary>

L1 (`CfnXxx`) map 1:1 to CloudFormation resources, auto-generated, no defaults. L2 are curated, intent-based constructs with secure defaults and helpers like `grant_*` and `metric_*`. L3 are patterns combining many resources. Use L1 (or escape hatches) when an L2 doesn't yet support a new property/service or when you need exact control.
</details>

<details><summary>2. What happens when you run `cdk deploy`?</summary>

CDK runs the app to build the construct tree, synthesises CloudFormation templates and assets into `cdk.out`, publishes assets to the bootstrap bucket/ECR, assumes the bootstrap deployment roles, creates and executes a CloudFormation change set, and streams events. CloudFormation handles ordering and rollback.
</details>

<details><summary>3. How do you avoid accidentally replacing a production database during a refactor?</summary>

Review `cdk diff`/`terraform plan` for replacements; keep logical IDs stable (`override_logical_id`, `moved` blocks, `cdk refactor`); set RETAIN/`prevent_destroy`, deletion protection, termination protection and stack policies; separate stateful stacks; test refactors in a lower environment with the same state.
</details>

<details><summary>4. How does Terraform state work, and how do you store it safely?</summary>

State maps configuration to real resource IDs and stores attributes (possibly secrets). Store it remotely in an S3 backend with encryption, versioning, restricted IAM access, and locking (`use_lockfile = true` in Terraform ≥1.10, replacing DynamoDB locking). One state per environment/component to limit blast radius. Never commit state to Git.
</details>

<details><summary>5. CDK or Terraform for a new customer project?</summary>

First ask what the customer uses and who will own it. If they have a Terraform platform team, use Terraform (maybe CDK for app layer with a clear contract). If it's a developer-led AWS-only team writing Python, CDK gives higher abstractions and testability. Terraform wins for multi-cloud/SaaS resources; SAM for small pure-serverless apps.
</details>

<details><summary>6. How do you test infrastructure code?</summary>

Unit tests with `aws_cdk.assertions` (or `terraform test`), snapshot tests for unintended changes, policy-as-code (cdk-nag, cfn-guard, Checkov) in CI, `cdk diff`/`plan` reviews in PRs, and integration tests by deploying to ephemeral environments and running smoke tests, then destroying.
</details>

<details><summary>7. What is drift and how do you handle it?</summary>

Drift is when real resources differ from IaC definitions (manual console changes). Detect with CloudFormation drift detection or scheduled `terraform plan -detailed-exitcode`. Prevent with SCPs/permissions limiting manual changes in prod; when a manual hotfix is needed, backport to code quickly; reconcile deliberately.
</details>

<details><summary>8. What does `cdk bootstrap` create and why might a customer object?</summary>

A `CDKToolkit` stack with an S3 assets bucket, ECR repo, and IAM roles (deploy, file publishing, image publishing, lookup, CloudFormation execution role — AdministratorAccess by default). Security teams may object to the admin execution role; customise with `--cloudformation-execution-policies`, permission boundaries, or a custom bootstrap template, and `--trust` only the pipeline account.
</details>

## Self-check

1. Which file must you commit to make CDK lookups deterministic?
2. What Terraform feature replaces DynamoDB-based state locking in recent versions?
3. Why are cross-stack exports risky for frequently changing stacks?
4. Name two ways to adopt a resource created manually into IaC.
5. What is the difference between `RemovalPolicy.RETAIN` and termination protection?

<details><summary>Answers</summary>

1. `cdk.context.json`.
2. S3 native locking with `use_lockfile = true`.
3. An export can't be changed or deleted while imported, causing deployment deadlocks.
4. CloudFormation resource import / IaC generator; Terraform `import` blocks (or `terraform import`).
5. RETAIN keeps a specific resource when it's removed from the stack or the stack is deleted; termination protection prevents the whole stack from being deleted.
</details>

## Further reading

- AWS CloudFormation User Guide — https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/Welcome.html
- CloudFormation drift detection — https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-drift.html
- AWS CDK Developer Guide — https://docs.aws.amazon.com/cdk/v2/guide/home.html
- CDK Python API reference — https://docs.aws.amazon.com/cdk/api/v2/python/
- CDK testing — https://docs.aws.amazon.com/cdk/v2/guide/testing.html
- CDK bootstrapping — https://docs.aws.amazon.com/cdk/v2/guide/bootstrapping.html
- CDK best practices — https://docs.aws.amazon.com/cdk/v2/guide/best-practices.html
- AWS SAM Developer Guide — https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/what-is-sam.html
- Terraform AWS provider — https://registry.terraform.io/providers/hashicorp/aws/latest/docs
- Terraform S3 backend — https://developer.hashicorp.com/terraform/language/backend/s3
- Terraform modules — https://developer.hashicorp.com/terraform/language/modules
- Terraform `moved` and `import` blocks — https://developer.hashicorp.com/terraform/language/moved and https://developer.hashicorp.com/terraform/language/import
- AWS Prescriptive Guidance: Terraform on AWS — https://docs.aws.amazon.com/prescriptive-guidance/latest/terraform-aws-provider-best-practices/introduction.html
