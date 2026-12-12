# Module 2.7 — Serverless with AWS Lambda & Amazon API Gateway

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 12 hours

## Why this matters for an FDE

Most GenAI prototypes you build with customers start as "an API that calls Bedrock": a Lambda function behind API Gateway, authenticated with the customer's identity provider. Serverless lets you ship a working, secure demo in days, scale to production without managing servers, and pay nothing when idle. But production brings hard questions: cold starts, 29-second integration timeouts versus 60-second LLM answers, streaming tokens to the browser, throttling, retries, and connecting to private databases. An FDE must know these limits by heart and design around them.

## Learning objectives

- [ ] Explain the Lambda execution model (init, invoke, shutdown) and invocation types
- [ ] Reduce cold starts (package size, SnapStart, provisioned concurrency) and reuse connections
- [ ] Use layers, environment variables, Parameter Store/Secrets Manager safely
- [ ] Manage concurrency (reserved, provisioned, account quotas), timeouts and retries
- [ ] Run Lambda in a VPC correctly
- [ ] Use Powertools for AWS Lambda (Python): logging, tracing, metrics, idempotency, event handlers
- [ ] Choose REST vs HTTP vs WebSocket APIs and configure throttling, usage plans and CORS
- [ ] Secure APIs with Cognito, JWT authorizers, Lambda authorizers and IAM
- [ ] Stream LLM responses to clients
- [ ] Build and deploy a full GenAI API with SAM (and know the CDK equivalent)

---

## Part 1 — Basics

### 1.1 What is serverless?

Analogy: a taxi instead of owning a car. You do not maintain anything; you pay per ride; when there are more passengers, more taxis appear automatically. Serverless = no servers to manage, automatic scaling, pay per use, built-in high availability.

AWS serverless building blocks: **Lambda** (compute), **API Gateway** (HTTP front door), **DynamoDB** (DB), **S3** (storage), **SQS/SNS/EventBridge** (messaging), **Step Functions** (workflows), **Cognito** (users), **Bedrock** (GenAI models).

### 1.2 Lambda basics

A Lambda function = your code + a runtime + configuration. AWS runs it in a secure micro-VM (Firecracker) when an event arrives.

| Setting | Range / default | Notes |
|---|---|---|
| Runtimes | Python 3.10-3.13 (3.14 added late 2025), Node.js, Java, .NET, Ruby, custom (`provided.al2023`), container images | Use latest supported Python |
| Memory | 128 MB - 10,240 MB | **CPU scales with memory** (1,769 MB ≈ 1 vCPU, up to 6 vCPU) |
| Timeout | 1 s - **900 s (15 min)** | Default 3 s! |
| Ephemeral `/tmp` | 512 MB - 10,240 MB | |
| Package size | 50 MB zipped direct upload, 250 MB unzipped (incl. layers); container image up to 10 GB | |
| Sync payload | 6 MB request/response (streamed responses up to 20 MB soft limit — raised to 200 MB in 2025) | |
| Async payload | 256 KB (raised to 1 MB in 2025) | |
| Architecture | `x86_64` or `arm64` (Graviton, ~20% cheaper per GB-s) | |

Pricing: per request (~USD 0.20 per 1M) + per GB-second of duration. **Always-free tier**: 1M requests + 400,000 GB-seconds per month.

Minimal function:
```python
# app.py
import json

def handler(event, context):
    name = (event.get("queryStringParameters") or {}).get("name", "world")
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"message": f"Hello, {name}!",
                            "request_id": context.aws_request_id,
                            "remaining_ms": context.get_remaining_time_in_millis()}),
    }
```

Deploy with the CLI (to understand the pieces):
```bash
zip function.zip app.py
aws lambda create-function --function-name hello-lab \
  --runtime python3.12 --handler app.handler --architectures arm64 \
  --role arn:aws:iam::111122223333:role/demo-lambda-role \
  --zip-file fileb://function.zip --timeout 10 --memory-size 256

aws lambda invoke --function-name hello-lab \
  --cli-binary-format raw-in-base64-out \
  --payload '{"queryStringParameters":{"name":"Ravi"}}' out.json && cat out.json
```

### 1.3 Invocation types

| Type | Who waits? | Retries | Examples |
|---|---|---|---|
| **Synchronous** | Caller waits for the result | Caller's responsibility | API Gateway, Function URLs, SDK `invoke` |
| **Asynchronous** | Event queued internally; caller gets 202 | 2 retries by Lambda (configurable 0-2), then **on-failure destination**/DLQ | S3, SNS, EventBridge |
| **Event source mapping (poll-based)** | Lambda polls the source | Until success/expiry; batch semantics | SQS, Kinesis, DynamoDB Streams, Kafka |

### 1.4 The execution environment lifecycle

```
 COLD START                                     WARM INVOKES
 ┌───────────────┬──────────────────┐        ┌─────────┐ ┌─────────┐ ┌─────────┐
 │ Download code │ INIT: runtime +  │ ─────► │ handler │ │ handler │ │ handler │ ... idle → shutdown
 │ start microVM │ your global code │        └─────────┘ └─────────┘ └─────────┘
 └───────────────┴──────────────────┘
   (100 ms - several seconds)              Same environment reused: globals, /tmp, connections survive
```

- One environment handles **one request at a time**. 100 parallel requests → 100 environments.
- Code **outside the handler** runs once per environment (init). Put SDK clients, DB connections and config loading there.
- Since August 2025, the INIT phase is **billed** for on-demand ZIP functions with managed runtimes (it was free before) — another reason to keep init lean.

```python
import os, boto3
from botocore.config import Config

# Init phase: runs once per environment
bedrock = boto3.client("bedrock-runtime", config=Config(read_timeout=120, retries={"max_attempts": 3, "mode": "adaptive"}))
MODEL_ID = os.environ["MODEL_ID"]

def handler(event, context):
    # Invoke phase: runs on every request; reuses `bedrock`
    ...
```

### 1.5 Environment variables and configuration

- Environment variables: non-secret config (`TABLE_NAME`, `MODEL_ID`, `LOG_LEVEL`). Encrypted at rest with KMS; still visible to anyone with `lambda:GetFunctionConfiguration`.
- **Secrets**: Secrets Manager or SSM Parameter Store (SecureString). Fetch at init and cache, or use the **AWS Parameters and Secrets Lambda Extension** (local HTTP cache) or Powertools `parameters` utility with caching.

```python
from aws_lambda_powertools.utilities import parameters
API_KEY = parameters.get_secret("prod/partner-api-key", max_age=300)  # cached 5 minutes
```

### 1.6 Layers

A layer is a zip of libraries/data mounted at `/opt`. Up to 5 layers per function; counts toward the 250 MB unzipped limit.

Use for: shared internal libraries, large dependencies, the **Powertools for AWS Lambda** public layer (ARN published per Region/version in Powertools docs). Do not use layers as a substitute for proper dependency management — for most apps, bundling dependencies with SAM/CDK is simpler. Version layers and pin versions.

```bash
mkdir -p layer/python && pip install requests -t layer/python --platform manylinux2014_aarch64 --only-binary=:all:
cd layer && zip -r ../requests-layer.zip python && cd ..
aws lambda publish-layer-version --layer-name requests --zip-file fileb://requests-layer.zip \
  --compatible-runtimes python3.12 --compatible-architectures arm64
```

---

## Part 2 — Intermediate

### 2.1 Concurrency

**Concurrency** = number of requests being processed at the same moment ≈ requests/sec × average duration (s). Example: 200 req/s × 3 s Bedrock call = 600 concurrent executions.

| Control | What it does |
|---|---|
| Account concurrency quota | Default **1,000** per Region (shared by all functions); request increases |
| Scaling rate | Each function can add 1,000 concurrent environments every 10 seconds |
| **Reserved concurrency** | Guarantees and **caps** a function's concurrency (set to 0 to disable a function in an emergency) |
| **Provisioned concurrency** | Pre-initialized environments → no cold starts; costs money even when idle |

```bash
aws lambda put-function-concurrency --function-name chat-api --reserved-concurrent-executions 200
aws lambda put-provisioned-concurrency-config --function-name chat-api --qualifier live \
  --provisioned-concurrent-executions 20
```

Protect downstream systems: a Lambda with no reserved limit can overwhelm a database or exhaust your **Bedrock tokens-per-minute quota**. Set reserved concurrency to match what downstream can handle; throttled requests return `429 TooManyRequestsException` to sync callers.

### 2.2 Cold start reduction

| Technique | Effect |
|---|---|
| Smaller package, fewer imports, lazy-import rarely used libs | Faster init |
| More memory (more CPU) | Faster init and execution; sometimes cheaper overall |
| arm64 | Often similar or better, cheaper |
| **SnapStart** (Java, **Python 3.12+**, .NET 8+) | Snapshot of initialized environment; restores fast. Watch uniqueness (random seeds) and network connections at restore — use runtime hooks |
| Provisioned concurrency | Eliminates cold starts for N environments |
| Avoid VPC? | Not needed anymore — VPC cold-start penalty was removed in 2019 (Hyperplane ENIs) |

For typical Python APIs with boto3 only, cold starts are ~200-500 ms; heavy libraries (pandas, langchain) can push it to several seconds.

### 2.3 Timeouts and retries — the chain must be consistent

```
 Client (browser timeout 60 s)
   └► API Gateway (integration timeout 29 s default; REST regional/private can be raised beyond 29 s via quota request since 2024)
        └► Lambda (timeout e.g. 28 s)
             └► Bedrock SDK call (read_timeout e.g. 25 s, retries 2)
```

Rule: **each inner timeout must be shorter than the outer one**, otherwise the client gets a timeout while work continues (and you pay for it). For long LLM work (> 29 s): use **response streaming**, or an **async pattern** (submit job → return 202 + job ID → process via SQS/Step Functions → poll or WebSocket/notify).

Async invocations: configure retries and destinations:
```bash
aws lambda put-function-event-invoke-config --function-name ingest-doc \
  --maximum-retry-attempts 1 --maximum-event-age-in-seconds 3600 \
  --destination-config '{"OnFailure":{"Destination":"arn:aws:sqs:ap-south-1:111122223333:ingest-dlq"}}'
```

SQS event source: set queue visibility timeout ≥ 6 × function timeout; use `ReportBatchItemFailures` (partial batch response); configure `maximum concurrency` on the event source mapping to protect downstream.

### 2.4 Lambda in a VPC

Attach a function to private subnets when it must reach private resources (RDS, ElastiCache, on-prem via TGW).

- Lambda creates shared Hyperplane ENIs in your subnets (needs free IPs; role needs `AWSLambdaVPCAccessExecutionRole` permissions).
- **No internet by default** — even in a public subnet (Lambda ENIs never get public IPs). To reach AWS APIs (Bedrock, Secrets Manager, DynamoDB) or the internet: NAT Gateway or VPC endpoints (see Module 2.3).
- Use subnets in ≥ 2 AZs; SG egress must allow needed ports.
- Only put Lambda in a VPC if it needs private resources. A function that only calls DynamoDB, S3 and Bedrock does not need a VPC (unless policy requires all traffic through endpoints).

### 2.5 Powertools for AWS Lambda (Python)

Open-source toolkit maintained by AWS; implements serverless best practices. Install with `pip install "aws-lambda-powertools[tracer]"` or use the public layer.

```python
import os, json
from aws_lambda_powertools import Logger, Tracer, Metrics
from aws_lambda_powertools.metrics import MetricUnit
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from aws_lambda_powertools.event_handler.exceptions import BadRequestError
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.utilities.idempotency import (
    DynamoDBPersistenceLayer, IdempotencyConfig, idempotent_function)
from aws_lambda_powertools.utilities.typing import LambdaContext

logger = Logger()                         # structured JSON logs, service name from POWERTOOLS_SERVICE_NAME
tracer = Tracer()                         # AWS X-Ray
metrics = Metrics(namespace="GenAIApp")   # CloudWatch Embedded Metric Format (no API calls)
app = APIGatewayHttpResolver()

persistence = DynamoDBPersistenceLayer(table_name=os.environ["IDEMPOTENCY_TABLE"])
idem_config = IdempotencyConfig(event_key_jmespath="request_id", expires_after_seconds=3600)

@app.post("/orders")
@tracer.capture_method
def create_order():
    body = app.current_event.json_body or {}
    if "request_id" not in body:
        raise BadRequestError("request_id is required")
    result = process_order(order=body)
    metrics.add_metric(name="OrdersCreated", unit=MetricUnit.Count, value=1)
    return {"order": result}, 201

@idempotent_function(data_keyword_argument="order", persistence_store=persistence, config=idem_config)
def process_order(order: dict) -> dict:
    logger.info("Processing order", extra={"request_id": order["request_id"]})
    return {"id": order["request_id"], "status": "CREATED"}

@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
def handler(event: dict, context: LambdaContext) -> dict:
    idem_config.register_lambda_context(context)
    return app.resolve(event, context)
```

Other utilities: `batch` (SQS partial failures), `parameters` (SSM/Secrets with cache), `validation` / `parser` (Pydantic models), `feature_flags`, `data_masking`, `event_handler` for REST/HTTP/ALB/Function URL/AppSync/**Bedrock Agents** action groups.

### 2.6 API Gateway: REST vs HTTP vs WebSocket

| Feature | REST API (v1) | HTTP API (v2) | WebSocket API |
|---|---|---|---|
| Price (first tier) | ~USD 3.50 / M requests | ~USD 1.00 / M (≈70% cheaper) | per message + connection-minute |
| Latency | Higher | Lower | Persistent connection |
| Auth | IAM, Cognito user pools, Lambda authorizer, API keys + usage plans | IAM, **JWT authorizer** (Cognito/any OIDC), Lambda authorizer | IAM, Lambda authorizer on `$connect` |
| Request validation/transformation | Yes (models, VTL mapping templates) | Parameter mapping only | Route selection |
| AWS WAF | **Yes** | No (put CloudFront + WAF in front) | No |
| Private APIs (VPC-only) | **Yes** | No (private *integrations* yes) | No |
| Caching | Yes | No | No |
| Usage plans / API keys | Yes | No | No |
| Response streaming | **Yes (since Nov 2025)** | No | n/a (push messages) |
| Max integration timeout | 29 s default, can be increased for Regional/private APIs | 30 s | 29 s per message; connection up to 2 h, 10 min idle |
| Typical use | Enterprise APIs needing WAF, private, usage plans | Simple, cheap, JWT-secured APIs | Chat UIs, real-time updates |

Rule of thumb: **HTTP API** by default; **REST API** when you need WAF, private endpoints, API keys/usage plans, caching, request validation, or streaming; **WebSocket** for bidirectional real-time chat.

Payload: Lambda proxy integration passes the whole request as `event`. HTTP API uses **payload format 2.0** (simpler `event["requestContext"]["http"]["method"]`, `rawPath`, cookies), REST uses 1.0.

Throttling: account-level default **10,000 req/s with 5,000 burst** per Region; set stage/route limits and (REST) per-client usage plans. Configure **CORS** on the API (HTTP API has a simple CORS config) — and return CORS headers from Lambda for REST proxy integrations.

### 2.7 Authentication and authorization options

```
 Browser ──login──► Cognito User Pool (or Entra ID/Okta via OIDC federation)
    │                      │ returns ID + access tokens (JWT)
    └──── Authorization: Bearer <access token> ──► API Gateway
                                                    ├─ JWT authorizer (HTTP API): checks signature, issuer, audience, scopes
                                                    ├─ Cognito authorizer (REST)
                                                    ├─ Lambda authorizer: custom logic (API keys in DB, legacy tokens, fine-grained)
                                                    └─ IAM (SigV4): service-to-service, internal tools
```

| Option | Best for | Notes |
|---|---|---|
| JWT authorizer (HTTP API) | Any OIDC IdP, scopes | No code; cached by API GW |
| Cognito user pool authorizer (REST) | Cognito users | Validates ID or access token |
| Lambda authorizer (TOKEN/REQUEST) | Custom tokens, multi-tenant rules, enrich context | Cache results (TTL) to save cost/latency |
| IAM auth | Machine-to-machine within AWS, cross-account | Caller signs with SigV4 |
| Mutual TLS | B2B partners with certificates | Custom domain required |
| API keys (REST) | Identifying/rate-limiting clients | **Not** authentication alone |

Lambda authorizer (HTTP API, simple response format):
```python
import os, hmac

VALID_KEYS = {os.environ["PARTNER_KEY_HASH"]: "partner-a"}   # demo only; store in DynamoDB/Secrets

def handler(event, context):
    token = (event.get("headers") or {}).get("x-api-key", "")
    for k, tenant in VALID_KEYS.items():
        if hmac.compare_digest(token, k):
            return {"isAuthorized": True, "context": {"tenant": tenant}}
    return {"isAuthorized": False}
```

In the backend, read identity from the request context — never trust a tenant ID sent in the body:
```python
claims = event["requestContext"]["authorizer"]["jwt"]["claims"]   # HTTP API JWT authorizer
user_id, groups = claims["sub"], claims.get("cognito:groups", "")
```

---

## Part 3 — Advanced / Production

### 3.1 Response streaming for LLM answers

Users expect tokens to appear as they are generated. Options:

| Option | How | Notes |
|---|---|---|
| **Lambda Function URL** with `InvokeMode: RESPONSE_STREAM` | Native streaming in Node.js; for Python use **Lambda Web Adapter** + FastAPI/Flask | Auth with IAM (e.g. CloudFront + OAC) or your own token check |
| **API Gateway REST API response streaming** (Nov 2025) | Lambda proxy integration with streaming enabled | WAF, authorizers, longer responses |
| **WebSocket API** | Lambda posts chunks to the connection via `@connections` API | Bidirectional, good for chat UIs |
| ALB → ECS/Fargate | Server-sent events from a container | No Lambda limits; for heavy traffic |

Python streaming with Bedrock `converse_stream`, FastAPI and Lambda Web Adapter:
```python
# app/main.py
import boto3, os
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

br = boto3.client("bedrock-runtime")
MODEL_ID = os.environ.get("MODEL_ID", "amazon.nova-lite-v1:0")
api = FastAPI()

class Ask(BaseModel):
    question: str

@api.post("/chat")
def chat(req: Ask):
    def gen():
        resp = br.converse_stream(
            modelId=MODEL_ID,
            messages=[{"role": "user", "content": [{"text": req.question}]}],
            inferenceConfig={"maxTokens": 800, "temperature": 0.3})
        for ev in resp["stream"]:
            if "contentBlockDelta" in ev:
                yield ev["contentBlockDelta"]["delta"].get("text", "")
    return StreamingResponse(gen(), media_type="text/plain")
```
SAM snippet (container or zip + adapter layer):
```yaml
  StreamFn:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: app/
      Handler: run.sh                # script: exec python -m uvicorn main:api --port=$PORT
      Runtime: python3.12
      Architectures: [arm64]
      MemorySize: 1024
      Timeout: 300
      Layers:
        - !Sub arn:aws:lambda:${AWS::Region}:753240598075:layer:LambdaAdapterLayerArm64:25   # check latest version
      Environment:
        Variables:
          AWS_LAMBDA_EXEC_WRAPPER: /opt/bootstrap
          AWS_LWA_INVOKE_MODE: response_stream
          PORT: "8000"
      FunctionUrlConfig:
        AuthType: AWS_IAM
        InvokeMode: RESPONSE_STREAM
```

### 3.2 Architecture patterns

```
 Pattern A — Sync GenAI API (answers < ~25 s)
 Client ─► CloudFront+WAF ─► API GW (HTTP, JWT) ─► Lambda ─► Bedrock
                                                      └────► DynamoDB (history)

 Pattern B — Async long jobs (document summarization, minutes)
 Client ─POST /jobs─► API GW ─► Lambda ─► SQS ─► Worker Lambda / Step Functions ─► Bedrock
    ▲                     └─ returns 202 {jobId}                         └─► DynamoDB status + S3 result
    └──GET /jobs/{id} (poll) or WebSocket push / EventBridge notification

 Pattern C — Storage-first: API GW → SQS direct service integration (no Lambda) for high-volume ingestion
```

Step Functions are excellent for multi-step GenAI workflows (extract → classify → summarize → human approval) with built-in retries and a direct **Bedrock InvokeModel** integration.

### 3.3 Full worked example — "Ask the Policy" GenAI API with SAM

Goal: `POST /ask` authenticated with Cognito JWT; Lambda calls Bedrock `converse`; stores Q&A in DynamoDB with TTL; Powertools logging/metrics/tracing; `GET /history` returns the user's last 10 questions.

Project layout:
```
ask-policy/
├── template.yaml
├── src/
│   ├── app.py
│   └── requirements.txt      # aws-lambda-powertools[tracer]
└── events/ask.json
```

`template.yaml`:
```yaml
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31
Description: Ask-the-Policy GenAI API

Parameters:
  ModelId:
    Type: String
    Default: amazon.nova-lite-v1:0      # confirm availability in your Region / use inference profile ID if required
  Stage:
    Type: String
    Default: dev

Globals:
  Function:
    Runtime: python3.12
    Architectures: [arm64]
    MemorySize: 512
    Timeout: 25
    Tracing: Active
    LoggingConfig:
      LogFormat: JSON
    Environment:
      Variables:
        POWERTOOLS_SERVICE_NAME: ask-policy
        POWERTOOLS_METRICS_NAMESPACE: AskPolicy
        TABLE_NAME: !Ref HistoryTable
        MODEL_ID: !Ref ModelId

Resources:
  UserPool:
    Type: AWS::Cognito::UserPool
    Properties:
      UserPoolName: !Sub ask-policy-${Stage}
      UsernameAttributes: [email]
      AutoVerifiedAttributes: [email]
      Policies:
        PasswordPolicy: {MinimumLength: 12, RequireNumbers: true, RequireSymbols: true, RequireUppercase: true, RequireLowercase: true}

  UserPoolClient:
    Type: AWS::Cognito::UserPoolClient
    Properties:
      UserPoolId: !Ref UserPool
      GenerateSecret: false
      ExplicitAuthFlows: [ALLOW_USER_PASSWORD_AUTH, ALLOW_REFRESH_TOKEN_AUTH, ALLOW_USER_SRP_AUTH]

  HttpApi:
    Type: AWS::Serverless::HttpApi
    Properties:
      StageName: !Ref Stage
      DefaultRouteSettings:
        ThrottlingBurstLimit: 50
        ThrottlingRateLimit: 20
      CorsConfiguration:
        AllowOrigins: ["http://localhost:3000"]
        AllowMethods: [GET, POST, OPTIONS]
        AllowHeaders: [authorization, content-type]
      Auth:
        DefaultAuthorizer: CognitoJwt
        Authorizers:
          CognitoJwt:
            IdentitySource: $request.header.Authorization
            JwtConfiguration:
              issuer: !Sub https://cognito-idp.${AWS::Region}.amazonaws.com/${UserPool}
              audience: [!Ref UserPoolClient]

  HistoryTable:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - {AttributeName: pk, AttributeType: S}
        - {AttributeName: sk, AttributeType: S}
      KeySchema:
        - {AttributeName: pk, KeyType: HASH}
        - {AttributeName: sk, KeyType: RANGE}
      TimeToLiveSpecification: {AttributeName: expires_at, Enabled: true}
      PointInTimeRecoverySpecification: {PointInTimeRecoveryEnabled: true}
      SSESpecification: {SSEEnabled: true}

  AskFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: src/
      Handler: app.handler
      ReservedConcurrentExecutions: 50          # protect Bedrock quota & cost
      Policies:
        - DynamoDBCrudPolicy: {TableName: !Ref HistoryTable}
        - Statement:
            - Effect: Allow
              Action: [bedrock:InvokeModel]
              Resource:
                - !Sub arn:aws:bedrock:${AWS::Region}::foundation-model/${ModelId}
      Events:
        Ask:
          Type: HttpApi
          Properties: {ApiId: !Ref HttpApi, Path: /ask, Method: POST}
        History:
          Type: HttpApi
          Properties: {ApiId: !Ref HttpApi, Path: /history, Method: GET}

  ErrorsAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmDescription: AskFunction errors
      Namespace: AWS/Lambda
      MetricName: Errors
      Dimensions: [{Name: FunctionName, Value: !Ref AskFunction}]
      Statistic: Sum
      Period: 300
      EvaluationPeriods: 1
      Threshold: 5
      ComparisonOperator: GreaterThanOrEqualToThreshold
      TreatMissingData: notBreaching

Outputs:
  ApiUrl: {Value: !Sub "https://${HttpApi}.execute-api.${AWS::Region}.amazonaws.com/${Stage}"}
  UserPoolId: {Value: !Ref UserPool}
  UserPoolClientId: {Value: !Ref UserPoolClient}
```

`src/app.py`:
```python
import os, time
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key
from botocore.config import Config
from aws_lambda_powertools import Logger, Tracer, Metrics
from aws_lambda_powertools.metrics import MetricUnit
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from aws_lambda_powertools.event_handler.exceptions import BadRequestError, ServiceError
from aws_lambda_powertools.logging import correlation_paths

logger, tracer, metrics = Logger(), Tracer(), Metrics()
app = APIGatewayHttpResolver()

bedrock = boto3.client("bedrock-runtime",
                       config=Config(connect_timeout=3, read_timeout=20, retries={"max_attempts": 2, "mode": "adaptive"}))
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
MODEL_ID = os.environ["MODEL_ID"]

SYSTEM_PROMPT = ("You are a helpful assistant for company HR policies. "
                 "Answer briefly. If you do not know, say you do not know.")

def current_user() -> str:
    return app.current_event.request_context.authorizer.jwt_claim["sub"]

@app.post("/ask")
@tracer.capture_method
def ask():
    body = app.current_event.json_body or {}
    question = (body.get("question") or "").strip()
    if not question or len(question) > 2000:
        raise BadRequestError("question is required (max 2000 chars)")

    start = time.time()
    try:
        resp = bedrock.converse(
            modelId=MODEL_ID,
            system=[{"text": SYSTEM_PROMPT}],
            messages=[{"role": "user", "content": [{"text": question}]}],
            inferenceConfig={"maxTokens": 500, "temperature": 0.2})
    except bedrock.exceptions.ThrottlingException:
        raise ServiceError(429, "Model is busy, please retry")
    answer = resp["output"]["message"]["content"][0]["text"]
    usage = resp["usage"]

    metrics.add_metric(name="InputTokens", unit=MetricUnit.Count, value=usage["inputTokens"])
    metrics.add_metric(name="OutputTokens", unit=MetricUnit.Count, value=usage["outputTokens"])
    metrics.add_metric(name="ModelLatencyMs", unit=MetricUnit.Milliseconds, value=(time.time() - start) * 1000)

    now = datetime.now(timezone.utc).isoformat()
    table.put_item(Item={
        "pk": f"USER#{current_user()}", "sk": f"Q#{now}",
        "question": question, "answer": answer,
        "expires_at": int(time.time()) + 30 * 24 * 3600})
    return {"answer": answer, "usage": usage}

@app.get("/history")
@tracer.capture_method
def history():
    resp = table.query(KeyConditionExpression=Key("pk").eq(f"USER#{current_user()}") & Key("sk").begins_with("Q#"),
                       ScanIndexForward=False, Limit=10)
    return {"items": [{"question": i["question"], "answer": i["answer"], "at": i["sk"][2:]} for i in resp["Items"]]}

@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
def handler(event, context):
    return app.resolve(event, context)
```

Build, deploy, test:
```bash
pip install aws-sam-cli            # or use the installer
sam build
sam deploy --guided                # first time; saves samconfig.toml
# Create a test user
POOL=<UserPoolId>; CLIENT=<UserPoolClientId>; API=<ApiUrl>
aws cognito-idp sign-up --client-id $CLIENT --username you@example.com --password 'Str0ng!Passw0rd'
aws cognito-idp admin-confirm-sign-up --user-pool-id $POOL --username you@example.com
TOKEN=$(aws cognito-idp initiate-auth --client-id $CLIENT --auth-flow USER_PASSWORD_AUTH \
  --auth-parameters USERNAME=you@example.com,PASSWORD='Str0ng!Passw0rd' \
  --query AuthenticationResult.AccessToken --output text)

curl -s -X POST "$API/ask" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"question":"How many days of annual leave do new employees get?"}'
curl -s "$API/history" -H "Authorization: Bearer $TOKEN"
curl -s -o /dev/null -w "%{http_code}\n" -X POST "$API/ask"      # 401 without token

sam logs -n AskFunction --stack-name ask-policy --tail
sam delete                         # cleanup
```

Note on the JWT audience: Cognito **access tokens** have no `aud` claim; API Gateway JWT authorizers then check the `client_id` claim against `audience`, so the configuration above works for both ID and access tokens.

Local testing: `sam local invoke AskFunction -e events/ask.json` or `sam local start-api`; for quick iteration in the cloud use `sam sync --watch`.

### 3.4 Same API in CDK (Python) — key parts

```python
from aws_cdk import Stack, Duration, aws_lambda as _lambda, aws_dynamodb as ddb, aws_iam as iam, aws_cognito as cognito
from aws_cdk.aws_apigatewayv2 import HttpApi, HttpMethod, CorsPreflightOptions, CorsHttpMethod
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration
from aws_cdk.aws_apigatewayv2_authorizers import HttpUserPoolAuthorizer
from constructs import Construct

class AskPolicyStack(Stack):
    def __init__(self, scope: Construct, cid: str, **kw):
        super().__init__(scope, cid, **kw)
        model_id = "amazon.nova-lite-v1:0"
        pool = cognito.UserPool(self, "Pool", sign_in_aliases=cognito.SignInAliases(email=True), self_sign_up_enabled=False)
        client = pool.add_client("Web", auth_flows=cognito.AuthFlow(user_password=True, user_srp=True))
        table = ddb.TableV2(self, "History",
            partition_key=ddb.Attribute(name="pk", type=ddb.AttributeType.STRING),
            sort_key=ddb.Attribute(name="sk", type=ddb.AttributeType.STRING),
            time_to_live_attribute="expires_at")

        fn = _lambda.Function(self, "Ask", runtime=_lambda.Runtime.PYTHON_3_12, architecture=_lambda.Architecture.ARM_64,
            handler="app.handler", code=_lambda.Code.from_asset("src"),   # bundle deps or use the Powertools layer
            timeout=Duration.seconds(25), memory_size=512, tracing=_lambda.Tracing.ACTIVE,
            reserved_concurrent_executions=50,
            environment={"TABLE_NAME": table.table_name, "MODEL_ID": model_id, "POWERTOOLS_SERVICE_NAME": "ask-policy"})
        table.grant_read_write_data(fn)
        fn.add_to_role_policy(iam.PolicyStatement(actions=["bedrock:InvokeModel"],
            resources=[f"arn:aws:bedrock:{self.region}::foundation-model/{model_id}"]))

        api = HttpApi(self, "Api", cors_preflight=CorsPreflightOptions(
            allow_origins=["http://localhost:3000"], allow_methods=[CorsHttpMethod.GET, CorsHttpMethod.POST],
            allow_headers=["authorization", "content-type"]))
        auth = HttpUserPoolAuthorizer("Jwt", pool, user_pool_clients=[client])
        integ = HttpLambdaIntegration("AskInteg", fn)
        api.add_routes(path="/ask", methods=[HttpMethod.POST], integration=integ, authorizer=auth)
        api.add_routes(path="/history", methods=[HttpMethod.GET], integration=integ, authorizer=auth)
```

For Python dependency bundling in CDK, use `aws_cdk.aws_lambda_python_alpha.PythonFunction` (Docker-based) or add the Powertools public layer.

### 3.5 Observability and operations

- **Logs**: JSON structured logs (Powertools Logger or native `LoggingConfig: JSON`), log retention set (default is *never expire* — cost!), correlation IDs.
- **Metrics**: Errors, Throttles, Duration p95/p99, ConcurrentExecutions, IteratorAge (streams), API GW 4XX/5XX/Latency; custom token metrics for GenAI cost.
- **Tracing**: X-Ray (or CloudWatch Application Signals / OpenTelemetry).
- **Deployments**: versions + aliases; **gradual deployment** with CodeDeploy (`DeploymentPreference: Canary10Percent5Minutes` in SAM) and automatic rollback on alarms.
- **Security**: one role per function; code signing for regulated customers; Lambda recursive loop detection is on by default; scan dependencies; use Secrets Manager.

### 3.6 Cost model and when NOT to use Lambda

Monthly cost ≈ requests × USD 0.20/M + GB-s × ~USD 0.0000133 (arm64) + API GW + downstream (Bedrock tokens usually dominate GenAI cost).

Example: 3M requests/month, 512 MB, 2 s average (waiting on Bedrock): GB-s = 3M × 0.5 × 2 = 3M GB-s ≈ USD 40 + requests USD 0.60 + HTTP API USD 3. Cheap — but note you pay Lambda while it **waits** for the model.

Consider containers (ECS Fargate/App Runner/EKS) when: steady high traffic (always-on is cheaper), long-lived connections/streams > 15 min, large models or GPUs, heavy frameworks with slow cold start, or need for > 10 GB memory.

---

## Real-world FDE scenario

**Customer:** A retail bank wants an internal "Policy Copilot" for 8,000 branch staff, answering questions on lending and KYC policies, integrated with their Microsoft Entra ID SSO. Must pass the bank's security review in 6 weeks.

**Design decisions:**
1. **API type**: The bank requires AWS WAF on every internet-facing endpoint and private access from branch networks over Direct Connect. → **REST API** (Regional, with WAF) instead of HTTP API, plus a **private REST API** for internal tooling via an `execute-api` VPC endpoint. Trade-off: ~3.5× higher API cost, accepted (API cost is small vs model cost).
2. **Auth**: Entra ID as OIDC IdP federated into a **Cognito user pool**; Cognito authorizer validates tokens; branch role from an Entra group claim used for document-level filtering. Tenant/role read only from verified claims.
3. **Latency**: some answers took 35-50 s (long policy context). Initially hit the 29 s timeout → 504s. Fix: **REST API response streaming** so first tokens arrive in ~1.5 s; Lambda timeout 120 s; reduced context via better retrieval.
4. **Concurrency & quotas**: Bank-wide morning peak (10:00 branch opening) produced 600 concurrent requests. Bedrock tokens-per-minute quota was the bottleneck, not Lambda. Actions: quota increase request, reserved concurrency 300 on the function (fail fast with friendly "busy" message), semantic cache for top FAQs, and provisioned concurrency of 50 between 09:30-11:00 via Application Auto Scaling scheduled actions.
5. **VPC**: Lambda in VPC only because it needed the on-prem KYC rules service; Bedrock/DynamoDB/Secrets via interface/gateway endpoints, no NAT.
6. **Ops**: canary deployments with automatic rollback on 5XX alarm; Powertools idempotency on the "report wrong answer" endpoint to prevent duplicates.

**Outcome:** Security review passed on first attempt because every control (WAF, private API, SSO, least-privilege roles, encryption, logging) was in the SAM template and easy to audit.

## Common mistakes & how to avoid them

| Mistake | Impact | How to avoid |
|---|---|---|
| Default 3 s timeout with Bedrock calls | Random timeouts | Set realistic timeouts; align chain (client > API GW > Lambda > SDK) |
| Creating SDK clients inside the handler | Slower, more cold-start-like latency | Create at module level |
| Lambda timeout > API GW timeout | Client sees 504 while Lambda keeps running/billing | Lambda timeout < integration timeout, or async/streaming |
| No reserved concurrency | Downstream DB/Bedrock overwhelmed; one function starves others | Reserved concurrency per critical function |
| Putting Lambda in VPC "for security" without endpoints | Calls to AWS APIs hang | Endpoints/NAT, or don't use VPC if not needed |
| Trusting `user_id` from request body | Privilege escalation between users | Use authorizer claims |
| API keys as the only auth | Keys leak; no identity | JWT/IAM auth; API keys for throttling only |
| Logs never expire | Growing CloudWatch bill | Set log retention (e.g. 30-90 days) |
| Non-idempotent handlers with retries | Duplicate orders/emails | Powertools idempotency, conditional writes |
| Huge deployment packages | Slow cold starts, size limits | Trim deps, container images, lazy imports |
| Recursive triggers (S3 → Lambda → same bucket) | Runaway cost | Separate prefixes/buckets; recursion detection |

## Best practices / strategies

- **Design**: one function per responsibility (or a small "Lambdalith" with an event-handler router for one API — both fine; be consistent). Keep handlers thin; business logic testable without AWS.
- **Performance**: init outside handler; tune memory with **AWS Lambda Power Tuning**; arm64; SnapStart for Python 3.12+ when init is heavy.
- **Resilience**: timeouts and retries with jitter; DLQs/on-failure destinations; idempotency; partial batch responses; reserved concurrency to protect downstream.
- **Security**: least-privilege role per function; secrets in Secrets Manager; JWT/IAM auth; WAF on public APIs; input validation (Powertools parser/Pydantic); no sensitive data in logs (Powertools data masking).
- **GenAI specifics**: stream responses; track token usage as metrics; cap `maxTokens`; cache frequent answers; handle `ThrottlingException` gracefully; consider Bedrock cross-Region inference profiles for throughput (if residency allows).
- **Cost**: log retention; right-size memory; avoid Lambda idle-waiting for very long jobs (Step Functions wait states are free-ish); HTTP API when features suffice.
- **Delivery**: IaC (SAM/CDK), CI/CD with OIDC, gradual deployments with alarms, `sam sync` for dev loops.

## Hands-on labs

### Lab 1 (Easy) — Hello Lambda + Function URL

**Tasks**: Create the `hello-lab` function (section 1.2) and add a Function URL with `AuthType NONE` (lab only). Call it from the browser. Observe cold vs warm duration in CloudWatch Logs (`Init Duration` appears only on cold start).

**Acceptance criteria**: Browser shows JSON greeting; you can point to a REPORT line with and without `Init Duration`.

**Cleanup**: Delete function URL, function and log group.

<details><summary>Solution</summary>

```bash
aws lambda create-function-url-config --function-name hello-lab --auth-type NONE
aws lambda add-permission --function-name hello-lab --statement-id url --action lambda:InvokeFunctionUrl \
  --principal "*" --function-url-auth-type NONE
# Since late 2025, public Function URLs also need lambda:InvokeFunction permission:
aws lambda add-permission --function-name hello-lab --statement-id url-invoke --action lambda:InvokeFunction \
  --principal "*" --invoked-via-function-url
URL=$(aws lambda get-function-url-config --function-name hello-lab --query FunctionUrl --output text)
curl "${URL}?name=Ravi"; curl "${URL}?name=Ravi"
aws logs tail /aws/lambda/hello-lab --since 5m | grep REPORT
# Cleanup
aws lambda delete-function-url-config --function-name hello-lab
aws lambda delete-function --function-name hello-lab
aws logs delete-log-group --log-group-name /aws/lambda/hello-lab
```
(If `--invoked-via-function-url` is not recognized by your CLI version, update the CLI; older accounts only need the first permission.)
</details>

### Lab 2 (Medium) — SQS → Lambda with partial batch failures

**Tasks**: SAM app with an SQS queue + DLQ (maxReceiveCount 3) and a Lambda using Powertools `BatchProcessor`. Messages with body containing `"fail"` raise an exception. Send 10 messages, 2 failing.

**Acceptance criteria**: 8 processed once; the 2 failing ones end in the DLQ after 3 attempts; successful messages are not reprocessed.

**Cleanup**: `sam delete`.

<details><summary>Solution</summary>

```python
from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.batch import BatchProcessor, EventType, process_partial_response
processor = BatchProcessor(event_type=EventType.SQS)
logger = Logger()

def record_handler(record):
    if "fail" in record.body:
        raise ValueError("bad message")
    logger.info("ok", extra={"body": record.body})

def handler(event, context):
    return process_partial_response(event=event, record_handler=record_handler,
                                    processor=processor, context=context)
```
```yaml
  Dlq: {Type: AWS::SQS::Queue}
  Queue:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 60
      RedrivePolicy: {deadLetterTargetArn: !GetAtt Dlq.Arn, maxReceiveCount: 3}
  Worker:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: src/
      Handler: app.handler
      Runtime: python3.12
      Timeout: 10
      Events:
        Sqs:
          Type: SQS
          Properties: {Queue: !GetAtt Queue.Arn, BatchSize: 10, FunctionResponseTypes: [ReportBatchItemFailures]}
```
</details>

### Lab 3 (Medium) — Deploy the "Ask the Policy" API

**Tasks**: Deploy section 3.3 with SAM. Enable model access in the Bedrock console if needed. Test `/ask` and `/history` with a Cognito token. Find your `InputTokens` metric in CloudWatch (namespace `AskPolicy`) and the X-Ray trace.

**Acceptance criteria**: 200 with an answer; 401 without token; history returns your question; metrics and trace visible.

**Cleanup**: `sam delete` (removes Cognito pool, table, API, function). Delete leftover log groups.

<details><summary>Solution</summary>

Follow the commands in section 3.3. Common problems:
- `AccessDeniedException` from Bedrock → model not enabled in the Region, or the model requires an inference profile ID (e.g. `apac.amazon.nova-lite-v1:0`); then grant `bedrock:InvokeModel` on the inference profile ARN and the underlying model ARNs.
- 401 with valid token → wrong `audience` (must be the app client ID) or using `IdToken` vs `AccessToken` mismatch.
- Timeouts → increase Lambda timeout (keep < 30 s for HTTP API).
</details>

### Lab 4 (Hard) — Streaming endpoint

**Tasks**: Add the FastAPI streaming function (section 3.1) to the stack with a Function URL (`AWS_IAM`, `RESPONSE_STREAM`). Call it with a SigV4-signed request from Python and print tokens as they arrive.

**Acceptance criteria**: Text appears progressively; total response may exceed 30 s without error.

**Cleanup**: `sam delete`.

<details><summary>Solution</summary>

```python
import boto3, requests, json
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

url = "https://<id>.lambda-url.ap-south-1.on.aws/chat"
body = json.dumps({"question": "Explain RAG in 10 bullet points"})
req = AWSRequest(method="POST", url=url, data=body, headers={"Content-Type": "application/json"})
SigV4Auth(boto3.Session().get_credentials(), "lambda", "ap-south-1").add_auth(req)
with requests.post(url, data=body, headers=dict(req.headers), stream=True) as r:
    for chunk in r.iter_content(chunk_size=None):
        print(chunk.decode(), end="", flush=True)
```
`run.sh` in `app/`: `#!/bin/bash` then `exec python -m uvicorn --port=$PORT main:api`; `chmod +x run.sh`; include `fastapi` and `uvicorn` in `requirements.txt`. The function role needs `bedrock:InvokeModelWithResponseStream`.
</details>

### Lab 5 (Hard) — Async job pattern with Step Functions

**Tasks**: `POST /jobs` stores `{jobId, status: PENDING}` in DynamoDB and starts a Step Functions Express or Standard workflow that (1) calls Bedrock via the optimized `bedrock:invokeModel` integration to summarize text, (2) writes the result to DynamoDB with status `DONE`. `GET /jobs/{id}` returns status/result.

**Acceptance criteria**: POST returns 202 + jobId within 1 s; GET shows DONE with summary within ~30 s; failed model call sets status `FAILED` via a Catch.

**Cleanup**: `sam delete`.

<details><summary>Solution</summary>

State machine (ASL, key part):
```json
{
  "StartAt": "Summarize",
  "States": {
    "Summarize": {
      "Type": "Task",
      "Resource": "arn:aws:states:::bedrock:invokeModel",
      "Parameters": {
        "ModelId": "amazon.nova-lite-v1:0",
        "Body": {
          "messages": [{"role": "user", "content": [{"text.$": "States.Format('Summarize: {}', $.text)"}]}],
          "inferenceConfig": {"maxTokens": 300}
        }
      },
      "ResultSelector": {"summary.$": "$.Body.output.message.content[0].text"},
      "ResultPath": "$.result",
      "Retry": [{"ErrorEquals": ["Bedrock.ThrottlingException"], "IntervalSeconds": 2, "MaxAttempts": 3, "BackoffRate": 2}],
      "Catch": [{"ErrorEquals": ["States.ALL"], "ResultPath": "$.error", "Next": "MarkFailed"}],
      "Next": "MarkDone"
    },
    "MarkDone": {
      "Type": "Task", "Resource": "arn:aws:states:::dynamodb:updateItem",
      "Parameters": {"TableName": "Jobs", "Key": {"pk": {"S.$": "$.jobId"}},
        "UpdateExpression": "SET #s = :s, summary = :r",
        "ExpressionAttributeNames": {"#s": "status"},
        "ExpressionAttributeValues": {":s": {"S": "DONE"}, ":r": {"S.$": "$.result.summary"}}},
      "End": true
    },
    "MarkFailed": {
      "Type": "Task", "Resource": "arn:aws:states:::dynamodb:updateItem",
      "Parameters": {"TableName": "Jobs", "Key": {"pk": {"S.$": "$.jobId"}},
        "UpdateExpression": "SET #s = :s", "ExpressionAttributeNames": {"#s": "status"},
        "ExpressionAttributeValues": {":s": {"S": "FAILED"}}},
      "End": true
    }
  }
}
```
The POST Lambda: generate `jobId = str(uuid.uuid4())`, `put_item` with PENDING, `sfn.start_execution(stateMachineArn=..., input=json.dumps({"jobId": jobId, "text": text}))`, return `202`. State machine role needs `bedrock:InvokeModel` and `dynamodb:UpdateItem`.
</details>

## Interview questions

<details><summary>1. Explain a Lambda cold start and how you reduce it.</summary>

When no warm environment exists, Lambda creates a micro-VM, downloads code, starts the runtime and runs init code — adding latency. Reduce with smaller packages and lazy imports, more memory, init work outside the handler (reused when warm), SnapStart (Java/Python/.NET), provisioned concurrency for latency-critical paths. VPC no longer adds significant cold start.
</details>

<details><summary>2. Reserved vs provisioned concurrency?</summary>

Reserved: guarantees a slice of the account concurrency and caps the function at that number; no extra cost. Provisioned: keeps N environments initialized to avoid cold starts; billed while configured; can be scheduled/auto-scaled. Often used together.
</details>

<details><summary>3. Your LLM endpoint returns 504 after 29 seconds. Options?</summary>

Stream responses (Function URL streaming, REST API streaming, WebSocket), switch to an async job pattern (202 + polling/push), reduce latency (smaller model, fewer tokens, better retrieval, prompt caching), or request a higher integration timeout for REST regional/private APIs. Align timeouts so Lambda stops before the gateway.
</details>

<details><summary>4. REST API vs HTTP API — how do you choose?</summary>

HTTP API is cheaper and faster with JWT auth and simple CORS — default for new APIs. REST API needed for WAF, private APIs, API keys/usage plans, caching, request validation/transformations, edge-optimized endpoints, response streaming.
</details>

<details><summary>5. How do you secure a multi-tenant API on API Gateway + Lambda?</summary>

Authenticate with JWT (Cognito/OIDC) or Lambda authorizer; derive tenant from verified claims only; enforce authorization in backend (tenant-scoped keys in DynamoDB, row-level filters, per-tenant IAM session tags/ABAC); throttling per client (usage plans); WAF; input validation; audit logging; least-privilege per function.
</details>

<details><summary>6. How do retries work for async Lambda and SQS, and why idempotency?</summary>

Async: Lambda retries twice by default, then sends to on-failure destination/DLQ. SQS: message reappears after visibility timeout until maxReceiveCount, then DLQ; use partial batch responses. Both are at-least-once, so handlers must be idempotent (idempotency keys, conditional writes, Powertools idempotency).
</details>

<details><summary>7. When would you not use Lambda?</summary>

Long-running (> 15 min) jobs, steady high throughput where containers are cheaper, GPU workloads, very large memory needs, long-lived connections, latency-critical paths where cold starts are unacceptable and provisioned concurrency is too costly, or heavy frameworks with very slow init.
</details>

<details><summary>8. What does Powertools for AWS Lambda give you?</summary>

Structured logging with correlation IDs, X-Ray tracing helpers, CloudWatch EMF metrics, event handler routers, batch processing with partial failures, idempotency, parameters/secrets caching, validation/parsing, feature flags, data masking — consistent best practices with little code.
</details>

<details><summary>9. A Lambda in a VPC can't reach DynamoDB. Why?</summary>

VPC-attached Lambda has no internet access. Without a NAT Gateway route or a DynamoDB gateway endpoint on the subnet route tables, calls time out. Also check SG egress (443) and endpoint policies.
</details>

## Self-check

1. What is the maximum Lambda timeout?
2. How does Lambda CPU allocation change?
3. Where should you create boto3 clients in a Lambda and why?
4. Which API Gateway type supports AWS WAF and private endpoints?
5. Which SQS setting must be at least 6× the Lambda timeout?

<details><summary>Answers</summary>

1. 900 seconds (15 minutes).
2. Proportionally to configured memory (up to 6 vCPU at 10,240 MB).
3. Outside the handler (init), so they are reused across warm invocations.
4. REST API.
5. The queue's visibility timeout.
</details>

## Further reading

- AWS Lambda Developer Guide — https://docs.aws.amazon.com/lambda/latest/dg/welcome.html
- Lambda execution environment lifecycle — https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html
- Lambda quotas — https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html
- Lambda concurrency — https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html
- Lambda SnapStart — https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html
- Response streaming — https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html
- Lambda in a VPC — https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc.html
- Powertools for AWS Lambda (Python) — https://docs.aws.amazon.com/powertools/python/latest/
- Choosing between REST and HTTP APIs — https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html
- API Gateway JWT authorizers — https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html
- Lambda authorizers — https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-use-lambda-authorizer.html
- WebSocket APIs — https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-websocket-api.html
- AWS SAM Developer Guide — https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/what-is-sam.html
- Serverless Applications Lens — https://docs.aws.amazon.com/wellarchitected/latest/serverless-applications-lens/welcome.html
- Bedrock Converse API — https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html
- AWS Lambda pricing — https://aws.amazon.com/lambda/pricing/
