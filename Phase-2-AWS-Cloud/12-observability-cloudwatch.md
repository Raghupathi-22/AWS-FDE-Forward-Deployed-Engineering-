# Module 2.12 — Observability (CloudWatch, X-Ray, OpenTelemetry, CloudTrail)

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 14 hours

## Why this matters for an FDE

The first week after go-live is when customers decide whether they trust you. Something will go wrong: latency spikes, Bedrock throttles, a Lambda times out on a 300-page PDF, a user says "the bot gave a wrong answer yesterday at 4 PM". If you cannot answer **what happened, to whom, and why** within minutes, the project loses credibility. Observability is how you see inside the system: logs, metrics, traces, and audit trails. For GenAI apps you also need to observe **tokens, cost, model latency, and answer quality** — things traditional monitoring ignores. As an FDE you set this up from day one and hand over dashboards, alarms and runbooks to the customer's operations team.

## Learning objectives

- [ ] Explain the three pillars (logs, metrics, traces) plus audit events, with analogies
- [ ] Use CloudWatch Logs: log groups, retention, structured JSON logging, Logs Insights queries
- [ ] Publish custom metrics (PutMetricData and Embedded Metric Format)
- [ ] Create alarms (static, metric math, anomaly detection, composite) and dashboards
- [ ] Instrument apps with X-Ray / OpenTelemetry (ADOT) and Powertools
- [ ] Define SLIs and SLOs with error budgets; use CloudWatch Application Signals
- [ ] Use CloudTrail to answer "who did what, when"
- [ ] Monitor GenAI-specific signals: tokens, throttles, latency, guardrails, cost
- [ ] Debug a production incident systematically

---

## Part 1 — Basics

### 1.1 Monitoring vs observability

- **Monitoring** = watching known things ("Is CPU > 80%?"). Like the fuel gauge in a car.
- **Observability** = being able to answer **new questions** you did not plan for ("Why are only Hindi-language queries from the Pune branch slow since 2 PM?"). Like a mechanic connecting a diagnostic computer to the car.

### 1.2 The pillars

| Pillar | What it is | Analogy | AWS service |
|---|---|---|---|
| **Logs** | Detailed text/JSON records of events | Diary entries | CloudWatch Logs |
| **Metrics** | Numbers over time (count, latency, %) | Heart rate on a hospital monitor | CloudWatch Metrics |
| **Traces** | The path of one request across services, with timing | GPS route of a delivery | AWS X-Ray, CloudWatch Application Signals / Transaction Search (OpenTelemetry) |
| **Audit events** | Who called which AWS API | CCTV at the bank vault | AWS CloudTrail |

```
 User request ─► API GW ─► Lambda ─► Bedrock KB retrieve ─► Bedrock converse ─► DynamoDB
                  │          │              │                     │               │
   Metrics: count, latency, errors per service ──────────────────────────────────► CloudWatch Metrics
   Logs: JSON line per step with requestId, userId(hash), tokens, latency ────────► CloudWatch Logs
   Trace: one trace ID connecting all segments with timings ──────────────────────► X-Ray / App Signals
   Audit: "role X changed the Lambda config at 14:02" ────────────────────────────► CloudTrail
```

### 1.3 CloudWatch Logs basics

| Concept | Meaning |
|---|---|
| Log group | Container for logs of one app/function (e.g. `/aws/lambda/summarise`) |
| Log stream | Sequence from one source (one Lambda execution environment, one ECS task) |
| Retention | How long to keep. **Default is "Never expire"** → costs grow forever! |
| Log class | Standard, or Infrequent Access (cheaper ingestion, fewer features) |
| Metric filter | Turn log patterns into metrics |
| Subscription filter | Stream logs to Lambda / Firehose / OpenSearch in real time |

```bash
# Set retention (do this for EVERY log group)
aws logs put-retention-policy --log-group-name /aws/lambda/summarise --retention-in-days 30

# Tail logs live
aws logs tail /aws/lambda/summarise --follow --since 10m

# Find log groups without retention
aws logs describe-log-groups --query 'logGroups[?retentionInDays==`null`].logGroupName'
```

### 1.4 Structured logging (JSON) — the single most useful habit

Bad (free text, hard to search):

```
Processed doc inv-001 for user 42 in 3.2s using 1830 tokens
```

Good (JSON, every field queryable):

```json
{"level":"INFO","message":"doc processed","service":"summariser","doc_id":"inv-001",
 "tenant":"acme","latency_ms":3204,"input_tokens":1500,"output_tokens":330,
 "model_id":"anthropic.claude-3-haiku-20240307-v1:0","correlation_id":"c-7f3a","xray_trace_id":"1-..."}
```

Using **Powertools for AWS Lambda (Python)** Logger:

```python
from aws_lambda_powertools import Logger

logger = Logger(service="summariser")          # JSON output, adds cold_start, function info

@logger.inject_lambda_context(correlation_id_path="headers.x-correlation-id", log_event=False)
def handler(event, context):
    logger.append_keys(tenant=event.get("tenant", "unknown"))
    logger.info("doc processed", extra={"doc_id": "inv-001", "latency_ms": 3204})
    return {"ok": True}
```

Lambda also supports **native JSON log format** and log-level control (`LoggingConfig: LogFormat=JSON, ApplicationLogLevel=INFO`) without any library.

For containers (FastAPI), log JSON to stdout:

```python
import json, logging, sys, time

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)),
                   "level": record.levelname, "message": record.getMessage(), "logger": record.name}
        payload.update(getattr(record, "extra_fields", {}))
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
logging.basicConfig(level=logging.INFO, handlers=[handler])
log = logging.getLogger("api")
log.info("request done", extra={"extra_fields": {"path": "/ask", "status": 200, "latency_ms": 812}})
```

> ⚠️ **Never log secrets, full prompts with PII, or full documents.** Log IDs, lengths, hashes, token counts. If you must log prompts for debugging, use a separate, access-restricted, short-retention log group and data protection policies (masking).

### 1.5 CloudWatch Metrics basics

A metric = **namespace** + **metric name** + **dimensions** (key/value labels) + datapoints.

- AWS services publish metrics automatically (e.g. `AWS/Lambda` `Errors`, `AWS/SQS` `ApproximateAgeOfOldestMessage`, `AWS/Bedrock` `InvocationLatency`).
- **Statistics**: `Sum`, `Average`, `Minimum`, `Maximum`, `SampleCount`, percentiles `p50`, `p90`, `p99`.
- **Period**: aggregation window (1 min standard; 1 s for high-resolution custom metrics).

> Use **percentiles (p95/p99) for latency**, not averages. An average of 1 s can hide that 5% of users wait 20 s.

Bedrock runtime metrics you should know (namespace `AWS/Bedrock`, dimension `ModelId`):

| Metric | Use |
|---|---|
| `Invocations` | Traffic |
| `InvocationLatency` | Model latency (p50/p99) |
| `InputTokenCount`, `OutputTokenCount` | Usage → cost |
| `InvocationThrottles` | Quota problems |
| `InvocationClientErrors`, `InvocationServerErrors` | Failures |

### 1.6 Alarms basics

An alarm watches one metric (or a math expression) and changes state: `OK` → `ALARM` → `INSUFFICIENT_DATA`. Actions: SNS notification, Auto Scaling, EC2 actions, Systems Manager OpsItem/Incident.

```bash
aws cloudwatch put-metric-alarm \
  --alarm-name summarise-errors \
  --namespace AWS/Lambda --metric-name Errors \
  --dimensions Name=FunctionName,Value=summarise \
  --statistic Sum --period 60 --evaluation-periods 5 --datapoints-to-alarm 3 \
  --threshold 5 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions arn:aws:sns:ap-south-1:123456789012:oncall
```

"3 out of 5 datapoints" (`M of N`) reduces noisy alerts from single spikes.

---

## Part 2 — Intermediate

### 2.1 CloudWatch Logs Insights — query cookbook

Logs Insights is a query language for log groups. You pay per GB scanned, so always limit the **time range** and **log groups**.

```sql
-- 1. Latest errors
fields @timestamp, level, message, doc_id, @logStream
| filter level = "ERROR"
| sort @timestamp desc
| limit 50
```

```sql
-- 2. Error count over time (paste into a dashboard widget)
filter level = "ERROR"
| stats count(*) as errors by bin(5m)
```

```sql
-- 3. Lambda cold starts, duration and memory (uses the REPORT line Lambda writes)
filter @type = "REPORT"
| stats count(*) as invocations,
        sum(strcontains(@message, "Init Duration")) as cold_starts,
        avg(@duration) as avg_ms, pct(@duration, 99) as p99_ms,
        max(@maxMemoryUsed / 1000 / 1000) as max_mem_mb, max(@memorySize / 1000 / 1000) as mem_mb
  by bin(1h)
```

```sql
-- 4. LLM token usage and p95 latency per model and tenant
filter ispresent(input_tokens)
| stats sum(input_tokens) as in_tok, sum(output_tokens) as out_tok,
        pct(latency_ms, 95) as p95_ms, count(*) as calls
  by model_id, tenant
| sort in_tok desc
```

```sql
-- 5. Follow one request across services (query several log groups at once)
fields @timestamp, @log, message, latency_ms
| filter correlation_id = "c-7f3a"
| sort @timestamp asc
```

```sql
-- 6. Top error messages (group similar errors)
filter level = "ERROR"
| stats count(*) as n by message
| sort n desc
| limit 20
```

```sql
-- 7. API Gateway access logs: slowest routes
fields @timestamp, routeKey, status, integrationLatency
| stats pct(integrationLatency, 99) as p99, count(*) as n by routeKey
| sort p99 desc
```

Newer features: **pattern** command (`| pattern @message`) auto-clusters log lines into patterns; natural-language query generation in the console; saved queries; Logs Insights also supports OpenSearch PPL and SQL query languages.

Run a query from Python (e.g. in an automated report):

```python
import time, boto3
logs = boto3.client("logs")

q = logs.start_query(
    logGroupNames=["/aws/lambda/summarise"],
    startTime=int(time.time()) - 3600, endTime=int(time.time()),
    queryString='filter level="ERROR" | stats count(*) by bin(5m)',
)
while True:
    r = logs.get_query_results(queryId=q["queryId"])
    if r["status"] in ("Complete", "Failed", "Cancelled"):
        break
    time.sleep(1)
for row in r["results"]:
    print({c["field"]: c["value"] for c in row})
```

### 2.2 Custom metrics — EMF is the best way from Lambda/containers

Calling `PutMetricData` synchronously adds latency and API cost. **Embedded Metric Format (EMF)** = you write a specially formatted JSON log line; CloudWatch extracts metrics asynchronously. Powertools does it for you:

```python
from aws_lambda_powertools import Metrics, Logger
from aws_lambda_powertools.metrics import MetricUnit

metrics = Metrics(namespace="DocsAI", service="summariser")
logger = Logger()

@metrics.log_metrics(capture_cold_start_metric=True)
def handler(event, context):
    usage = {"inputTokens": 1500, "outputTokens": 330}   # from Bedrock response
    metrics.add_dimension(name="ModelFamily", value="claude-haiku")
    metrics.add_metric(name="InputTokens", unit=MetricUnit.Count, value=usage["inputTokens"])
    metrics.add_metric(name="OutputTokens", unit=MetricUnit.Count, value=usage["outputTokens"])
    metrics.add_metric(name="DocsProcessed", unit=MetricUnit.Count, value=1)
    return {"ok": True}
```

> ⚠️ **Cost warning — cardinality**: each unique combination of namespace + name + dimensions is a separate custom metric (~$0.30/month each for the first 10,000). Using `userId` or `docId` as a dimension can create millions of metrics → huge bill. Put high-cardinality values in **log fields**, not metric dimensions.

### 2.3 Alarms that actually help

**Metric math** — alarm on error *rate*, not count:

```python
from aws_cdk import Duration, aws_cloudwatch as cw, aws_cloudwatch_actions as cwa

errors = fn.metric_errors(period=Duration.minutes(1), statistic="Sum")
invocations = fn.metric_invocations(period=Duration.minutes(1), statistic="Sum")
error_rate = cw.MathExpression(
    expression="IF(inv > 10, 100 * err / inv, 0)",     # ignore very low traffic
    using_metrics={"err": errors, "inv": invocations},
    period=Duration.minutes(1), label="Error rate %",
)
rate_alarm = cw.Alarm(self, "ErrorRate", metric=error_rate, threshold=5,
    evaluation_periods=5, datapoints_to_alarm=3,
    comparison_operator=cw.ComparisonOperator.GREATER_THAN_THRESHOLD,
    treat_missing_data=cw.TreatMissingData.NOT_BREACHING)
rate_alarm.add_alarm_action(cwa.SnsAction(oncall_topic))
```

**Anomaly detection** — for metrics with daily patterns (traffic, tokens):

```python
tokens = cw.Metric(namespace="DocsAI", metric_name="InputTokens",
                   dimensions_map={"service": "summariser", "ModelFamily": "claude-haiku"},
                   statistic="Sum", period=Duration.minutes(5))
cw.CfnAlarm(self, "TokenAnomaly",
    comparison_operator="GreaterThanUpperThreshold",
    evaluation_periods=3, threshold_metric_id="band",
    metrics=[
        cw.CfnAlarm.MetricDataQueryProperty(id="m1", return_data=True,
            metric_stat=cw.CfnAlarm.MetricStatProperty(
                metric=cw.CfnAlarm.MetricProperty(namespace="DocsAI", metric_name="InputTokens",
                    dimensions=[cw.CfnAlarm.DimensionProperty(name="service", value="summariser"),
                                cw.CfnAlarm.DimensionProperty(name="ModelFamily", value="claude-haiku")]),
                period=300, stat="Sum")),
        cw.CfnAlarm.MetricDataQueryProperty(id="band", expression="ANOMALY_DETECTION_BAND(m1, 3)", return_data=True),
    ])
```

This catches "someone is looping our chatbot and burning tokens" — a real cost risk.

**Composite alarms** — reduce alert noise: page only when *both* error rate is high *and* traffic is non-trivial, or combine many service alarms into one "Customer-facing API unhealthy" alarm.

```python
cw.CompositeAlarm(self, "ApiUnhealthy",
    alarm_rule=cw.AlarmRule.any_of(
        cw.AlarmRule.from_alarm(rate_alarm, cw.AlarmState.ALARM),
        cw.AlarmRule.from_alarm(latency_alarm, cw.AlarmState.ALARM)))
```

Alarm design rules:
- **Alert on symptoms users feel** (error rate, latency, queue age), not on every cause (CPU).
- Every paging alarm must have a **runbook link** in its description.
- Separate severity: **page** (wake someone) vs **ticket** (fix in working hours).

### 2.4 Dashboards

Build dashboards **as code** so every environment gets the same view:

```python
dash = cw.Dashboard(self, "Dash", dashboard_name="docs-ai-prod")
dash.add_widgets(
    cw.TextWidget(markdown="# Docs AI — prod\nRunbook: https://wiki.example.com/docs-ai/runbook", width=24, height=2),
    cw.GraphWidget(title="Requests & errors", left=[invocations], right=[errors], width=12),
    cw.GraphWidget(title="Latency p50/p99", left=[
        fn.metric_duration(statistic="p50"), fn.metric_duration(statistic="p99")], width=12),
    cw.GraphWidget(title="Bedrock tokens", left=[
        cw.Metric(namespace="AWS/Bedrock", metric_name="InputTokenCount", statistic="Sum",
                  dimensions_map={"ModelId": "anthropic.claude-3-haiku-20240307-v1:0"}),
        cw.Metric(namespace="AWS/Bedrock", metric_name="OutputTokenCount", statistic="Sum",
                  dimensions_map={"ModelId": "anthropic.claude-3-haiku-20240307-v1:0"})], width=12),
    cw.GraphWidget(title="Queue age (s)", left=[queue.metric_approximate_age_of_oldest_message()], width=12),
    cw.LogQueryWidget(title="Top errors", log_group_names=[fn.log_group.log_group_name],
        query_lines=['filter level="ERROR"', "stats count(*) as n by message", "sort n desc", "limit 10"], width=24),
    cw.AlarmStatusWidget(title="Alarms", alarms=[rate_alarm], width=24),
)
```

Good dashboard layout: top row = **business/user view** (requests, success rate, latency, cost/tokens), then **per-component** rows, then **logs widgets**. Consider the "four golden signals": latency, traffic, errors, saturation.

### 2.5 Distributed tracing: X-Ray, OpenTelemetry, ADOT

A **trace** follows one request; it is made of **segments/spans** (one per service/operation) with start/end times, errors and annotations.

```
Trace 1-67a1f2...   total 4.8 s
├─ API Gateway                         ██ 30 ms
├─ Lambda ask-handler                  ████████████████████████████ 4.7 s
│   ├─ DynamoDB GetItem (session)      █ 8 ms
│   ├─ Bedrock Retrieve (KB)           ████ 620 ms
│   └─ Bedrock Converse                ███████████████████ 3.9 s   ← bottleneck
└─ ...
```

Options:
1. **X-Ray SDK / Powertools Tracer** (simple for Lambda):

```python
from aws_lambda_powertools import Tracer
tracer = Tracer(service="ask")       # patches boto3, requests automatically

@tracer.capture_method
def retrieve(question): ...

@tracer.capture_lambda_handler
def handler(event, context):
    tracer.put_annotation(key="tenant", value=event["tenant"])   # indexed → filterable
    tracer.put_metadata(key="question_len", value=len(event["q"])) # not indexed
    return retrieve(event["q"])
```

Enable tracing on the function: CDK `tracing=_lambda.Tracing.ACTIVE`. Note: AWS has announced X-Ray SDKs/daemon are moving to maintenance in favour of OpenTelemetry — **for new projects prefer OpenTelemetry (ADOT)**; Powertools Tracer is still widely used for Lambda.

2. **OpenTelemetry (OTel)** — vendor-neutral standard. **AWS Distro for OpenTelemetry (ADOT)** is AWS's supported distribution. Send traces to X-Ray / CloudWatch, or to other backends (Datadog, Grafana, New Relic) that customers may already use.

FastAPI on ECS with OTel auto-instrumentation:

```dockerfile
RUN pip install aws-opentelemetry-distro
ENV OTEL_PYTHON_DISTRO=aws_distro \
    OTEL_PYTHON_CONFIGURATOR=aws_configurator \
    OTEL_SERVICE_NAME=genai-api \
    OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf \
    OTEL_TRACES_SAMPLER=xray
CMD ["opentelemetry-instrument", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Run the **CloudWatch agent** (or ADOT collector) as a sidecar in the task to receive OTLP and forward to X-Ray/CloudWatch. With **CloudWatch Application Signals** enabled, you automatically get service maps, RED metrics (rate, errors, duration) per operation, and SLOs. **Transaction Search** stores 100% of spans as structured logs for search (cost-controlled with indexing percentage).

### 2.6 CloudTrail — who did what

CloudTrail records AWS API calls.

| Type | What | Default |
|---|---|---|
| Management events | Control plane: `CreateBucket`, `PutRolePolicy`, `UpdateFunctionConfiguration` | Last 90 days visible in Event history for free |
| Data events | Data plane: S3 `GetObject`, Lambda `Invoke`, DynamoDB item ops, Bedrock invocations on some resources | Off — enable per resource (paid) |
| Insights events | Unusual API rates/errors | Off (paid) |

Create an **organization trail** to a central, locked S3 bucket (Log Archive account) with log file validation. For SQL queries over events use **CloudTrail Lake** (or Athena on the S3 logs).

```bash
# Who changed the Lambda function in the last day?
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceName,AttributeValue=summarise \
  --start-time $(date -u -d '-1 day' +%Y-%m-%dT%H:%M:%SZ) \
  --query 'Events[].{time:EventTime,name:EventName,user:Username}'
```

CloudTrail Lake SQL example:

```sql
SELECT eventTime, eventName, userIdentity.arn, sourceIPAddress
FROM <event-data-store-id>
WHERE eventSource = 'iam.amazonaws.com'
  AND eventName IN ('AttachRolePolicy','PutRolePolicy','CreateAccessKey')
  AND eventTime > '2026-01-01 00:00:00'
ORDER BY eventTime DESC
```

For GenAI: enable **Bedrock model invocation logging** (to S3 and/or CloudWatch Logs) to record full prompts and responses for audit — treat that destination as sensitive data (KMS, strict access, retention policy agreed with the customer's compliance team).

---

## Part 3 — Advanced / Production

### 3.1 SLIs, SLOs, error budgets

| Term | Meaning | Example |
|---|---|---|
| **SLI** (indicator) | A measurement of user experience | % of `/ask` requests that return 2xx in < 8 s |
| **SLO** (objective) | Target for the SLI over a window | 99.0% over 28 days |
| **SLA** (agreement) | Contract with penalties | Usually looser than SLO (e.g. 98.5%) |
| **Error budget** | Allowed failures = 100% − SLO | 1% of requests ≈ 7.2 hours of full outage per 30 days |

Why it matters: error budgets turn arguments ("Is it stable enough to ship new features?") into data. If the budget is burning fast, freeze features and fix reliability.

GenAI-specific SLIs to propose:
- **Availability**: successful responses / total (exclude user 4xx).
- **Latency**: time to first token (TTFT) p95 < 2 s for chat; full response p95 < 10 s.
- **Freshness**: documents searchable within 15 min of upload (queue age).
- **Quality** (offline/online): groundedness score on sampled traffic ≥ 0.9; thumbs-down rate < 5%.
- **Cost**: average tokens per request within budget.

**CloudWatch Application Signals SLOs** can be created on service operations or on any CloudWatch metric, with **burn-rate** alarms. Burn rate = how fast you are spending the budget; alert on fast burn (e.g. 14× over 1 h) for paging and slow burn (e.g. 2× over 6 h) for tickets.

```bash
aws application-signals create-service-level-objective --name ask-availability \
  --sli-config '{
    "SliMetricConfig": {
      "MetricDataQueries": [
        {"Id":"good","MetricStat":{"Metric":{"Namespace":"DocsAI","MetricName":"AskSuccess",
          "Dimensions":[{"Name":"service","Value":"ask"}]},"Period":60,"Stat":"Sum"},"ReturnData":false},
        {"Id":"total","MetricStat":{"Metric":{"Namespace":"DocsAI","MetricName":"AskTotal",
          "Dimensions":[{"Name":"service","Value":"ask"}]},"Period":60,"Stat":"Sum"},"ReturnData":false},
        {"Id":"ratio","Expression":"100*good/total","ReturnData":true}
      ]
    },
    "MetricThreshold": 99, "ComparisonOperator": "GreaterThanOrEqualTo"
  }' \
  --goal '{"Interval":{"RollingInterval":{"DurationUnit":"DAY","Duration":28}},"AttainmentGoal":99.0}'
```

(Check the current API shape in the Application Signals docs — the console wizard is the easiest way to start.)

### 3.2 GenAI observability checklist

| Signal | Source | Why |
|---|---|---|
| Tokens in/out per request, tenant, feature | Bedrock response `usage` → EMF + logs | Cost allocation, abuse detection |
| Model latency, TTFT | App timing + `AWS/Bedrock InvocationLatency` | UX |
| Throttles | `InvocationThrottles`, app retry counts | Quota planning |
| Retrieval quality | Number of chunks, top score, "no results" rate | RAG debugging |
| Guardrail interventions | Bedrock Guardrails metrics / trace in response | Safety, false positives |
| User feedback | Thumbs up/down events | Quality SLI |
| Prompt/model version | Log field on every call | Correlate regressions to changes |
| Full prompt/response (sampled, sensitive) | Bedrock invocation logging | Audit & debugging, with strict controls |

For agents built on **Amazon Bedrock AgentCore**, built-in observability emits OTel traces/metrics for agent steps, tool calls and memory into CloudWatch (GenAI observability views).

### 3.3 Debugging a production incident — a method

```
1. DETECT     Alarm / customer report. Note exact time window and who is affected.
2. TRIAGE     Dashboard: which golden signal is bad? Since when? All tenants or some?
              Was there a deploy/config change? (deploy annotations, CloudTrail)
3. MITIGATE   Stop the bleeding first: roll back, scale out, switch model, enable fallback,
              shed load. Fix root cause later.
4. INVESTIGATE  Traces: which span is slow/failing? Logs Insights: error messages by count,
              by tenant, by version. Compare good vs bad requests.
5. RESOLVE    Fix, deploy via pipeline, verify SLI recovered.
6. LEARN      Blameless post-incident review: timeline, root cause, what detection/
              response could be faster, action items with owners.
```

Worked example — "Chatbot slow since 14:00":
1. Dashboard: p99 latency 4 s → 22 s at 14:05; error rate normal; traffic normal.
2. Traces filtered by `responsetime > 10`: Bedrock Converse span is 3 s as usual, but **Retrieve** span went from 0.5 s → 18 s.
3. Logs Insights: `filter span="retrieve" | stats pct(latency_ms,99) by bin(5m), index_name` — only index `policies-v2` slow.
4. CloudTrail: at 13:58 someone ran `UpdateCollection` / an ingestion job started re-indexing 2M documents on the shared vector store.
5. Mitigation: pause ingestion job; latency recovers by 14:20.
6. Action items: schedule bulk ingestion off-hours (EventBridge Scheduler), separate ingestion/search capacity, alarm on retrieval p99.

### 3.4 Centralised, multi-account observability

- **CloudWatch cross-account observability**: link source accounts (dev/stage/prod workloads) to a monitoring account; view metrics, logs, traces in one place.
- Org-wide CloudTrail to Log Archive account.
- Export logs to S3 (Firehose) for long-term cheap retention and Athena queries; or OpenSearch for full-text search.
- Many customers already use Datadog/Splunk/Grafana/Dynatrace — use OTel/ADOT and Firehose so you integrate with their tools, don't fight them.
- **Amazon Managed Grafana / Managed Service for Prometheus** for EKS-heavy customers.

### 3.5 Cost of observability (approximate, check pricing for your region)

| Item | Approx price | Typical trap |
|---|---|---|
| Logs ingestion (Standard) | ~$0.50/GB | Debug logging left on in prod; logging full prompts |
| Logs storage | ~$0.03/GB-month | Retention "Never expire" |
| Logs Insights | ~$0.005/GB scanned | Dashboards with log widgets over 30 days auto-refreshing |
| Custom metrics | ~$0.30/metric-month (first 10k) | High-cardinality dimensions |
| Alarms | ~$0.10/standard alarm-month; more for high-res/anomaly | Thousands of per-resource alarms |
| X-Ray traces | ~$5 per million traces recorded (after free tier) | 100% sampling at high volume |
| CloudTrail data events | ~$0.10 per 100k events | Enabling S3 data events on a busy bucket |
| Dashboards | ~$3/dashboard-month beyond free 3 | Usually small |

> ⚠️ **Cost warning**: It is common for CloudWatch Logs to become one of the top 3 line items on a GenAI project bill because of verbose prompt logging. Set retention, use INFO in prod, sample debug logs, and consider the Infrequent Access log class for audit-only logs.

### 3.6 Observability as code (handover package)

Deliver to the customer:
1. Dashboards (CDK/Terraform) per environment.
2. Alarms with severity, SNS → their on-call tool (PagerDuty/Opsgenie/ServiceNow), runbook links.
3. Saved Logs Insights queries (`aws logs put-query-definition`).
4. SLO definitions and monthly SLO report.
5. Runbooks: top 10 alarms → what to check → how to mitigate.
6. Log retention + data protection policies documented with compliance sign-off.

---

## Real-world FDE scenario

**Customer**: An Indian e-commerce marketplace ("BazaarKart") launched a GenAI shopping assistant before the festive sale. Expected 5× traffic on sale day.

**Before your involvement**: only default Lambda metrics; logs were free-text `print()` statements; no retention (12 TB of logs, ₹4 lakh/month); alerts went to an email nobody read.

**What you did in 2 weeks**:
- Switched to Powertools Logger (JSON) + Metrics (EMF): tokens, latency, retrieval hits, guardrail blocks, per `feature` dimension (5 values — low cardinality), tenant ID only in logs.
- Retention: 14 days app logs, 90 days audit logs in IA class, archive to S3 via Firehose for 1 year. **Log cost dropped ~70%.**
- SLOs: availability 99.5%, TTFT p95 < 2.5 s. Burn-rate alarms to PagerDuty.
- Anomaly detection alarm on `InputTokens` per feature.
- Application Signals for the ECS recommendation service; Powertools Tracer for Lambdas.
- Sale-day "war room" dashboard with deploy annotations.

**Sale day**: At 20:10, token anomaly alarm fired: a scraper was hitting the assistant with long prompts (cost rising ₹50k/hour). Logs Insights by `client_ip_hash` showed 3 sources responsible for 40% of tokens. Mitigation: WAF rate-based rule + max input length check. Without the anomaly alarm, it would have been noticed only on the monthly bill.

**Trade-off**: Application Signals and Transaction Search add cost; you enabled them for the 2 critical services only and sampled traces at 10% for the rest.

---

## Common mistakes & how to avoid them

| Mistake | Impact | Fix |
|---|---|---|
| No log retention | Ever-growing cost | Retention on every log group (enforce via IaC / Config rule) |
| Free-text logs | Slow investigations | JSON structured logs with consistent field names |
| Logging PII/prompts/secrets | Compliance breach | Log IDs/lengths; data protection masking; separate restricted group |
| High-cardinality metric dimensions | Huge custom metric bill | IDs in logs, low-cardinality dims in metrics |
| Alarming on averages | Miss tail latency | Use p95/p99 |
| Too many noisy alarms | Alert fatigue, real alarms ignored | Symptom-based, M-of-N, composite alarms, severities |
| Alarms without actions/runbooks | Nobody responds | SNS → on-call + runbook link |
| No correlation ID | Can't follow a request | Propagate correlation ID + trace context everywhere |
| `treat_missing_data` default on low-traffic metrics | Flapping `INSUFFICIENT_DATA` | Set `notBreaching` (or `breaching` for heartbeat metrics) deliberately |
| Not tracking tokens | Surprise Bedrock bill | Token metrics + anomaly alarm + budgets |
| 100% trace sampling at scale | High cost | Sampling rules; keep errors/slow traces |
| CloudTrail only in Event history | Lost after 90 days, no data events | Org trail to S3, Lake for queries |

## Best practices / strategies

1. **Instrument on day one**, not after the first incident.
2. **One correlation ID** through API → queue → workflow → model calls → logs.
3. **Log the version** (git SHA, prompt version, model ID) in every line.
4. **Dashboards and alarms as code**, identical in every environment.
5. **SLOs agreed with the customer** in business language; review monthly.
6. **Alert on user pain**, investigate with everything else.
7. **Annotate deployments** on dashboards.
8. **Practice incidents** (game days, AWS Fault Injection Service) before go-live.
9. **Use OpenTelemetry** to stay vendor-neutral and fit the customer's existing tools.
10. **Budget for observability** (~5-15% of infra cost is common) and review it.

---

## Hands-on labs

> ⚠️ Costs: small (Lambda, a few custom metrics, alarms, Logs Insights scans). Delete stacks after. X-Ray and Application Signals have free tiers but can add cost if left running with traffic.

### Lab 1 (Easy) — Structured logs + Logs Insights

**Tasks**: Deploy a Lambda using Powertools Logger that logs `doc_id`, `tenant`, `latency_ms`, `input_tokens`, and randomly raises errors (10%). Invoke 200 times. Write Logs Insights queries: error count per 5 min, p95 latency per tenant, top error messages.

**Acceptance criteria**: Three saved queries producing correct results; log group retention set to 7 days.

**Cleanup**: `cdk destroy`; delete saved queries.

<details><summary>Solution</summary>

```python
import random, time
from aws_lambda_powertools import Logger
logger = Logger(service="lab")

@logger.inject_lambda_context
def handler(event, context):
    tenant = random.choice(["acme", "globex", "initech"])
    start = time.time()
    time.sleep(random.uniform(0.05, 0.5))
    if random.random() < 0.1:
        logger.error("bedrock timeout", extra={"tenant": tenant, "doc_id": event.get("i")})
        raise TimeoutError("bedrock timeout")
    logger.info("doc processed", extra={"tenant": tenant, "doc_id": event.get("i"),
        "latency_ms": int((time.time() - start) * 1000), "input_tokens": random.randint(500, 3000)})
```

```bash
for i in $(seq 1 200); do aws lambda invoke --function-name lab-fn --invocation-type Event \
  --cli-binary-format raw-in-base64-out --payload "{\"i\":$i}" /dev/null >/dev/null; done
aws logs put-retention-policy --log-group-name /aws/lambda/lab-fn --retention-in-days 7
aws logs put-query-definition --name lab/p95-by-tenant --log-group-names /aws/lambda/lab-fn \
  --query-string 'filter ispresent(latency_ms) | stats pct(latency_ms,95) as p95 by tenant'
```

Note: Powertools puts `extra` keys at the top level of the JSON, so `tenant` is directly queryable.
</details>

### Lab 2 (Easy–Medium) — Custom metrics with EMF + error-rate alarm

**Tasks**: Extend Lab 1 to emit `InputTokens` and `DocsProcessed` via Powertools Metrics. Create an error-rate alarm using metric math (alarm when > 5% over 3 of 5 minutes) that notifies your email via SNS.

**Acceptance criteria**: Custom metrics visible in namespace `Lab`; alarm goes to ALARM during the invocation loop and email arrives.

**Cleanup**: `cdk destroy`; confirm SNS subscription removed.

<details><summary>Solution</summary>

Use the `MathExpression` alarm from section 2.3 with `threshold=5`. Subscribe email: `topic.add_subscription(subs.EmailSubscription("you@example.com"))` and confirm the email. If the alarm doesn't trigger, raise the error probability to 0.3 temporarily and invoke continuously for 5 minutes (`while true; do ...; done`).
</details>

### Lab 3 (Medium) — Tracing a RAG-style Lambda

**Tasks**: Create a Lambda with Powertools Tracer (`tracing=ACTIVE`) that calls DynamoDB `GetItem`, sleeps to simulate retrieval, then calls Bedrock `converse`. Add annotation `tenant`. Find the slowest traces filtered by tenant in the X-Ray/CloudWatch traces console.

**Acceptance criteria**: Trace map shows Lambda → DynamoDB → Bedrock; you can filter traces with `annotation.tenant = "acme"`.

**Cleanup**: `cdk destroy`.

<details><summary>Solution</summary>

```python
import time, boto3
from aws_lambda_powertools import Tracer
tracer = Tracer(service="rag")
ddb = boto3.client("dynamodb")
brt = boto3.client("bedrock-runtime")

@tracer.capture_method
def retrieve(q):
    time.sleep(0.4)
    return ["chunk1", "chunk2"]

@tracer.capture_lambda_handler
def handler(event, context):
    tracer.put_annotation("tenant", event.get("tenant", "acme"))
    ddb.get_item(TableName="sessions", Key={"pk": {"S": "s1"}})
    ctx = retrieve(event["q"])
    r = brt.converse(modelId="anthropic.claude-3-haiku-20240307-v1:0",
        messages=[{"role": "user", "content": [{"text": f"Context: {ctx}\nQ: {event['q']}"}]}],
        inferenceConfig={"maxTokens": 100})
    return r["output"]["message"]["content"][0]["text"]
```

Grant `dynamodb:GetItem` and `bedrock:InvokeModel`. Filter expression in the trace console: `annotation.tenant = "acme" AND responsetime > 1`.
</details>

### Lab 4 (Medium–Hard) — Dashboard + anomaly detection as code

**Tasks**: Build the dashboard from section 2.4 in CDK for your lab function, including a log query widget and alarm status. Add an anomaly detection alarm on `InputTokens`. Generate a traffic spike and observe the band.

**Acceptance criteria**: Dashboard renders all widgets; anomaly band visible after the model trains (can take hours — note this); alarm deployed.

**Cleanup**: `cdk destroy`.

<details><summary>Solution</summary>

Use section 2.4 and 2.3 code. Anomaly detection models need historical data (minimum several hours; better with 2 weeks for daily patterns). For the lab, accept that the band may be wide initially. Verify with `aws cloudwatch describe-anomaly-detectors`.
</details>

### Lab 5 (Hard) — Incident investigation game day

**Tasks**: With a partner: one person injects a hidden fault into the Lab 3 function (e.g. raises latency for tenant `globex` only, or changes an env var to a bad model ID via the console). The other investigates **using only dashboards, traces, Logs Insights and CloudTrail**, then writes a 1-page post-incident review.

**Acceptance criteria**: Root cause identified with evidence (query results, trace screenshot, CloudTrail event showing who changed what); time-to-detect and time-to-resolve recorded; at least 2 action items.

**Cleanup**: revert the fault; `cdk destroy`.

<details><summary>Solution</summary>

Investigation path:
1. Dashboard shows p99 up; error rate maybe up.
2. Logs Insights: `stats pct(latency_ms,99) by tenant` → only `globex` slow; or `stats count(*) by message` → `ValidationException: The provided model identifier is invalid`.
3. CloudTrail: `lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=UpdateFunctionConfiguration20150331v2` shows the user and time of the env var change.
4. Post-incident review template: Summary, Impact, Timeline (UTC/IST), Root cause, Detection, Mitigation, What went well, What went wrong, Action items (owner, due date).

Typical action items: block console changes in prod (SCP / IaC only), alarm on `InvocationClientErrors` for Bedrock, add per-tenant latency SLO.
</details>

---

## Interview questions

<details><summary>1. What's the difference between logs, metrics and traces? When do you use each?</summary>

Metrics are cheap aggregated numbers for alerting and trends. Logs are detailed per-event records for investigation. Traces show one request's path and timing across services for finding bottlenecks and failing dependencies. You alarm on metrics, find "where" with traces, and find "why" with logs; correlation IDs/trace IDs link them.
</details>

<details><summary>2. How would you monitor a Bedrock-based chatbot in production?</summary>

Golden signals at the API (requests, errors, latency p95/p99, TTFT), Bedrock metrics (invocations, latency, throttles, token counts by model), custom EMF metrics for tokens per feature/tenant, retrieval hit rate, guardrail interventions, user feedback; structured logs with correlation ID, model/prompt version; traces across retrieval and generation; SLOs with burn-rate alarms; anomaly detection on tokens for cost abuse; invocation logging for audit with strict access control.
</details>

<details><summary>3. What is EMF and why use it?</summary>

Embedded Metric Format is a JSON log structure that CloudWatch parses to create custom metrics asynchronously. It avoids synchronous PutMetricData calls (latency, throttling, cost), and keeps the raw context in logs for investigation. Powertools Metrics implements it.
</details>

<details><summary>4. Define SLI, SLO and error budget with an example.</summary>

SLI: % of chat requests answered successfully in < 8 s. SLO: 99% over 28 days. Error budget: 1% of requests may fail or be slow. If the budget burns too fast (burn-rate alarm), prioritise reliability work over features.
</details>

<details><summary>5. How do you avoid alert fatigue?</summary>

Alert on user-facing symptoms; use M-of-N datapoints, metric math rates instead of counts, minimum traffic guards, composite alarms, anomaly detection for seasonal metrics, and severities (page vs ticket). Every alarm must be actionable with a runbook; review and delete alarms that never lead to action.
</details>

<details><summary>6. How do you find who changed a production resource?</summary>

CloudTrail: Event history (90 days, management events) via console or `lookup-events`, or an organization trail in S3 queried with Athena or CloudTrail Lake for longer history. Look at `eventName`, `userIdentity` (role session name, SSO user), `sourceIPAddress`, time. AWS Config shows the configuration timeline of the resource.
</details>

<details><summary>7. X-Ray vs OpenTelemetry — what would you recommend?</summary>

For new work, OpenTelemetry via ADOT/CloudWatch agent: vendor-neutral, auto-instrumentation, works with Application Signals and X-Ray backend and with third-party tools. Powertools Tracer remains convenient for Lambda. X-Ray SDKs are moving to maintenance mode, so avoid building new heavy dependencies on them.
</details>

<details><summary>8. Your CloudWatch bill tripled. What do you check?</summary>

Cost Explorer by usage type: log ingestion (DataProcessing-Bytes), storage (TimedStorage), Logs Insights scans, custom metrics count, alarms, X-Ray, Application Signals. Typical causes: debug logs, logging full prompts, no retention, high-cardinality dimensions, dashboards querying logs frequently, 100% trace sampling. Fix and set budgets/alerts.
</details>

## Self-check

1. What is the default retention of a new CloudWatch log group?
2. Which Lambda log line contains `@duration` and `@maxMemoryUsed`?
3. Why are percentiles better than averages for latency?
4. Name three Bedrock metrics in the `AWS/Bedrock` namespace.
5. What does an organization trail give you that Event history does not?

<details><summary>Answers</summary>

1. Never expire.
2. The `REPORT` line (`@type = "REPORT"`).
3. Averages hide the slow tail that real users experience.
4. `Invocations`, `InvocationLatency`, `InputTokenCount`, `OutputTokenCount`, `InvocationThrottles`.
5. Long-term storage of all accounts' events in S3, optional data events, integrity validation, and queryability via Athena/Lake.
</details>

## Further reading

- Amazon CloudWatch User Guide — https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html
- CloudWatch Logs Insights query syntax — https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html
- Embedded Metric Format — https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Embedded_Metric_Format.html
- CloudWatch anomaly detection — https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Anomaly_Detection.html
- CloudWatch Application Signals — https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Application-Monitoring-Sections.html
- AWS X-Ray Developer Guide — https://docs.aws.amazon.com/xray/latest/devguide/aws-xray.html
- AWS Distro for OpenTelemetry — https://aws-otel.github.io/docs/introduction
- Monitoring Amazon Bedrock — https://docs.aws.amazon.com/bedrock/latest/userguide/monitoring.html
- Bedrock model invocation logging — https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html
- AWS CloudTrail User Guide — https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-user-guide.html
- CloudTrail Lake — https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-lake.html
- Powertools for AWS Lambda (Python) — https://docs.powertools.aws.dev/lambda/python/latest/
- AWS Observability Best Practices — https://aws-observability.github.io/observability-best-practices/
