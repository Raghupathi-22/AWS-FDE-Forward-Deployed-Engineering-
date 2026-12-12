# AWS Services Cheatsheet (FDE Edition)

> Quick reference for the AWS services an FDE uses most. Prices and limits change — always confirm in the official docs before quoting numbers to a customer.

---

## Compute

| Service | Use it for | Key limits / facts | Watch out for |
|---------|-----------|--------------------|---------------|
| **Lambda** | Event handlers, APIs with spiky traffic, glue code | Max 15 min; memory 128 MB–10 GB (CPU scales with memory); zip 250 MB unzipped / container 10 GB; /tmp up to 10 GB | Cold starts; account concurrency shared (use reserved concurrency); VPC needs endpoints/NAT |
| **ECS Fargate** | Containers without servers: APIs, streaming chat, workers, MCP servers | Task sizes up to 16 vCPU/120 GB (check current) | Min tasks cost 24/7; ALB idle timeout for SSE |
| **EKS** | Kubernetes when customer standardised on it | Control plane hourly cost | Ops complexity |
| **EC2** | Full control, GPUs, special software | Many instance families | Patching, scaling are your job |
| **AWS Batch** | Large batch jobs | Uses EC2/Fargate | Job queue design |
| **App Runner** | Simple container web apps | Less control | Feature limits vs ECS |

## Orchestration and messaging

| Service | Use it for | Key facts |
|---------|-----------|-----------|
| **Step Functions Standard** | Long workflows (up to 1 year), human approval, retries | Priced per state transition; full history; redrive |
| **Step Functions Express** | High-volume short workflows (≤ 5 min) | Priced per request/duration; at-least-once |
| **Distributed Map** | Massive parallel processing over S3 objects | Up to thousands of parallel child executions |
| **SQS Standard** | Buffering, decoupling, smoothing load | At-least-once; visibility timeout ≥ 6× Lambda timeout |
| **SQS FIFO** | Ordered processing per group | Lower throughput than standard (high-throughput mode available) |
| **SNS** | Pub/sub fan-out, notifications | Push to SQS/Lambda/email/HTTP |
| **EventBridge** | Event bus, routing rules, SaaS events, schedules | Content-based filtering; archive & replay |
| **EventBridge Scheduler** | Cron/rate schedules at scale | Time zones, flexible windows |
| **Kinesis Data Streams** | Real-time streaming, ordered per shard | Shards/on-demand mode; retention |
| **Data Firehose** | Deliver streams to S3/OpenSearch/Redshift | Buffering; format conversion to Parquet |

## Storage and databases

| Service | Use it for | Key facts | Watch out |
|---------|-----------|-----------|-----------|
| **S3** | Objects: docs, data lake, artifacts | 11 9s durability; storage classes; versioning; Object Lock | Block public access; SSE-KMS; lifecycle rules |
| **DynamoDB** | Key-value/document at any scale | Single-digit ms; on-demand or provisioned; GSIs; Streams; TTL; PITR | Design for access patterns; hot partitions; 400 KB item limit |
| **Aurora PostgreSQL** | Relational + **pgvector** | Serverless v2 scales in ACUs; Multi-AZ | Connection limits (use RDS Proxy for Lambda) |
| **RDS** | Managed MySQL/Postgres/etc. | | |
| **ElastiCache (Redis/Valkey)** | Caching, rate limiting, sessions | In-memory, sub-ms | Eviction, cluster sizing |
| **OpenSearch Service / Serverless** | Search, logs, **vector + hybrid search** | k-NN; hybrid query + normalization; Serverless uses OCUs (min capacity cost) | Idle cost of Serverless; shard sizing on managed |
| **S3 Vectors** | Low-cost large-scale vector storage | Integrates with Bedrock KB (check current features) | Feature set vs OpenSearch |
| **Redshift** | Data warehouse, analytics SQL | Serverless option | Concurrency, cost of scans |
| **Athena** | Serverless SQL on S3 | Priced per data scanned; workgroups enforce limits | Partition & use Parquet |
| **Glue** | Data catalog, ETL (Spark), crawlers | Data Catalog used by Athena/Redshift Spectrum | Crawler schema surprises |
| **Lake Formation** | Fine-grained data lake permissions | Row/column/cell-level filters | Interaction with IAM |

## AI / ML

| Service | Use it for |
|---------|-----------|
| **Amazon Bedrock** | Foundation models (Anthropic Claude, Amazon Nova, Meta Llama, Mistral, Cohere, etc.), Converse API, KBs, Agents, Guardrails, Evaluations, batch, customisation |
| **Bedrock Knowledge Bases** | Managed RAG: ingest/chunk/embed/retrieve; metadata filters |
| **Bedrock Guardrails** | Content filters, denied topics, PII, grounding check, prompt attack |
| **Bedrock Data Automation** | Multimodal document/image/audio/video extraction to structured output |
| **Bedrock AgentCore** | Runtime, Gateway (tools/MCP), Memory, Identity, Observability, built-in tools for production agents |
| **SageMaker AI** | Train/host custom models, endpoints, pipelines |
| **Textract** | OCR, forms, tables, queries, IDs, expenses (invoices/receipts) |
| **Transcribe** | Speech-to-text, channel ID, diarization, custom vocab, PII redaction |
| **Comprehend** | NLP: entities, PII detection, classification |
| **Translate** | Machine translation |
| **Rekognition** | Image/video analysis |
| **Polly** | Text-to-speech |
| **Kendra** | Enterprise search with connectors |
| **Amazon Q Business** | Managed enterprise assistant over company data |
| **Amazon Q in QuickSight** | Natural-language BI |
| **Amazon Connect** | Contact centre with AI features |

## Networking

| Service / concept | Key facts |
|-------------------|-----------|
| **VPC** | Subnets (public/private/isolated), route tables, IGW, NAT GW |
| **Security groups** | Stateful, allow-only, ENI-level |
| **NACLs** | Stateless, subnet-level, allow + deny |
| **Gateway endpoints** | S3, DynamoDB; free; route-table based |
| **Interface endpoints (PrivateLink)** | Most AWS services (bedrock-runtime, bedrock-agent-runtime, sts, logs, ecr, secretsmanager, ssm, kms, textract, states…); hourly per AZ + per GB |
| **NAT Gateway** | Outbound internet; hourly + per-GB processing (cost trap) |
| **Transit Gateway** | Hub for many VPCs/on-prem |
| **Direct Connect / Site-to-Site VPN** | Hybrid connectivity to on-prem |
| **Route 53** | DNS; Resolver rules for hybrid DNS |
| **ALB / NLB** | L7 HTTP routing / L4 high-performance |
| **API Gateway** | REST/HTTP/WebSocket APIs; auth, throttling, usage plans; REST default integration timeout 29 s |
| **CloudFront** | CDN; signed URLs |
| **WAF** | Web firewall, rate-based rules |
| **VPC Reachability Analyzer** | Debug network paths |
| **VPC Flow Logs** | Who talks to whom; cost and security analysis |

## Security and identity

| Service | Key facts |
|---------|-----------|
| **IAM** | Users, roles, policies; prefer roles + temporary creds |
| **IAM Identity Center** | Workforce SSO to accounts/apps |
| **Organizations + SCPs** | Multi-account; SCPs cap permissions |
| **Permission boundaries** | Cap what identity policies can grant |
| **IAM Access Analyzer** | External access findings, unused access, policy validation/custom checks |
| **Cognito** | App user auth (user pools), federation, JWTs |
| **KMS** | Encryption keys; key policies; grants; rotation |
| **Secrets Manager** | Secrets with rotation |
| **Systems Manager Parameter Store** | Config + SecureString |
| **GuardDuty / Security Hub / Inspector / Macie** | Threat detection / posture / vulnerability scanning / sensitive data discovery in S3 |
| **CloudTrail** | API audit logs (management by default; data events opt-in) |
| **AWS Config** | Resource configuration history & rules |

## Observability and operations

| Service | Use it for |
|---------|-----------|
| **CloudWatch Metrics/Alarms** | Metrics, alarms (static, anomaly detection), composite alarms |
| **CloudWatch Logs + Logs Insights** | Logs and query language |
| **Embedded Metric Format (EMF)** | Metrics from structured log lines |
| **CloudWatch Dashboards** | Visual ops |
| **CloudWatch Synthetics** | Canary tests of endpoints/workflows |
| **X-Ray / ADOT (OpenTelemetry)** | Distributed tracing |
| **AWS Health Dashboard** | Service events affecting your account |
| **Service Quotas** | View/request quota increases |
| **Systems Manager** | Run commands, Session Manager (no SSH), parameters |

## Developer tools and IaC

| Tool | Notes |
|------|-------|
| **CDK** | IaC in Python/TS; synthesises CloudFormation; constructs L1/L2/L3 |
| **CloudFormation** | Declarative stacks; drift detection; change sets |
| **SAM** | Serverless shorthand on CloudFormation |
| **Terraform** | Common in enterprises; state management |
| **CodeBuild / CodePipeline / CodeArtifact** | Build, pipelines, package mirror (useful with no internet) |
| **ECR** | Container registry; image scanning; pull-through cache |

## Cost management

| Tool | Use |
|------|-----|
| **Cost Explorer** | Analyse by service, tag, usage type |
| **Budgets** | Threshold alerts and actions |
| **Cost Anomaly Detection** | ML-based unusual spend alerts |
| **Cost allocation tags** | `project`, `env`, `owner`, `tenant` |
| **Pricing Calculator** | Estimates for designs |
| **Savings Plans / Reserved** | Commit discounts for steady compute |

---

## Top cost traps (FDE edition)

| Trap | Avoid by |
|------|----------|
| NAT gateway data processing for S3/AWS traffic | Gateway endpoints (S3/DynamoDB) + interface endpoints |
| OpenSearch Serverless idle minimum | Delete in dev; use pgvector/S3 Vectors for small/learning |
| Interface endpoints × AZs × environments | Share endpoints via centralised networking where policy allows |
| Unbounded LLM tokens | max tokens, budgets per session, alarms |
| CloudWatch Logs ingestion of verbose logs | Log levels, sampling, retention policies |
| Idle ECS tasks / Aurora in dev | Scale to zero / schedules / destroy |
| Athena scanning CSV without partitions | Parquet + partitions + workgroup limits |
| Cross-AZ / cross-region data transfer | Co-locate; understand data paths |

---

## Default limits worth remembering (verify current values)

| Item | Typical default |
|------|-----------------|
| Lambda concurrent executions per region | 1,000 (increasable) |
| Lambda payload (sync) | 6 MB request/response |
| Step Functions state payload | 256 KB |
| SQS message size | 256 KB (use S3 pointer for larger) |
| API Gateway REST integration timeout | 29 s (can be raised for some cases) |
| DynamoDB item size | 400 KB |
| Bedrock quotas | Per model/region RPM & TPM — check Service Quotas |

---

## Further reading

- AWS documentation home: https://docs.aws.amazon.com/
- Service quotas: https://docs.aws.amazon.com/general/latest/gr/aws_service_limits.html
- AWS Pricing Calculator: https://calculator.aws/
- AWS Architecture Center: https://aws.amazon.com/architecture/
