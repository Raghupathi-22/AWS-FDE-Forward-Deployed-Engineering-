# Module 2.8 — Messaging & Orchestration (SQS, SNS, EventBridge, Step Functions)

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 14 hours

## Why this matters for an FDE

Almost every GenAI project you build for a customer has a "pipeline" inside it: documents arrive, you extract text, you chunk it, you call an LLM, you store results, you notify someone. These steps are slow, they fail sometimes (throttling, timeouts, bad PDFs), and the load is spiky (10 files today, 200,000 files at month end). If you connect them with direct synchronous calls, one slow step breaks everything. Queues, events and workflows let you **decouple** steps, **absorb spikes**, **retry safely** and **see** what failed. In customer meetings you will often be asked: "What happens if Bedrock throttles at 2 AM?" — this module gives you the answer.

## Learning objectives

- [ ] Explain the difference between a queue, a topic, an event bus and a workflow, with a simple analogy for each
- [ ] Create SQS Standard and FIFO queues, and choose between them
- [ ] Configure visibility timeout, long polling, and a dead-letter queue (DLQ) correctly
- [ ] Use SNS fan-out with message filtering to send one event to many consumers
- [ ] Write EventBridge rules, use EventBridge Pipes and EventBridge Scheduler
- [ ] Build Step Functions state machines (Standard and Express) with Retry and Catch
- [ ] Implement the saga pattern with compensating actions
- [ ] Design an event-driven document processing pipeline for a GenAI use case
- [ ] Estimate cost and spot common failure modes (poison messages, duplicate processing, retry storms)

---

## Part 1 — Basics

### 1.1 Synchronous vs asynchronous

**Synchronous**: you call someone on the phone and wait until they answer. If they are busy, you are stuck.
**Asynchronous**: you send a WhatsApp message. They reply when they are free. You continue with your work.

```
Synchronous (tight coupling)
  API ──► Extract ──► Summarise (LLM, 30s) ──► Store
  If LLM is slow or throttled → API times out → user sees error

Asynchronous (loose coupling)
  API ──► [Queue] ──► Worker ──► LLM ──► Store
  API returns "202 Accepted" in 50 ms; worker processes at its own speed
```

### 1.2 The four building blocks (with analogies)

| Service | Analogy | Pattern | Key idea |
|---|---|---|---|
| **SQS** (Simple Queue Service) | Token queue at a bank counter | Point-to-point | One message is processed by **one** consumer. Messages wait until someone picks them. |
| **SNS** (Simple Notification Service) | Announcement on a loudspeaker | Pub/sub fan-out | One message is **pushed** to **many** subscribers at once. No storage. |
| **EventBridge** | Post office sorting room | Event routing | Events are matched against **rules** and routed to targets. Content-based routing, SaaS & AWS events, scheduling. |
| **Step Functions** | Project manager with a checklist | Orchestration | A **state machine** that calls steps in order, with retries, branches, waits and error handling. |

**Choreography vs orchestration**:
- *Choreography* = each service reacts to events (dancers who know the music). Uses SNS/EventBridge/SQS. Very decoupled, but the full flow is hard to see.
- *Orchestration* = one central controller tells each service what to do (a conductor). Uses Step Functions. Easier to see and debug the flow.

Real systems use both: EventBridge to start things, Step Functions to run the multi-step business process.

### 1.3 SQS basics

Key concepts:

| Concept | Meaning |
|---|---|
| Producer | Sends messages (`SendMessage`) |
| Consumer | Polls messages (`ReceiveMessage`), processes, then **deletes** them (`DeleteMessage`) |
| Visibility timeout | After a consumer receives a message, it is hidden from others for this time (default 30 s, max 12 h). If not deleted in time, it becomes visible again and is retried. |
| Retention period | How long an undeleted message stays (1 min – 14 days, default 4 days) |
| Max message size | 1 MiB (raised from 256 KiB in 2025). For bigger payloads, store in S3 and send the S3 key ("claim-check" pattern). |
| Long polling | `WaitTimeSeconds` 1–20. Consumer waits for messages instead of getting empty responses. Cheaper and faster. |
| DLQ | Dead-letter queue. After `maxReceiveCount` failed attempts, the message is moved here for investigation. |

**Standard vs FIFO**:

| Feature | Standard | FIFO |
|---|---|---|
| Delivery | At-least-once (duplicates possible) | Exactly-once processing (within 5-minute dedup window) |
| Ordering | Best effort | Strict order **per message group ID** |
| Throughput | Nearly unlimited | 300 API calls/s per action (3,000 msgs/s with batching of 10); high-throughput mode gives much more (tens of thousands/s, region-dependent) |
| Name | any | must end with `.fifo` |
| Use when | Most workloads; you make consumers idempotent | Order really matters (bank ledger per account, chat messages per conversation) |

> Rule of thumb: **Start with Standard + idempotent consumers.** Use FIFO only when ordering is a business requirement.

### 1.4 First SQS commands (AWS CLI)

```bash
# Create a standard queue with long polling enabled by default
aws sqs create-queue \
  --queue-name doc-jobs \
  --attributes ReceiveMessageWaitTimeSeconds=20,VisibilityTimeout=120

QURL=$(aws sqs get-queue-url --queue-name doc-jobs --query QueueUrl --output text)

# Send
aws sqs send-message --queue-url "$QURL" \
  --message-body '{"bucket":"acme-docs","key":"invoices/inv-001.pdf"}'

# Receive (long poll up to 20s)
aws sqs receive-message --queue-url "$QURL" --max-number-of-messages 10 --wait-time-seconds 20

# Delete using the ReceiptHandle from the receive output
aws sqs delete-message --queue-url "$QURL" --receipt-handle "<paste-receipt-handle>"
```

### 1.5 A simple Python consumer (boto3)

```python
import json
import boto3

sqs = boto3.client("sqs")
QUEUE_URL = "https://sqs.ap-south-1.amazonaws.com/123456789012/doc-jobs"

def process(job: dict) -> None:
    print(f"Processing s3://{job['bucket']}/{job['key']}")

def main() -> None:
    while True:
        resp = sqs.receive_message(
            QueueUrl=QUEUE_URL,
            MaxNumberOfMessages=10,
            WaitTimeSeconds=20,          # long polling
            MessageAttributeNames=["All"],
        )
        for msg in resp.get("Messages", []):
            try:
                process(json.loads(msg["Body"]))
                sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=msg["ReceiptHandle"])
            except Exception as exc:
                # Do NOT delete: message becomes visible again after the visibility timeout
                print(f"Failed, will retry: {exc}")

if __name__ == "__main__":
    main()
```

Important: **delete only after successful processing**. If you delete first and then crash, the message is lost.

### 1.6 SNS basics

```bash
TOPIC_ARN=$(aws sns create-topic --name doc-events --query TopicArn --output text)

# Email subscription (you must confirm from the inbox)
aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol email --notification-endpoint you@example.com

aws sns publish --topic-arn "$TOPIC_ARN" \
  --subject "Document processed" \
  --message '{"docId":"inv-001","status":"DONE"}'
```

SNS supports subscribers: SQS, Lambda, HTTP/S, email, SMS, mobile push, Firehose. SNS does **not** store messages — if a subscriber is down, SNS retries with a delivery policy, and for SQS/Lambda you can attach a DLQ to the subscription.

### 1.7 EventBridge basics

EventBridge has **event buses**. The `default` bus automatically receives events from AWS services (EC2 state change, S3 if enabled, CodePipeline, etc.). You can create **custom buses** for your application events.

An event looks like this:

```json
{
  "version": "0",
  "id": "6a7e8feb-b491-4cf7-a9f1-bf3703467718",
  "detail-type": "Object Created",
  "source": "aws.s3",
  "account": "123456789012",
  "time": "2026-01-10T10:00:00Z",
  "region": "ap-south-1",
  "resources": ["arn:aws:s3:::acme-docs"],
  "detail": {
    "bucket": {"name": "acme-docs"},
    "object": {"key": "invoices/inv-001.pdf", "size": 182734}
  }
}
```

A **rule** has an **event pattern** (a filter) and up to 5 **targets**:

```json
{
  "source": ["aws.s3"],
  "detail-type": ["Object Created"],
  "detail": {
    "bucket": {"name": ["acme-docs"]},
    "object": {"key": [{"prefix": "invoices/"}], "size": [{"numeric": [">", 0]}]}
  }
}
```

### 1.8 Step Functions basics

A **state machine** is written in Amazon States Language (ASL), a JSON format. Common state types:

| State | Purpose |
|---|---|
| `Task` | Do work (call Lambda, Bedrock, DynamoDB, any AWS SDK API) |
| `Choice` | If/else branching |
| `Parallel` | Run branches at the same time |
| `Map` | Loop over a list (Inline for small lists, Distributed for up to millions of items, e.g. S3 objects) |
| `Wait` | Pause for seconds or until a timestamp |
| `Pass` | Transform data / placeholder |
| `Succeed` / `Fail` | End the execution |

**Standard vs Express**:

| | Standard | Express |
|---|---|---|
| Max duration | 1 year | 5 minutes |
| Execution semantics | Exactly-once per step | At-least-once (async) / at-most-once (sync) |
| Pricing | Per state transition (~$0.025 per 1,000 transitions) | Per request + duration × memory |
| History | Full visual history for 90 days in console | Only in CloudWatch Logs (you must enable) |
| Supports `.waitForTaskToken`, `.sync` jobs | Yes | No |
| Best for | Long, human-in-the-loop, auditable business flows | High-volume, short, event processing (IoT, streaming, API backends) |

> Prices are approximate (us-east-1) — always check the official pricing page for your region.

---

## Part 2 — Intermediate

### 2.1 Visibility timeout done right

```
t=0s    Consumer A receives msg  → msg hidden for 120s
t=90s   A finishes, calls DeleteMessage → done ✔

t=0s    Consumer A receives msg  → hidden 120s
t=150s  A is still calling the LLM... visibility expired at 120s!
t=121s  Consumer B receives the SAME msg → duplicate work + duplicate LLM cost ✘
```

Rules:
1. Visibility timeout > worst-case processing time.
2. With Lambda as consumer, AWS recommends visibility timeout **≥ 6 × the function timeout**.
3. For long jobs, extend it while working with `ChangeMessageVisibility` (a "heartbeat").

```python
import threading

def heartbeat(sqs, queue_url, receipt_handle, stop: threading.Event, extend_to=120, every=60):
    while not stop.wait(every):
        sqs.change_message_visibility(
            QueueUrl=queue_url, ReceiptHandle=receipt_handle, VisibilityTimeout=extend_to
        )
```

### 2.2 Dead-letter queues and redrive

```bash
# 1. Create DLQ with long retention
aws sqs create-queue --queue-name doc-jobs-dlq --attributes MessageRetentionPeriod=1209600
DLQ_ARN=$(aws sqs get-queue-attributes \
  --queue-url $(aws sqs get-queue-url --queue-name doc-jobs-dlq --query QueueUrl --output text) \
  --attribute-names QueueArn --query Attributes.QueueArn --output text)

# 2. Attach redrive policy to the main queue: after 5 failed receives -> DLQ
aws sqs set-queue-attributes --queue-url "$QURL" --attributes "{
  \"RedrivePolicy\": \"{\\\"deadLetterTargetArn\\\":\\\"$DLQ_ARN\\\",\\\"maxReceiveCount\\\":\\\"5\\\"}\"
}"
```

Escaping JSON inside JSON in bash is painful — use a file instead:

```bash
cat > attrs.json <<EOF
{"RedrivePolicy": "{\"deadLetterTargetArn\":\"$DLQ_ARN\",\"maxReceiveCount\":\"5\"}"}
EOF
aws sqs set-queue-attributes --queue-url "$QURL" --attributes file://attrs.json
```

After you fix the bug, move messages back with **DLQ redrive**:

```bash
aws sqs start-message-move-task --source-arn "$DLQ_ARN"   # back to original source queue
aws sqs list-message-move-tasks --source-arn "$DLQ_ARN"
```

Rules for DLQs:
- DLQ must be the same type (Standard → Standard, FIFO → FIFO).
- DLQ retention should be **longer** than the source queue (enqueue timestamp is kept for standard queues, so a message can expire quickly in the DLQ otherwise).
- **Always alarm** on `ApproximateNumberOfMessagesVisible > 0` for the DLQ.

### 2.3 Lambda + SQS with partial batch failures

When Lambda reads 10 messages and 1 fails, by default the **whole batch** returns to the queue → 9 good messages processed again. Fix it with `ReportBatchItemFailures`.

```python
# handler.py
import json

def handler(event, context):
    failures = []
    for record in event["Records"]:
        try:
            job = json.loads(record["body"])
            process(job)
        except Exception as exc:
            print(json.dumps({"level": "ERROR", "messageId": record["messageId"], "error": str(exc)}))
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}

def process(job):
    if not job.get("key"):
        raise ValueError("missing key")
```

CDK (Python) wiring:

```python
from aws_cdk import Duration, Stack, aws_lambda as _lambda, aws_sqs as sqs
from aws_cdk.aws_lambda_event_sources import SqsEventSource
from constructs import Construct

class DocQueueStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        dlq = sqs.Queue(self, "DocJobsDlq", retention_period=Duration.days(14),
                        encryption=sqs.QueueEncryption.SQS_MANAGED, enforce_ssl=True)

        queue = sqs.Queue(
            self, "DocJobs",
            visibility_timeout=Duration.seconds(6 * 60),   # 6 x function timeout
            receive_message_wait_time=Duration.seconds(20),
            dead_letter_queue=sqs.DeadLetterQueue(max_receive_count=5, queue=dlq),
            encryption=sqs.QueueEncryption.SQS_MANAGED,
            enforce_ssl=True,
        )

        fn = _lambda.Function(
            self, "Worker",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="handler.handler",
            code=_lambda.Code.from_asset("lambda"),
            timeout=Duration.seconds(60),
            reserved_concurrent_executions=20,   # protect downstream (e.g. Bedrock quota)
        )

        fn.add_event_source(SqsEventSource(
            queue,
            batch_size=10,
            max_batching_window=Duration.seconds(5),
            report_batch_item_failures=True,
            max_concurrency=20,                 # cap pollers for this source
        ))
```

> `max_concurrency` on the event source (2–1000) is better than reserved concurrency for throttling SQS consumers: reserved concurrency alone can cause throttled messages to go to the DLQ.

### 2.4 FIFO queues in practice

```python
import hashlib, json, boto3
sqs = boto3.client("sqs")

body = json.dumps({"accountId": "A-42", "op": "debit", "amount": 500})
sqs.send_message(
    QueueUrl="https://sqs.ap-south-1.amazonaws.com/123456789012/ledger.fifo",
    MessageBody=body,
    MessageGroupId="A-42",                                   # order is per account
    MessageDeduplicationId=hashlib.sha256(body.encode()).hexdigest(),
)
```

- **MessageGroupId** = ordering unit. Different groups are processed in parallel. Use many groups (e.g. per customer) for throughput; one group = one-at-a-time.
- **Deduplication**: explicit ID or `ContentBasedDeduplication=true`. Window is 5 minutes.
- If one message in a group fails, the group is **blocked** until it succeeds or goes to DLQ.

### 2.5 SNS fan-out with filtering

```
                         ┌──► SQS: summarise-queue   (filter: docType = contract)
S3 upload ─► SNS topic ──┼──► SQS: invoice-queue     (filter: docType = invoice)
                         └──► SQS: audit-queue       (no filter → all)
```

```bash
aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol sqs \
  --notification-endpoint arn:aws:sqs:ap-south-1:123456789012:invoice-queue \
  --attributes '{"RawMessageDelivery":"true","FilterPolicyScope":"MessageBody","FilterPolicy":"{\"docType\":[\"invoice\"]}"}'
```

The SQS queue needs a **resource policy** allowing SNS to send:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "sns.amazonaws.com"},
    "Action": "sqs:SendMessage",
    "Resource": "arn:aws:sqs:ap-south-1:123456789012:invoice-queue",
    "Condition": {"ArnEquals": {"aws:SourceArn": "arn:aws:sns:ap-south-1:123456789012:doc-events"}}
  }]
}
```

In CDK, `topic.add_subscription(subs.SqsSubscription(queue, raw_message_delivery=True, filter_policy_with_message_body=...))` creates this policy for you.

**Why SNS → SQS instead of SNS → Lambda directly?** The queue buffers messages, controls concurrency, gives you a DLQ and retry. It's the classic "fan-out" pattern.

### 2.6 EventBridge rules, Pipes, Scheduler

**Rule with input transformer → SQS** (CDK):

```python
from aws_cdk import aws_events as events, aws_events_targets as targets, aws_s3 as s3

bucket = s3.Bucket(self, "Docs", event_bridge_enabled=True)   # S3 → EventBridge

rule = events.Rule(
    self, "InvoiceUploaded",
    event_pattern=events.EventPattern(
        source=["aws.s3"],
        detail_type=["Object Created"],
        detail={"bucket": {"name": [bucket.bucket_name]},
                "object": {"key": [{"prefix": "invoices/"}]}},
    ),
)
rule.add_target(targets.SqsQueue(
    queue,
    message=events.RuleTargetInput.from_object({
        "bucket": events.EventField.from_path("$.detail.bucket.name"),
        "key": events.EventField.from_path("$.detail.object.key"),
    }),
    dead_letter_queue=dlq,               # for failed deliveries to the target
    retry_attempts=8,
))
```

**Publishing custom events** (boto3):

```python
import json, boto3
eb = boto3.client("events")
resp = eb.put_events(Entries=[{
    "EventBusName": "acme-app",
    "Source": "acme.docs",
    "DetailType": "DocumentSummarised",
    "Detail": json.dumps({"docId": "inv-001", "tokens": 1830, "model": "anthropic.claude"}),
}])
assert resp["FailedEntryCount"] == 0, resp   # PutEvents can PARTIALLY fail — always check
```

**EventBridge Pipes** connect a source to a target with optional filter + enrichment — no glue Lambda:

```
Source (SQS / DynamoDB Stream / Kinesis / Kafka / MQ)
   → Filter (event pattern)
   → Enrichment (Lambda / Step Functions Express / API Gateway / API destination)
   → Target (Step Functions, EventBridge bus, SQS, Lambda, ...)
```

Example: DynamoDB Stream (new document record) → filter `INSERT` only → start a Step Functions workflow.

**EventBridge Scheduler** — the modern way to run things on a schedule (replaces "scheduled rules"). Supports one-time schedules, cron/rate, **time zones**, flexible windows, and millions of schedules.

```bash
aws scheduler create-schedule \
  --name nightly-reindex \
  --schedule-expression "cron(30 1 * * ? *)" \
  --schedule-expression-timezone "Asia/Kolkata" \
  --flexible-time-window '{"Mode":"FLEXIBLE","MaximumWindowInMinutes":15}' \
  --target '{
    "Arn":"arn:aws:states:ap-south-1:123456789012:stateMachine:reindex",
    "RoleArn":"arn:aws:iam::123456789012:role/scheduler-invoke-sfn",
    "Input":"{\"mode\":\"incremental\"}",
    "RetryPolicy":{"MaximumRetryAttempts":3,"MaximumEventAgeInSeconds":3600}
  }'
```

**Archive & replay**: EventBridge can archive events and replay them later — very useful after fixing a bug in a consumer.

### 2.7 Step Functions with Retry and Catch

```json
{
  "Comment": "Summarise one document",
  "StartAt": "ExtractText",
  "States": {
    "ExtractText": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Parameters": {"FunctionName": "extract-text", "Payload.$": "$"},
      "ResultSelector": {"text.$": "$.Payload.text"},
      "ResultPath": "$.extract",
      "Retry": [
        {"ErrorEquals": ["Lambda.TooManyRequestsException", "Lambda.ServiceException"],
         "IntervalSeconds": 2, "MaxAttempts": 6, "BackoffRate": 2, "JitterStrategy": "FULL"}
      ],
      "Catch": [
        {"ErrorEquals": ["States.ALL"], "ResultPath": "$.error", "Next": "MarkFailed"}
      ],
      "Next": "Summarise"
    },
    "Summarise": {
      "Type": "Task",
      "Resource": "arn:aws:states:::bedrock:invokeModel",
      "Parameters": {
        "ModelId": "anthropic.claude-3-haiku-20240307-v1:0",
        "Body": {
          "anthropic_version": "bedrock-2023-05-31",
          "max_tokens": 500,
          "messages": [{"role": "user", "content": [{"type": "text",
            "text.$": "States.Format('Summarise this document:\\n{}', $.extract.text)"}]}]
        }
      },
      "ResultSelector": {"summary.$": "$.Body.content[0].text"},
      "ResultPath": "$.result",
      "Retry": [
        {"ErrorEquals": ["Bedrock.ThrottlingException"],
         "IntervalSeconds": 5, "MaxAttempts": 8, "BackoffRate": 2, "MaxDelaySeconds": 120, "JitterStrategy": "FULL"}
      ],
      "Catch": [{"ErrorEquals": ["States.ALL"], "ResultPath": "$.error", "Next": "MarkFailed"}],
      "Next": "Done"
    },
    "MarkFailed": {
      "Type": "Task",
      "Resource": "arn:aws:states:::dynamodb:updateItem",
      "Parameters": {
        "TableName": "documents",
        "Key": {"docId": {"S.$": "$.docId"}},
        "UpdateExpression": "SET #s = :f",
        "ExpressionAttributeNames": {"#s": "status"},
        "ExpressionAttributeValues": {":f": {"S": "FAILED"}}
      },
      "Next": "FailState"
    },
    "FailState": {"Type": "Fail", "Error": "DocumentFailed"},
    "Done": {"Type": "Succeed"}
  }
}
```

Key points:
- **Retry** fields: `ErrorEquals`, `IntervalSeconds`, `MaxAttempts`, `BackoffRate`, `MaxDelaySeconds`, `JitterStrategy` (`FULL` adds randomness to avoid "thundering herd").
- **Catch** routes to a recovery state. `ResultPath: "$.error"` keeps the original input and adds the error.
- Step Functions has **direct service integrations** (DynamoDB, Bedrock, SQS, SNS, ECS, Glue…) and **AWS SDK integrations** (`arn:aws:states:::aws-sdk:textract:startDocumentAnalysis`) — fewer Lambdas to maintain.
- Newer state machines can use **JSONata** (`"QueryLanguage": "JSONata"`) and **variables** instead of JSONPath. Both are supported; teams usually standardise on one.
- Model IDs and availability vary by region; many newer models require an **inference profile** ID (e.g. `apac.anthropic...`). Check the Bedrock console for the exact ID.

Integration patterns:

| Suffix | Behaviour | Example |
|---|---|---|
| (none) — Request/Response | Call API, move on immediately | `sqs:sendMessage` |
| `.sync` | Start a job and **wait** until it completes | `ecs:runTask.sync`, `glue:startJobRun.sync` |
| `.waitForTaskToken` | Pause until someone calls `SendTaskSuccess` with the token | Human approval, external system callback |

---

## Part 3 — Advanced / Production

### 3.1 Idempotency — the most important word in messaging

Because SQS Standard, SNS, EventBridge and Lambda async are **at-least-once**, your consumer *will* see duplicates. Make the operation idempotent: processing the same message twice has the same effect as once.

Pattern: conditional write to DynamoDB with an idempotency key.

```python
import boto3
from botocore.exceptions import ClientError

ddb = boto3.client("dynamodb")

def claim(idempotency_key: str, ttl_epoch: int) -> bool:
    try:
        ddb.put_item(
            TableName="idempotency",
            Item={"pk": {"S": idempotency_key}, "status": {"S": "IN_PROGRESS"},
                  "expiresAt": {"N": str(ttl_epoch)}},
            ConditionExpression="attribute_not_exists(pk)",
        )
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False   # already processed / in progress
        raise
```

Easier: **Powertools for AWS Lambda (Python)** has `@idempotent` and `BatchProcessor` utilities that implement this properly. Use them in customer projects.

### 3.2 Saga pattern (distributed transactions)

You can't use one database transaction across S3, DynamoDB, an external CRM and a payment API. A **saga** runs a sequence of local steps; if step N fails, it runs **compensating actions** for steps N-1…1 in reverse.

```
 ReserveCredits ──► GenerateReport (LLM) ──► ChargeCustomer ──► Notify
      │                    │                       │
      ▼ (on fail)          ▼ (on fail)             ▼ (on fail)
                     ReleaseCredits       DeleteReport → ReleaseCredits
```

Step Functions makes sagas readable:

```json
{
  "StartAt": "ReserveCredits",
  "States": {
    "ReserveCredits": {"Type": "Task", "Resource": "arn:aws:states:::lambda:invoke",
      "Parameters": {"FunctionName": "reserve-credits", "Payload.$": "$"},
      "ResultPath": "$.reservation",
      "Catch": [{"ErrorEquals": ["States.ALL"], "ResultPath": "$.error", "Next": "SagaFailed"}],
      "Next": "GenerateReport"},
    "GenerateReport": {"Type": "Task", "Resource": "arn:aws:states:::lambda:invoke",
      "Parameters": {"FunctionName": "generate-report", "Payload.$": "$"},
      "ResultPath": "$.report",
      "Catch": [{"ErrorEquals": ["States.ALL"], "ResultPath": "$.error", "Next": "ReleaseCredits"}],
      "Next": "ChargeCustomer"},
    "ChargeCustomer": {"Type": "Task", "Resource": "arn:aws:states:::lambda:invoke",
      "Parameters": {"FunctionName": "charge-customer", "Payload.$": "$"},
      "ResultPath": "$.charge",
      "Catch": [{"ErrorEquals": ["States.ALL"], "ResultPath": "$.error", "Next": "DeleteReport"}],
      "Next": "Notify"},
    "Notify": {"Type": "Task", "Resource": "arn:aws:states:::sns:publish",
      "Parameters": {"TopicArn": "arn:aws:sns:ap-south-1:123456789012:reports", "Message.$": "States.JsonToString($.report)"},
      "End": true},
    "DeleteReport": {"Type": "Task", "Resource": "arn:aws:states:::lambda:invoke",
      "Parameters": {"FunctionName": "delete-report", "Payload.$": "$"},
      "ResultPath": null,
      "Retry": [{"ErrorEquals": ["States.ALL"], "MaxAttempts": 5, "BackoffRate": 2, "IntervalSeconds": 2}],
      "Next": "ReleaseCredits"},
    "ReleaseCredits": {"Type": "Task", "Resource": "arn:aws:states:::lambda:invoke",
      "Parameters": {"FunctionName": "release-credits", "Payload.$": "$"},
      "ResultPath": null,
      "Retry": [{"ErrorEquals": ["States.ALL"], "MaxAttempts": 5, "BackoffRate": 2, "IntervalSeconds": 2}],
      "Next": "SagaFailed"},
    "SagaFailed": {"Type": "Fail", "Error": "SagaRolledBack"}
  }
}
```

Saga rules:
- Compensations must be **idempotent** and **retried aggressively** (they must eventually succeed).
- Not everything can be undone (an email sent). Put irreversible steps **last**.
- Store saga state (Step Functions history gives you this for free with Standard workflows).

### 3.3 Reference architecture: GenAI document processing pipeline

```
                    ┌────────────────────────── EventBridge (custom bus) ─────────────────────┐
                    │                                                                          │
 Users/SFTP ─► S3 "raw/" ─(Object Created)─► EventBridge rule ─► SQS ingest-queue (+DLQ)      │
                                                                     │                         │
                                              EventBridge Pipe (filter: pdf/docx, size<50MB)   │
                                                                     │                         │
                                                                     ▼                         │
                                   ┌──────────── Step Functions (Standard) ─────────────┐      │
                                   │ 1. Textract StartDocumentAnalysis (.waitForTaskToken│      │
                                   │    via SNS completion → Lambda → SendTaskSuccess)   │      │
                                   │ 2. Chunk text (Lambda)                               │      │
                                   │ 3. Map (max concurrency 10):                         │      │
                                   │      Bedrock invokeModel: classify + extract fields  │      │
                                   │      Retry on ThrottlingException w/ jitter          │      │
                                   │ 4. Choice: confidence < 0.8 ?                        │      │
                                   │      yes → Human review (task token, A2I / web app)  │      │
                                   │ 5. Write results → DynamoDB + S3 "processed/"        │      │
                                   │ 6. PutEvents "DocumentProcessed" ────────────────────┼──────┘
                                   │ Catch → mark FAILED, send to ops SNS                 │
                                   └──────────────────────────────────────────────────────┘
                                                                     │
                     "DocumentProcessed" rule ──► SNS ──► email/Slack, ERP connector, analytics (Firehose)
```

Design decisions to explain to the customer:

| Decision | Why |
|---|---|
| SQS between S3 events and the workflow | Buffers 200k month-end uploads; controls how fast we start workflows (protects Textract/Bedrock quotas) |
| Standard workflow (not Express) | Jobs can take > 5 minutes (Textract async, human review); need audit history |
| Map `MaxConcurrency` | Bedrock has tokens-per-minute quotas; uncontrolled parallelism → throttling storm |
| Task token for human review | Workflow pauses for hours/days at zero compute cost |
| Events at the end | Other teams subscribe without changing our pipeline (loose coupling) |
| DLQ + alarm everywhere | Nothing is silently lost |

For very large batches (e.g. reprocess 2 million archived PDFs), use **Distributed Map** reading directly from an S3 prefix or manifest, with `ToleratedFailurePercentage` and results written to S3.

### 3.4 Backpressure and throttling

Every downstream has a limit (Bedrock TPM/RPM, Textract TPS, a customer's on-prem API). Control the **flow rate**:

- Lambda SQS event source `maximum_concurrency`
- Step Functions Map `MaxConcurrency`
- EventBridge API destinations have `InvocationRateLimitPerSecond`
- Retries with exponential backoff + jitter (never fixed-interval retries at scale)
- Monitor `ApproximateAgeOfOldestMessage` — if it grows, you are not keeping up.

### 3.5 Ordering, duplicates and exactly-once — what is really possible

- "Exactly-once delivery" across a distributed system is basically impossible; aim for **at-least-once delivery + idempotent processing = effectively-once**.
- Ordering usually matters per entity (per customer, per document), not globally. Use FIFO with `MessageGroupId=entityId`, or a version number/timestamp check in DynamoDB (`ConditionExpression: version < :new`).

### 3.6 Observability for async systems

Alarm on these metrics:

| Service | Metric | Alarm when |
|---|---|---|
| SQS | `ApproximateAgeOfOldestMessage` | > your SLA (e.g. 15 min) |
| SQS DLQ | `ApproximateNumberOfMessagesVisible` | > 0 |
| Lambda | `Errors`, `Throttles`, `IteratorAge` (streams) | > threshold |
| Step Functions | `ExecutionsFailed`, `ExecutionsTimedOut`, `ExecutionThrottled` | > 0 |
| EventBridge | `FailedInvocations`, `InvocationsSentToDlq` | > 0 |
| SNS | `NumberOfNotificationsFailed` | > 0 |

Propagate a **correlation ID** (e.g. `docId`) through every message and log line so you can trace one document across services. X-Ray tracing works through SQS, SNS, EventBridge, Lambda and Step Functions.

### 3.7 Security

- Encrypt queues/topics: SSE-SQS (free) or SSE-KMS (customer-managed key; need `kms:GenerateDataKey`/`kms:Decrypt` for producers/consumers, and SNS/EventBridge service principals need key policy access).
- Enforce TLS with `aws:SecureTransport` condition (`enforce_ssl=True` in CDK).
- Least-privilege resource policies with `aws:SourceArn` / `aws:SourceAccount` conditions.
- Never put PII/PHI in message attributes or Step Functions execution names (they appear in logs and console); pass S3 keys/IDs instead.

### 3.8 Cost notes (approximate, check the pricing pages)

| Service | Price driver | Approx |
|---|---|---|
| SQS Standard | per million requests (64 KB chunk = 1 request) | ~$0.40 / million (first 1M/month free) |
| SQS FIFO | per million requests | ~$0.50 / million |
| SNS | per million publishes + deliveries | ~$0.50 / million publishes |
| EventBridge custom events | per million events published | ~$1.00 / million |
| Step Functions Standard | per state transition | ~$25 / million transitions |
| Step Functions Express | per request + GB-second | ~$1 / million requests + duration |

> ⚠️ **Cost warning**: Step Functions Standard for very high-volume, tiny workflows gets expensive (10 states × 10 million executions = 100M transitions ≈ $2,500/month). Move such paths to Express, or nest an Express workflow inside a Standard one. Empty receives on SQS without long polling also add cost.

---

## Real-world FDE scenario

**Customer**: A large Indian insurance company (call it "Suraksha General"). They receive ~40,000 claim documents/day (scanned PDFs, photos, hospital bills), with peaks of 150,000 after floods. Today, a team of 60 people reads claims manually; SLA is 72 hours.

**Ask**: "Use GenAI to extract claim details and flag fraud signals. Must never lose a document. Must keep data in India (ap-south-1 / ap-south-2)."

**What you built**:
1. Uploads land in S3 (SSE-KMS). EventBridge rule → SQS `claims-ingest` (+ DLQ, 14-day retention).
2. A Lambda (event source `maximum_concurrency=50`) starts one Standard Step Functions execution per claim, using `claimId` as the **execution name** (Step Functions rejects a duplicate name for 90 days for Standard — free idempotency!).
3. Workflow: Textract → chunk → Bedrock extraction (Map, MaxConcurrency 5 per claim) → fraud rules → low-confidence → human review via task token → write to DynamoDB → `ClaimProcessed` event.
4. The core claims system (on-prem, rate limit 20 req/s) is called via EventBridge API destination with `InvocationRateLimitPerSecond=20`.

**Trade-offs discussed with the customer**:
- *FIFO vs Standard*: They first asked for FIFO "to be safe". You explained claims are independent; ordering isn't needed; FIFO would add throughput limits and blocking. Chose Standard + idempotent execution names.
- *Step Functions Standard cost*: ~25 transitions/claim × 40k/day × 30 ≈ 30M transitions ≈ $750/month — acceptable vs. the value. For the high-volume image pre-check (thumbnails, 1M/day), used Express.
- *Flood peaks*: Instead of raising Bedrock quotas to peak, the queue absorbs the spike and the backlog drains within the SLA. You set an alarm on `ApproximateAgeOfOldestMessage > 4h`.
- *Bedrock throttling at peak*: handled by retries with jitter + cross-region inference profile (after confirming with the customer's compliance team that the inference geography is acceptable for their data residency rules).

**Outcome**: 85% of claims auto-processed; SLA reduced from 72h to 6h; zero lost documents (DLQ reviewed daily, redriven after fixes).

---

## Common mistakes & how to avoid them

| Mistake | What happens | How to avoid |
|---|---|---|
| Visibility timeout shorter than processing time | Duplicate processing, double LLM cost | Set ≥ 6× Lambda timeout; heartbeat for long jobs |
| No DLQ | Poison message retried until retention expires, blocks FIFO groups | Always configure DLQ + alarm on DLQ depth |
| Deleting message before processing | Data loss on crash | Delete only after success |
| Not using `ReportBatchItemFailures` | One bad message reprocesses whole batch | Enable it and return `batchItemFailures` |
| Short polling | High cost, empty responses | `WaitTimeSeconds=20` |
| Assuming exactly-once with Standard/SNS/EventBridge | Duplicate records, double charges | Idempotency keys, conditional writes |
| Ignoring `FailedEntryCount` in `PutEvents` | Silent event loss | Check response and retry failed entries |
| Unbounded parallelism to Bedrock | Throttling storm, retries make it worse | `MaxConcurrency`, event source max concurrency, jitter |
| Using Express workflows for long/human steps | Executions time out at 5 min | Standard for long or callback flows |
| Large payloads in Step Functions | 256 KB state payload limit errors | Store in S3, pass references |
| Putting PII in execution names/attributes | Compliance violation in logs | Use IDs only |
| DLQ retention ≤ source retention | Messages expire in DLQ before investigation | DLQ retention 14 days |

## Best practices / strategies

1. **Default design**: S3/API → EventBridge or SNS → SQS (+DLQ) → consumer. Buffer before every expensive or rate-limited step.
2. **Make every consumer idempotent** from day one. Use Powertools `@idempotent`.
3. **Claim-check pattern**: big data in S3, small pointers in messages.
4. **Use service integrations** in Step Functions (DynamoDB, Bedrock, SQS, SDK) instead of "Lambda that just calls one API".
5. **Retry with exponential backoff + full jitter**; cap total attempts; send to DLQ after.
6. **Separate buses/queues per domain**, not one giant queue — different SLAs, different scaling.
7. **Schema discipline**: version your events (`"detail-type": "DocumentProcessed.v1"` or a `version` field); use EventBridge Schema Registry for discovery.
8. **Name executions with business IDs** for idempotency and easy search.
9. **Runbooks**: document how to inspect DLQ, redrive, replay EventBridge archive. Hand these to the customer.
10. **Load test** the pipeline with realistic peaks before go-live; watch queue age and throttles.
11. Prefer **EventBridge Scheduler** over cron on EC2 or old scheduled rules.
12. Keep the **customer's ops team** in mind: Step Functions visual console is a great handover tool — non-developers can see where a document failed.

---

## Hands-on labs

> ⚠️ Use a sandbox account. Costs for these labs are a few cents if you clean up. Region used: `ap-south-1` (change as needed).

### Lab 1 (Easy) — Queue with DLQ and poison message

**Tasks**
1. Create `lab-jobs` (visibility 10 s, long polling 20 s) and `lab-jobs-dlq` (retention 14 days).
2. Set redrive policy with `maxReceiveCount=3`.
3. Send one message. Receive it 3 times *without deleting* (wait > 10 s between receives).
4. Observe the message move to the DLQ, then redrive it back.

**Acceptance criteria**: After the 4th receive attempt, the message appears in the DLQ; `start-message-move-task` moves it back.

**Cleanup**: `aws sqs delete-queue` for both queues.

<details><summary>Solution</summary>

```bash
aws sqs create-queue --queue-name lab-jobs-dlq --attributes MessageRetentionPeriod=1209600
DLQ_URL=$(aws sqs get-queue-url --queue-name lab-jobs-dlq --query QueueUrl --output text)
DLQ_ARN=$(aws sqs get-queue-attributes --queue-url $DLQ_URL --attribute-names QueueArn --query Attributes.QueueArn --output text)

cat > attrs.json <<EOF
{"VisibilityTimeout":"10","ReceiveMessageWaitTimeSeconds":"20",
 "RedrivePolicy":"{\"deadLetterTargetArn\":\"$DLQ_ARN\",\"maxReceiveCount\":\"3\"}"}
EOF
aws sqs create-queue --queue-name lab-jobs --attributes file://attrs.json
Q_URL=$(aws sqs get-queue-url --queue-name lab-jobs --query QueueUrl --output text)

aws sqs send-message --queue-url $Q_URL --message-body "poison"
for i in 1 2 3 4; do
  aws sqs receive-message --queue-url $Q_URL --wait-time-seconds 20 --query 'Messages[0].Body'
  sleep 12
done

aws sqs receive-message --queue-url $DLQ_URL --query 'Messages[0].Body'   # "poison"
# Wait for the visibility timeout of the DLQ receive (30s default) before moving
sleep 35
aws sqs start-message-move-task --source-arn $DLQ_ARN
aws sqs list-message-move-tasks --source-arn $DLQ_ARN

# Cleanup
aws sqs delete-queue --queue-url $Q_URL
aws sqs delete-queue --queue-url $DLQ_URL
rm attrs.json
```

</details>

### Lab 2 (Easy–Medium) — SNS fan-out with filter policies

**Tasks**
1. Create topic `lab-docs` and two queues `lab-invoices`, `lab-contracts`.
2. Subscribe both with raw delivery and body filter policies on `docType`.
3. Publish 4 messages (2 invoice, 2 contract). Verify each queue gets only its type.

**Acceptance criteria**: `lab-invoices` has exactly 2 invoice messages; `lab-contracts` has exactly 2 contract messages.

**Cleanup**: delete subscriptions (auto when topic deleted), topic and queues.

<details><summary>Solution</summary>

```python
import json, time, boto3
sns, sqs = boto3.client("sns"), boto3.client("sqs")

topic = sns.create_topic(Name="lab-docs")["TopicArn"]
queues = {}
for t in ["invoice", "contract"]:
    url = sqs.create_queue(QueueName=f"lab-{t}s")["QueueUrl"]
    arn = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    policy = {"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Principal": {"Service": "sns.amazonaws.com"},
        "Action": "sqs:SendMessage", "Resource": arn,
        "Condition": {"ArnEquals": {"aws:SourceArn": topic}}}]}
    sqs.set_queue_attributes(QueueUrl=url, Attributes={"Policy": json.dumps(policy)})
    sns.subscribe(TopicArn=topic, Protocol="sqs", Endpoint=arn, Attributes={
        "RawMessageDelivery": "true",
        "FilterPolicyScope": "MessageBody",
        "FilterPolicy": json.dumps({"docType": [t]})})
    queues[t] = url

for t in ["invoice", "contract", "invoice", "contract"]:
    sns.publish(TopicArn=topic, Message=json.dumps({"docType": t, "id": time.time()}))

time.sleep(5)
for t, url in queues.items():
    msgs = sqs.receive_message(QueueUrl=url, MaxNumberOfMessages=10, WaitTimeSeconds=5).get("Messages", [])
    print(t, [json.loads(m["Body"])["docType"] for m in msgs])

# Cleanup
sns.delete_topic(TopicArn=topic)
for url in queues.values():
    sqs.delete_queue(QueueUrl=url)
```

Note: `receive_message` may return fewer than all messages in one call for small queues; call again if needed.
</details>

### Lab 3 (Medium) — Lambda consumer with partial batch failure (CDK)

**Tasks**
1. Use the CDK stack from section 2.3. The handler fails for messages without `key`.
2. Deploy, send 10 messages where 2 have no `key`.
3. Verify 8 are processed once (CloudWatch Logs) and 2 end in the DLQ after 5 attempts.

**Acceptance criteria**: Logs show the 8 good messages processed exactly once; DLQ has 2 messages.

**Cleanup**: `cdk destroy`.

<details><summary>Solution</summary>

```bash
mkdir lab3 && cd lab3
cdk init app --language python
source .venv/bin/activate && pip install -r requirements.txt
mkdir lambda   # put handler.py from section 2.3 here
# replace the generated stack with DocQueueStack from section 2.3, then:
cdk deploy --outputs-file out.json

Q_URL=$(aws sqs get-queue-url --queue-name <generated-queue-name> --query QueueUrl --output text)
for i in $(seq 1 8); do aws sqs send-message --queue-url $Q_URL --message-body "{\"key\":\"doc-$i\"}"; done
for i in 1 2; do aws sqs send-message --queue-url $Q_URL --message-body '{"bad":true}'; done
```

Add a `CfnOutput` for `queue.queue_url` and `dlq.queue_url` to avoid looking up generated names. Because visibility timeout is 6 minutes, the 2 bad messages take up to ~30 minutes to reach the DLQ (5 receives × 6 min). For a faster lab, temporarily set visibility timeout to 60 s and the function timeout to 10 s.

Check logs: `aws logs tail /aws/lambda/<function-name> --since 30m`.

Cleanup: `cdk destroy`.
</details>

### Lab 4 (Medium–Hard) — Step Functions with Retry, Catch and Bedrock

**Tasks**
1. Create a Standard state machine: `Pass` (input text) → `bedrock:invokeModel` (summarise) → `dynamodb:putItem` (store) with Retry on throttling and a Catch to a `Fail` state.
2. Run with a valid input and with an invalid model ID; compare execution histories.

**Acceptance criteria**: Successful run stores a summary in DynamoDB; failed run ends in the Catch path with `$.error` visible.

**Cleanup**: delete state machine, table, IAM role.

<details><summary>Solution</summary>

CDK (Python) — uses `DefinitionBody.from_string` with the ASL from section 2.7 adapted:

```python
import json
from aws_cdk import Stack, RemovalPolicy, aws_dynamodb as ddb, aws_iam as iam, aws_stepfunctions as sfn
from constructs import Construct

MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"   # confirm it is enabled in your region

class SummariseStack(Stack):
    def __init__(self, scope: Construct, cid: str, **kw):
        super().__init__(scope, cid, **kw)
        table = ddb.Table(self, "Summaries",
            partition_key=ddb.Attribute(name="docId", type=ddb.AttributeType.STRING),
            billing_mode=ddb.BillingMode.PAY_PER_REQUEST, removal_policy=RemovalPolicy.DESTROY)

        definition = {
          "StartAt": "Summarise",
          "States": {
            "Summarise": {
              "Type": "Task", "Resource": "arn:aws:states:::bedrock:invokeModel",
              "Parameters": {"ModelId.$": "$.modelId", "Body": {
                  "anthropic_version": "bedrock-2023-05-31", "max_tokens": 300,
                  "messages": [{"role": "user", "content": [{"type": "text",
                      "text.$": "States.Format('Summarise in 3 bullets:\\n{}', $.text)"}]}]}},
              "ResultSelector": {"summary.$": "$.Body.content[0].text"},
              "ResultPath": "$.result",
              "Retry": [{"ErrorEquals": ["Bedrock.ThrottlingException"], "IntervalSeconds": 3,
                         "MaxAttempts": 5, "BackoffRate": 2, "JitterStrategy": "FULL"}],
              "Catch": [{"ErrorEquals": ["States.ALL"], "ResultPath": "$.error", "Next": "Failed"}],
              "Next": "Store"},
            "Store": {
              "Type": "Task", "Resource": "arn:aws:states:::dynamodb:putItem",
              "Parameters": {"TableName": table.table_name, "Item": {
                  "docId": {"S.$": "$.docId"}, "summary": {"S.$": "$.result.summary"}}},
              "End": True},
            "Failed": {"Type": "Fail", "Error": "SummariseFailed"}
          }}

        sm = sfn.StateMachine(self, "Summarise",
            definition_body=sfn.DefinitionBody.from_string(json.dumps(definition)),
            state_machine_type=sfn.StateMachineType.STANDARD)
        table.grant_write_data(sm)
        sm.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel"],
            resources=[f"arn:aws:bedrock:{self.region}::foundation-model/*"]))
```

Run:

```bash
aws stepfunctions start-execution --state-machine-arn <arn> \
  --input '{"docId":"d1","modelId":"anthropic.claude-3-haiku-20240307-v1:0","text":"AWS Step Functions is a serverless orchestration service..."}'
aws stepfunctions start-execution --state-machine-arn <arn> \
  --input '{"docId":"d2","modelId":"bad-model","text":"x"}'
```

The second run fails with a `Bedrock.ValidationException` (not retried, because Retry only matches throttling) and goes to `Failed`.

Cleanup: `cdk destroy`.
</details>

### Lab 5 (Hard) — End-to-end document pipeline with saga compensation

**Tasks**
1. S3 bucket with EventBridge enabled → rule (prefix `incoming/`) → SQS → Lambda that starts a Step Functions execution named after the object's ETag-based ID.
2. Workflow: copy object to `processing/` → call Bedrock to classify → write to DynamoDB → move to `done/`. If DynamoDB write fails, compensate: move object back to `incoming-failed/`.
3. Add CloudWatch alarms on DLQ depth and `ExecutionsFailed`.

**Acceptance criteria**: Uploading a file results in an item in DynamoDB and the file in `done/`; forcing failure (deny `dynamodb:PutItem` temporarily) results in the file in `incoming-failed/`; uploading the same file twice does not create two executions.

**Cleanup**: empty the bucket, `cdk destroy`, delete alarms.

<details><summary>Solution</summary>

Key pieces (full stack is left as exercise; these are the tricky parts):

```python
# starter Lambda — idempotent start via execution name
import json, os, re, boto3
from botocore.exceptions import ClientError
sfn = boto3.client("stepfunctions")

def handler(event, context):
    failures = []
    for r in event["Records"]:
        try:
            body = json.loads(r["body"])
            key = body["key"]
            etag = body["etag"]
            name = re.sub(r"[^A-Za-z0-9_-]", "-", f"{etag}")[:80]
            sfn.start_execution(stateMachineArn=os.environ["SM_ARN"], name=name, input=json.dumps(body))
        except ClientError as e:
            if e.response["Error"]["Code"] == "ExecutionAlreadyExists":
                continue          # duplicate event — safe to ignore
            failures.append({"itemIdentifier": r["messageId"]})
        except Exception:
            failures.append({"itemIdentifier": r["messageId"]})
    return {"batchItemFailures": failures}
```

EventBridge input transformer for the rule target:

```python
message=events.RuleTargetInput.from_object({
    "bucket": events.EventField.from_path("$.detail.bucket.name"),
    "key": events.EventField.from_path("$.detail.object.key"),
    "etag": events.EventField.from_path("$.detail.object.etag"),
})
```

S3 "move" in Step Functions = two SDK integration steps: `arn:aws:states:::aws-sdk:s3:copyObject` then `arn:aws:states:::aws-sdk:s3:deleteObject`. The compensation branch is a Catch on the DynamoDB step that runs copyObject to `incoming-failed/` and deleteObject on `processing/`, each with Retry.

Alarms:

```python
from aws_cdk import aws_cloudwatch as cw
cw.Alarm(self, "DlqNotEmpty", metric=dlq.metric_approximate_number_of_messages_visible(),
         threshold=0, comparison_operator=cw.ComparisonOperator.GREATER_THAN_THRESHOLD, evaluation_periods=1)
cw.Alarm(self, "SfnFailed", metric=sm.metric_failed(), threshold=0,
         comparison_operator=cw.ComparisonOperator.GREATER_THAN_THRESHOLD, evaluation_periods=1)
```

Note: identical content uploaded twice has the same ETag (for non-multipart uploads), so the second execution start returns `ExecutionAlreadyExists`. For production use a content hash you compute, or `bucket/key/versionId`, depending on the business definition of "duplicate".
</details>

---

## Interview questions

<details><summary>1. When would you choose SQS vs SNS vs EventBridge?</summary>

SQS when one consumer group must process each message with buffering, retries and backpressure (work queue). SNS when one message must be pushed to many subscribers quickly (fan-out), usually into SQS queues. EventBridge when you need content-based routing on event fields, AWS service/SaaS events, many independent rules, archive/replay, schema registry, or scheduling. Common combo: EventBridge/SNS for routing → SQS per consumer for buffering.
</details>

<details><summary>2. Explain visibility timeout and what goes wrong if it is misconfigured.</summary>

When a consumer receives a message, SQS hides it for the visibility timeout. If the consumer deletes it before the timeout, it's done; otherwise it reappears for retry. Too short → duplicates (and double LLM cost) while the first consumer is still working. Too long → slow retries after a crash. Set it above worst-case processing time (≥6× Lambda timeout for Lambda), and use `ChangeMessageVisibility` heartbeats for long jobs.
</details>

<details><summary>3. Standard vs FIFO queue — how do you decide?</summary>

Standard: near-unlimited throughput, at-least-once, best-effort ordering. FIFO: strict ordering per message group and deduplication, lower throughput, and a failing message blocks its group. Choose FIFO only if business correctness needs ordering per entity (ledger, per-conversation chat). Otherwise use Standard with idempotent consumers. Use many message group IDs to scale FIFO.
</details>

<details><summary>4. Step Functions Standard vs Express?</summary>

Standard: up to 1 year, exactly-once step execution, full execution history, supports `.sync` and `.waitForTaskToken`, priced per transition — for long, auditable business processes and human approval. Express: up to 5 minutes, at-least-once (async) or at-most-once (sync), priced per request/duration, logs to CloudWatch — for high-volume, short event processing. You can nest Express inside Standard.
</details>

<details><summary>5. How do you handle Bedrock throttling in a batch pipeline?</summary>

(1) Limit concurrency: SQS event source max concurrency, Map MaxConcurrency. (2) Retry `ThrottlingException` with exponential backoff, full jitter and max delay. (3) Buffer in SQS so spikes become backlog, not errors; alarm on oldest message age. (4) Request quota increases or use cross-region inference / provisioned throughput if needed. (5) Reduce tokens (smaller prompts, caching, smaller model for simple steps).
</details>

<details><summary>6. What is the saga pattern and how do you implement it on AWS?</summary>

A saga replaces a distributed transaction with a series of local transactions plus compensating actions to undo completed steps when a later step fails. On AWS, Step Functions orchestrates it: each step has a Catch that routes to compensation states in reverse order; compensations are idempotent and retried. Irreversible steps (send email, charge) go last. Execution history gives audit trail.
</details>

<details><summary>7. How do you guarantee a document is not processed twice?</summary>

You can't guarantee single delivery, so make processing idempotent: use a business key (doc ID / content hash) with a DynamoDB conditional write, Powertools `@idempotent`, Step Functions execution names (unique per state machine for 90 days in Standard), FIFO dedup IDs within 5 minutes, and idempotent downstream writes (PutItem with same key, S3 overwrite).
</details>

<details><summary>8. A customer says "messages are disappearing". How do you debug?</summary>

Check: Is the consumer deleting before processing? Are messages going to a DLQ (check DLQ depth)? Retention period too short? Is SNS filter policy dropping them (check `NumberOfNotificationsFilteredOut`)? EventBridge rule pattern not matching (check `MatchedEvents`, `FailedInvocations`)? `PutEvents` partial failures ignored? Queue policy missing so SNS/EventBridge can't deliver? KMS key policy denying the service principal? Use CloudTrail, CloudWatch metrics, and X-Ray traces with a correlation ID.
</details>

<details><summary>9. What is EventBridge Pipes and when would you use it?</summary>

Pipes is a point-to-point integration: source (SQS, DynamoDB/Kinesis streams, Kafka, MQ) → optional filter → optional enrichment (Lambda, Step Functions Express, API Gateway, API destination) → target. Use it to remove "glue" Lambdas, e.g. DynamoDB stream INSERTs → enrich → start Step Functions. Filtering before the target also reduces cost.
</details>

## Self-check

1. What happens to an SQS message if a consumer receives it but never deletes it?
2. Why should the DLQ's retention period be longer than the source queue's?
3. Which Step Functions integration pattern would you use for a human approval that takes 2 days?
4. What does `JitterStrategy: FULL` solve?
5. Name three metrics you would alarm on for an SQS → Lambda → Step Functions pipeline.

<details><summary>Answers</summary>

1. It becomes visible again after the visibility timeout and is retried; after `maxReceiveCount` it goes to the DLQ (if configured), otherwise it is deleted when retention expires.
2. For standard queues the original enqueue timestamp is kept, so a message could expire soon after landing in the DLQ.
3. `.waitForTaskToken` in a Standard workflow.
4. Many clients retrying at the same moments (thundering herd); randomness spreads retries out.
5. `ApproximateAgeOfOldestMessage`, DLQ `ApproximateNumberOfMessagesVisible`, Lambda `Errors`/`Throttles`, Step Functions `ExecutionsFailed`.
</details>

## Further reading

- Amazon SQS Developer Guide — https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/welcome.html
- SQS dead-letter queues — https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html
- Using Lambda with SQS — https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html
- Amazon SNS message filtering — https://docs.aws.amazon.com/sns/latest/dg/sns-message-filtering.html
- Amazon EventBridge User Guide — https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-what-is.html
- EventBridge Pipes — https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-pipes.html
- EventBridge Scheduler — https://docs.aws.amazon.com/scheduler/latest/UserGuide/what-is-scheduler.html
- AWS Step Functions Developer Guide — https://docs.aws.amazon.com/step-functions/latest/dg/welcome.html
- Step Functions error handling — https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html
- Step Functions + Bedrock — https://docs.aws.amazon.com/step-functions/latest/dg/connect-bedrock.html
- Powertools for AWS Lambda (Python) — https://docs.powertools.aws.dev/lambda/python/latest/
- Saga pattern (AWS Prescriptive Guidance) — https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga.html
