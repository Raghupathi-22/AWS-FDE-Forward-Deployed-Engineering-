# Module 2.9 — Containers on AWS (ECR, ECS/Fargate, App Runner, EKS)

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 16 hours

## Why this matters for an FDE

Most GenAI applications you ship for customers are not a single Lambda. They are a FastAPI or Node.js service that streams LLM responses, talks to a vector database, holds a connection pool, and runs for minutes. Containers are the standard way to package these apps, and **ECS on Fargate** is the fastest path from "works on my laptop" to "running in the customer's VPC behind a load balancer with autoscaling". Some customers already run Kubernetes (EKS) and will ask you to deploy there instead. As an FDE you must be able to build the image, push it to ECR, deploy it securely, scale it, and explain the trade-offs between ECS, EKS, App Runner and Lambda in a 10-minute architecture discussion.

## Learning objectives

- [ ] Explain containers, images, registries and orchestrators using simple analogies
- [ ] Build a production-quality Docker image for a Python FastAPI app
- [ ] Push images to Amazon ECR with scanning, immutable tags and lifecycle policies
- [ ] Deploy an ECS Fargate service end-to-end: cluster, task definition, service, ALB
- [ ] Understand the difference between the task role and the task execution role
- [ ] Inject secrets safely from Secrets Manager / Parameter Store
- [ ] Configure service autoscaling, health checks, circuit breaker rollback
- [ ] Know when App Runner, ECS, EKS or Lambda is the right choice
- [ ] Deploy a FastAPI app that streams responses from Amazon Bedrock

---

## Part 1 — Basics

### 1.1 Containers in one analogy

Think of a **shipping container**. Whatever is inside (rice, electronics, clothes), the ship, crane and truck handle it the same way. A software container packages your code + Python version + libraries + OS libraries into one standard box. It runs the same way on your laptop, in CI, and on AWS.

| Term | Meaning | Analogy |
|---|---|---|
| Image | Read-only template (built from a `Dockerfile`) | The recipe + packed ingredients |
| Container | A running instance of an image | The cooked dish |
| Registry | Storage for images (ECR, Docker Hub) | The warehouse |
| Orchestrator | Runs, restarts, scales, and connects containers (ECS, EKS) | The restaurant manager |

### 1.2 AWS container services map

```
              ┌─────────────── You manage less ◄──────────────────────────┐
              │                                                            │
  App Runner      ECS on Fargate       ECS on EC2        EKS (Auto Mode / Fargate / nodes)
  (source/image   (serverless tasks,   (you manage       (Kubernetes API, huge ecosystem,
   → HTTPS URL)    AWS orchestrator)    EC2 capacity,     most flexible, most to learn)
                                        GPUs, cheaper
                                        at scale)
              └───────────────────────► You control more ─────────────────────┘

All of them pull images from: Amazon ECR
```

### 1.3 Amazon ECR (Elastic Container Registry)

```bash
REGION=ap-south-1
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REPO=genai-api

aws ecr create-repository \
  --repository-name $REPO \
  --image-tag-mutability IMMUTABLE \
  --image-scanning-configuration scanOnPush=true \
  --encryption-configuration encryptionType=KMS

# Log Docker in to ECR (token valid 12 hours)
aws ecr get-login-password --region $REGION | \
  docker login --username AWS --password-stdin $ACCOUNT.dkr.ecr.$REGION.amazonaws.com
```

Key features:
- **Immutable tags** — `v1.4.2` can never be overwritten. Prevents "who pushed over latest?" incidents.
- **Scanning** — basic scanning, or enhanced scanning with Amazon Inspector (continuous, OS + language packages).
- **Lifecycle policies** — auto-delete old images to save storage cost.
- **Pull-through cache** — cache public images (Docker Hub, ECR Public, Quay) inside your account; avoids Docker Hub rate limits and keeps traffic private.
- **Replication** — cross-region / cross-account.

Lifecycle policy example (keep last 30 tagged releases, delete untagged after 7 days):

```json
{
  "rules": [
    {"rulePriority": 1, "description": "expire untagged",
     "selection": {"tagStatus": "untagged", "countType": "sinceImagePushed", "countUnit": "days", "countNumber": 7},
     "action": {"type": "expire"}},
    {"rulePriority": 2, "description": "keep last 30 releases",
     "selection": {"tagStatus": "tagged", "tagPrefixList": ["v"], "countType": "imageCountMoreThan", "countNumber": 30},
     "action": {"type": "expire"}}
  ]
}
```

```bash
aws ecr put-lifecycle-policy --repository-name $REPO --lifecycle-policy-text file://lifecycle.json
```

### 1.4 A FastAPI LLM app

`app/main.py`:

```python
import json
import os

import boto3
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

MODEL_ID = os.environ.get("MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
bedrock = boto3.client("bedrock-runtime", region_name=os.environ.get("AWS_REGION", "ap-south-1"))

app = FastAPI(title="genai-api")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask")
def ask(req: AskRequest) -> dict:
    try:
        resp = bedrock.converse(
            modelId=MODEL_ID,
            messages=[{"role": "user", "content": [{"text": req.question}]}],
            inferenceConfig={"maxTokens": 512, "temperature": 0.2},
        )
    except bedrock.exceptions.ThrottlingException:
        raise HTTPException(status_code=429, detail="Model is busy, retry later")
    return {
        "answer": resp["output"]["message"]["content"][0]["text"],
        "usage": resp["usage"],
    }


@app.post("/ask/stream")
def ask_stream(req: AskRequest) -> StreamingResponse:
    def gen():
        resp = bedrock.converse_stream(
            modelId=MODEL_ID,
            messages=[{"role": "user", "content": [{"text": req.question}]}],
            inferenceConfig={"maxTokens": 512},
        )
        for event in resp["stream"]:
            if "contentBlockDelta" in event:
                yield event["contentBlockDelta"]["delta"].get("text", "")
            elif "metadata" in event:
                yield "\n" + json.dumps({"usage": event["metadata"]["usage"]})
    return StreamingResponse(gen(), media_type="text/plain")
```

`requirements.txt`:

```text
fastapi==0.115.*
uvicorn[standard]==0.32.*
boto3>=1.35
pydantic>=2.7
```

> Model IDs differ by region and some newer models need an **inference profile ID** (for example `apac.` or `global.` prefixes). Check the Bedrock console → Model catalog for the exact ID available to your account.

### 1.5 A good Dockerfile

```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

FROM base AS deps
WORKDIR /app
COPY requirements.txt .
RUN pip install --prefix=/install -r requirements.txt

FROM base AS runtime
RUN useradd --create-home --uid 10001 appuser
WORKDIR /app
COPY --from=deps /install /usr/local
COPY app ./app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--timeout-keep-alive", "75"]
```

Why each line matters:
- `slim` base → smaller image, fewer CVEs.
- Multi-stage → build tools don't end up in the final image.
- Non-root user → if the app is hacked, the attacker is not root.
- `--timeout-keep-alive 75` → greater than the ALB idle timeout (default 60 s) to avoid random 502 errors.

Build and push (note `--platform` — Fargate defaults to x86_64; build `linux/arm64` if you use Graviton):

```bash
TAG=v1.0.0
docker build --platform linux/amd64 -t $REPO:$TAG .
docker tag $REPO:$TAG $ACCOUNT.dkr.ecr.$REGION.amazonaws.com/$REPO:$TAG
docker push $ACCOUNT.dkr.ecr.$REGION.amazonaws.com/$REPO:$TAG
```

### 1.6 ECS building blocks

| Concept | What it is |
|---|---|
| **Cluster** | A logical group of tasks/services. With Fargate, no servers to manage. |
| **Task definition** | JSON "blueprint": image, CPU/memory, ports, env vars, secrets, logging, IAM roles. Versioned (`family:revision`). |
| **Task** | One running copy of a task definition (one or more containers sharing network). |
| **Service** | Keeps N tasks running, replaces unhealthy ones, connects to a load balancer, does rolling deployments. |
| **Capacity provider** | Where tasks run: `FARGATE`, `FARGATE_SPOT`, or EC2 Auto Scaling groups. |

**Two IAM roles — the #1 beginner confusion:**

| Role | Used by | Needs permissions for |
|---|---|---|
| **Task execution role** | ECS agent (before your code starts) | Pull from ECR, write logs to CloudWatch, read secrets referenced in the task definition |
| **Task role** | Your application code (boto3 inside the container) | Bedrock `InvokeModel`, S3, DynamoDB, etc. |

---

## Part 2 — Intermediate

### 2.1 Task definition (JSON)

```json
{
  "family": "genai-api",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "runtimePlatform": {"cpuArchitecture": "X86_64", "operatingSystemFamily": "LINUX"},
  "executionRoleArn": "arn:aws:iam::123456789012:role/genai-api-exec",
  "taskRoleArn": "arn:aws:iam::123456789012:role/genai-api-task",
  "containerDefinitions": [{
    "name": "api",
    "image": "123456789012.dkr.ecr.ap-south-1.amazonaws.com/genai-api:v1.0.0",
    "essential": true,
    "portMappings": [{"containerPort": 8000, "protocol": "tcp"}],
    "environment": [
      {"name": "MODEL_ID", "value": "anthropic.claude-3-haiku-20240307-v1:0"},
      {"name": "LOG_LEVEL", "value": "INFO"}
    ],
    "secrets": [
      {"name": "VECTOR_DB_PASSWORD", "valueFrom": "arn:aws:secretsmanager:ap-south-1:123456789012:secret:prod/vectordb-AbCdEf:password::"},
      {"name": "FEATURE_FLAGS", "valueFrom": "arn:aws:ssm:ap-south-1:123456789012:parameter/genai-api/flags"}
    ],
    "logConfiguration": {
      "logDriver": "awslogs",
      "options": {
        "awslogs-group": "/ecs/genai-api",
        "awslogs-region": "ap-south-1",
        "awslogs-stream-prefix": "api",
        "mode": "non-blocking",
        "max-buffer-size": "25m"
      }
    },
    "readonlyRootFilesystem": true,
    "mountPoints": [{"sourceVolume": "tmp", "containerPath": "/tmp"}],
    "healthCheck": {
      "command": ["CMD-SHELL", "python -c \"import urllib.request;urllib.request.urlopen('http://localhost:8000/health')\""],
      "interval": 30, "timeout": 5, "retries": 3, "startPeriod": 20
    }
  }],
  "volumes": [{"name": "tmp"}]
}
```

Notes:
- `secrets.valueFrom` with Secrets Manager can select a JSON key: `<secret-arn>:<json-key>:<version-stage>:<version-id>`. Secrets are read **at task start** — rotating a secret needs a new deployment (or have the app read from Secrets Manager at runtime with caching).
- Fargate CPU/memory must be a valid combination (e.g. 0.25 vCPU → 0.5–2 GB; 1 vCPU → 2–8 GB; up to 16 vCPU / 120 GB).
- `readonlyRootFilesystem` is a security best practice; mount a writable `/tmp` volume.
- `awslogs` in `non-blocking` mode prevents the app from hanging if CloudWatch Logs is slow (some logs may be dropped if the buffer fills).

### 2.2 Full ECS Fargate service with CDK (Python)

```python
from aws_cdk import (
    CfnOutput, Duration, RemovalPolicy, Stack,
    aws_ec2 as ec2, aws_ecr as ecr, aws_ecs as ecs, aws_ecs_patterns as ecs_patterns,
    aws_iam as iam, aws_logs as logs, aws_secretsmanager as sm,
)
from constructs import Construct


class GenAiApiStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, *, image_tag: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        vpc = ec2.Vpc(
            self, "Vpc", max_azs=2, nat_gateways=1,     # ⚠️ 1 NAT for dev; use 1 per AZ in prod
            subnet_configuration=[
                ec2.SubnetConfiguration(name="public", subnet_type=ec2.SubnetType.PUBLIC, cidr_mask=24),
                ec2.SubnetConfiguration(name="app", subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS, cidr_mask=22),
            ],
        )
        # Keep Bedrock / ECR / logs traffic on the AWS network (and reduce NAT data cost)
        vpc.add_interface_endpoint("BedrockRuntime", service=ec2.InterfaceVpcEndpointAwsService.BEDROCK_RUNTIME)
        vpc.add_interface_endpoint("EcrApi", service=ec2.InterfaceVpcEndpointAwsService.ECR)
        vpc.add_interface_endpoint("EcrDocker", service=ec2.InterfaceVpcEndpointAwsService.ECR_DOCKER)
        vpc.add_interface_endpoint("Logs", service=ec2.InterfaceVpcEndpointAwsService.CLOUDWATCH_LOGS)
        vpc.add_gateway_endpoint("S3", service=ec2.GatewayVpcEndpointAwsService.S3)

        cluster = ecs.Cluster(self, "Cluster", vpc=vpc,
                              container_insights_v2=ecs.ContainerInsights.ENHANCED)

        repo = ecr.Repository.from_repository_name(self, "Repo", "genai-api")
        db_secret = sm.Secret.from_secret_name_v2(self, "DbSecret", "prod/vectordb")

        log_group = logs.LogGroup(self, "Logs", retention=logs.RetentionDays.ONE_MONTH,
                                  removal_policy=RemovalPolicy.DESTROY)

        svc = ecs_patterns.ApplicationLoadBalancedFargateService(
            self, "Api",
            cluster=cluster,
            cpu=1024, memory_limit_mib=2048,
            desired_count=2,
            public_load_balancer=True,
            task_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
            circuit_breaker=ecs.DeploymentCircuitBreaker(enable=True, rollback=True),
            min_healthy_percent=100, max_healthy_percent=200,
            enable_execute_command=True,
            idle_timeout=Duration.seconds(120),          # longer for streaming LLM answers
            task_image_options=ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
                image=ecs.ContainerImage.from_ecr_repository(repo, tag=image_tag),
                container_port=8000,
                environment={"MODEL_ID": "anthropic.claude-3-haiku-20240307-v1:0"},
                secrets={"VECTOR_DB_PASSWORD": ecs.Secret.from_secrets_manager(db_secret, "password")},
                log_driver=ecs.LogDrivers.aws_logs(stream_prefix="api", log_group=log_group),
            ),
            runtime_platform=ecs.RuntimePlatform(
                cpu_architecture=ecs.CpuArchitecture.X86_64,
                operating_system_family=ecs.OperatingSystemFamily.LINUX,
            ),
        )

        svc.target_group.configure_health_check(
            path="/health", healthy_http_codes="200",
            interval=Duration.seconds(15), healthy_threshold_count=2, unhealthy_threshold_count=3,
        )
        svc.target_group.set_attribute("deregistration_delay.timeout_seconds", "30")

        # Task role: what the application may do
        svc.task_definition.add_to_task_role_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
            resources=[f"arn:aws:bedrock:{self.region}::foundation-model/*"],
        ))

        scaling = svc.service.auto_scale_task_count(min_capacity=2, max_capacity=20)
        scaling.scale_on_cpu_utilization("Cpu", target_utilization_percent=60,
                                         scale_in_cooldown=Duration.seconds(300),
                                         scale_out_cooldown=Duration.seconds(60))
        scaling.scale_on_request_count("Rps", requests_per_target=50, target_group=svc.target_group)

        CfnOutput(self, "Url", value=f"http://{svc.load_balancer.load_balancer_dns_name}")
```

`app.py`:

```python
import aws_cdk as cdk
from stacks.genai_api import GenAiApiStack

app = cdk.App()
GenAiApiStack(app, "GenAiApi-dev",
              image_tag=app.node.try_get_context("imageTag") or "v1.0.0",
              env=cdk.Environment(account="123456789012", region="ap-south-1"))
app.synth()
```

```bash
cdk deploy GenAiApi-dev -c imageTag=v1.0.0
curl -X POST "$URL/ask" -H 'content-type: application/json' -d '{"question":"What is Amazon ECS?"}'
```

> ⚠️ **Cost warning**: This stack runs 24×7: 2 Fargate tasks (1 vCPU/2 GB) ≈ $70/month, ALB ≈ $20+/month, NAT Gateway ≈ $35/month + data, 5 interface endpoints × 2 AZs ≈ $75/month. Destroy after labs (`cdk destroy`).

### 2.3 What happens during a rolling deployment

```
desired=2, minHealthy=100%, maxHealthy=200%

 Before:   [v1] [v1]
 Step 1:   [v1] [v1] [v2] [v2]      ← new tasks start, register to ALB, pass health checks
 Step 2:   [v1→draining] [v1→draining] [v2] [v2]   ← ALB stops new requests to v1 (deregistration delay)
 After:    [v2] [v2]

 If v2 keeps failing health checks → deployment circuit breaker marks it FAILED
 → automatically rolls back to the last COMPLETED deployment (v1).
```

Health check checklist:
- ALB target group health check path (`/health`) must return 200 **fast** and must not call the LLM.
- Set a `healthCheckGracePeriod` if the app needs time to load (e.g. loading an embedding model).
- Container health check (in the task def) and ALB health check are **different**; both can kill tasks.

### 2.4 Autoscaling options

| Policy | Metric | Good for |
|---|---|---|
| Target tracking — CPU | `ECSServiceAverageCPUUtilization` | CPU-heavy apps |
| Target tracking — requests | `ALBRequestCountPerTarget` | Most HTTP APIs |
| Target tracking — custom | e.g. in-flight LLM requests, SQS backlog per task | LLM proxies (I/O bound — CPU stays low while waiting for Bedrock!) |
| Step scaling | Any CloudWatch alarm | Fine control |
| Scheduled | Time | Known peaks (9 AM office hours) |

> LLM apps spend most time **waiting** for the model. CPU may be 10% while the app is overloaded. Scale on **request count or concurrent requests**, not CPU alone.

Queue workers: scale on "backlog per task" = `ApproximateNumberOfMessagesVisible / running tasks` (custom metric math), or use `QueueProcessingFargateService` in CDK.

### 2.5 Debugging a running task

```bash
# Shell into a running container (requires enable_execute_command + SSM permissions on the task role)
aws ecs execute-command --cluster <cluster> --task <task-id> --container api --interactive --command "/bin/sh"

# Why did my task stop?
aws ecs describe-tasks --cluster <cluster> --tasks <task-id> \
  --query 'tasks[0].{stopCode:stopCode,reason:stoppedReason,containers:containers[].{n:name,exit:exitCode,r:reason}}'

# Service events (deployment progress, health check failures)
aws ecs describe-services --cluster <cluster> --services <service> --query 'services[0].events[:10]'
```

Common stopped reasons:

| Message | Likely cause |
|---|---|
| `CannotPullContainerError` | No route to ECR (no NAT/endpoints), wrong tag, execution role missing ECR permissions |
| `ResourceInitializationError: unable to pull secrets` | Execution role can't read secret / KMS key, or no network path to Secrets Manager |
| `Essential container in task exited` with exit 137 | Out of memory (OOM killed) |
| `Task failed ELB health checks` | Wrong health path/port, app slow to start, security group blocks ALB → task |

### 2.6 App Runner — the simplest option

App Runner takes a container image (or source code) and gives you an HTTPS URL with autoscaling, no VPC/ALB setup.

```bash
aws apprunner create-service --service-name genai-api \
  --source-configuration '{
    "ImageRepository": {
      "ImageIdentifier": "123456789012.dkr.ecr.ap-south-1.amazonaws.com/genai-api:v1.0.0",
      "ImageRepositoryType": "ECR",
      "ImageConfiguration": {"Port": "8000"}
    },
    "AuthenticationConfiguration": {"AccessRoleArn": "arn:aws:iam::123456789012:role/AppRunnerECRAccess"},
    "AutoDeploymentsEnabled": false
  }' \
  --instance-configuration '{"Cpu":"1 vCPU","Memory":"2 GB","InstanceRoleArn":"arn:aws:iam::123456789012:role/genai-api-task"}'
```

Good for demos, PoCs and simple internal tools. Limits: less control over networking (VPC connector for outbound only, private endpoints for inbound), regional availability is narrower than ECS (check if your customer's region is supported — e.g. confirm before promising it in Mumbai), request timeout limits, fewer deployment controls. Many teams start a PoC on App Runner and move to ECS for production. Before recommending it, check the current App Runner service page for the latest status and region list.

---

## Part 3 — Advanced / Production

### 3.1 Production architecture for a GenAI API on ECS

```
                Internet
                   │
             ┌─────▼──────┐     AWS WAF (rate limit, IP allowlist, managed rules)
             │ CloudFront │◄──── optional: caching static UI, TLS at edge
             └─────┬──────┘
                   │ HTTPS (ACM cert)
        ┌──────────▼───────────┐   public subnets (2-3 AZs)
        │ Application LB       │   idle timeout 120-300s for streaming
        └──────────┬───────────┘
                   │ SG: only ALB SG → task port 8000
   ┌───────────────▼───────────────────────────┐ private subnets
   │ ECS Service (Fargate, min 2 tasks/AZ-spread)│
   │  ├─ api container (FastAPI, uvicorn)       │
   │  └─ adot/otel sidecar (traces → X-Ray)     │
   └───────┬─────────────┬──────────────┬───────┘
           │             │              │
   VPC endpoints:   Aurora/OpenSearch  ElastiCache (semantic cache,
   bedrock-runtime, (vector store)     rate limit counters)
   secretsmanager,
   ecr, logs, s3
```

### 3.2 Security hardening checklist

- Tasks in **private subnets**, `assignPublicIp=DISABLED`.
- Security group of tasks allows inbound **only from the ALB security group**.
- **Least-privilege task role** (specific model ARNs, specific buckets).
- Execution role only for ECR/logs/specific secrets.
- Non-root user, read-only root filesystem, no privileged mode, drop Linux capabilities.
- ECR immutable tags + Inspector enhanced scanning; block deploys with CRITICAL CVEs in CI.
- Deploy by **image digest** (`@sha256:...`) for full reproducibility.
- WAF on ALB/CloudFront with rate-based rules (protects your Bedrock bill from abuse!).
- HTTPS listener with ACM certificate; redirect HTTP → HTTPS.

### 3.3 Deployment strategies on ECS

| Strategy | How on ECS | Notes |
|---|---|---|
| Rolling update | Default ECS deployment controller | With circuit breaker + rollback. Simple and good for most. |
| Blue/green | ECS native blue/green deployment strategy (launched 2025) or CodeDeploy deployment controller | Two target groups, test listener, lifecycle hooks (Lambda) for validation, instant rollback |
| Canary / linear | ECS native deployment strategies or CodeDeploy configs like `CodeDeployDefault.ECSCanary10Percent5Minutes` | Shift a small % of traffic first, watch alarms |

Module 2.11 (CI/CD) covers these in depth. Always attach **CloudWatch alarms** (5xx rate, p99 latency) so deployments roll back automatically.

### 3.4 Cost optimisation for containers

- **Graviton (ARM64)**: ~20% cheaper per vCPU-hour on Fargate; build multi-arch images (`docker buildx build --platform linux/arm64`).
- **Fargate Spot**: up to ~70% discount, can be interrupted with 2-minute warning. Good for queue workers and dev; mix with on-demand for APIs:

```python
cluster = ecs.Cluster(self, "Cluster", vpc=vpc, enable_fargate_capacity_providers=True)

svc = ecs_patterns.ApplicationLoadBalancedFargateService(
    self, "Api",
    cluster=cluster,
    # ... same options as section 2.2 ...
    capacity_provider_strategies=[
        ecs.CapacityProviderStrategy(capacity_provider="FARGATE", base=2, weight=1),       # 2 always on-demand
        ecs.CapacityProviderStrategy(capacity_provider="FARGATE_SPOT", weight=3),          # extra tasks 75% Spot
    ],
)
```

- **Compute Savings Plans** apply to Fargate (and Lambda, EC2).
- Rightsize with Container Insights (CPU/memory utilisation per task).
- Scale dev environments to 0 at night (scheduled scaling).
- VPC endpoints vs NAT: NAT data processing (~$0.045/GB in many regions) adds up when pulling big images or sending large payloads; interface endpoints also cost per hour per AZ — calculate both.

### 3.5 When to choose EKS

| Choose **ECS** when | Choose **EKS** when |
|---|---|
| Team is small, wants AWS-native simplicity | Customer already standardised on Kubernetes |
| Few services (1-30) | Many teams/services, platform team exists |
| Want fastest time to production | Need Kubernetes ecosystem: Helm, operators, Argo CD, KServe, Ray, Kubeflow |
| No K8s skills at the customer | Multi-cloud / hybrid portability is a real requirement |
| Lower ops overhead | Advanced GPU scheduling for self-hosted models (vLLM, Triton) with Karpenter |

EKS essentials (2025-2026):
- **Control plane** cost: ~$0.10/hour per cluster (standard support). Versions out of standard support move to **extended support** at a much higher hourly price — plan upgrades!
- **EKS Auto Mode**: AWS manages nodes, Karpenter-based scaling, load balancer controller, storage, networking add-ons. Big reduction in ops work; recommended starting point for new clusters.
- **EKS Pod Identity**: simple way to give pods IAM roles (successor to IRSA for most cases).
- **Karpenter**: fast, cost-aware node autoscaling (Spot, Graviton, GPU instances).
- **Fargate on EKS**: per-pod serverless, but no DaemonSets/GPUs.

Minimal EKS deployment of the same app:

```bash
eksctl create cluster --name genai --region ap-south-1 --enable-auto-mode
```

```yaml
# k8s/app.yaml
apiVersion: apps/v1
kind: Deployment
metadata: {name: genai-api}
spec:
  replicas: 2
  selector: {matchLabels: {app: genai-api}}
  template:
    metadata: {labels: {app: genai-api}}
    spec:
      serviceAccountName: genai-api          # bound to an IAM role via Pod Identity
      containers:
        - name: api
          image: 123456789012.dkr.ecr.ap-south-1.amazonaws.com/genai-api:v1.0.0
          ports: [{containerPort: 8000}]
          resources:
            requests: {cpu: "500m", memory: "1Gi"}
            limits: {memory: "2Gi"}
          readinessProbe: {httpGet: {path: /health, port: 8000}, periodSeconds: 10}
          livenessProbe: {httpGet: {path: /health, port: 8000}, periodSeconds: 20}
          securityContext: {runAsNonRoot: true, readOnlyRootFilesystem: true, allowPrivilegeEscalation: false}
          volumeMounts: [{name: tmp, mountPath: /tmp}]
      volumes: [{name: tmp, emptyDir: {}}]
---
apiVersion: v1
kind: Service
metadata: {name: genai-api}
spec:
  selector: {app: genai-api}
  ports: [{port: 80, targetPort: 8000}]
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: genai-api
  annotations:
    alb.ingress.kubernetes.io/scheme: internet-facing
    alb.ingress.kubernetes.io/target-type: ip
    alb.ingress.kubernetes.io/healthcheck-path: /health
spec:
  ingressClassName: alb        # with Auto Mode, create an IngressClass using controller eks.amazonaws.com/alb
  rules:
    - http:
        paths:
          - {path: /, pathType: Prefix, backend: {service: {name: genai-api, port: {number: 80}}}}
```

```bash
aws eks create-pod-identity-association --cluster-name genai --namespace default \
  --service-account genai-api --role-arn arn:aws:iam::123456789012:role/genai-api-task
kubectl create serviceaccount genai-api
kubectl apply -f k8s/app.yaml
```

> ⚠️ **Cost warning**: EKS cluster ($0.10/hr ≈ $73/month) + Auto Mode management fee on top of EC2 + nodes + ALB + NAT. Delete with `eksctl delete cluster --name genai` after the lab.

### 3.6 Containers vs Lambda for GenAI APIs

| Factor | Lambda | ECS Fargate |
|---|---|---|
| Max duration | 15 min | Unlimited |
| Response streaming | Supported (Function URLs / response streaming) with limits | Native (SSE/websockets via ALB) |
| Cold starts | Yes (mitigate with provisioned concurrency / SnapStart for Python) | No (always-on tasks) |
| Idle cost | Zero | You pay for running tasks |
| Steady high traffic | Can be more expensive | Usually cheaper |
| Heavy libs (torch, big models) | 10 GB image limit, cold starts painful | Fine |
| Connection pools / in-memory cache | Limited | Natural |

Typical FDE answer: "Lambda for spiky, event-driven, short tasks; Fargate for always-on APIs with streaming, websockets, or heavy dependencies."

---

## Real-world FDE scenario

**Customer**: A Bengaluru-based fintech ("PaisaPro") wants an internal "policy assistant" chatbot for 3,000 support agents, using RAG over 20,000 policy PDFs. Must run in their VPC in `ap-south-1`, no public internet egress for data, and their security team requires container image scanning.

**Initial ask**: "We want Kubernetes because everyone uses it."

**Discovery**: The team has 4 developers, no Kubernetes experience, no platform team. Only 2 services (chat API, ingestion worker).

**Recommendation**: ECS on Fargate. You explained: "Kubernetes gives flexibility you don't need today, at the cost of upgrades every few months, node management, and add-on security patching. ECS gets us to production in weeks. If you later build a platform team, the same container images run on EKS."

**What you built**:
- ECR with immutable tags + Inspector scanning; GitHub Actions blocks images with CRITICAL findings.
- Chat API: ECS service, 3 tasks across 3 AZs, internal ALB (only reachable via the corporate network over Direct Connect), WAF rate limiting per user.
- Ingestion worker: `QueueProcessingFargateService` on Fargate Spot, scaling 0 → 10 on SQS backlog.
- VPC interface endpoints for Bedrock Runtime, ECR, Logs, Secrets Manager, STS; S3 gateway endpoint. No NAT gateway at all → satisfies "no internet egress".
- ALB idle timeout 300 s for streaming answers; uvicorn keep-alive 310 s.
- Autoscaling on `ALBRequestCountPerTarget` because CPU stayed at 15% during load tests even when latency rose.

**Trade-offs**: No NAT means every AWS API the app uses needs an endpoint (they discovered a missing STS endpoint during testing — tasks failed to assume roles via web identity for one library). Interface endpoints cost ~$7-8/month each per AZ, which is cheaper than NAT + compliance exceptions.

---

## Common mistakes & how to avoid them

| Mistake | Symptom | Fix |
|---|---|---|
| Image built on Apple Silicon (arm64) deployed to x86 Fargate | `exec format error` | `docker build --platform linux/amd64` or set ARM64 runtime platform |
| Mixing up task role and execution role | `AccessDenied` from Bedrock, or `CannotPullContainerError` | Execution role = pull/logs/secrets; task role = app permissions |
| Tasks in private subnet with no NAT/endpoints | `CannotPullContainerError`, secret fetch timeout | Add NAT or ECR (api + dkr), S3 gateway, Logs, Secrets Manager endpoints |
| Health check calls the LLM | Random task kills when model is slow, extra cost | `/health` should be cheap and local |
| ALB idle timeout 60 s for streaming responses | Streams cut at 60 s, 504s | Increase ALB idle timeout; app keep-alive > ALB timeout |
| Scaling on CPU for I/O-bound LLM proxy | Latency rises but no scale-out | Scale on request count / in-flight requests |
| Using `latest` tag | Unknown version in prod, rollback impossible | Immutable semantic tags or git SHA, deploy by digest |
| Secrets as plain environment variables in task def | Secrets visible in console/CloudTrail | Use `secrets` with Secrets Manager/SSM |
| No circuit breaker | Bad deploy loops forever | Enable circuit breaker with rollback |
| Too little memory | Exit code 137 | Watch memory utilisation; rightsize |
| Leaving labs running | Surprise bill (NAT + ALB + endpoints) | `cdk destroy`, check Cost Explorer next day |

## Best practices / strategies

1. **One image, many environments** — configuration via env vars/SSM, never rebuild per environment.
2. **Tag with git SHA** (`genai-api:3f9c2ab`) and also a semantic version for humans.
3. **Spread across ≥2 AZs**, min 2 tasks for anything customer-facing.
4. **Graceful shutdown**: handle `SIGTERM`, finish in-flight requests within `stopTimeout` (default 30 s, max 120 s on Fargate) and the ALB deregistration delay.
5. **Structured JSON logs** to stdout; let `awslogs` or FireLens ship them.
6. **Use ECS Exec instead of SSH**; it's audited in CloudTrail.
7. **Use `ecs_patterns`** in CDK for speed, but understand what it creates (`cdk synth`).
8. **Benchmark** your LLM API with realistic concurrent streams (`locust`, `k6`) before go-live; tune workers and task size.
9. **Keep base images updated** — rebuild weekly even without code changes to pick up OS patches.
10. **Document "how to deploy, how to roll back, how to read logs"** in the handover runbook.

---

## Hands-on labs

> ⚠️ Labs 2-5 create billable resources (ALB, NAT, Fargate, endpoints, EKS). Expect $1-5 if you finish and destroy within a few hours. Always run the cleanup steps.

### Lab 1 (Easy) — Containerise the FastAPI app and push to ECR

**Tasks**: Build the image from section 1.5, run locally with your AWS credentials, push to an ECR repo with immutable tags and scan-on-push, and view scan results.

**Acceptance criteria**: `curl localhost:8000/health` returns `{"status":"ok"}`; image visible in ECR; scan findings listed.

**Cleanup**: `aws ecr delete-repository --repository-name genai-api --force`.

<details><summary>Solution</summary>

```bash
docker build --platform linux/amd64 -t genai-api:v1.0.0 .
docker run --rm -p 8000:8000 -e AWS_REGION=ap-south-1 \
  -v ~/.aws:/home/appuser/.aws:ro -e AWS_PROFILE=default genai-api:v1.0.0 &
curl localhost:8000/health
curl -X POST localhost:8000/ask -H 'content-type: application/json' -d '{"question":"Hello"}'

aws ecr create-repository --repository-name genai-api --image-tag-mutability IMMUTABLE \
  --image-scanning-configuration scanOnPush=true
aws ecr get-login-password | docker login --username AWS --password-stdin $ACCOUNT.dkr.ecr.$REGION.amazonaws.com
docker tag genai-api:v1.0.0 $ACCOUNT.dkr.ecr.$REGION.amazonaws.com/genai-api:v1.0.0
docker push $ACCOUNT.dkr.ecr.$REGION.amazonaws.com/genai-api:v1.0.0

aws ecr wait image-scan-complete --repository-name genai-api --image-id imageTag=v1.0.0
aws ecr describe-image-scan-findings --repository-name genai-api --image-id imageTag=v1.0.0 \
  --query 'imageScanFindings.findingSeverityCounts'
```

Mounting `~/.aws` is for local testing only — never bake credentials into images.
</details>

### Lab 2 (Medium) — Deploy to ECS Fargate with CDK

**Tasks**: Deploy `GenAiApiStack` (section 2.2). Call `/ask` through the ALB. Find the logs in CloudWatch. Use ECS Exec to open a shell.

**Acceptance criteria**: `/ask` returns an answer through the ALB DNS name; logs visible in `/ecs/...` log group; ECS Exec works.

**Cleanup**: `cdk destroy GenAiApi-dev`.

<details><summary>Solution</summary>

Create the secret first (or remove the secret lines for the lab):

```bash
aws secretsmanager create-secret --name prod/vectordb --secret-string '{"password":"lab-only"}'
cdk bootstrap aws://$ACCOUNT/ap-south-1
cdk deploy GenAiApi-dev -c imageTag=v1.0.0
URL=$(aws cloudformation describe-stacks --stack-name GenAiApi-dev --query "Stacks[0].Outputs[?OutputKey=='Url'].OutputValue" --output text)
curl -X POST $URL/ask -H 'content-type: application/json' -d '{"question":"Explain Fargate in one line"}'

CLUSTER=$(aws ecs list-clusters --query 'clusterArns[0]' --output text)
TASK=$(aws ecs list-tasks --cluster $CLUSTER --query 'taskArns[0]' --output text)
aws ecs execute-command --cluster $CLUSTER --task $TASK --container web --interactive --command "/bin/sh"
```

Note: `ApplicationLoadBalancedFargateService` names the container `web` by default. ECS Exec needs the Session Manager plugin installed locally.

Cleanup: `cdk destroy GenAiApi-dev`, `aws secretsmanager delete-secret --secret-id prod/vectordb --force-delete-without-recovery`.
</details>

### Lab 3 (Medium) — Break it and let the circuit breaker roll back

**Tasks**: Push `v1.0.1` whose `/health` returns 500. Deploy it. Watch service events until the circuit breaker rolls back to `v1.0.0`.

**Acceptance criteria**: Service events show deployment failed and rollback; traffic never fully moved to the bad version (no outage observed with a `curl` loop).

**Cleanup**: same as Lab 2.

<details><summary>Solution</summary>

```python
@app.get("/health")
def health():
    raise HTTPException(status_code=500, detail="broken on purpose")
```

```bash
docker build --platform linux/amd64 -t $ACCOUNT.dkr.ecr.$REGION.amazonaws.com/genai-api:v1.0.1 . && \
docker push $ACCOUNT.dkr.ecr.$REGION.amazonaws.com/genai-api:v1.0.1
while true; do curl -s -o /dev/null -w "%{http_code}\n" $URL/health; sleep 2; done &
cdk deploy GenAiApi-dev -c imageTag=v1.0.1     # CloudFormation will eventually report failure/rollback
aws ecs describe-services --cluster $CLUSTER --services <svc> --query 'services[0].events[:15].message'
```

You should see "deployment failed: tasks failed to start" / "rolling back to deployment ...". The curl loop keeps returning 200 because `minHealthyPercent=100` keeps v1 tasks running. The rollback can take 10-30 minutes depending on thresholds.
</details>

### Lab 4 (Hard) — Autoscaling on request count with a load test

**Tasks**: Use `hey` or `k6` to generate 100 concurrent requests to `/health` for 10 minutes. Observe scale-out via `ALBRequestCountPerTarget`, then scale-in.

**Acceptance criteria**: Desired count increases above 2 during load and returns to 2 after cooldown; you can explain why CPU alone would not have scaled the `/ask` endpoint.

**Cleanup**: stop load test, `cdk destroy`.

<details><summary>Solution</summary>

```bash
hey -z 10m -c 100 $URL/health
watch -n 15 "aws ecs describe-services --cluster $CLUSTER --services <svc> --query 'services[0].[desiredCount,runningCount]'"
aws application-autoscaling describe-scaling-activities --service-namespace ecs --max-items 5
```

Target tracking creates CloudWatch alarms automatically (`TargetTracking-service/...-AlarmHigh/AlarmLow`). Scale-in is slower on purpose (cooldown 300 s + 15 datapoints for AlarmLow). For `/ask`, each request mostly waits on Bedrock, so CPU stays low; request-count scaling reacts to the real load.
</details>

### Lab 5 (Hard, optional) — Same app on EKS Auto Mode

**Tasks**: Create an EKS Auto Mode cluster, set up Pod Identity for the service account, deploy section 3.5 manifests, and call the app through the ALB created by the Ingress.

**Acceptance criteria**: `kubectl get ingress` shows an ALB address; `/ask` works using the pod's IAM role.

**Cleanup**: `kubectl delete -f k8s/app.yaml` (wait for ALB deletion), then `eksctl delete cluster --name genai`.

<details><summary>Solution</summary>

```bash
eksctl create cluster --name genai --region ap-south-1 --enable-auto-mode   # ~15-20 min
cat <<'EOF' | kubectl apply -f -
apiVersion: networking.k8s.io/v1
kind: IngressClass
metadata: {name: alb}
spec: {controller: eks.amazonaws.com/alb}
EOF
# IAM role trust policy for Pod Identity: principal pods.eks.amazonaws.com, actions sts:AssumeRole + sts:TagSession
kubectl create serviceaccount genai-api
aws eks create-pod-identity-association --cluster-name genai --namespace default \
  --service-account genai-api --role-arn arn:aws:iam::$ACCOUNT:role/genai-api-task
kubectl apply -f k8s/app.yaml
kubectl get ingress genai-api -w
```

Important: delete the Ingress **before** the cluster, otherwise the ALB may be orphaned and keep billing.
</details>

---

## Interview questions

<details><summary>1. What is the difference between the ECS task role and task execution role?</summary>

The execution role is used by the ECS/Fargate agent to set up the task: pull images from ECR, send logs to CloudWatch, fetch secrets referenced in the task definition. The task role is assumed by the application code inside the container for its own AWS API calls (Bedrock, S3, DynamoDB). Keep both least-privilege and separate.
</details>

<details><summary>2. ECS vs EKS — how do you advise a customer?</summary>

Start from team skills and requirements. ECS: AWS-native, simpler, no cluster upgrades, fast to production — great for small/medium teams. EKS: Kubernetes API and ecosystem (Helm, Argo CD, operators, Karpenter, GPU scheduling for self-hosted models), portability, but needs platform skills and regular version upgrades (or extended-support costs). If the customer already runs K8s well, use EKS; otherwise ECS Fargate is usually the faster, lower-risk choice.
</details>

<details><summary>3. Your Fargate tasks fail with CannotPullContainerError. How do you debug?</summary>

Check: the image URI/tag exists; execution role has ECR permissions (`ecr:GetAuthorizationToken`, `BatchGetImage`, `GetDownloadUrlForLayer`) and KMS decrypt if the repo uses a CMK; network path to ECR — tasks in private subnets need NAT or VPC endpoints for `ecr.api`, `ecr.dkr` and S3 gateway (layers come from S3); security groups/NACLs allow 443 to endpoints; public subnet tasks need a public IP; architecture matches.
</details>

<details><summary>4. How do you scale an LLM proxy service on ECS?</summary>

LLM calls are I/O-bound so CPU is a poor signal. Use target tracking on `ALBRequestCountPerTarget`, or a custom metric such as in-flight requests per task. Set min tasks ≥2 across AZs, quick scale-out and slow scale-in, and remember the real limit is often the Bedrock quota — scaling tasks beyond it only adds throttling. Combine with rate limiting (WAF/API Gateway) and request queueing.
</details>

<details><summary>5. How do you handle secrets in ECS?</summary>

Store in Secrets Manager or SSM Parameter Store (SecureString), reference them in the task definition `secrets` field (injected as env vars at task start, fetched by the execution role), or read them at runtime with caching via the task role for rotation without redeploys. Never bake secrets into images or plain `environment`. Encrypt with KMS, restrict IAM access, use VPC endpoints.
</details>

<details><summary>6. How does an ECS rolling deployment avoid downtime, and how does it roll back?</summary>

With `minimumHealthyPercent=100` and `maximumPercent=200`, ECS starts new tasks first, registers them with the ALB, waits for health checks, then drains old tasks using the deregistration delay. The deployment circuit breaker detects tasks that fail to start or fail health checks and automatically rolls back to the last completed deployment. CloudWatch alarm-based rollback can also be configured.
</details>

<details><summary>7. Why do users see 502/504 errors on long streaming LLM responses behind an ALB?</summary>

ALB idle timeout (default 60 s) closes connections with no data for that time; if the model takes longer before the first token, or the app's keep-alive is shorter than the ALB's, you get 502/504. Fix: raise ALB idle timeout, set app keep-alive greater than ALB timeout, stream tokens (keeps connection active), and set reasonable `maxTokens`.
</details>

<details><summary>8. When would you choose App Runner or Lambda over ECS?</summary>

App Runner for quick PoCs/simple web services where minimal setup matters and its region/feature limits are acceptable. Lambda for spiky, event-driven, short tasks with zero idle cost. ECS for long-running, streaming, high-steady-traffic, private-network, or heavy-dependency services needing fine control.
</details>

## Self-check

1. Which Fargate setting must match the image architecture?
2. Name the VPC endpoints needed for a private Fargate task to pull from ECR and log to CloudWatch without NAT.
3. What exit code usually means a container was killed for memory?
4. Why should `/health` not call Bedrock?
5. What is EKS Pod Identity used for?

<details><summary>Answers</summary>

1. `runtimePlatform.cpuArchitecture` (X86_64 or ARM64).
2. `com.amazonaws.<region>.ecr.api`, `ecr.dkr`, S3 gateway endpoint, `logs` (plus `secretsmanager`/`ssm` if secrets are used).
3. 137 (SIGKILL, OOM).
4. It is slow, costs money, and a model slowdown would make healthy tasks look unhealthy and be killed.
5. Giving Kubernetes pods (via service accounts) IAM role credentials without node-level permissions.
</details>

## Further reading

- Amazon ECR User Guide — https://docs.aws.amazon.com/AmazonECR/latest/userguide/what-is-ecr.html
- Amazon ECS Developer Guide — https://docs.aws.amazon.com/AmazonECS/latest/developerguide/Welcome.html
- ECS task definition parameters — https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definition_parameters.html
- ECS best practices guide — https://docs.aws.amazon.com/AmazonECS/latest/bestpracticesguide/intro.html
- ECS deployment circuit breaker — https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html
- Passing secrets to ECS containers — https://docs.aws.amazon.com/AmazonECS/latest/developerguide/specifying-sensitive-data.html
- AWS CDK `aws_ecs_patterns` — https://docs.aws.amazon.com/cdk/api/v2/python/aws_cdk.aws_ecs_patterns/README.html
- AWS App Runner Developer Guide — https://docs.aws.amazon.com/apprunner/latest/dg/what-is-apprunner.html
- Amazon EKS User Guide — https://docs.aws.amazon.com/eks/latest/userguide/what-is-eks.html
- EKS Auto Mode — https://docs.aws.amazon.com/eks/latest/userguide/automode.html
- EKS Pod Identity — https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html
- EKS Best Practices Guide — https://docs.aws.amazon.com/eks/latest/best-practices/introduction.html
- Bedrock Converse API — https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html
