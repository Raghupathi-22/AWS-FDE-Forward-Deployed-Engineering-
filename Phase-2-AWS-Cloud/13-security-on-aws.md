# Module 2.13 — Security on AWS (for GenAI and Enterprise Workloads)

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 18 hours

## Why this matters for an FDE

In enterprise deals, **security review is where projects slow down or die**. A bank, hospital or government customer will not let your GenAI prototype touch real data until their CISO team is satisfied: "Is data encrypted with *our* keys? Does traffic go over the internet? Does Bedrock train on our prompts? Where is data stored — inside India? Who can see the chat logs? How do you stop prompt injection?" An FDE who can answer these clearly, show the architecture, and point to AWS compliance reports moves the project forward in one meeting instead of six weeks. This module gives you the building blocks and the vocabulary.

## Learning objectives

- [ ] Explain the shared responsibility model and defence in depth
- [ ] Use AWS KMS: key types, key policies, envelope encryption, rotation, grants
- [ ] Choose between Secrets Manager and Parameter Store; implement secret rotation
- [ ] Enforce encryption in transit and at rest across S3, DynamoDB, RDS, SQS, Bedrock
- [ ] Protect web apps with AWS WAF and Shield
- [ ] Use detection services: GuardDuty, Security Hub, Config, Macie, Inspector, IAM Access Analyzer
- [ ] Add user authentication with Amazon Cognito
- [ ] Design private networking for sensitive data (VPC endpoints, PrivateLink, endpoint policies)
- [ ] Map requirements for HIPAA, PCI DSS, GDPR, India DPDP Act and RBI data localisation
- [ ] Run a threat modeling session (STRIDE + OWASP Top 10 for LLM apps)

---

## Part 1 — Basics

### 1.1 Shared responsibility model

Think of renting a flat. The builder (AWS) is responsible for the building's foundation, walls, lifts and main gate security. You (customer) are responsible for locking your own door, who you give keys to, and what you keep inside.

| AWS is responsible for ("security **of** the cloud") | Customer is responsible for ("security **in** the cloud") |
|---|---|
| Physical data centres, hardware, network | IAM users/roles and permissions |
| Hypervisor, managed service infrastructure | Data classification and encryption choices |
| Patching of managed services (Lambda runtime hosts, RDS hosts) | Application code, dependencies, container images |
| Global infrastructure availability | Network configuration (security groups, NACLs, public access) |
| Compliance of the AWS platform (audited) | Configuring services compliantly; logging and monitoring |

The line moves with the service: on EC2 you patch the OS; on Lambda/Fargate AWS does; on Bedrock AWS runs the model infrastructure, you control access, data, prompts and guardrails.

### 1.2 Defence in depth

```
 ┌─────────────────────────────────────────────────────────────┐
 │ Governance: Organizations, SCPs, Control Tower, Config       │
 │ ┌─────────────────────────────────────────────────────────┐ │
 │ │ Identity: IAM least privilege, SSO, MFA, Cognito         │ │
 │ │ ┌─────────────────────────────────────────────────────┐ │ │
 │ │ │ Edge: CloudFront, WAF, Shield                        │ │ │
 │ │ │ ┌─────────────────────────────────────────────────┐ │ │ │
 │ │ │ │ Network: private subnets, SGs, VPC endpoints     │ │ │ │
 │ │ │ │ ┌─────────────────────────────────────────────┐ │ │ │ │
 │ │ │ │ │ Compute/app: patched images, input checks,   │ │ │ │ │
 │ │ │ │ │ Bedrock Guardrails                           │ │ │ │ │
 │ │ │ │ │ ┌─────────────────────────────────────────┐ │ │ │ │ │
 │ │ │ │ │ │ Data: KMS encryption, Macie, backups     │ │ │ │ │ │
 │ │ │ │ │ └─────────────────────────────────────────┘ │ │ │ │ │
 │ Detection & response across all layers: CloudTrail, GuardDuty, Security Hub
```

If one layer fails (e.g. a leaked credential), other layers still protect the data.

### 1.3 Encryption basics

- **At rest**: data stored on disk is encrypted (S3 objects, EBS volumes, databases).
- **In transit**: data moving over the network is encrypted with TLS (HTTPS).
- **Symmetric** key: same key encrypts and decrypts (AES-256). Fast. Used for data.
- **Asymmetric** key: public key encrypts/verifies, private key decrypts/signs (RSA, ECC). Used for signing, key exchange.

### 1.4 AWS KMS (Key Management Service)

KMS stores keys in hardware security modules (HSMs, FIPS 140-3 validated). Keys **never leave KMS unencrypted**. You call KMS to encrypt/decrypt or to generate data keys.

| Key type | Who manages | Key policy control | Cost | Use when |
|---|---|---|---|---|
| AWS owned keys | AWS, shared across accounts | None (not visible) | Free | Default encryption in many services |
| AWS managed keys (`aws/s3`, `aws/ebs`) | AWS, in your account | Can't edit policy | No monthly fee (API calls charged) | Simple encryption, no cross-account need |
| **Customer managed keys (CMK)** | You | Full: key policy, grants, rotation, disable, delete | ~$1/key/month + API calls | Regulated data, cross-account access, audit, "customer controls keys" requirement |

Basic CLI:

```bash
KEY_ID=$(aws kms create-key --description "docs-ai data key" --query KeyMetadata.KeyId --output text)
aws kms create-alias --alias-name alias/docs-ai --target-key-id $KEY_ID
aws kms enable-key-rotation --key-id $KEY_ID          # yearly by default; period configurable 90-2560 days

aws kms encrypt --key-id alias/docs-ai --plaintext fileb://secret.txt \
  --query CiphertextBlob --output text | base64 --decode > secret.enc
aws kms decrypt --ciphertext-blob fileb://secret.enc --query Plaintext --output text | base64 --decode
```

> `kms:Encrypt` directly is limited to 4 KB of data. For bigger data, use **envelope encryption** (Part 2).

### 1.5 Secrets Manager vs Parameter Store

| Feature | Secrets Manager | SSM Parameter Store |
|---|---|---|
| Purpose | Secrets (DB passwords, API keys) | Config values + simple secrets (`SecureString`) |
| Automatic rotation | Yes (built-in for RDS/Aurora/Redshift/DocumentDB, Lambda for custom) | No (build your own) |
| Cross-account access | Yes (resource policy) | Limited (advanced parameters can be shared via RAM) |
| Replication across regions | Yes | No |
| Size | 64 KB | 4 KB (standard) / 8 KB (advanced) |
| Cost | ~$0.40/secret/month + $0.05 per 10k API calls | Standard: free; Advanced: $0.05/param/month; higher throughput costs extra |
| Versioning | Staging labels (`AWSCURRENT`, `AWSPREVIOUS`) | Version numbers + labels |

Rule of thumb: **credentials that should rotate → Secrets Manager. Configuration and feature flags → Parameter Store.**

```python
import json, boto3
sm = boto3.client("secretsmanager")
secret = json.loads(sm.get_secret_value(SecretId="prod/vectordb")["SecretString"])

ssm = boto3.client("ssm")
model_id = ssm.get_parameter(Name="/docs-ai/prod/model-id")["Parameter"]["Value"]
api_key = ssm.get_parameter(Name="/docs-ai/prod/partner-key", WithDecryption=True)["Parameter"]["Value"]
```

Cache secrets in memory (e.g. 5 minutes) — don't call the API on every request. In Lambda, use the **AWS Parameters and Secrets Lambda Extension** or Powertools `parameters` utility (has caching built in):

```python
from aws_lambda_powertools.utilities import parameters
db = parameters.get_secret("prod/vectordb", transform="json", max_age=300)
```

---

## Part 2 — Intermediate

### 2.1 KMS key policies (the most misunderstood part)

Every KMS key has exactly one **key policy**. IAM policies alone are not enough: the key policy must allow the account (or the principal) first.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "EnableRootAccountIAMPolicies",
      "Effect": "Allow",
      "Principal": {"AWS": "arn:aws:iam::123456789012:root"},
      "Action": "kms:*",
      "Resource": "*"
    },
    {
      "Sid": "KeyAdmins",
      "Effect": "Allow",
      "Principal": {"AWS": "arn:aws:iam::123456789012:role/SecurityKeyAdmins"},
      "Action": ["kms:Create*","kms:Describe*","kms:Enable*","kms:List*","kms:Put*","kms:Update*",
                 "kms:Revoke*","kms:Disable*","kms:Get*","kms:Delete*","kms:TagResource",
                 "kms:UntagResource","kms:ScheduleKeyDeletion","kms:CancelKeyDeletion","kms:RotateKeyOnDemand"],
      "Resource": "*"
    },
    {
      "Sid": "AppUseViaS3Only",
      "Effect": "Allow",
      "Principal": {"AWS": "arn:aws:iam::123456789012:role/docs-ai-task"},
      "Action": ["kms:Decrypt", "kms:GenerateDataKey"],
      "Resource": "*",
      "Condition": {"StringEquals": {"kms:ViaService": "s3.ap-south-1.amazonaws.com"}}
    }
  ]
}
```

Key ideas:
- The first statement ("root") **delegates** to IAM: IAM policies in this account can then grant key use. Without it, only principals named in the key policy can use the key.
- **Separation of duties**: key administrators can manage but not use the key; apps can use but not manage.
- `kms:ViaService` limits use to a specific service (the role can decrypt S3 objects but can't call `kms:Decrypt` directly on arbitrary ciphertext).
- **Encryption context** (key-value pairs bound to ciphertext) adds integrity and appears in CloudTrail — great for audit ("which tenant's data was decrypted?").
- Deleting a key has a 7–30 day waiting period. **Deleted key = data lost forever.** Prefer disabling.

CDK:

```python
from aws_cdk import Duration, RemovalPolicy, aws_kms as kms, aws_s3 as s3, aws_iam as iam

key = kms.Key(self, "DataKey", alias="alias/docs-ai-data", enable_key_rotation=True,
              rotation_period=Duration.days(365), removal_policy=RemovalPolicy.RETAIN,
              pending_window=Duration.days(30))

bucket = s3.Bucket(self, "Docs", encryption=s3.BucketEncryption.KMS, encryption_key=key,
                   bucket_key_enabled=True,           # cuts KMS request cost for S3 by up to ~99%
                   enforce_ssl=True, block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
                   versioned=True)
bucket.grant_read(task_role)                          # also grants kms:Decrypt on the key
```

### 2.2 Envelope encryption

KMS encrypts a small **data key**; the data key encrypts your big data locally. You store the **encrypted data key** next to the encrypted data.

```
 GenerateDataKey(KeyId) ──► { Plaintext data key, Encrypted data key }
 Plaintext key + AES-GCM ──► encrypt file locally ──► store [encrypted file + encrypted data key]
 Forget plaintext key.
 To decrypt: KMS Decrypt(encrypted data key) ──► plaintext key ──► decrypt file locally
```

```python
import os, boto3
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

kms = boto3.client("kms")
CTX = {"tenant": "acme", "purpose": "chat-transcript"}

def encrypt(plaintext: bytes) -> dict:
    dk = kms.generate_data_key(KeyId="alias/docs-ai-data", KeySpec="AES_256", EncryptionContext=CTX)
    nonce = os.urandom(12)
    ct = AESGCM(dk["Plaintext"]).encrypt(nonce, plaintext, None)
    return {"ciphertext": ct, "nonce": nonce, "encrypted_key": dk["CiphertextBlob"]}

def decrypt(blob: dict) -> bytes:
    key = kms.decrypt(CiphertextBlob=blob["encrypted_key"], EncryptionContext=CTX)["Plaintext"]
    return AESGCM(key).decrypt(blob["nonce"], blob["ciphertext"], None)

assert decrypt(encrypt(b"hello")) == b"hello"
```

In production, use the **AWS Encryption SDK** (handles formats, key caching, multi-key) instead of writing this yourself. AWS services (S3, DynamoDB, EBS) do envelope encryption for you when you select a KMS key.

### 2.3 Encryption in transit and at rest — checklist by service

| Service | At rest | In transit |
|---|---|---|
| S3 | SSE-S3 default for all new objects; SSE-KMS with CMK for regulated data; bucket keys | Bucket policy deny `aws:SecureTransport = false` |
| DynamoDB | Always encrypted; choose AWS owned / AWS managed / CMK | HTTPS endpoints only |
| RDS/Aurora | Enable at creation with KMS (can't enable later without snapshot-copy-restore) | `rds.force_ssl` / `require_secure_transport` parameter |
| SQS / SNS | SSE-SQS or SSE-KMS | `aws:SecureTransport` condition |
| EBS | Account-level "encrypt by default" setting | n/a |
| OpenSearch | Encryption at rest + node-to-node encryption | Enforce HTTPS, TLS policy |
| Bedrock | Data encrypted at rest; custom models, Knowledge Bases, agents can use CMKs | TLS 1.2+; use VPC endpoints |
| ALB/API Gateway/CloudFront | — | ACM certificates, TLS 1.2+ security policies, HTTP→HTTPS redirect |

Deny insecure transport (S3 bucket policy):

```json
{
  "Sid": "DenyInsecureTransport",
  "Effect": "Deny",
  "Principal": "*",
  "Action": "s3:*",
  "Resource": ["arn:aws:s3:::acme-docs", "arn:aws:s3:::acme-docs/*"],
  "Condition": {"Bool": {"aws:SecureTransport": "false"}}
}
```

### 2.4 Secrets rotation

```python
from aws_cdk import Duration, aws_rds as rds, aws_ec2 as ec2

db = rds.DatabaseCluster(self, "Db",
    engine=rds.DatabaseClusterEngine.aurora_postgres(version=rds.AuroraPostgresEngineVersion.VER_16_4),
    credentials=rds.Credentials.from_generated_secret("app_admin"),   # stored in Secrets Manager
    writer=rds.ClusterInstance.serverless_v2("writer"),
    vpc=vpc, storage_encrypted=True, storage_encryption_key=key)
db.add_rotation_single_user(automatically_after=Duration.days(30))
```

Apps must handle rotation: re-fetch the secret when authentication fails, and don't cache longer than the rotation window. Also consider **RDS IAM authentication** or **RDS-managed master passwords** to avoid handling passwords at all.

### 2.5 AWS WAF and Shield

**WAF** inspects HTTP(S) requests at CloudFront, ALB, API Gateway, AppSync, Cognito, App Runner, Verified Access.

| Rule type | Example |
|---|---|
| AWS Managed Rules | `AWSManagedRulesCommonRuleSet` (OWASP-style), `KnownBadInputsRuleSet`, `SQLiRuleSet`, `AmazonIpReputationList`, `AnonymousIpList` |
| Rate-based | Block an IP (or a header like API key) above N requests per 1–10 min window |
| Geo match | Allow only India for an internal app (be careful with VPN users) |
| Size constraints | Block request bodies > 16 KB (stops "prompt stuffing" cost attacks) |
| Bot Control / Fraud Control | Paid add-ons for scrapers, account takeover |

CDK (L1 — WAFv2 has no L2 yet):

```python
from aws_cdk import aws_wafv2 as waf

def managed(name, priority):
    return waf.CfnWebACL.RuleProperty(
        name=name, priority=priority,
        statement=waf.CfnWebACL.StatementProperty(
            managed_rule_group_statement=waf.CfnWebACL.ManagedRuleGroupStatementProperty(
                vendor_name="AWS", name=name)),
        override_action=waf.CfnWebACL.OverrideActionProperty(none={}),
        visibility_config=waf.CfnWebACL.VisibilityConfigProperty(
            cloud_watch_metrics_enabled=True, metric_name=name, sampled_requests_enabled=True))

acl = waf.CfnWebACL(self, "ApiAcl", scope="REGIONAL",
    default_action=waf.CfnWebACL.DefaultActionProperty(allow={}),
    visibility_config=waf.CfnWebACL.VisibilityConfigProperty(
        cloud_watch_metrics_enabled=True, metric_name="api-acl", sampled_requests_enabled=True),
    rules=[
        managed("AWSManagedRulesCommonRuleSet", 1),
        managed("AWSManagedRulesKnownBadInputsRuleSet", 2),
        managed("AWSManagedRulesAmazonIpReputationList", 3),
        waf.CfnWebACL.RuleProperty(
            name="RateLimitPerIp", priority=10,
            action=waf.CfnWebACL.RuleActionProperty(block={}),
            statement=waf.CfnWebACL.StatementProperty(
                rate_based_statement=waf.CfnWebACL.RateBasedStatementProperty(
                    limit=300, evaluation_window_sec=300, aggregate_key_type="IP")),
            visibility_config=waf.CfnWebACL.VisibilityConfigProperty(
                cloud_watch_metrics_enabled=True, metric_name="rate", sampled_requests_enabled=True)),
    ])
waf.CfnWebACLAssociation(self, "Assoc", resource_arn=alb.load_balancer_arn, web_acl_arn=acl.attr_arn)
```

> Tip: Deploy new managed rule groups in **Count** mode first (`override_action=count`) for a few days, check for false positives (long LLM prompts sometimes trigger body-size or XSS rules), then switch to block.

**Shield Standard** (free, automatic) protects against common L3/L4 DDoS. **Shield Advanced** (~$3,000/month per organization + data transfer fees, 1-year commitment) adds L7 DDoS protection with WAF, 24×7 Shield Response Team, cost protection for scaling during attacks — for high-profile public apps.

### 2.6 Detection and posture services

| Service | Question it answers | Notes |
|---|---|---|
| **GuardDuty** | "Is something malicious happening?" | Analyses CloudTrail, VPC Flow Logs, DNS logs; plus protection plans: S3, EKS, Runtime Monitoring (ECS/EKS/EC2), Lambda, RDS login, Malware Protection (EC2/EBS and S3 uploads). Extended Threat Detection correlates multi-stage attacks. |
| **Security Hub** | "What's my overall security posture?" | Aggregates findings (GuardDuty, Inspector, Macie, Config, partners); runs standards like AWS Foundational Security Best Practices, CIS, PCI DSS, NIST 800-53. Newer Security Hub experience adds correlation, exposure and risk prioritisation. |
| **AWS Config** | "What is configured, and is it compliant? What changed?" | Resource inventory + configuration history; managed/custom rules; conformance packs (e.g. Operational Best Practices for HIPAA, RBI). Auto-remediation with SSM documents. |
| **Amazon Macie** | "Where is sensitive data (PII) in S3?" | ML + pattern matching (Aadhaar, PAN, credit cards, names, addresses — check supported identifiers); custom data identifiers via regex. |
| **Amazon Inspector** | "Which vulnerabilities do my workloads have?" | EC2, ECR images, Lambda code and dependencies; network reachability. |
| **IAM Access Analyzer** | "What is shared outside my account? What permissions are unused?" | External access, unused access findings, policy validation, policy generation from CloudTrail. |
| **Amazon Detective** | "Investigate this finding" | Graph of related activity |
| **CloudTrail** | "Who did what?" | See Module 2.12 |

Enable these **organization-wide with a delegated administrator** (security account), not account by account.

```bash
aws guardduty create-detector --enable --features '[{"Name":"S3_DATA_EVENTS","Status":"ENABLED"},{"Name":"RUNTIME_MONITORING","Status":"ENABLED"}]'
aws securityhub enable-security-hub --enable-default-standards
aws macie2 enable-macie
aws inspector2 enable --resource-types ECR LAMBDA EC2
```

> ⚠️ **Cost warning**: These services charge per volume analysed (events, GB scanned, resources). GuardDuty and Inspector have 30-day free trials; Macie sensitive data discovery charges per GB scanned — use **automated sensitive data discovery** (sampling) rather than full scans of huge buckets. Check the "usage" page in each console after the trial.

### 2.7 Amazon Cognito for user authentication

- **User pools**: user directory and sign-in (username/password, MFA, social, SAML/OIDC federation with the customer's Entra ID/Okta). Issues JWTs (ID, access, refresh tokens).
- **Identity pools**: exchange tokens for temporary AWS credentials (e.g. browser uploads directly to S3 under a per-user prefix).

```
 Browser ─(login via Hosted UI / Managed Login, SAML to Entra ID)─► Cognito User Pool
    │◄────────────── JWT access token ───────────────┘
    │
    └─ Authorization: Bearer <JWT> ─► API Gateway (JWT/Cognito authorizer validates) ─► Lambda
                                                                       └ uses claims: sub, groups, tenant
```

CDK:

```python
from aws_cdk import aws_cognito as cognito, Duration

pool = cognito.UserPool(self, "Users",
    self_sign_up_enabled=False,
    sign_in_aliases=cognito.SignInAliases(email=True),
    mfa=cognito.Mfa.REQUIRED,
    mfa_second_factor=cognito.MfaSecondFactor(otp=True, sms=False),
    password_policy=cognito.PasswordPolicy(min_length=12, require_symbols=True),
    account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
    feature_plan=cognito.FeaturePlan.PLUS)          # threat protection (adaptive auth, compromised creds)

client = pool.add_client("Web",
    o_auth=cognito.OAuthSettings(flows=cognito.OAuthFlows(authorization_code_grant=True),
        scopes=[cognito.OAuthScope.OPENID, cognito.OAuthScope.EMAIL],
        callback_urls=["https://app.example.com/callback"]),
    access_token_validity=Duration.minutes(60), prevent_user_existence_errors=True)
```

Validating a Cognito JWT in a FastAPI app (behind ALB without API Gateway):

```python
import jwt   # PyJWT
from jwt import PyJWKClient

REGION, POOL_ID, CLIENT_ID = "ap-south-1", "ap-south-1_AbCdEf", "4abc..."
ISSUER = f"https://cognito-idp.{REGION}.amazonaws.com/{POOL_ID}"
jwks = PyJWKClient(f"{ISSUER}/.well-known/jwks.json")

def verify(token: str) -> dict:
    key = jwks.get_signing_key_from_jwt(token).key
    claims = jwt.decode(token, key, algorithms=["RS256"], issuer=ISSUER,
                        options={"require": ["exp", "iss", "token_use"]})
    if claims["token_use"] != "access" or claims.get("client_id") != CLIENT_ID:
        raise PermissionError("wrong token")
    return claims
```

(ALB can also authenticate users with Cognito/OIDC directly via listener rules.)

**Multi-tenant authorization**: put `tenant_id` in a custom attribute / group, and enforce it **server-side** in every data access (DynamoDB partition key prefix, S3 prefix, Knowledge Base metadata filter). Never trust a tenant ID sent from the browser. For fine-grained policies, consider **Amazon Verified Permissions** (Cedar policies).

---

## Part 3 — Advanced / Production

### 3.1 Private networking for sensitive data

Goal: sensitive data never crosses the public internet and only flows to approved services.

```
 Corporate network ──(Direct Connect / Site-to-Site VPN)──► Transit Gateway
                                                             │
 ┌──────────────────────── Workload VPC (ap-south-1) ────────▼──────────────────────────┐
 │  Private subnets only (no IGW / NAT for the app tier)                                │
 │                                                                                       │
 │  Internal ALB ─► ECS tasks (SG: only ALB) ──► Interface endpoints (SG: only tasks):   │
 │                                               • bedrock-runtime, bedrock-agent-runtime│
 │                                               • secretsmanager, kms, logs, sts, ecr   │
 │                                              ─► S3 gateway endpoint (with policy)     │
 │                                              ─► DynamoDB gateway endpoint            │
 │  Aurora / OpenSearch (VPC, SG: only tasks)                                            │
 └───────────────────────────────────────────────────────────────────────────────────────┘
```

**VPC endpoint policies** restrict *what* can be done through the endpoint — e.g. only access the customer's buckets (prevents data exfiltration to an attacker's bucket):

```json
{
  "Statement": [{
    "Effect": "Allow",
    "Principal": "*",
    "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
    "Resource": ["arn:aws:s3:::acme-docs-prod", "arn:aws:s3:::acme-docs-prod/*"],
    "Condition": {"StringEquals": {"aws:ResourceOrgID": "o-abc123xyz"}}
  }]
}
```

Bedrock endpoint policy example — allow only specific models:

```json
{
  "Statement": [{
    "Effect": "Allow",
    "Principal": "*",
    "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
    "Resource": ["arn:aws:bedrock:ap-south-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0"]
  }]
}
```

And the **bucket side**: allow access only via the VPC endpoint:

```json
{
  "Sid": "DenyNotFromVpce",
  "Effect": "Deny",
  "Principal": "*",
  "Action": ["s3:GetObject", "s3:PutObject"],
  "Resource": "arn:aws:s3:::acme-docs-prod/*",
  "Condition": {"StringNotEquals": {"aws:SourceVpce": "vpce-0abc123def456"}}
}
```

> ⚠️ Careful: such deny policies can lock out administrators and AWS services (e.g. Bedrock Knowledge Base ingestion reading from S3). Add exceptions (`aws:PrincipalArn`, `aws:CalledVia`) and test in non-prod. This pattern is called a **data perimeter** — combine with SCPs and resource control policies (RCPs) at the organization level.

### 3.2 Bedrock-specific security facts (what CISOs ask)

| Question | Answer (verify against current Bedrock docs/data-privacy FAQ) |
|---|---|
| Does AWS or the model provider train on our prompts? | No. Bedrock does not use prompts/completions to train AWS or third-party models and does not share them with model providers. |
| Where is data processed? | In the region you call, unless you use **cross-region inference profiles** — then requests may be routed to other regions within the profile's geography (e.g. APAC). Confirm acceptability with compliance; use in-region model IDs if strict residency is required, and check which models are available in-region. |
| Encryption? | TLS in transit; at rest with AWS keys or your CMK for Knowledge Bases, agents, custom models, evaluation jobs, etc. |
| Private access? | VPC interface endpoints (PrivateLink) for bedrock-runtime, bedrock-agent-runtime, etc. |
| Audit? | CloudTrail for API calls; model invocation logging (opt-in) for full prompts/responses to your S3/CloudWatch. |
| Content safety? | **Bedrock Guardrails**: denied topics, content filters, prompt attack filter, PII redaction, contextual grounding checks, automated reasoning checks. |
| Compliance? | Bedrock is in scope for many programs (ISO, SOC, HIPAA eligible, PCI, etc.) — check AWS Services in Scope page. |

IAM tips for Bedrock:
- Restrict `bedrock:InvokeModel` to specific model/inference-profile ARNs.
- Use SCPs to deny model access to unapproved models organization-wide.
- Use condition `bedrock:GuardrailIdentifier` in IAM to **force** a guardrail on every `InvokeModel`/`Converse` call.

### 3.3 Compliance frameworks — what an FDE must know

> You are not the lawyer or auditor. Your job: understand requirements, map them to AWS controls, provide evidence (AWS Artifact reports, Config conformance packs, architecture), and involve the customer's compliance team early.

| Framework | Scope | Key AWS actions |
|---|---|---|
| **HIPAA** (US health data, PHI) | Covered entities & business associates | Sign the **AWS BAA** (via AWS Artifact); use only **HIPAA-eligible services** for PHI; encryption, access logging, audit; Config HIPAA conformance pack |
| **PCI DSS** (card data) | Anyone storing/processing/transmitting cardholder data | Minimise scope: tokenize, never send PANs to LLMs; segmented CDE network; WAF; logging; quarterly scans; AWS PCI Attestation of Compliance in Artifact |
| **GDPR** (EU personal data) | Processing data of people in the EU | Lawful basis, data minimisation, right to erasure (design deletion of chat history/embeddings!), DPA with AWS (in service terms), EU region choice, transfer safeguards |
| **India DPDP Act 2023** (+ DPDP Rules notified 2025, phased commencement) | Digital personal data of individuals in India | Consent and notice, purpose limitation, data principal rights (access, correction, erasure), breach notification to the Data Protection Board and affected individuals, security safeguards; obligations for Significant Data Fiduciaries. Cross-border transfer allowed except to countries the government restricts — but **sectoral rules (RBI, SEBI, IRDAI) still apply**. |
| **RBI data localisation** (2018 directive on storage of payment system data) | Payment system operators & their service providers | **Entire payment data must be stored only in India.** Processing abroad is allowed only under specific conditions with data returned to India within the defined time. Use **ap-south-1 (Mumbai) / ap-south-2 (Hyderabad)**; avoid cross-region features that move data out (cross-region replication, global inference profiles, global tables to other countries). RBI also has outsourcing and IT governance directions (audit rights, BCP). |
| **SEBI cloud framework / IRDAI guidelines** | Securities market / insurance entities | Data localisation requirements, empanelled CSPs, audit, security controls — confirm the latest circulars with the customer's compliance team |
| **CERT-In directions (2022)** | Service providers/entities in India | Report specified cyber incidents within 6 hours; maintain logs for 180 days within Indian jurisdiction; NTP sync |

AWS tools for compliance evidence:
- **AWS Artifact** — download SOC 2, ISO 27001, PCI AOC, and agreements (BAA).
- **AWS Config conformance packs** and **Security Hub standards** — continuous control checks.
- **AWS Audit Manager** — collect evidence mapped to frameworks.
- **AWS Control Tower** — landing zone with guardrails (incl. region deny control to keep workloads in India).

Region restriction SCP (keep workloads in Indian regions; exempt global services):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "DenyOutsideIndia",
    "Effect": "Deny",
    "NotAction": ["iam:*", "organizations:*", "sts:*", "support:*", "cloudfront:*", "route53:*",
                  "waf:*", "budgets:*", "ce:*", "health:*", "account:*"],
    "Resource": "*",
    "Condition": {"StringNotEquals": {"aws:RequestedRegion": ["ap-south-1", "ap-south-2"]}}
  }]
}
```

(Review the exempt list carefully; Control Tower's region deny control maintains a vetted list.) Note: an SCP on `aws:RequestedRegion` does **not** stop a cross-region inference profile from routing to other regions — control that separately with IAM on inference profile ARNs.

### 3.4 Threat modeling

Do a 60–90 minute threat modeling session with the customer for every production design. Simple 4-question framework:
1. **What are we building?** (data-flow diagram with trust boundaries)
2. **What can go wrong?** (STRIDE + LLM-specific threats)
3. **What are we going to do about it?** (mitigations)
4. **Did we do a good job?** (review, tests)

**STRIDE** applied to a RAG chatbot:

| Threat | Example | Mitigation |
|---|---|---|
| **S**poofing | Attacker uses stolen JWT | Short token lifetime, MFA, Cognito threat protection, validate `aud/iss/token_use` |
| **T**ampering | Poisoned document uploaded to KB changes answers | Controlled ingestion, Macie/malware scan on uploads, document approval, source attribution |
| **R**epudiation | User denies asking something | CloudTrail + app audit logs with user ID; invocation logging |
| **I**nformation disclosure | User from tenant A retrieves tenant B's docs | Metadata filters enforced server-side per tenant, separate indexes/KBs for strict isolation |
| **D**enial of service / wallet | Bot sends huge prompts → token bill explodes | WAF rate limits & size limits, per-user quotas, max tokens, budgets & anomaly alarms |
| **E**levation of privilege | Agent tool call with broad IAM deletes data | Least-privilege tool roles, human approval for destructive actions, no admin roles for agents |

**OWASP Top 10 for LLM Applications (2025)** — know these names:
1. Prompt Injection (direct and **indirect** — malicious instructions hidden in retrieved documents/web pages)
2. Sensitive Information Disclosure
3. Supply Chain (models, plugins, datasets)
4. Data and Model Poisoning
5. Improper Output Handling (e.g. LLM output executed as SQL/HTML)
6. Excessive Agency (agents with too many permissions)
7. System Prompt Leakage
8. Vector and Embedding Weaknesses (cross-tenant leakage in vector DBs)
9. Misinformation (hallucinations)
10. Unbounded Consumption (cost/DoS)

Mitigations for prompt injection (no single fix exists):
- Treat all model output as **untrusted input** — validate, escape, never `eval`.
- Keep secrets/authorization **out of prompts**; enforce permissions in code, not in instructions.
- Use **Guardrails prompt attack filters**, tag user/retrieved content distinctly (e.g. input tags) so the model and guardrail know what is untrusted.
- Least-privilege tools; confirmation for sensitive actions.
- Red-team tests in the CI eval suite.

### 3.5 Incident response basics

- Have a runbook: isolate (SG change, disable access key, revoke sessions), preserve evidence (snapshots, logs), eradicate, recover, report (CERT-In 6 hours in India!).
- Automate common responses: EventBridge rule on GuardDuty finding → Lambda/SSM Automation (e.g. quarantine instance, disable compromised key).
- Use **AWS Security Incident Response** service or the customer's SOC; know the AWS Support escalation path.

```python
# EventBridge pattern for high-severity GuardDuty findings
{"source": ["aws.guardduty"], "detail-type": ["GuardDuty Finding"], "detail": {"severity": [{"numeric": [">=", 7]}]}}
```

---

## Real-world FDE scenario

**Customer**: A health-insurance TPA (third-party administrator) in Hyderabad processes hospital bills and discharge summaries (sensitive health data). Some clients are US-based employers (HIPAA in scope for that portfolio). They want a GenAI claim adjudication assistant.

**Security requirements from the CISO**:
1. Data stays in India (their regulator + client contracts).
2. Customer-managed keys, with key admins in the security team only.
3. No internet path for data.
4. Full audit of who viewed which claim and what the AI said.
5. No PHI in logs.
6. Penetration test before go-live.

**Design**:
- Region: ap-south-2 (Hyderabad) primary, ap-south-1 DR. Verified that the chosen Bedrock model is available **in-region**; cross-region inference profiles disabled via IAM (only foundation-model ARNs in-region allowed).
- KMS CMKs per data domain (claims docs, transcripts, logs), key policy with separation of duties; encryption context `{"claim_id": ...}` for audit.
- Private subnets, VPC endpoints with endpoint policies, S3 bucket policies requiring `aws:SourceVpce`; data perimeter SCP + RCP.
- Bedrock Guardrails: PII masking on outputs, denied topic "medical advice to patients", prompt attack filter; IAM condition forces guardrail ID.
- Bedrock invocation logging to a dedicated S3 bucket (CMK, Object Lock compliance mode 7 years, access only via break-glass role).
- App logs: claim IDs and token counts only; CloudWatch Logs data protection policy masks accidental PAN/Aadhaar/emails.
- Macie automated discovery on the raw documents bucket to verify classification; GuardDuty Malware Protection for S3 scans every uploaded file before processing (EventBridge on scan result).
- HIPAA portfolio: BAA accepted in AWS Artifact; Config HIPAA conformance pack; only HIPAA-eligible services used in the PHI path.
- Threat model workshop produced 23 threats; top 3 mitigated before pilot (tenant isolation tests, indirect prompt injection in uploaded documents, token abuse).

**Trade-offs**: In-region-only model choice limited them to fewer models than with cross-region inference; latency was acceptable. VPC endpoints across 3 AZs × 9 services cost ~$600/month — accepted vs. NAT + compliance exceptions. Object Lock compliance mode means logs **cannot** be deleted even by root for 7 years — confirmed with legal (GDPR-style erasure requests don't apply to this portfolio; documented).

---

## Common mistakes & how to avoid them

| Mistake | Risk | Fix |
|---|---|---|
| Removing the "root" statement from a KMS key policy without care | Key becomes unmanageable | Keep account delegation or ensure admins are in the policy; test |
| Scheduling deletion of a CMK still in use | Permanent data loss | Disable first, monitor CloudTrail for usage, long pending window |
| Using SSE-KMS on high-traffic S3 without bucket keys | KMS throttling and cost | `bucket_key_enabled=True` |
| Secrets in env vars in plain task definitions / Lambda env vars | Visible in console/API | Secrets Manager/SSM references, decrypt at runtime |
| Wildcard `bedrock:*` on `*` | Any model, any action | Specific actions and model ARNs; SCPs |
| Trusting tenant ID from client | Cross-tenant data leak | Derive from validated JWT claims server-side |
| WAF rules straight to Block | Legit long prompts blocked | Count mode first, tune |
| Enabling security services in one account only | Blind spots | Org-wide with delegated admin |
| Logging full prompts with PII | Breach via logs | Minimise; masking policies; restricted log groups |
| Assuming "Bedrock is in Mumbai" means data stays in Mumbai with inference profiles | Residency violation | Understand cross-region inference; use in-region models where required |
| Security review at the end | Project delays | Threat model in week 1; share architecture early |
| Ignoring CERT-In 6-hour reporting | Legal exposure | Include in IR runbook |

## Best practices / strategies

1. **Start with the data**: classify (public/internal/confidential/restricted) and design controls per class.
2. **Least privilege everywhere**, verified with IAM Access Analyzer policy generation and unused access findings.
3. **Multi-account** with Organizations: separate security, log archive, workloads; SCP guardrails.
4. **Encrypt everything** with CMKs for regulated data; per-domain keys; encryption context.
5. **Private by default**: no public subnets for app/data tiers; VPC endpoints with policies.
6. **Detect continuously**: GuardDuty + Security Hub + Config + Inspector + Macie org-wide.
7. **Automate response** for common findings.
8. **Guardrails + IAM conditions** for every LLM call in regulated environments.
9. **Threat model** each new feature, especially agents with tools.
10. **Prepare the security review pack**: architecture diagram, data flow, encryption matrix, IAM roles list, compliance mapping, pen-test plan, AWS Artifact reports. Reuse it across customers.

---

## Hands-on labs

> ⚠️ Costs: KMS CMK ~$1/month (prorated; schedule deletion after), Secrets Manager $0.40/secret/month, WAF ~$5/web ACL/month + $1/rule/month (prorated), GuardDuty/Macie trials. Clean up the same day.

### Lab 1 (Easy) — KMS CMK and envelope encryption

**Tasks**: Create a CMK with rotation. Run the envelope encryption code from 2.2 with an encryption context. Try decrypting with the wrong context and observe the error. Find the `GenerateDataKey` and `Decrypt` events in CloudTrail with the context.

**Acceptance criteria**: Round-trip works; wrong context fails with `InvalidCiphertextException`; CloudTrail shows `encryptionContext`.

**Cleanup**: `aws kms schedule-key-deletion --key-id <id> --pending-window-in-days 7`.

<details><summary>Solution</summary>

```python
blob = encrypt(b"claim 123 diagnosis")
try:
    kms.decrypt(CiphertextBlob=blob["encrypted_key"], EncryptionContext={"tenant": "evil"})
except kms.exceptions.InvalidCiphertextException:
    print("Context mismatch blocked decryption ✔")
```

```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=Decrypt \
  --max-results 5 --query 'Events[].CloudTrailEvent' --output text | python -m json.tool | grep -A3 encryptionContext
```
</details>

### Lab 2 (Easy–Medium) — Secrets Manager with rotation-safe client

**Tasks**: Store a fake API key in Secrets Manager. Write a Python client with a 5-minute cache using Powertools `parameters`. Rotate the value manually (`put-secret-value`) and show the app picks up the new value after cache expiry.

**Acceptance criteria**: Value changes after TTL; no API call per request (check CloudTrail count of `GetSecretValue`).

**Cleanup**: `aws secretsmanager delete-secret --secret-id lab/api-key --force-delete-without-recovery`.

<details><summary>Solution</summary>

```python
import time
from aws_lambda_powertools.utilities import parameters
for i in range(12):
    print(time.strftime("%X"), parameters.get_secret("lab/api-key", max_age=60))
    time.sleep(10)
```

In another terminal after ~20 s: `aws secretsmanager put-secret-value --secret-id lab/api-key --secret-string NEW`. Output changes within 60 s. CloudTrail shows ~2 `GetSecretValue` calls, not 12.
</details>

### Lab 3 (Medium) — WAF in front of an API with rate limiting

**Tasks**: Put the WAF web ACL from 2.5 on an ALB or API Gateway stage (reuse Module 2.9 ALB). Set the rate limit to 100 per 5 minutes. Generate traffic with `hey` and confirm 403s. Add a body size rule (block > 8 KB) in Count mode and review sampled requests.

**Acceptance criteria**: Rate-limited requests return 403; WAF metrics show `BlockedRequests`; size rule appears in sampled requests as counted.

**Cleanup**: Delete association and web ACL (`cdk destroy`).

<details><summary>Solution</summary>

Size rule:

```python
waf.CfnWebACL.RuleProperty(name="MaxBody8KB", priority=20,
    action=waf.CfnWebACL.RuleActionProperty(count={}),
    statement=waf.CfnWebACL.StatementProperty(size_constraint_statement=
        waf.CfnWebACL.SizeConstraintStatementProperty(
            field_to_match=waf.CfnWebACL.FieldToMatchProperty(body=waf.CfnWebACL.BodyProperty(oversize_handling="MATCH")),
            comparison_operator="GT", size=8192,
            text_transformations=[waf.CfnWebACL.TextTransformationProperty(priority=0, type="NONE")])),
    visibility_config=waf.CfnWebACL.VisibilityConfigProperty(
        cloud_watch_metrics_enabled=True, metric_name="maxbody", sampled_requests_enabled=True))
```

```bash
hey -n 400 -c 20 $URL/health
aws wafv2 get-sampled-requests --web-acl-arn <arn> --rule-metric-name maxbody --scope REGIONAL \
  --time-window StartTime=$(date -u -d '-1 hour' +%s),EndTime=$(date -u +%s) --max-items 10
```

Rate-based rules take ~30-60 s to start blocking after the threshold is crossed. Note: for ALB, WAF inspects only the first part of the body (default 8 KB for regional; configurable for some resources) — `oversize_handling` decides what happens beyond it.
</details>

### Lab 4 (Medium–Hard) — Detect and auto-respond

**Tasks**: Enable GuardDuty and Security Hub (trial). Generate sample findings (`create-sample-findings`). Build an EventBridge rule for severity ≥ 7 → SNS email + a Lambda that writes a summary to a DynamoDB "incidents" table. Enable Macie and run a one-time job on a bucket where you upload a CSV with fake PAN/credit-card-like test data.

**Acceptance criteria**: Email and DynamoDB item created for sample high findings; Macie finding shows sensitive data detected in the test CSV.

**Cleanup**: Disable Macie, GuardDuty (or let the trial lapse and disable), Security Hub; delete bucket, table, rule.

<details><summary>Solution</summary>

```bash
DET=$(aws guardduty list-detectors --query 'DetectorIds[0]' --output text)
aws guardduty create-sample-findings --detector-id $DET
aws macie2 create-classification-job --job-type ONE_TIME --name lab-scan \
  --s3-job-definition '{"bucketDefinitions":[{"accountId":"'$ACCOUNT'","buckets":["lab-pii-bucket"]}]}'
```

Use only **synthetic** test data (e.g. the well-known test card number 4111 1111 1111 1111). Never upload real personal data to a lab.

Lambda:

```python
import boto3, json
t = boto3.resource("dynamodb").Table("incidents")
def handler(event, context):
    d = event["detail"]
    t.put_item(Item={"id": d["id"], "type": d["type"], "severity": str(d["severity"]),
                     "account": d["accountId"], "region": d["region"]})
```

Cleanup: `aws guardduty delete-detector --detector-id $DET`, `aws macie2 disable-macie`, `aws securityhub disable-security-hub`.
</details>

### Lab 5 (Hard) — Threat model + private RAG perimeter

**Tasks**: (a) Draw the data-flow diagram of your Module 2.9 GenAI API with trust boundaries; produce a STRIDE + OWASP LLM table with ≥12 threats and mitigations. (b) Implement at least three mitigations: Bedrock VPC endpoint with model-restricted endpoint policy; IAM condition forcing a guardrail; S3 bucket policy restricted to the VPC endpoint. (c) Prove each with a negative test.

**Acceptance criteria**: Document + tests showing: calling a non-allowed model through the endpoint is denied; `Converse` without the guardrail is denied; S3 `GetObject` from outside the VPC is denied.

**Cleanup**: `cdk destroy`; remove endpoints.

<details><summary>Solution</summary>

IAM statement forcing a guardrail:

```json
{
  "Effect": "Allow",
  "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
  "Resource": "arn:aws:bedrock:ap-south-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0",
  "Condition": {"StringEquals": {"bedrock:GuardrailIdentifier": "arn:aws:bedrock:ap-south-1:123456789012:guardrail/abc123:1"}}
}
```

Also allow `bedrock:ApplyGuardrail` on the guardrail ARN. The Converse API is authorised as `bedrock:InvokeModel`, so the same condition applies.

Negative tests (pytest):

```python
import pytest, botocore
def test_converse_without_guardrail_denied(brt):
    with pytest.raises(botocore.exceptions.ClientError) as e:
        brt.converse(modelId=MODEL, messages=[{"role": "user", "content": [{"text": "hi"}]}])
    assert e.value.response["Error"]["Code"] == "AccessDeniedException"

def test_converse_with_guardrail_ok(brt):
    brt.converse(modelId=MODEL, messages=[{"role": "user", "content": [{"text": "hi"}]}],
                 guardrailConfig={"guardrailIdentifier": GR_ARN, "guardrailVersion": "1"})
```

Run S3 test from your laptop (outside VPC) — expect `AccessDenied`; from an ECS Exec shell inside the task — expect success.
</details>

---

## Interview questions

<details><summary>1. Explain envelope encryption and why KMS uses it.</summary>

KMS generates a data key; the plaintext data key encrypts the data locally (fast, any size), and the data key itself is encrypted by the KMS key and stored with the data. To decrypt, KMS decrypts the data key. Benefits: KMS keys never leave the HSM, large data isn't sent to KMS (4 KB limit), fewer KMS calls, and each object can have its own data key.
</details>

<details><summary>2. Secrets Manager or Parameter Store — how do you choose?</summary>

Secrets Manager for credentials needing rotation, cross-account sharing, or multi-region replication (paid per secret). Parameter Store for configuration and simple secrets (SecureString) at low/no cost, hierarchies, no built-in rotation. Both encrypt with KMS and integrate with ECS/Lambda.
</details>

<details><summary>3. How do you keep a GenAI workload's data private and inside India?</summary>

Deploy in ap-south-1/ap-south-2; use in-region Bedrock models (avoid or restrict cross-region/global inference profiles via IAM); private subnets with VPC interface endpoints and endpoint policies; S3/KMS policies restricting access to the VPC endpoint and organization; SCP/Control Tower region deny; disable cross-region replication outside India; CMKs; invocation logs and backups in Indian regions; document with compliance (RBI/DPDP/sectoral).
</details>

<details><summary>4. What does each of GuardDuty, Security Hub, Config, Macie and Inspector do?</summary>

GuardDuty: threat detection from logs and runtime signals. Security Hub: aggregates findings and checks against standards (posture). Config: resource inventory, configuration history, compliance rules and remediation. Macie: discovers sensitive data in S3. Inspector: vulnerability scanning of EC2, ECR images and Lambda.
</details>

<details><summary>5. How would you mitigate prompt injection in a RAG app with tools?</summary>

Defence in depth: treat retrieved content and outputs as untrusted; separate system instructions from user/retrieved content; Bedrock Guardrails prompt-attack filters; least-privilege tool permissions enforced in code; human confirmation for sensitive actions; output validation (schemas, allow-lists); no secrets in prompts; per-tenant data filters enforced server-side; red-team evaluation in CI; monitoring for anomalies.
</details>

<details><summary>6. What is a KMS key policy and how does it interact with IAM?</summary>

A resource policy attached to every KMS key that is the primary access control. IAM policies grant KMS permissions only if the key policy allows the account to delegate (the "root" statement). Cross-account use requires both the key policy allowing the external account and IAM permissions in that account. Grants provide temporary, scoped permissions used by AWS services.
</details>

<details><summary>7. A customer asks "Is Bedrock HIPAA compliant?" How do you answer?</summary>

Compliance is shared: Bedrock is a HIPAA-eligible service, which means it can be used to process PHI **after** the customer signs the AWS BAA and configures it properly (encryption, access control, logging, only eligible services in the PHI flow). AWS doesn't "make" the workload compliant; the customer's controls and processes do. Point to AWS Services in Scope and AWS Artifact.
</details>

<details><summary>8. What is a data perimeter on AWS?</summary>

A set of preventive controls ensuring only trusted identities access trusted resources from expected networks: SCPs (identity side), resource-based policies and RCPs (resource side, e.g. `aws:PrincipalOrgID`), and VPC endpoint policies / `aws:SourceVpce` conditions (network side). It prevents data exfiltration even with valid credentials.
</details>

<details><summary>9. Walk through STRIDE for a multi-tenant chatbot.</summary>

Spoofing (stolen tokens → MFA, short-lived JWTs), Tampering (poisoned KB docs → controlled ingestion, scanning), Repudiation (audit logs), Information disclosure (cross-tenant retrieval → server-side tenant filters, separate indexes), DoS/denial of wallet (rate limits, token caps, budgets), Elevation (over-privileged agent tools → least privilege, approvals).
</details>

## Self-check

1. What's the maximum plaintext size for `kms:Encrypt`?
2. What does `kms:ViaService` restrict?
3. Which S3 condition key enforces HTTPS?
4. Under RBI's 2018 directive, where must payment system data be stored?
5. Which AWS service do you use to download a SOC 2 report or accept the BAA?

<details><summary>Answers</summary>

1. 4 KB.
2. That the key can only be used when the request comes through a specified AWS service (e.g. S3 in a region).
3. `aws:SecureTransport`.
4. Only in India.
5. AWS Artifact.
</details>

## Further reading

- AWS Shared Responsibility Model — https://aws.amazon.com/compliance/shared-responsibility-model/
- AWS KMS Developer Guide — https://docs.aws.amazon.com/kms/latest/developerguide/overview.html
- KMS key policies — https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html
- AWS Secrets Manager — https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html
- Systems Manager Parameter Store — https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html
- AWS WAF Developer Guide — https://docs.aws.amazon.com/waf/latest/developerguide/waf-chapter.html
- Amazon GuardDuty — https://docs.aws.amazon.com/guardduty/latest/ug/what-is-guardduty.html
- AWS Security Hub — https://docs.aws.amazon.com/securityhub/latest/userguide/what-is-securityhub.html
- Amazon Macie — https://docs.aws.amazon.com/macie/latest/user/what-is-macie.html
- Amazon Cognito — https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html
- Data perimeters on AWS — https://docs.aws.amazon.com/whitepapers/latest/building-a-data-perimeter-on-aws/building-a-data-perimeter-on-aws.html
- Amazon Bedrock security — https://docs.aws.amazon.com/bedrock/latest/userguide/security.html
- Bedrock Guardrails — https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html
- AWS Services in Scope by Compliance Program — https://aws.amazon.com/compliance/services-in-scope/
- AWS compliance programs (incl. India-specific programs) — https://aws.amazon.com/compliance/programs/
- AWS Artifact — https://docs.aws.amazon.com/artifact/latest/ug/what-is-aws-artifact.html
- AWS Security Reference Architecture — https://docs.aws.amazon.com/prescriptive-guidance/latest/security-reference-architecture/welcome.html
