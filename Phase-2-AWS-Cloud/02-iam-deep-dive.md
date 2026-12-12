# Module 2.2 — IAM Deep Dive

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 10 hours

## Why this matters for an FDE

IAM is where most customer projects get stuck. The model is ready, the code works in your sandbox, and then in the customer account you see `AccessDeniedException` — because of an SCP, a permission boundary, a KMS key policy or a missing trust policy. Customer security teams will also review every role you create. An FDE who can write tight least-privilege policies, explain policy evaluation, and debug AccessDenied in minutes gains the customer's trust fast and unblocks the whole team.

## Learning objectives

- [ ] Explain principals: root, IAM users, groups, roles, federated identities, service principals
- [ ] Read and write identity, resource and trust policies (Effect, Action, Resource, Condition, Principal)
- [ ] Walk through the full policy evaluation logic, including SCPs, RCPs, boundaries and session policies
- [ ] Apply least privilege using conditions, ABAC tags and IAM Access Analyzer
- [ ] Use STS `AssumeRole` from the CLI and boto3, including `ExternalId` and session tags
- [ ] Set up cross-account access correctly (both sides)
- [ ] Configure IAM Identity Center permission sets
- [ ] Use permission boundaries for safe delegation
- [ ] Debug AccessDenied systematically with CloudTrail and the policy simulator

---

## Part 1 — Basics

### 1.1 Authentication vs authorization

- **Authentication (AuthN)**: *Who are you?* — password + MFA, access keys, SSO, or temporary credentials.
- **Authorization (AuthZ)**: *What are you allowed to do?* — decided by policies on every API call.

Analogy: an office building. Your ID card proves who you are (AuthN). The rules programmed into the card reader decide which floors you can enter (AuthZ). A **role** is like a visitor badge you pick up at reception: temporary, and anyone allowed by reception can wear it.

### 1.2 Principals

| Principal | What it is | Credentials | Use for |
|---|---|---|---|
| Root user | Owner of the account | Email + password + MFA | Almost nothing (see Module 2.1) |
| IAM user | Long-lived identity in one account | Password and/or access keys | Legacy, break-glass, rare third-party tools |
| IAM group | Collection of users | none (not a principal) | Attaching policies to many users |
| IAM role | Identity with no long-term credentials, *assumed* by someone | Temporary STS credentials | Workloads (EC2, Lambda, ECS), cross-account, federation |
| Federated user | Human from Entra ID/Okta/Google via Identity Center or SAML/OIDC | Temporary | All human access (recommended) |
| Service principal | An AWS service, e.g. `lambda.amazonaws.com` | n/a | Appears in trust/resource policies |

**Modern rule**: humans use IAM Identity Center (federation); workloads use roles. IAM users with access keys should be the rare exception.

### 1.3 Policy types

| Type | Attached to | Grants? | Example |
|---|---|---|---|
| Identity-based (managed or inline) | User, group, role | Yes | `AmazonS3ReadOnlyAccess` |
| Resource-based | Resource (S3 bucket, KMS key, SQS, Lambda, Secrets Manager...) | Yes (can grant cross-account) | Bucket policy |
| Trust policy | Role (a special resource policy) | Who can assume the role | `lambda.amazonaws.com` can assume |
| Permission boundary | User or role | No – sets max | Developer roles limited to certain services |
| SCP | Org account/OU | No – sets max for principals | Region restriction |
| RCP | Org account/OU | No – sets max for resources | Only org principals may access S3 |
| Session policy | Passed in `AssumeRole` | No – sets max for the session | Down-scope a session |
| ACLs | S3 (legacy), VPC | Yes (legacy) | Disabled by default on new buckets |

Managed policy types:
- **AWS managed** — maintained by AWS, often too broad (e.g. `AmazonS3FullAccess`). Fine for learning.
- **Customer managed** — you write and version them. Use in production.
- **Inline** — embedded in one identity; deleted with it. Use only for strict 1:1 cases.

### 1.4 Anatomy of a policy

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadClaimsDocs",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::acme-claims-docs",
        "arn:aws:s3:::acme-claims-docs/incoming/*"
      ],
      "Condition": {
        "Bool": {"aws:SecureTransport": "true"}
      }
    }
  ]
}
```

| Element | Meaning | Notes |
|---|---|---|
| `Version` | Policy language version | Always `2012-10-17` (enables `${aws:username}` variables) |
| `Sid` | Statement ID | Optional label; use it for readability |
| `Effect` | `Allow` or `Deny` | |
| `Action` / `NotAction` | API operations, `service:Operation` | Wildcards allowed: `s3:Get*` |
| `Resource` / `NotResource` | ARNs | `s3:ListBucket` acts on the **bucket** ARN; `GetObject` on the **object** ARN |
| `Principal` / `NotPrincipal` | Who (only in resource/trust policies) | |
| `Condition` | When the statement applies | Operators + condition keys |

ARN format: `arn:partition:service:region:account-id:resource`. Examples:
- `arn:aws:iam::111122223333:role/AppRole` (IAM is global → empty Region)
- `arn:aws:s3:::my-bucket/path/*` (S3 bucket ARNs have no Region/account)
- `arn:aws:bedrock:ap-south-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0` (foundation models have no account)

### 1.5 Creating a role for Lambda (first example)

A role has two parts:
1. **Trust policy** — *who* can assume it.
2. **Permission policies** — *what* it can do.

`trust-lambda.json`:
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "lambda.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
```

```bash
aws iam create-role --role-name demo-lambda-role \
  --assume-role-policy-document file://trust-lambda.json
aws iam attach-role-policy --role-name demo-lambda-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

### 1.6 Groups and users (when you must)

```bash
aws iam create-group --group-name readonly-auditors
aws iam attach-group-policy --group-name readonly-auditors \
  --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam create-user --user-name auditor1
aws iam add-user-to-group --user-name auditor1 --group-name readonly-auditors
```

Note: groups cannot be nested and are not principals (you cannot put a group in a bucket policy).

---

## Part 2 — Intermediate

### 2.1 Policy evaluation logic

Default: **everything is denied** (implicit deny). Then:

```
Request arrives (principal, action, resource, context)
        │
        ▼
1. Any explicit Deny in ANY applicable policy? ──yes──► DENY (final)
        │ no
        ▼
2. Organizations SCPs allow it? (member accounts) ──no──► DENY
        │ yes
        ▼
3. Organizations RCPs allow it? (on the resource) ──no──► DENY
        │ yes
        ▼
4. Resource-based policy allows it?  ──yes──► ALLOW*  (same-account, for some principal types)
        │ no
        ▼
5. Identity-based policy allows it? ──no──► DENY (implicit)
        │ yes
        ▼
6. Permission boundary (if set) allows it? ──no──► DENY
        │ yes
        ▼
7. Session policy (if used) allows it? ──no──► DENY
        │ yes
        ▼
      ALLOW
```

Key rules to memorize:
1. **Explicit Deny always wins.**
2. SCPs, RCPs, boundaries and session policies **never grant** — they only limit.
3. **Same account**: identity policy **OR** resource policy allowing is enough (except special cases like KMS keys and IAM role trust policies, which require the resource policy).
4. **Cross-account**: **both** sides must allow — the identity policy in account A **and** the resource policy in account B (or the role trust policy in B).
5. **KMS**: the key policy must allow access (directly or by delegating to IAM with the "enable IAM policies" statement).

*Fine print: when a same-account resource policy names an IAM role ARN directly, permission boundaries/session policies may not limit it in the same way. When in doubt, test with the policy simulator.

### 2.2 Condition keys you will use constantly

| Condition | Example use |
|---|---|
| `aws:SecureTransport` | Deny HTTP (non-TLS) access to S3 |
| `aws:SourceIp` | Allow only from office IPs (not for calls via VPC endpoints) |
| `aws:SourceVpce` / `aws:SourceVpc` | Allow S3 access only via a VPC endpoint |
| `aws:PrincipalOrgID` | Allow any principal in our Organization |
| `aws:ResourceOrgID` | Only access resources in our Org |
| `aws:RequestedRegion` | Region lock |
| `aws:MultiFactorAuthPresent` | Require MFA for sensitive actions |
| `aws:PrincipalTag/...` / `aws:ResourceTag/...` | ABAC |
| `aws:SourceArn` / `aws:SourceAccount` | Prevent confused deputy with service principals |
| `s3:prefix` | Restrict `ListBucket` to a folder |
| `kms:ViaService` | KMS key usable only through a given service |
| `iam:PassedToService` | Restrict which service a role can be passed to |

Operators: `StringEquals`, `StringLike`, `StringNotEquals`, `ArnLike`, `IpAddress`, `Bool`, `NumericLessThan`, `DateGreaterThan`, plus `...IfExists`, and set operators `ForAnyValue:` / `ForAllValues:` for multi-valued keys.

Logic: multiple keys in one `Condition` block = **AND**; multiple values for one key = **OR**.

### 2.3 Least privilege in practice

Example: a GenAI Lambda that reads documents from one S3 prefix, calls one Bedrock model, and writes to one DynamoDB table.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadDocs",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::acme-docs-prod/uploads/*"
    },
    {
      "Sid": "InvokeOneModel",
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
      "Resource": "arn:aws:bedrock:ap-south-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0"
    },
    {
      "Sid": "WriteResults",
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:GetItem"],
      "Resource": "arn:aws:dynamodb:ap-south-1:111122223333:table/summaries"
    }
  ]
}
```

Note: the Bedrock **Converse** API uses the same `bedrock:InvokeModel` / `bedrock:InvokeModelWithResponseStream` permissions. If you use a cross-Region inference profile, you need permission on the **inference profile ARN** *and* the foundation model ARNs in the destination Regions.

How to get to least privilege in real projects:
1. Start with a reasonable scoped policy in dev.
2. Use **IAM Access Analyzer policy generation** — it reads CloudTrail and generates a policy from actual usage.
3. Use **last accessed information** (`aws iam generate-service-last-accessed-details`) to remove unused services.
4. Use **Access Analyzer policy validation** and **custom policy checks** (`check-no-new-access`, `check-access-not-granted`) in CI.

```bash
aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY \
  --policy-document file://lambda-policy.json \
  --query "findings[].{Type:findingType,Issue:issueCode,Msg:findingDetails}"

aws accessanalyzer check-access-not-granted --policy-type IDENTITY_POLICY \
  --policy-document file://lambda-policy.json \
  --access '[{"actions":["s3:DeleteObject","iam:PassRole"]}]'
```

### 2.4 STS and AssumeRole

**AWS STS** (Security Token Service) issues temporary credentials: Access Key ID + Secret + **Session Token**, valid 15 minutes to 12 hours (default 1 hour; max set by role's `MaxSessionDuration`; role chaining is limited to 1 hour).

Main APIs:

| API | Used by |
|---|---|
| `AssumeRole` | Users/roles assuming another role (same or cross-account) |
| `AssumeRoleWithWebIdentity` | OIDC: EKS IRSA, GitHub Actions, Cognito |
| `AssumeRoleWithSAML` | SAML federation |
| `GetSessionToken` | Get MFA-backed temporary creds for an IAM user |
| `GetCallerIdentity` | "Who am I?" — never needs permissions |

CLI:
```bash
aws sts assume-role \
  --role-arn arn:aws:iam::222233334444:role/ReadOnlyAudit \
  --role-session-name ravi-audit \
  --duration-seconds 3600
```

boto3 — assume a role and create a session from it:
```python
import boto3

def assumed_session(role_arn: str, session_name: str, external_id: str | None = None,
                    region: str = "ap-south-1") -> boto3.Session:
    sts = boto3.client("sts")
    params = {"RoleArn": role_arn, "RoleSessionName": session_name, "DurationSeconds": 3600}
    if external_id:
        params["ExternalId"] = external_id
    creds = sts.assume_role(**params)["Credentials"]
    return boto3.Session(
        aws_access_key_id=creds["AccessKeyId"],
        aws_secret_access_key=creds["SecretAccessKey"],
        aws_session_token=creds["SessionToken"],
        region_name=region,
    )

s = assumed_session("arn:aws:iam::222233334444:role/ReadOnlyAudit", "ravi-audit")
print(s.client("sts").get_caller_identity()["Arn"])
# arn:aws:sts::222233334444:assumed-role/ReadOnlyAudit/ravi-audit
```

For long-running processes, prefer the CLI/SDK **profile with `role_arn` + `source_profile`** — the SDK refreshes credentials automatically.

### 2.5 `iam:PassRole` — the most misunderstood permission

When you create a Lambda function, EC2 instance profile or ECS task, you "pass" a role to the service. You need `iam:PassRole` on that role. Unrestricted `iam:PassRole` on `*` lets someone pass an admin role to a Lambda they control → **privilege escalation**.

```json
{
  "Effect": "Allow",
  "Action": "iam:PassRole",
  "Resource": "arn:aws:iam::111122223333:role/app-lambda-*",
  "Condition": {"StringEquals": {"iam:PassedToService": "lambda.amazonaws.com"}}
}
```

### 2.6 Resource-based policies

Example: S3 bucket policy allowing a role from another account to read, only over TLS:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowPartnerRead",
      "Effect": "Allow",
      "Principal": {"AWS": "arn:aws:iam::444455556666:role/PartnerReader"},
      "Action": ["s3:GetObject"],
      "Resource": "arn:aws:s3:::acme-shared-data/exports/*"
    },
    {
      "Sid": "DenyInsecureTransport",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": ["arn:aws:s3:::acme-shared-data", "arn:aws:s3:::acme-shared-data/*"],
      "Condition": {"Bool": {"aws:SecureTransport": "false"}}
    }
  ]
}
```

Services supporting resource policies (common ones): S3, KMS, SQS, SNS, Lambda, Secrets Manager, ECR, API Gateway, EventBridge, OpenSearch, Glacier, Backup vaults, DynamoDB (since 2024).

Confused deputy protection when allowing a **service** principal:

```json
{
  "Effect": "Allow",
  "Principal": {"Service": "sns.amazonaws.com"},
  "Action": "sqs:SendMessage",
  "Resource": "arn:aws:sqs:ap-south-1:111122223333:orders",
  "Condition": {"ArnEquals": {"aws:SourceArn": "arn:aws:sns:ap-south-1:111122223333:order-events"}}
}
```

### 2.7 ABAC (attribute-based access control)

Instead of one policy per project, use tags. A developer tagged `Project=claims` can manage only resources tagged `Project=claims`.

```json
{
  "Effect": "Allow",
  "Action": ["ec2:StartInstances", "ec2:StopInstances", "ec2:RebootInstances"],
  "Resource": "arn:aws:ec2:*:*:instance/*",
  "Condition": {
    "StringEquals": {"aws:ResourceTag/Project": "${aws:PrincipalTag/Project}"}
  }
}
```

Also prevent users from changing the tag that grants access (deny `ec2:CreateTags`/`DeleteTags` on the `Project` key unless it matches). With Identity Center you can pass user attributes from your IdP as session tags.

---

## Part 3 — Advanced / Production

### 3.1 Cross-account access pattern

```
 Account A (FDE tooling, 111111111111)          Account B (Customer prod, 222222222222)
 ┌───────────────────────────────┐              ┌─────────────────────────────────────┐
 │ Role: CICDDeployer            │  sts:Assume  │ Role: DeployRole                     │
 │ Identity policy:              │─────Role────►│ Trust policy: Principal = A's        │
 │  Allow sts:AssumeRole on      │              │   CICDDeployer, Condition ExternalId │
 │  arn:...:222...:role/DeployRole              │ Permissions: CloudFormation, etc.    │
 └───────────────────────────────┘              └─────────────────────────────────────┘
```

Account B trust policy:
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"AWS": "arn:aws:iam::111111111111:role/CICDDeployer"},
    "Action": ["sts:AssumeRole", "sts:TagSession"],
    "Condition": {
      "StringEquals": {"sts:ExternalId": "acme-7f3c9b"}
    }
  }]
}
```

Account A identity policy:
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "sts:AssumeRole",
    "Resource": "arn:aws:iam::222222222222:role/DeployRole"
  }]
}
```

**ExternalId**: protects against the *confused deputy* problem when a **third party** (e.g. a SaaS vendor or consultancy) assumes roles in many customer accounts. The third party generates a unique ID per customer. It is not a secret password, but it prevents customer X from tricking the vendor into accessing customer Y's account.

Trust tip: trust a specific **role ARN**, not the whole account root (`arn:aws:iam::111111111111:root`), unless you intentionally delegate to account A's admins.

### 3.2 IAM Identity Center (successor to AWS SSO)

```
 Corporate IdP (Entra ID / Okta / Google)
        │ SAML 2.0 + SCIM (user/group sync)
        ▼
 IAM Identity Center (in management or delegated admin account)
        │  Permission sets (= templates of IAM policies)
        │  Assignments: Group × Permission set × Account
        ▼
 Creates roles AWSReservedSSO_<PermissionSet>_<hash> in each target account
```

- **Permission set**: AWS managed policies + customer managed policy *names* + inline policy + optional permission boundary + session duration.
- **Assignment**: e.g. group `genai-developers` gets `PowerUserAccess` in `genai-dev`, and `ReadOnlyAccess` in `genai-prod`.
- Users log in at the access portal, or with `aws sso login` (Module 2.1).

```bash
INSTANCE_ARN=$(aws sso-admin list-instances --query "Instances[0].InstanceArn" --output text)
PS_ARN=$(aws sso-admin create-permission-set --instance-arn $INSTANCE_ARN \
  --name GenAIDeveloper --session-duration PT8H \
  --query "PermissionSet.PermissionSetArn" --output text)
aws sso-admin attach-managed-policy-to-permission-set --instance-arn $INSTANCE_ARN \
  --permission-set-arn $PS_ARN --managed-policy-arn arn:aws:iam::aws:policy/PowerUserAccess
aws sso-admin create-account-assignment --instance-arn $INSTANCE_ARN \
  --target-id 111111111111 --target-type AWS_ACCOUNT \
  --permission-set-arn $PS_ARN --principal-type GROUP --principal-id <group-id>
```

Do **not** manually edit `AWSReservedSSO_*` roles — Identity Center will overwrite them.

### 3.3 Permission boundaries — safe delegation

Problem: developers need to create roles for their Lambdas, but must not create an admin role and escalate.

Solution: allow `iam:CreateRole` **only if** a boundary is attached, and the boundary caps what any created role can do.

Boundary policy `DevBoundary`:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowAppServices",
      "Effect": "Allow",
      "Action": ["s3:*", "dynamodb:*", "lambda:*", "logs:*", "bedrock:*", "sqs:*", "xray:*"],
      "Resource": "*"
    },
    {
      "Sid": "DenyBoundaryTampering",
      "Effect": "Deny",
      "Action": ["iam:DeleteRolePermissionsBoundary", "iam:PutRolePermissionsBoundary"],
      "Resource": "*"
    }
  ]
}
```

Developer identity policy (relevant part):
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "CreateRolesOnlyWithBoundary",
      "Effect": "Allow",
      "Action": ["iam:CreateRole", "iam:PutRolePolicy", "iam:AttachRolePolicy"],
      "Resource": "arn:aws:iam::111122223333:role/app-*",
      "Condition": {
        "StringEquals": {"iam:PermissionsBoundary": "arn:aws:iam::111122223333:policy/DevBoundary"}
      }
    },
    {
      "Sid": "PassOnlyAppRoles",
      "Effect": "Allow",
      "Action": "iam:PassRole",
      "Resource": "arn:aws:iam::111122223333:role/app-*"
    },
    {
      "Sid": "NoEditingTheBoundaryPolicy",
      "Effect": "Deny",
      "Action": ["iam:CreatePolicyVersion", "iam:DeletePolicy", "iam:SetDefaultPolicyVersion"],
      "Resource": "arn:aws:iam::111122223333:policy/DevBoundary"
    }
  ]
}
```

Effective permissions = **intersection** of identity policy and boundary.

CDK can apply a boundary to every role in a stack:
```python
from aws_cdk import aws_iam as iam, PermissionsBoundary
boundary = iam.ManagedPolicy.from_managed_policy_name(self, "Boundary", "DevBoundary")
PermissionsBoundary.of(self).apply(boundary)
```

### 3.4 SCPs and RCPs as guardrails

Common SCPs in enterprises:
- Deny disabling CloudTrail, GuardDuty, Config
- Region lock
- Deny creating IAM users / access keys (force SSO)
- Deny `s3:PutBucketPublicAccessBlock` changes
- Require IMDSv2 on EC2

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ProtectSecurityServices",
      "Effect": "Deny",
      "Action": [
        "cloudtrail:StopLogging", "cloudtrail:DeleteTrail",
        "guardduty:DeleteDetector", "config:StopConfigurationRecorder"
      ],
      "Resource": "*",
      "Condition": {
        "ArnNotLike": {"aws:PrincipalArn": "arn:aws:iam::*:role/SecurityBreakGlass"}
      }
    },
    {
      "Sid": "NoIAMUserKeys",
      "Effect": "Deny",
      "Action": ["iam:CreateUser", "iam:CreateAccessKey"],
      "Resource": "*"
    }
  ]
}
```

RCP example — data perimeter: only principals in our org can access our S3 data (AWS services acting on our behalf still allowed):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "EnforceOrgIdentities",
    "Effect": "Deny",
    "Principal": "*",
    "Action": "s3:*",
    "Resource": "*",
    "Condition": {
      "StringNotEqualsIfExists": {"aws:PrincipalOrgID": "o-abc123xyz"},
      "BoolIfExists": {"aws:PrincipalIsAWSService": "false"}
    }
  }]
}
```

Always test SCPs/RCPs on a sandbox OU first. A bad SCP can break production instantly.

### 3.5 Debugging AccessDenied — a checklist

Modern error messages often say **which policy type** denied:
`... is not authorized to perform: s3:GetObject on resource: ... with an explicit deny in a service control policy`.

Step by step:

1. **Who am I?** `aws sts get-caller-identity` — is it the role you expected?
2. **Read the full error.** Note action, resource ARN, and "explicit deny in ... / no identity-based policy allows".
3. **Identity policy**: does any attached policy allow this exact action and resource ARN? (Watch bucket vs object ARN.)
4. **Explicit denies**: in identity policies, permission boundary, SCPs, RCPs, resource policy, VPC endpoint policy.
5. **Resource policy**: required for cross-account, KMS keys, and some services.
6. **KMS**: S3/DynamoDB/Secrets with a customer managed key need `kms:Decrypt`/`GenerateDataKey` in both IAM and the key policy.
7. **Conditions**: wrong Region, missing tag, `aws:SourceIp` failing because traffic goes through a VPC endpoint, MFA missing.
8. **Network**: VPC endpoint policy can deny even if IAM allows.
9. **CloudTrail**: find the event with `errorCode` = `AccessDenied` and inspect `userIdentity`, `requestParameters`.
10. **Policy simulator / Access Analyzer**: test the exact call.

```bash
# Find recent AccessDenied events (CloudTrail event history, 90 days, management events)
aws cloudtrail lookup-events --max-results 50 \
  --lookup-attributes AttributeKey=EventName,AttributeValue=GetSecretValue \
  --query "Events[].CloudTrailEvent" --output text | \
  python -c "import sys,json; [print(json.loads(l).get('errorCode'), json.loads(l)['userIdentity'].get('arn')) for l in sys.stdin if l.strip()]"

# Simulate
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::111122223333:role/app-summarizer \
  --action-names s3:GetObject bedrock:InvokeModel \
  --resource-arns arn:aws:s3:::acme-docs-prod/uploads/a.pdf \
  --query "EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}"
```

Note: S3 data events (GetObject) are **not** in CloudTrail event history; you need a trail with data events or CloudTrail Lake. The simulator does not evaluate SCPs from other accounts or resource policies unless you pass them.

### 3.6 Workload identity patterns

| Workload | How it gets credentials |
|---|---|
| EC2 | Instance profile → IMDSv2 |
| Lambda | Execution role |
| ECS task | Task role (and separate task execution role for pulling images/secrets) |
| EKS pod | EKS Pod Identity (recommended) or IRSA |
| GitHub Actions | OIDC → `AssumeRoleWithWebIdentity` |
| On-prem server | IAM Roles Anywhere (X.509 certs) |

GitHub Actions trust policy (no stored keys!):
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com"},
      "StringLike": {"token.actions.githubusercontent.com:sub": "repo:acme-org/genai-app:ref:refs/heads/main"}
    }
  }]
}
```

Always restrict `sub` to the specific repo and branch/environment. A wildcard `repo:*` would let any GitHub repo assume your role.

### 3.7 CDK: least-privilege grants

CDK `grant*` methods generate scoped policies automatically:

```python
from aws_cdk import Stack, Duration, aws_lambda as _lambda, aws_s3 as s3, aws_dynamodb as ddb, aws_iam as iam
from constructs import Construct

class SummarizerStack(Stack):
    def __init__(self, scope: Construct, cid: str, **kw):
        super().__init__(scope, cid, **kw)
        bucket = s3.Bucket(self, "Docs", enforce_ssl=True)
        table = ddb.TableV2(self, "Summaries",
                            partition_key=ddb.Attribute(name="pk", type=ddb.AttributeType.STRING))
        fn = _lambda.Function(self, "Fn",
            runtime=_lambda.Runtime.PYTHON_3_12, handler="app.handler",
            code=_lambda.Code.from_asset("src"), timeout=Duration.seconds(60))
        bucket.grant_read(fn, "uploads/*")
        table.grant_read_write_data(fn)
        fn.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel"],
            resources=[f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-haiku-20240307-v1:0"],
        ))
```

Use **cdk-nag** to catch wildcard policies in CI.

---

## Real-world FDE scenario

**Customer:** A large hospital network building a RAG assistant over clinical guidelines. HIPAA-aligned controls, strict security team.

**Problem:** The FDE team works from their own AWS account; code must deploy into the hospital's `clinical-ai-prod` account. The hospital forbids IAM users and long-lived keys, and requires that no human can read patient-related S3 data except a named break-glass role.

**Design:**
1. **Deployment**: GitHub Actions OIDC → role `GitHubDeploy` in the hospital's tooling account → assumes `CDKDeployRole` in `clinical-ai-prod` (role chaining limited to 1 hour; enough for deploys). The CDK bootstrap roles were created with `--trust` for the tooling account only, and with a custom `--cloudformation-execution-policies` instead of `AdministratorAccess`.
2. **Humans**: Identity Center groups from Entra ID. `ClinicalAIDev` permission set in dev; only `ReadOnlyNoData` in prod (ReadOnlyAccess **minus** `s3:GetObject`, `dynamodb:GetItem/Query/Scan`, `secretsmanager:GetSecretValue` via explicit Deny).
3. **Data**: S3 bucket with SSE-KMS customer managed key. Key policy allows decrypt only to the app's Lambda role and the break-glass role. Bucket policy denies access unless `aws:SourceVpce` is the app VPC endpoint.
4. **Guardrail**: Permission boundary on all roles created by the pipeline.

**Trade-off and issue:** On day 1 of prod deploy, the Lambda failed with `AccessDeniedException` on `kms:Decrypt`. IAM allowed it, but the KMS key policy did not include the new Lambda role (the role was recreated by CDK with a new name). Fix: key policy references a role name pattern via `aws:PrincipalArn` with `ArnLike` condition, and the role name was fixed in CDK (`role_name="clinical-ai-retriever"`). Lesson: fixed names for roles referenced by external policies; random names for everything else.

## Common mistakes & how to avoid them

| Mistake | Why it hurts | How to avoid |
|---|---|---|
| `"Action": "*", "Resource": "*"` for apps | Full compromise if app is hacked | Scope actions and ARNs; use CDK grants; Access Analyzer |
| `iam:PassRole` on `*` | Privilege escalation | Restrict role ARN + `iam:PassedToService` |
| Wrong S3 ARN (`bucket` vs `bucket/*`) | AccessDenied on List or Get | `ListBucket` → bucket ARN; object actions → `bucket/*` |
| Trusting `arn:aws:iam::ACCOUNT:root` without conditions | Any admin in that account can assume | Trust specific role ARNs; add ExternalId for third parties |
| Forgetting KMS key policy | AccessDenied even though IAM allows | Check key policy; use `kms:ViaService` |
| Long-lived access keys in CI | Leaks → breach | OIDC federation |
| GitHub OIDC trust with `repo:org/*` | Any repo can deploy | Pin repo + branch/environment |
| Editing `AWSReservedSSO_*` roles | Overwritten | Change the permission set |
| SCP tested directly in prod OU | Outage | Test on sandbox OU first |
| Relying on `aws:SourceIp` with VPC endpoints | Deny/allow unexpected | Use `aws:SourceVpce`/`aws:SourceVpc` |

## Best practices / strategies

- **Humans → Identity Center; workloads → roles; CI → OIDC; on-prem → Roles Anywhere.** No IAM user keys.
- One role per workload/function; never share roles across unrelated apps.
- Use customer managed policies, versioned in Git, reviewed in PRs, validated by Access Analyzer in CI.
- Turn on **Access Analyzer** (external access + unused access analyzers) and review findings monthly.
- Add explicit **Deny** guardrails for the few things that must never happen (disable CloudTrail, public buckets).
- Use **data perimeter** controls: `aws:PrincipalOrgID`, `aws:ResourceOrgID`, `aws:SourceVpce`, RCPs.
- Require **IMDSv2** on EC2 to protect instance credentials from SSRF.
- Keep a documented **break-glass** process: a role/user with MFA, alarms on use.
- Name roles predictably (`app-<service>-<env>`) so patterns in PassRole/boundaries work.
- For customer audits, export the IAM credential report (`aws iam generate-credential-report`).

## Hands-on labs

### Lab 1 (Easy) — Read-only user group via CLI and test it

**Tasks**: Create group `lab-readers` with `ReadOnlyAccess`, a user `lab-reader` with an access key (sandbox only), verify that `s3 ls` works and `s3 mb` fails.

**Acceptance criteria**: `aws s3 mb` returns AccessDenied.

**Cleanup**: Delete access key, remove user from group, delete user and group.

<details><summary>Solution</summary>

```bash
aws iam create-group --group-name lab-readers
aws iam attach-group-policy --group-name lab-readers --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam create-user --user-name lab-reader
aws iam add-user-to-group --group-name lab-readers --user-name lab-reader
aws iam create-access-key --user-name lab-reader   # save output, then configure profile lab-reader
aws s3 ls --profile lab-reader
aws s3 mb s3://lab-reader-test-$RANDOM --profile lab-reader   # AccessDenied

# Cleanup
KEY=$(aws iam list-access-keys --user-name lab-reader --query "AccessKeyMetadata[0].AccessKeyId" --output text)
aws iam delete-access-key --user-name lab-reader --access-key-id $KEY
aws iam remove-user-from-group --group-name lab-readers --user-name lab-reader
aws iam delete-user --user-name lab-reader
aws iam detach-group-policy --group-name lab-readers --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam delete-group --group-name lab-readers
```
</details>

### Lab 2 (Medium) — Folder-level S3 access with policy variables

**Task**: Bucket `lab-home-<id>` with prefixes `home/alice/` and `home/bob/`. Write one policy so each IAM user can list and read/write only their own folder using `${aws:username}`.

**Acceptance criteria**: alice can `put` to `home/alice/`, gets AccessDenied for `home/bob/`.

**Cleanup**: Empty and delete bucket, delete users and policy.

<details><summary>Solution</summary>

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ListOwnPrefix",
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::lab-home-12345",
      "Condition": {"StringLike": {"s3:prefix": ["home/${aws:username}/*", "home/${aws:username}"]}}
    },
    {
      "Sid": "RWOwnPrefix",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
      "Resource": "arn:aws:s3:::lab-home-12345/home/${aws:username}/*"
    }
  ]
}
```
```bash
aws iam create-policy --policy-name lab-home --policy-document file://home.json
# attach to alice and bob, create keys/profiles, then:
echo hi > a.txt
aws s3 cp a.txt s3://lab-home-12345/home/alice/a.txt --profile alice   # OK
aws s3 cp a.txt s3://lab-home-12345/home/bob/a.txt --profile alice     # AccessDenied
```
</details>

### Lab 3 (Medium) — Assume role with MFA condition

**Task**: Create role `lab-admin-mfa` trusted by your account, requiring `aws:MultiFactorAuthPresent=true`. Configure a CLI profile with `mfa_serial` and assume it.

**Acceptance criteria**: Without MFA → AccessDenied; with MFA profile → `get-caller-identity` shows `assumed-role/lab-admin-mfa`.

**Cleanup**: Delete role.

<details><summary>Solution</summary>

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"AWS": "arn:aws:iam::111122223333:root"},
    "Action": "sts:AssumeRole",
    "Condition": {"Bool": {"aws:MultiFactorAuthPresent": "true"}}
  }]
}
```
```bash
aws iam create-role --role-name lab-admin-mfa --assume-role-policy-document file://trust-mfa.json
aws iam attach-role-policy --role-name lab-admin-mfa --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
```
`~/.aws/config`:
```ini
[profile lab-mfa]
role_arn = arn:aws:iam::111122223333:role/lab-admin-mfa
source_profile = my-iam-user
mfa_serial = arn:aws:iam::111122223333:mfa/my-device
```
```bash
aws sts get-caller-identity --profile lab-mfa   # prompts for MFA code
aws iam detach-role-policy --role-name lab-admin-mfa --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam delete-role --role-name lab-admin-mfa
```
</details>

### Lab 4 (Hard) — Permission boundary delegation

**Task**: Create `DevBoundary` (S3, Logs, Lambda only). Create role `lab-dev` that can create roles named `app-*` only with that boundary. Prove: (a) creating a role without the boundary fails; (b) a role created with boundary + `AdministratorAccess` attached still cannot call `iam:ListUsers`.

**Acceptance criteria**: Both proofs show AccessDenied.

**Cleanup**: Delete created roles, `lab-dev`, both policies.

<details><summary>Solution</summary>

Use the `DevBoundary` and developer identity policy from section 3.3 (replace the account ID; give `lab-dev` also `iam:AttachRolePolicy` and `sts:AssumeRole` on `app-*` for testing). Note: allowing a developer to attach `AdministratorAccess` is safe here only because the boundary caps it.

```bash
# As lab-dev:
aws iam create-role --role-name app-test --assume-role-policy-document file://trust-self.json
# -> AccessDenied (no boundary)
aws iam create-role --role-name app-test --assume-role-policy-document file://trust-self.json \
  --permissions-boundary arn:aws:iam::111122223333:policy/DevBoundary          # OK
aws iam attach-role-policy --role-name app-test --policy-arn arn:aws:iam::aws:policy/AdministratorAccess
# Assume app-test, then:
aws iam list-users   # AccessDenied: not allowed by permissions boundary
```
`trust-self.json` trusts `arn:aws:iam::111122223333:role/lab-dev`.
</details>

### Lab 5 (Hard) — Cross-account with ExternalId (two accounts)

**Task**: In account B, create `PartnerReadRole` (S3 read-only) trusting a role in account A with ExternalId. From A, assume it with boto3 and list buckets in B. Show failure without ExternalId.

**Acceptance criteria**: boto3 script prints B's buckets; without ExternalId → AccessDenied.

**Cleanup**: Delete roles in both accounts.

<details><summary>Solution</summary>

Use trust policy from section 3.1 (with `s3` read policy `AmazonS3ReadOnlyAccess`) and the `assumed_session` function from section 2.4:

```python
s = assumed_session("arn:aws:iam::222222222222:role/PartnerReadRole", "lab5", external_id="acme-7f3c9b")
print([b["Name"] for b in s.client("s3").list_buckets()["Buckets"]])
assumed_session("arn:aws:iam::222222222222:role/PartnerReadRole", "lab5")  # raises AccessDenied
```
</details>

## Interview questions

<details><summary>1. Walk me through IAM policy evaluation for a cross-account S3 GetObject.</summary>

Start with implicit deny. Any explicit Deny anywhere (SCP of either account, RCP, bucket policy, identity policy, boundary, VPC endpoint policy) → deny. SCPs of the caller's account must allow; RCPs on the bucket's account must allow. Because it is cross-account, the caller's identity policy must allow `s3:GetObject` on the object ARN **and** the bucket policy in account B must allow the caller's principal. If the object is encrypted with SSE-KMS, the KMS key policy in B must also allow the caller, and the caller's IAM policy must allow `kms:Decrypt`. Also, the object owner/ACL settings matter if Object Ownership isn't "bucket owner enforced".
</details>

<details><summary>2. What is the difference between an IAM role and an IAM user?</summary>

A user is a long-lived identity with permanent credentials (password, access keys). A role has no permanent credentials; principals assume it and get temporary STS credentials that expire. Roles are used by services, cross-account access and federation. Best practice: humans federate to roles, workloads use roles, avoid user keys.
</details>

<details><summary>3. Explain the confused deputy problem and how to prevent it.</summary>

A trusted party (deputy) with access to many accounts is tricked into acting on a resource it should not, on behalf of another customer. For third-party cross-account roles, use `sts:ExternalId` unique per customer. For AWS service principals in resource policies, use `aws:SourceArn` / `aws:SourceAccount` conditions.
</details>

<details><summary>4. SCP vs permission boundary vs identity policy?</summary>

Identity policy grants permissions. Permission boundary caps the maximum permissions of a specific user/role (used for delegated role creation). SCP caps the maximum for all principals in an account/OU (org guardrails; doesn't affect the management account or service-linked roles). Effective permission = intersection of all, minus any explicit Deny.
</details>

<details><summary>5. A Lambda gets AccessDenied reading an S3 object, but its role has s3:GetObject on the bucket. What do you check?</summary>

Resource ARN (`bucket/*` vs bucket); KMS key policy and `kms:Decrypt` permission if SSE-KMS; bucket policy explicit denies (e.g. `aws:SourceVpce`, TLS); VPC endpoint policy if Lambda in VPC; SCP/RCP denies; permission boundary on the role; object owned by another account (Object Ownership); the object really exists (S3 returns 403 instead of 404 when caller lacks `ListBucket`). Use the error message's "explicit deny in ..." text and CloudTrail data events.
</details>

<details><summary>6. How do you let GitHub Actions deploy to AWS securely?</summary>

Create the GitHub OIDC identity provider in IAM; a role trusting `token.actions.githubusercontent.com` with `aud = sts.amazonaws.com` and `sub` restricted to the repo and branch or environment; least-privilege permissions (or permission to assume CDK bootstrap roles); use `aws-actions/configure-aws-credentials` in the workflow. No stored secrets.
</details>

<details><summary>7. What is ABAC and when would you use it over RBAC?</summary>

Attribute-based access control uses tags on principals and resources (e.g. `aws:ResourceTag/Project == aws:PrincipalTag/Project`). It scales when there are many projects/teams — you don't write a new policy per project. Must protect tags from being changed by users. RBAC (role per job function) is simpler for few, stable roles; many companies combine both.
</details>

<details><summary>8. Why is iam:PassRole dangerous?</summary>

It lets a principal give a role to a service. If someone can pass an admin role to a Lambda/EC2 they control, they get admin permissions indirectly. Restrict the role ARNs and use `iam:PassedToService`.
</details>

<details><summary>9. How does IAM Identity Center work with an external IdP?</summary>

The IdP (Entra ID, Okta) is connected via SAML 2.0 for authentication and SCIM for automatic user/group provisioning. Permission sets define policies; assignments map group × permission set × account. Identity Center creates `AWSReservedSSO_*` roles in each account; users get short-lived credentials via the portal or `aws sso login`.
</details>

## Self-check

1. In the same account, if the bucket policy allows a role but the role's identity policy does not mention S3, can the role read the object?
2. What's the maximum session duration when chaining roles?
3. Which condition key restricts access to requests coming through a specific VPC endpoint?
4. Name two policy types that can never grant permissions.
5. What does `${aws:username}` resolve to for an assumed-role session?

<details><summary>Answers</summary>

1. Yes, generally — in the same account, an allow in either identity or resource policy is enough (no explicit deny, not KMS-encrypted with a key that denies).
2. 1 hour.
3. `aws:SourceVpce`.
4. Any two of: SCPs, RCPs, permission boundaries, session policies.
5. It does not exist for roles (the variable is only for IAM users) — use `aws:userid` or principal tags instead.
</details>

## Further reading

- IAM User Guide — https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html
- Policy evaluation logic — https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html
- IAM JSON policy elements reference — https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements.html
- Global condition context keys — https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-keys.html
- Security best practices in IAM — https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html
- Permissions boundaries — https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html
- Confused deputy problem — https://docs.aws.amazon.com/IAM/latest/UserGuide/confused-deputy.html
- Troubleshooting access denied — https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot_access-denied.html
- IAM Identity Center User Guide — https://docs.aws.amazon.com/singlesignon/latest/userguide/what-is.html
- Service control policies — https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html
- Resource control policies — https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_rcps.html
- IAM Access Analyzer — https://docs.aws.amazon.com/IAM/latest/UserGuide/what-is-access-analyzer.html
- Data perimeters on AWS — https://aws.amazon.com/identity/data-perimeters-on-aws/
