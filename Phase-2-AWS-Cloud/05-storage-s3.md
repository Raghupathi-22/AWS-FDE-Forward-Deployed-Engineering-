# Module 2.5 — Storage with Amazon S3

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 9 hours

## Why this matters for an FDE

In almost every GenAI project, the customer's knowledge lives in S3: PDFs, call transcripts, scanned claim forms, product catalogs. S3 is the source for Bedrock Knowledge Bases, the landing zone for data lakes, the store for model artifacts and the place where audit logs go. Customers will ask: "Is our data encrypted with our own key?", "Can anyone outside the bank read it?", "How do users upload 2 GB files from the browser?", "Why is our S3 bill growing?". Getting S3 security and lifecycle right is one of the fastest ways to win the trust of a customer's security team.

## Learning objectives

- [ ] Explain buckets, objects, keys, prefixes and the S3 consistency model
- [ ] Choose storage classes and write lifecycle rules
- [ ] Use versioning, Object Lock and replication for data protection
- [ ] Configure encryption (SSE-S3, SSE-KMS, DSSE-KMS, bucket keys) and enforce it
- [ ] Write bucket policies (TLS only, VPC endpoint only, org only) and use Block Public Access
- [ ] Generate presigned URLs for download and upload
- [ ] Upload large files with multipart upload and the transfer manager
- [ ] Trigger processing with event notifications and EventBridge
- [ ] Design S3 as a data lake (partitioning, formats, Athena, S3 Tables) and tune performance

---

## Part 1 — Basics

### 1.1 Buckets and objects

Analogy: S3 is an infinitely large, very reliable warehouse. A **bucket** is a named section of the warehouse; an **object** is a box with a label (the **key**), the contents (data, up to 5 TB) and a sticker of metadata.

- Bucket names are **globally unique**, 3-63 chars, lowercase, DNS-compatible. A bucket lives in one Region.
- There are no real folders. `invoices/2026/01/a.pdf` is one key; the console shows `/` as folders. The part before the object name is called a **prefix**.
- **Durability**: 99.999999999% (11 nines) for standard classes, stored across ≥3 AZs (except One Zone classes).
- **Consistency**: strong read-after-write for PUT, DELETE and LIST (since Dec 2020).
- Default limits: 10,000 general purpose buckets per account (raised from 100 in 2024; can request up to 1 million).

Bucket types:

| Type | What | Use |
|---|---|---|
| General purpose | Classic S3 | 99% of use cases |
| Directory buckets (S3 Express One Zone) | Single-AZ, single-digit-ms latency | ML training data, high-rate small reads |
| Table buckets (S3 Tables) | Managed Apache Iceberg tables | Analytics tables queried by Athena/Spark |
| Vector buckets (S3 Vectors) | Native vector storage and similarity search (preview July 2025, GA Dec 2025) | Low-cost vector store for RAG |

### 1.2 First commands

```bash
BUCKET=fde-lab-$(aws sts get-caller-identity --query Account --output text)-aps1
aws s3 mb s3://$BUCKET --region ap-south-1
echo "hello s3" > hello.txt
aws s3 cp hello.txt s3://$BUCKET/docs/hello.txt
aws s3 ls s3://$BUCKET --recursive --human-readable
aws s3 sync ./local-folder s3://$BUCKET/data/ --exclude "*.tmp"
aws s3api head-object --bucket $BUCKET --key docs/hello.txt
aws s3 rm s3://$BUCKET/docs/hello.txt
```

`aws s3` = high-level commands (cp, sync, ls). `aws s3api` = 1:1 with the API (for policies, versioning, etc.).

boto3:
```python
import boto3
s3 = boto3.client("s3", region_name="ap-south-1")
bucket = "fde-lab-111122223333-aps1"

s3.put_object(Bucket=bucket, Key="docs/note.txt", Body=b"hi", ContentType="text/plain",
              Metadata={"source": "lab"})
obj = s3.get_object(Bucket=bucket, Key="docs/note.txt")
print(obj["Body"].read().decode(), obj["Metadata"])

for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix="docs/"):
    for o in page.get("Contents", []):
        print(o["Key"], o["Size"], o["StorageClass"])
```

### 1.3 Default security (since 2023)

New buckets have by default:
- **Block Public Access** ON (all four settings)
- **Object Ownership = Bucket owner enforced** (ACLs disabled)
- **SSE-S3 encryption** for all new objects

Keep these on. Use bucket policies, not ACLs. Also turn on **account-level Block Public Access**:

```bash
aws s3control put-public-access-block --account-id 111122223333 \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
```

For public websites, put **CloudFront with Origin Access Control (OAC)** in front of a private bucket instead of making the bucket public.

### 1.4 Storage classes

| Class | Retrieval | Min duration | Min size billing | AZs | Use |
|---|---|---|---|---|---|
| S3 Standard | ms | — | — | ≥3 | Hot data |
| S3 Intelligent-Tiering | ms (archive tiers optional) | — | Objects <128 KB not auto-tiered | ≥3 | **Unknown/changing access — great default for data lakes and RAG corpora** |
| S3 Standard-IA | ms, retrieval fee | 30 days | 128 KB | ≥3 | Accessed monthly |
| S3 One Zone-IA | ms, retrieval fee | 30 days | 128 KB | 1 | Re-creatable data |
| S3 Express One Zone | single-digit ms | — | — | 1 | Latency-critical, high request rates |
| Glacier Instant Retrieval | ms, higher retrieval fee | 90 days | 128 KB | ≥3 | Quarterly access archives (medical images) |
| Glacier Flexible Retrieval | minutes-12 h | 90 days | — | ≥3 | Backups |
| Glacier Deep Archive | 12-48 h | 180 days | — | ≥3 | Compliance archives (7-10 years) — cheapest |

Rough price idea (ap-south-1/us-east-1, check pricing page): Standard ~USD 0.023-0.025/GB-month; Deep Archive ~USD 0.001/GB-month. **Requests and data transfer out also cost money** — for small objects, request cost can exceed storage cost.

Free tier warning: legacy free tier included 5 GB Standard for 12 months; new accounts use credits. Data transfer **into** S3 is free; data **out** to the internet is charged (first 100 GB/month free across AWS).

### 1.5 Versioning

Versioning keeps every version of an object. A DELETE adds a **delete marker** (object looks gone, but old versions remain). Protects against accidental overwrite/delete and ransomware (combined with MFA delete or Object Lock).

```bash
aws s3api put-bucket-versioning --bucket $BUCKET --versioning-configuration Status=Enabled
aws s3api list-object-versions --bucket $BUCKET --prefix docs/
aws s3api get-object --bucket $BUCKET --key docs/hello.txt --version-id <id> old.txt
```

Once enabled, versioning can only be **suspended**, not disabled. Old versions cost storage — always pair with lifecycle rules for noncurrent versions.

---

## Part 2 — Intermediate

### 2.1 Lifecycle rules

```json
{
  "Rules": [
    {
      "ID": "raw-docs-tiering",
      "Filter": {"Prefix": "raw/"},
      "Status": "Enabled",
      "Transitions": [
        {"Days": 30, "StorageClass": "STANDARD_IA"},
        {"Days": 180, "StorageClass": "GLACIER_IR"},
        {"Days": 365, "StorageClass": "DEEP_ARCHIVE"}
      ],
      "NoncurrentVersionTransitions": [{"NoncurrentDays": 30, "StorageClass": "GLACIER_IR"}],
      "NoncurrentVersionExpiration": {"NoncurrentDays": 90, "NewerNoncurrentVersions": 3}
    },
    {
      "ID": "tmp-cleanup",
      "Filter": {"Prefix": "tmp/"},
      "Status": "Enabled",
      "Expiration": {"Days": 7}
    },
    {
      "ID": "abort-incomplete-mpu",
      "Filter": {},
      "Status": "Enabled",
      "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7}
    },
    {
      "ID": "remove-expired-delete-markers",
      "Filter": {},
      "Status": "Enabled",
      "Expiration": {"ExpiredObjectDeleteMarker": true}
    }
  ]
}
```
```bash
aws s3api put-bucket-lifecycle-configuration --bucket $BUCKET --lifecycle-configuration file://lifecycle.json
```

Tips:
- **Always** include `AbortIncompleteMultipartUpload` — failed uploads leave invisible parts that you pay for.
- Transitions have costs per request; transitioning millions of tiny objects can cost more than it saves. Since 2024, objects smaller than 128 KB are by default not transitioned.
- Use **S3 Storage Lens** and **Storage Class Analysis** to see access patterns before designing rules.

### 2.2 Encryption

| Option | Key managed by | Audit of key use | Cost | When |
|---|---|---|---|---|
| SSE-S3 (AES-256) | AWS, fully | No | Free | Default, non-sensitive |
| SSE-KMS (AWS managed key `aws/s3`) | AWS KMS | Yes (CloudTrail) | KMS requests | Rarely chosen now; cannot use cross-account |
| **SSE-KMS (customer managed key)** | You control policy, rotation | Yes | USD 1/key-month + requests | **Regulated customers: banks, healthcare** |
| DSSE-KMS | Two layers of encryption | Yes | Higher | Specific compliance (e.g. US gov) |
| SSE-C | You provide key per request | You | — | Rare |
| Client-side | You encrypt before upload | You | — | End-to-end needs |

**S3 Bucket Keys**: reduce KMS request costs by up to 99% for SSE-KMS by using a bucket-level data key. Turn it on.

```bash
aws s3api put-bucket-encryption --bucket $BUCKET --server-side-encryption-configuration '{
  "Rules": [{
    "ApplyServerSideEncryptionByDefault": {
      "SSEAlgorithm": "aws:kms",
      "KMSMasterKeyID": "arn:aws:kms:ap-south-1:111122223333:key/1234abcd-12ab-34cd-56ef-1234567890ab"
    },
    "BucketKeyEnabled": true
  }]
}'
```

Remember: with SSE-KMS the reader needs `kms:Decrypt` and the writer needs `kms:GenerateDataKey` — in IAM **and** allowed by the key policy (see Module 2.2).

### 2.3 Bucket policies — common patterns

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyNonTLS",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": ["arn:aws:s3:::acme-docs-prod", "arn:aws:s3:::acme-docs-prod/*"],
      "Condition": {"Bool": {"aws:SecureTransport": "false"}}
    },
    {
      "Sid": "DenyOutsideOrg",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": ["arn:aws:s3:::acme-docs-prod", "arn:aws:s3:::acme-docs-prod/*"],
      "Condition": {
        "StringNotEquals": {"aws:PrincipalOrgID": "o-abc123xyz"},
        "BoolIfExists": {"aws:PrincipalIsAWSService": "false"}
      }
    },
    {
      "Sid": "DataOnlyViaVpce",
      "Effect": "Deny",
      "Principal": "*",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::acme-docs-prod/*",
      "Condition": {
        "StringNotEquals": {"aws:SourceVpce": "vpce-0a1b2c3d4e5f"},
        "ArnNotLike": {"aws:PrincipalArn": "arn:aws:iam::111122223333:role/BreakGlass"}
      }
    },
    {
      "Sid": "AllowKnowledgeBaseRole",
      "Effect": "Allow",
      "Principal": {"AWS": "arn:aws:iam::111122223333:role/bedrock-kb-role"},
      "Action": ["s3:GetObject", "s3:ListBucket"],
      "Resource": ["arn:aws:s3:::acme-docs-prod", "arn:aws:s3:::acme-docs-prod/*"]
    }
  ]
}
```

Warning: a `aws:SourceVpce` deny will also block the **console** and AWS services that access the bucket from outside your VPC (e.g. Bedrock Knowledge Bases ingestion reads S3 as the service role, not via your VPC endpoint). Test carefully and add exceptions for specific roles. Many teams put this kind of rule only on very sensitive buckets.

**S3 Access Points**: named endpoints with their own policies per application/team (e.g. `analytics-ap`, `chatbot-ap`), and can be restricted to a VPC. Simplifies a huge bucket policy. **Access Grants** map corporate directory identities (via Identity Center) to S3 prefixes for end-user data access.

### 2.4 Presigned URLs

A presigned URL lets someone without AWS credentials download or upload **one object** for a limited time, using **your** permissions.

```python
import boto3
from botocore.config import Config

s3 = boto3.client("s3", region_name="ap-south-1",
                  config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}))
bucket = "acme-docs-prod"

# Download link valid 15 minutes
url = s3.generate_presigned_url("get_object",
    Params={"Bucket": bucket, "Key": "reports/q3.pdf",
            "ResponseContentDisposition": 'attachment; filename="q3.pdf"'},
    ExpiresIn=900)

# Browser upload with constraints (size, content type) using presigned POST
post = s3.generate_presigned_post(
    Bucket=bucket, Key="uploads/${filename}",
    Fields={"Content-Type": "application/pdf"},
    Conditions=[{"Content-Type": "application/pdf"},
                ["content-length-range", 1, 50 * 1024 * 1024],
                ["starts-with", "$key", "uploads/"]],
    ExpiresIn=600)
print(post["url"], post["fields"])
```

```bash
aws s3 presign s3://acme-docs-prod/reports/q3.pdf --expires-in 900
```

Important facts:
- The URL is valid only as long as the **credentials that signed it**. If signed by a Lambda role (temporary credentials), it expires when the session expires, even if `ExpiresIn` is longer. Max 7 days with IAM user keys.
- Anyone with the URL can use it — treat it like a password; use short expiry.
- For browser uploads, configure **CORS** on the bucket.

```json
[{"AllowedOrigins": ["https://app.acme.com"], "AllowedMethods": ["PUT", "POST", "GET"],
  "AllowedHeaders": ["*"], "ExposeHeaders": ["ETag"], "MaxAgeSeconds": 3000}]
```

### 2.5 Multipart upload

Required for objects > 5 GB (single PUT max), recommended > 100 MB. Parts 5 MB-5 GB, up to 10,000 parts. Benefits: parallel uploads, retry only failed parts, start before the file is complete.

boto3 transfer manager does it automatically:
```python
import boto3
from boto3.s3.transfer import TransferConfig

cfg = TransferConfig(multipart_threshold=64 * 1024 * 1024,
                     multipart_chunksize=64 * 1024 * 1024,
                     max_concurrency=10, use_threads=True)
s3 = boto3.client("s3")
s3.upload_file("big-model.safetensors", "acme-models", "llm/v3/model.safetensors",
               Config=cfg, ExtraArgs={"ChecksumAlgorithm": "SHA256"})
s3.download_file("acme-models", "llm/v3/model.safetensors", "/mnt/nvme/model.safetensors", Config=cfg)
```

The AWS CLI also uses multipart automatically (`aws configure set default.s3.max_concurrent_requests 20`). For very high throughput (e.g. loading model weights on GPU instances), use the **AWS CRT-based transfer client** (`pip install "boto3[crt]"`), which the CLI and boto3 can use automatically on supported instance types, or **Mountpoint for Amazon S3**.

Low-level flow (useful for browser uploads of huge files with presigned part URLs): `create_multipart_upload` → `upload_part` (presign each) → `complete_multipart_upload` with part ETags.

### 2.6 Event notifications

```
 PUT uploads/claim123.pdf
        │
        ▼
 S3 ──► (A) Direct notification → Lambda / SQS / SNS      (simple, per prefix/suffix filter)
   └──► (B) EventBridge (enable once per bucket)           (rich filters, many targets, replay, archive)
```

```bash
aws s3api put-bucket-notification-configuration --bucket $BUCKET --notification-configuration '{
  "LambdaFunctionConfigurations": [{
    "LambdaFunctionArn": "arn:aws:lambda:ap-south-1:111122223333:function:ingest-doc",
    "Events": ["s3:ObjectCreated:*"],
    "Filter": {"Key": {"FilterRules": [{"Name": "prefix", "Value": "uploads/"}, {"Name": "suffix", "Value": ".pdf"}]}}
  }],
  "EventBridgeConfiguration": {}
}'
# Lambda needs a resource policy allowing s3.amazonaws.com with SourceArn/SourceAccount
aws lambda add-permission --function-name ingest-doc --statement-id s3invoke \
  --action lambda:InvokeFunction --principal s3.amazonaws.com \
  --source-arn arn:aws:s3:::$BUCKET --source-account 111122223333
```

Lambda handler (note: keys are URL-encoded in events):
```python
import urllib.parse

def handler(event, context):
    for rec in event["Records"]:
        bucket = rec["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(rec["s3"]["object"]["key"])
        size = rec["s3"]["object"].get("size")
        print(f"New object s3://{bucket}/{key} ({size} bytes)")
```

Notes: delivery is **at least once** — make processing idempotent. Avoid infinite loops: never write output to the same prefix that triggers the function. For production pipelines, prefer **S3 → SQS → Lambda** (buffering, retries, DLQ) or EventBridge.

---

## Part 3 — Advanced / Production

### 3.1 S3 as a data lake

```
 Sources (apps, DB CDC, logs, docs)
        │ Kinesis Firehose / DMS / Glue / Lambda
        ▼
 s3://acme-lake/
   raw/        (immutable, original format, JSON/CSV/PDF)
   curated/    (cleaned, Parquet/Iceberg, partitioned)
   analytics/  (aggregates for BI)
   genai/      (chunks, embeddings, KB sources)
        │
        ├─ AWS Glue Data Catalog (schemas) ── Lake Formation (fine-grained permissions)
        ├─ Amazon Athena (SQL, pay per TB scanned)
        ├─ EMR / Glue Spark, Redshift Spectrum
        └─ Bedrock Knowledge Bases / SageMaker
```

Rules:
- **Columnar formats** (Parquet/ORC) + compression → 10-100× less data scanned by Athena.
- **Partition** by query filters: `curated/transactions/year=2026/month=01/day=15/`. Avoid too many tiny partitions.
- File sizes ~128 MB-1 GB; compact small files.
- **Apache Iceberg** tables (via Glue/Athena or **S3 Tables** with automatic compaction) give ACID updates, time travel and schema evolution.
- **Lake Formation** for column/row-level security across Athena, Redshift, EMR.

```sql
-- Athena
CREATE EXTERNAL TABLE claims (
  claim_id string, amount double, status string)
PARTITIONED BY (dt string)
STORED AS PARQUET
LOCATION 's3://acme-lake/curated/claims/';
MSCK REPAIR TABLE claims;   -- or use partition projection
SELECT status, count(*) FROM claims WHERE dt = '2026-01-15' GROUP BY status;
```

### 3.2 Performance

- Each prefix supports at least **3,500 PUT/COPY/POST/DELETE** and **5,500 GET/HEAD** requests per second. Scale beyond by spreading keys across multiple prefixes (S3 partitions automatically, but sudden spikes may see `503 SlowDown` — retry with backoff).
- Use **byte-range GETs** to download parts of big objects in parallel.
- **Multipart** for large uploads; **Transfer Acceleration** for long-distance uploads (e.g. users in Europe uploading to Mumbai).
- **S3 Express One Zone** for ML training reads (up to 10× faster, lower request cost), co-located in the same AZ as compute.
- **Mountpoint for Amazon S3** to read S3 like a local file system (great for training data and model loading; not a full POSIX FS).
- **CloudFront** to cache downloads near users.
- **S3 Select** is no longer available to new customers (since 2024) — use Athena instead.

### 3.3 Data protection & compliance

| Feature | Protects against | Notes |
|---|---|---|
| Versioning | Accidental overwrite/delete | Needed for replication and Object Lock |
| MFA Delete | Deleting versions without MFA | Root-only to enable; rarely used now |
| **Object Lock** (Governance/Compliance mode, legal hold) | Ransomware, regulator WORM rules (SEC 17a-4, RBI retention) | Compliance mode: **nobody** can delete before retention, not even root |
| Replication (SRR/CRR) | Region failure, account compromise | Replicate to another account with ownership override; RTC for 15-min SLA |
| AWS Backup for S3 | Point-in-time restore | Central backup policies |
| Macie | Unknown sensitive data (PII, PAN, Aadhaar-like patterns via custom identifiers) | Scans buckets |
| CloudTrail data events | Who read which object | Costs per event — enable on sensitive buckets |
| Server access logs | Request logs | Cheaper, best-effort |

Cross-Region replication to a DR account:
```json
{
  "Role": "arn:aws:iam::111122223333:role/s3-replication",
  "Rules": [{
    "ID": "dr", "Status": "Enabled", "Priority": 1,
    "Filter": {"Prefix": "critical/"},
    "DeleteMarkerReplication": {"Status": "Disabled"},
    "Destination": {
      "Bucket": "arn:aws:s3:::acme-docs-dr-hyd",
      "Account": "444455556666",
      "AccessControlTranslation": {"Owner": "Destination"},
      "EncryptionConfiguration": {"ReplicaKmsKeyID": "arn:aws:kms:ap-south-2:444455556666:key/abcd..."},
      "StorageClass": "STANDARD_IA"
    },
    "SourceSelectionCriteria": {"SseKmsEncryptedObjects": {"Status": "Enabled"}}
  }]
}
```
Replication applies only to new objects; use **S3 Batch Replication** for existing ones.

### 3.4 S3 Batch Operations and inventory

For billions of objects: **S3 Inventory** (daily CSV/Parquet list) → **Batch Operations** job (copy, tag, restore from Glacier, invoke Lambda, replicate, change encryption). Example uses: re-encrypt a bucket with a new KMS key; tag all PII objects found by Macie.

### 3.5 S3 for GenAI workloads

- **Bedrock Knowledge Bases**: S3 is the most common data source. Use prefixes per tenant/department and **metadata files** (`doc.pdf.metadata.json`) for filtering at retrieval time.
- Keep **raw** documents and **processed** chunks separately; version processed outputs by pipeline version (`chunks/v3/...`).
- Store model artifacts and evaluation datasets with versioning on.
- **S3 Vectors** for very large, cost-sensitive vector indexes where query latency of ~100s of ms is fine (also integrates with Bedrock Knowledge Bases and OpenSearch).
- For PII: Macie scanning + Bedrock Guardrails; strict bucket policies.

### 3.6 Complete CDK: secure document bucket with ingestion Lambda

```python
from aws_cdk import (Stack, Duration, RemovalPolicy, aws_s3 as s3, aws_kms as kms,
                     aws_lambda as _lambda, aws_sqs as sqs, aws_s3_notifications as s3n,
                     aws_lambda_event_sources as les)
from constructs import Construct

class DocStoreStack(Stack):
    def __init__(self, scope: Construct, cid: str, **kw):
        super().__init__(scope, cid, **kw)
        key = kms.Key(self, "DocsKey", enable_key_rotation=True, alias="alias/docs")

        bucket = s3.Bucket(self, "Docs",
            encryption=s3.BucketEncryption.KMS, encryption_key=key, bucket_key_enabled=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            object_ownership=s3.ObjectOwnership.BUCKET_OWNER_ENFORCED,
            enforce_ssl=True, versioned=True,
            lifecycle_rules=[
                s3.LifecycleRule(abort_incomplete_multipart_upload_after=Duration.days(7)),
                s3.LifecycleRule(noncurrent_version_expiration=Duration.days(90)),
                s3.LifecycleRule(prefix="raw/", transitions=[
                    s3.Transition(storage_class=s3.StorageClass.INTELLIGENT_TIERING,
                                  transition_after=Duration.days(0))]),
            ],
            removal_policy=RemovalPolicy.RETAIN)

        dlq = sqs.Queue(self, "Dlq", retention_period=Duration.days(14))
        queue = sqs.Queue(self, "Ingest", visibility_timeout=Duration.minutes(6),
                          dead_letter_queue=sqs.DeadLetterQueue(queue=dlq, max_receive_count=3),
                          enforce_ssl=True)
        bucket.add_event_notification(s3.EventType.OBJECT_CREATED, s3n.SqsDestination(queue),
                                      s3.NotificationKeyFilter(prefix="raw/"))

        fn = _lambda.Function(self, "Processor", runtime=_lambda.Runtime.PYTHON_3_12,
            handler="app.handler", code=_lambda.Code.from_asset("src"),
            timeout=Duration.minutes(1), memory_size=1024,
            environment={"BUCKET": bucket.bucket_name})
        fn.add_event_source(les.SqsEventSource(queue, batch_size=5, report_batch_item_failures=True))
        bucket.grant_read(fn, "raw/*")
        bucket.grant_put(fn, "processed/*")
```

---

## Real-world FDE scenario

**Customer:** A private hospital chain in South India wants a GenAI assistant over 12 years of discharge summaries and radiology reports (~40 TB, 30 million objects) for doctors.

**Requirements:** Data stays in India; encryption with hospital-controlled keys; immutable retention of medical records for the legally required period; no public access ever; minimize cost because 90% of documents are rarely read.

**Decisions:**
1. **Buckets**: `records-raw` (original scans, Object Lock compliance mode with the hospital's legal retention period, versioning), `records-processed` (OCR text, chunks), `records-kb` (curated for Bedrock Knowledge Bases, with metadata JSON per document for department and year filters).
2. **Encryption**: SSE-KMS with customer managed keys per bucket, bucket keys on (KMS request cost dropped from an estimated USD 1,200/month to under USD 20). Key policy allows decrypt only to the ingestion role, KB role, and break-glass role.
3. **Storage classes**: raw scans → Intelligent-Tiering with Archive Instant Access; deep archive tier not used because doctors occasionally need old scans within minutes. Processed text in Standard (small, hot).
4. **Migration**: 40 TB from on-prem PACS/NAS via **AWS DataSync** over the existing Direct Connect, with checksum verification; small object count problem solved by DataSync's parallelism.
5. **Ingestion**: S3 → SQS → Lambda (Textract for OCR) → `processed/`. One mistake caught in testing: the Lambda wrote outputs to a prefix that also matched the trigger → recursive loop. Lambda's recursive loop detection stopped it, and the prefix filter was fixed.
6. **Audit**: CloudTrail data events only on `records-raw` and `records-kb` (cost trade-off), Macie monthly scan on `processed/`.

**Trade-off discussed with the customer:** Object Lock compliance mode means even a mistaken upload cannot be deleted until retention ends. The hospital accepted this for `records-raw` only; other buckets use governance mode.

## Common mistakes & how to avoid them

| Mistake | Impact | How to avoid |
|---|---|---|
| Making a bucket public to share files | Data breach | Presigned URLs or CloudFront + OAC; keep Block Public Access |
| Using ACLs | Confusing, legacy permissions | Bucket owner enforced; policies only |
| No `AbortIncompleteMultipartUpload` rule | Paying for invisible parts | Lifecycle rule on every bucket |
| Versioning without noncurrent expiration | Storage grows forever | Noncurrent version lifecycle rules |
| SSE-KMS without bucket keys at high request rates | Large KMS bill, KMS throttling | `BucketKeyEnabled: true` |
| Forgetting KMS permissions for readers | AccessDenied | Grant `kms:Decrypt` in IAM + key policy |
| Lambda writes to the prefix that triggers it | Infinite loop, cost | Separate input/output prefixes or buckets |
| Not URL-decoding keys in events | `NoSuchKey` for files with spaces | `urllib.parse.unquote_plus` |
| Long-lived presigned URLs | Leaked links work for days | Short expiry; sign with short sessions |
| Millions of tiny files in a data lake | Slow, expensive queries | Compact to ~128 MB+ Parquet/Iceberg |
| `aws s3 rm --recursive` on the wrong bucket | Data loss | Versioning, Object Lock, least privilege on deletes |

## Best practices / strategies

- **Security**: Block Public Access at account level; ACLs disabled; TLS-only and org-only bucket policies; SSE-KMS with CMK for sensitive data; Access Points per app; Macie for PII; CloudTrail data events for critical buckets.
- **Cost**: Intelligent-Tiering for unknown patterns; lifecycle for logs/tmp; abort incomplete MPU; avoid tiny objects in IA/Glacier; gateway endpoints to avoid NAT charges; use Storage Lens dashboards; watch request costs.
- **Reliability**: Versioning + replication for critical data; Object Lock for ransomware/regulatory; test restore.
- **Performance**: parallelize with prefixes, multipart and byte ranges; CRT client/Mountpoint for big data; Express One Zone for latency-critical ML.
- **Design**: separate buckets per data classification and lifecycle; consistent key naming (`domain/dataset/version/partition/file`); tag buckets.
- **Events**: S3 → SQS → Lambda with DLQ and idempotency for robust pipelines.

## Hands-on labs

### Lab 1 (Easy) — Bucket basics with versioning

**Tasks**: Create a bucket, enable versioning, upload `a.txt` three times with different content, delete it, then restore the second version.

**Acceptance criteria**: `list-object-versions` shows 3 versions + 1 delete marker; restored object contains version 2's content.

**Cleanup**: Delete all versions and the bucket.

<details><summary>Solution</summary>

```bash
aws s3 mb s3://$BUCKET
aws s3api put-bucket-versioning --bucket $BUCKET --versioning-configuration Status=Enabled
for v in one two three; do echo $v > a.txt; aws s3 cp a.txt s3://$BUCKET/a.txt; done
aws s3 rm s3://$BUCKET/a.txt
aws s3api list-object-versions --bucket $BUCKET --query "{V:Versions[].[VersionId,IsLatest],D:DeleteMarkers[].VersionId}"
V2=$(aws s3api list-object-versions --bucket $BUCKET --query "Versions[1].VersionId" --output text)  # versions are newest first
aws s3api copy-object --bucket $BUCKET --key a.txt --copy-source "$BUCKET/a.txt?versionId=$V2"
aws s3 cp s3://$BUCKET/a.txt -   # two
```
Cleanup (Python, deletes all versions):
```python
import boto3; b = boto3.resource("s3").Bucket("YOUR_BUCKET"); b.object_versions.delete(); b.delete()
```
</details>

### Lab 2 (Medium) — Secure bucket: KMS + TLS-only + lifecycle

**Tasks**: Create a KMS key, set default SSE-KMS with bucket key, apply a TLS-only bucket policy, add lifecycle rules (tmp/ expire 1 day, abort MPU 7 days). Verify an upload shows `ServerSideEncryption: aws:kms`.

**Acceptance criteria**: `head-object` shows KMS key ID and `BucketKeyEnabled: true`; `curl http://` (non-TLS) request with presigned URL fails.

**Cleanup**: Empty and delete bucket; schedule key deletion (`aws kms schedule-key-deletion --pending-window-in-days 7`).

<details><summary>Solution</summary>

```bash
KEY=$(aws kms create-key --description lab-s3 --query KeyMetadata.Arn --output text)
aws s3api put-bucket-encryption --bucket $BUCKET --server-side-encryption-configuration \
 "{\"Rules\":[{\"ApplyServerSideEncryptionByDefault\":{\"SSEAlgorithm\":\"aws:kms\",\"KMSMasterKeyID\":\"$KEY\"},\"BucketKeyEnabled\":true}]}"
# policy: use the DenyNonTLS statement from 2.3 with your bucket name
aws s3api put-bucket-policy --bucket $BUCKET --policy file://tls-only.json
aws s3api put-bucket-lifecycle-configuration --bucket $BUCKET --lifecycle-configuration file://lifecycle.json
aws s3 cp a.txt s3://$BUCKET/a.txt
aws s3api head-object --bucket $BUCKET --key a.txt
```
</details>

### Lab 3 (Medium) — Presigned upload from a "browser"

**Tasks**: Write a Python script that generates a presigned POST for `uploads/` with 5 MB max and PDF only. Use `requests` to upload a PDF (should succeed) and a 6 MB file (should fail with `EntityTooLarge`).

**Acceptance criteria**: Status 204 for the valid upload; 400 for the large one.

**Cleanup**: Delete uploaded objects.

<details><summary>Solution</summary>

```python
import boto3, requests, os
s3 = boto3.client("s3", region_name="ap-south-1")
post = s3.generate_presigned_post(Bucket=os.environ["BUCKET"], Key="uploads/${filename}",
    Fields={"Content-Type": "application/pdf"},
    Conditions=[{"Content-Type": "application/pdf"}, ["content-length-range", 1, 5 * 1024 * 1024],
                ["starts-with", "$key", "uploads/"]], ExpiresIn=300)
with open("small.pdf", "rb") as f:
    r = requests.post(post["url"], data=post["fields"], files={"file": ("small.pdf", f)})
print(r.status_code)   # 204
with open("big.bin", "wb") as f: f.write(os.urandom(6 * 1024 * 1024))
with open("big.bin", "rb") as f:
    r = requests.post(post["url"], data=post["fields"], files={"file": ("big.pdf", f)})
print(r.status_code, r.text[:200])   # 400 EntityTooLarge
```
</details>

### Lab 4 (Hard) — Event-driven document pipeline with CDK

**Tasks**: Deploy `DocStoreStack` (section 3.6) with a `src/app.py` that reads each new `raw/*.txt` object from the SQS batch, converts text to uppercase, and writes to `processed/<same-name>`. Use partial batch responses. Upload 20 files.

**Acceptance criteria**: 20 files in `processed/`; DLQ empty; uploading a file into `processed/` does **not** trigger the function.

**Cleanup**: Change `RemovalPolicy` to `DESTROY` + `auto_delete_objects=True` before `cdk destroy`, or empty the bucket manually; KMS key goes to pending deletion.

<details><summary>Solution</summary>

```python
# src/app.py
import json, os, urllib.parse, boto3
s3 = boto3.client("s3")
BUCKET = os.environ["BUCKET"]

def handler(event, context):
    failures = []
    for msg in event["Records"]:
        try:
            body = json.loads(msg["body"])
            for rec in body.get("Records", []):          # s3:TestEvent has no Records
                key = urllib.parse.unquote_plus(rec["s3"]["object"]["key"])
                text = s3.get_object(Bucket=BUCKET, Key=key)["Body"].read().decode()
                out = "processed/" + key.split("/", 1)[1]
                s3.put_object(Bucket=BUCKET, Key=out, Body=text.upper().encode())
        except Exception as e:
            print("failed", msg["messageId"], e)
            failures.append({"itemIdentifier": msg["messageId"]})
    return {"batchItemFailures": failures}
```
```bash
for i in $(seq 1 20); do echo "doc $i" > d$i.txt; aws s3 cp d$i.txt s3://<bucket>/raw/d$i.txt; done
aws s3 ls s3://<bucket>/processed/ | wc -l   # 20
```
</details>

## Interview questions

<details><summary>1. How would you share a 2 GB file with an external auditor securely?</summary>

Generate a short-lived presigned GET URL (signed by a role with access only to that object), sent over a secure channel. For repeated access: a dedicated access point or cross-account role, or AWS Transfer Family. Never make the bucket public. Enable CloudTrail data events to audit the download.
</details>

<details><summary>2. SSE-S3 vs SSE-KMS — when to use which?</summary>

SSE-S3 is free, transparent, default — fine for most data. SSE-KMS with a customer managed key gives control over the key policy (separate permission to decrypt), CloudTrail audit of every key use, rotation control and ability to disable the key (crypto-shredding). Required by many regulated customers. Enable bucket keys to reduce cost and KMS throttling.
</details>

<details><summary>3. How do you prevent data exfiltration from S3?</summary>

Block Public Access; bucket policies requiring `aws:PrincipalOrgID` and `aws:SourceVpce`; VPC endpoint policies allowing only company buckets (`aws:ResourceOrgID`); RCPs; SCPs; KMS key policies; Macie and GuardDuty S3 protection; CloudTrail data events + alerts.
</details>

<details><summary>4. Explain S3 storage classes for a data lake with unknown access patterns.</summary>

Use Intelligent-Tiering: automatically moves objects between frequent, infrequent and archive instant access tiers based on access, with no retrieval fees (small monitoring fee per object; objects < 128 KB stay in frequent tier). Add optional archive tiers only if minutes-to-hours retrieval is acceptable. Use lifecycle for known patterns (logs → Glacier after 90 days).
</details>

<details><summary>5. A Lambda triggered by S3 is processing some files twice. Why and what do you do?</summary>

S3 notifications are at-least-once, and Lambda/SQS retries on errors or timeouts. Make processing idempotent (deterministic output keys, conditional writes, DynamoDB idempotency table, or Powertools idempotency utility), use partial batch responses, set visibility timeout ≥ 6× function timeout.
</details>

<details><summary>6. How do you upload very large files from a browser?</summary>

Backend creates a multipart upload, returns presigned URLs per part; browser uploads parts in parallel (retrying failed parts), sends ETags back; backend completes the upload. Configure CORS with `ExposeHeaders: ETag`. Consider Transfer Acceleration for distant users. Lifecycle rule to abort incomplete uploads.
</details>

<details><summary>7. What is Object Lock and when is it needed?</summary>

WORM protection on object versions. Governance mode: special permission can override; compliance mode: no one can delete or shorten retention until it expires, including root. Legal holds have no end date. Used for financial/medical regulatory retention and ransomware protection of backups.
</details>

<details><summary>8. How does S3 scale request rates?</summary>

At least 3,500 writes and 5,500 reads per second per partitioned prefix; S3 automatically partitions as load grows. Spread hot keys across prefixes, use exponential backoff for 503 SlowDown, and consider Express One Zone for extreme request rates with low latency.
</details>

## Self-check

1. What is the maximum size of a single PUT and of an object?
2. What does a DELETE do in a versioned bucket?
3. Which feature cuts SSE-KMS request costs?
4. Which lifecycle action should be on every bucket?
5. Why might a presigned URL stop working before `ExpiresIn`?

<details><summary>Answers</summary>

1. 5 GB per PUT; 5 TB per object (via multipart).
2. Adds a delete marker; older versions remain.
3. S3 Bucket Keys.
4. `AbortIncompleteMultipartUpload`.
5. The temporary credentials that signed it expired.
</details>

## Further reading

- Amazon S3 User Guide — https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html
- Storage classes — https://aws.amazon.com/s3/storage-classes/
- Lifecycle management — https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html
- Protecting data with encryption — https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingEncryption.html
- S3 Bucket Keys — https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-key.html
- Security best practices for S3 — https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html
- Presigned URLs — https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html
- Multipart upload — https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html
- Event notifications — https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html
- Performance design patterns — https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance.html
- Object Lock — https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html
- S3 Tables — https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-tables.html
- S3 Vectors — https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors.html
- Amazon S3 pricing — https://aws.amazon.com/s3/pricing/
