# AWS CLI & Boto3 Cheatsheet

> Commands and snippets an FDE uses daily. Bash syntax shown; on Windows PowerShell, replace `\` line continuations with a backtick `` ` `` and quote JSON carefully (or put JSON in a file and use `file://params.json`).

---

## 1. Setup & identity

```bash
aws --version                                   # AWS CLI v2
aws configure sso                               # set up SSO profile (IAM Identity Center)
aws sso login --profile customer-dev
export AWS_PROFILE=customer-dev                 # PowerShell: $env:AWS_PROFILE="customer-dev"
export AWS_REGION=ap-south-1
aws sts get-caller-identity                     # WHO AM I? Run this first, always
aws configure list                              # where credentials come from
```

Assume a role manually:

```bash
aws sts assume-role --role-arn arn:aws:iam::123456789012:role/ReadOnly --role-session-name dbg
```

Useful global flags: `--region`, `--profile`, `--output json|table|text|yaml`, `--query '<JMESPath>'`, `--no-cli-pager`, `--debug`.

## 2. JMESPath `--query` patterns

```bash
aws ec2 describe-vpcs --query 'Vpcs[].{id:VpcId,cidr:CidrBlock}' --output table
aws lambda list-functions --query 'Functions[?Runtime==`python3.12`].FunctionName'
aws s3api list-objects-v2 --bucket b --query 'sort_by(Contents,&LastModified)[-5:].Key'
aws logs describe-log-groups --query 'logGroups[?contains(logGroupName,`claims`)].logGroupName'
```

## 3. S3

```bash
aws s3 ls s3://bucket/prefix/ --recursive --human-readable --summarize
aws s3 cp file.pdf s3://bucket/incoming/MC1/file.pdf
aws s3 sync ./docs s3://bucket/docs --delete --exclude "*.tmp"
aws s3 rm s3://bucket/tmp/ --recursive
aws s3 presign s3://bucket/report.pdf --expires-in 3600
aws s3api head-object --bucket b --key k             # size, encryption, KMS key
aws s3api get-bucket-policy --bucket b --query Policy --output text
aws s3api get-bucket-encryption --bucket b
```

## 4. IAM & permissions debugging

```bash
aws iam get-role --role-name app-role
aws iam list-attached-role-policies --role-name app-role
aws iam list-role-policies --role-name app-role
aws iam get-role-policy --role-name app-role --policy-name inline1
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::123456789012:role/app-role \
  --action-names bedrock:InvokeModel s3:GetObject \
  --resource-arns "*"
aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY --policy-document file://policy.json
aws kms get-key-policy --key-id <key-id> --policy-name default --output text
```

## 5. CloudTrail ("who changed what")

```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=PutBucketPolicy \
  --max-results 20 --query 'Events[].{t:EventTime,u:Username}'
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceName,AttributeValue=app-role
```

## 6. CloudWatch Logs & metrics

```bash
aws logs tail /aws/lambda/my-fn --follow --since 15m
aws logs tail /aws/lambda/my-fn --since 1h --filter-pattern ERROR
aws logs filter-log-events --log-group-name /aws/lambda/my-fn \
  --filter-pattern '"ThrottlingException"' --start-time $(($(date +%s) - 3600))000

# Logs Insights from CLI
QID=$(aws logs start-query --log-group-name /aws/lambda/my-fn \
  --start-time $(($(date +%s) - 3600)) --end-time $(date +%s) \
  --query-string 'filter @message like /ERROR/ | stats count() by bin(5m)' \
  --query queryId --output text)
aws logs get-query-results --query-id $QID

aws cloudwatch get-metric-statistics --namespace AWS/Bedrock \
  --metric-name InvocationThrottles --dimensions Name=ModelId,Value=<model-id> \
  --start-time 2026-03-01T00:00:00Z --end-time 2026-03-02T00:00:00Z \
  --period 300 --statistics Sum
aws cloudwatch describe-alarms --state-value ALARM
```

## 7. Lambda

```bash
aws lambda invoke --function-name my-fn --payload '{"k":"v"}' \
  --cli-binary-format raw-in-base64-out out.json && cat out.json
aws lambda get-function-configuration --function-name my-fn \
  --query '{t:Timeout,m:MemorySize,role:Role,vpc:VpcConfig}'
aws lambda put-function-concurrency --function-name my-fn --reserved-concurrent-executions 40
aws lambda update-function-configuration --function-name my-fn --environment "Variables={MODEL_ID=xyz}"
aws lambda get-account-settings      # account concurrency limits
```

## 8. Step Functions, SQS, EventBridge

```bash
aws stepfunctions start-execution --state-machine-arn <arn> --input file://input.json
aws stepfunctions list-executions --state-machine-arn <arn> --status-filter FAILED --max-results 10
aws stepfunctions get-execution-history --execution-arn <exec-arn> --reverse-order --max-results 5
aws stepfunctions redrive-execution --execution-arn <exec-arn>

aws sqs get-queue-attributes --queue-url <url> --attribute-names All
aws sqs receive-message --queue-url <dlq-url> --max-number-of-messages 5
aws sqs start-message-move-task --source-arn <dlq-arn>     # redrive DLQ → source

aws events list-rules --name-prefix claims
aws events put-events --entries file://test-event.json      # test a rule
```

## 9. VPC & networking

```bash
aws ec2 describe-vpc-endpoints --filters Name=vpc-id,Values=vpc-123 \
  --query 'VpcEndpoints[].{svc:ServiceName,type:VpcEndpointType,state:State,dns:PrivateDnsEnabled}' --output table
aws ec2 describe-route-tables --filters Name=vpc-id,Values=vpc-123 \
  --query 'RouteTables[].Routes[]'
aws ec2 describe-security-groups --group-ids sg-123 --query 'SecurityGroups[].IpPermissions'
aws ec2 describe-nat-gateways --query 'NatGateways[].{id:NatGatewayId,state:State,subnet:SubnetId}'
aws ec2 create-network-insights-path --source <eni-id> --destination <vpce-eni-id> --protocol tcp --destination-port 443
aws ec2 start-network-insights-analysis --network-insights-path-id <path-id>
```

## 10. Bedrock

```bash
aws bedrock list-foundation-models --by-provider anthropic \
  --query 'modelSummaries[].{id:modelId,in:inputModalities,stream:responseStreamingSupported}' --output table
aws bedrock list-inference-profiles --query 'inferenceProfileSummaries[].inferenceProfileId'
aws bedrock get-model-invocation-logging-configuration
aws bedrock list-guardrails

aws bedrock-runtime converse --model-id <model-or-profile-id> \
  --messages '[{"role":"user","content":[{"text":"Say hello"}]}]' \
  --inference-config '{"maxTokens":100}'

aws bedrock-agent list-knowledge-bases
aws bedrock-agent start-ingestion-job --knowledge-base-id KB --data-source-id DS
aws bedrock-agent list-ingestion-jobs --knowledge-base-id KB --data-source-id DS \
  --query 'ingestionJobSummaries[0].{s:status,stats:statistics}'
aws bedrock-agent-runtime retrieve --knowledge-base-id KB --retrieval-query '{"text":"leave policy"}'

aws service-quotas list-service-quotas --service-code bedrock \
  --query 'Quotas[?contains(QuotaName,`tokens per minute`)].{n:QuotaName,v:Value}' --output table
```

## 11. ECS / ECR

```bash
aws ecs list-services --cluster c
aws ecs describe-services --cluster c --services s --query 'services[].{d:desiredCount,r:runningCount,events:events[0:3]}'
aws ecs update-service --cluster c --service s --force-new-deployment
aws ecs execute-command --cluster c --task <task-id> --container app --interactive --command "/bin/sh"
aws ecr get-login-password | docker login --username AWS --password-stdin <acct>.dkr.ecr.<region>.amazonaws.com
```

## 12. CDK

```bash
cdk bootstrap aws://<account>/<region>
cdk synth                     # generate CloudFormation (catch errors early)
cdk diff                      # what will change — ALWAYS review before deploy
cdk deploy MyStack --require-approval broadening
cdk deploy --all -c stage=dev
cdk destroy --all
cdk ls
```

---

## 13. Boto3 essentials

### Sessions, clients, config

```python
import boto3
from botocore.config import Config

session = boto3.Session(profile_name="customer-dev", region_name="ap-south-1")
cfg = Config(retries={"max_attempts": 5, "mode": "adaptive"},
             connect_timeout=5, read_timeout=60, max_pool_connections=50)
s3 = session.client("s3", config=cfg)
ddb = session.resource("dynamodb")
print(session.client("sts").get_caller_identity()["Arn"])
```

### Error handling

```python
from botocore.exceptions import ClientError

try:
    s3.head_object(Bucket="b", Key="k")
except ClientError as e:
    code = e.response["Error"]["Code"]          # e.g. "404", "AccessDenied", "ThrottlingException"
    req_id = e.response["ResponseMetadata"].get("RequestId")
    if code in ("404", "NoSuchKey"):
        ...
    else:
        raise
```

Service-specific exceptions: `client.exceptions.ResourceNotFoundException`, `ddb.meta.client.exceptions.ConditionalCheckFailedException`.

### Paginators (never forget!)

```python
paginator = s3.get_paginator("list_objects_v2")
for page in paginator.paginate(Bucket="b", Prefix="docs/"):
    for obj in page.get("Contents", []):
        print(obj["Key"], obj["Size"])
```

### S3 patterns

```python
s3.upload_file("a.pdf", "b", "incoming/a.pdf", ExtraArgs={"ServerSideEncryption": "aws:kms"})
body = s3.get_object(Bucket="b", Key="k")["Body"].read()
url = s3.generate_presigned_url("get_object", Params={"Bucket": "b", "Key": "k"}, ExpiresIn=900)
```

### DynamoDB patterns

```python
from boto3.dynamodb.conditions import Key, Attr
t = ddb.Table("Orders")
t.put_item(Item={"pk": "C1", "sk": "O1", "amount": 499},
           ConditionExpression="attribute_not_exists(pk)")            # idempotent create
t.get_item(Key={"pk": "C1", "sk": "O1"}).get("Item")
t.query(KeyConditionExpression=Key("pk").eq("C1") & Key("sk").begins_with("O"))
t.update_item(Key={"pk": "C1", "sk": "O1"},
              UpdateExpression="SET #s = :s ADD retries :one",
              ExpressionAttributeNames={"#s": "status"},
              ExpressionAttributeValues={":s": "DONE", ":one": 1})
with t.batch_writer() as bw:
    for item in items:
        bw.put_item(Item=item)
```

Numbers come back as `Decimal` — convert before `json.dumps` (`default=str` or custom).

### SQS / Step Functions / Lambda

```python
import json
sqs = session.client("sqs")
sqs.send_message(QueueUrl=url, MessageBody=json.dumps({"doc": "k"}))

sfn = session.client("stepfunctions")
sfn.start_execution(stateMachineArn=arn, name="doc-MC1-a",           # deterministic name = idempotency
                    input=json.dumps({"bucket": "b", "key": "k"}))

lam = session.client("lambda")
r = lam.invoke(FunctionName="fn", Payload=json.dumps({"x": 1}))
result = json.loads(r["Payload"].read())
```

### Bedrock

```python
br = session.client("bedrock-runtime", config=cfg)
resp = br.converse(modelId=MODEL_ID, messages=[{"role": "user", "content": [{"text": "Hi"}]}],
                   inferenceConfig={"maxTokens": 200})
print(resp["output"]["message"]["content"][0]["text"], resp["usage"])
```

### Textract async

```python
tx = session.client("textract")
job = tx.start_document_text_detection(DocumentLocation={"S3Object": {"Bucket": "b", "Name": "k.pdf"}})
# poll get_document_text_detection(JobId=...) until JobStatus != IN_PROGRESS; paginate with NextToken
```

### Testing with Stubber

```python
from botocore.stub import Stubber
client = boto3.client("s3", region_name="us-east-1")
with Stubber(client) as stub:
    stub.add_response("head_object", {"ContentLength": 10}, {"Bucket": "b", "Key": "k"})
    assert client.head_object(Bucket="b", Key="k")["ContentLength"] == 10
```

(Also see `moto` for mocking many AWS services in tests.)

---

## 14. Handy environment variables

| Variable | Purpose |
|----------|---------|
| `AWS_PROFILE`, `AWS_REGION` | Default profile/region |
| `AWS_CA_BUNDLE` | Custom CA (corporate TLS inspection) |
| `HTTPS_PROXY`, `NO_PROXY` | Proxy; add `.amazonaws.com` to `NO_PROXY` when using VPC endpoints |
| `AWS_MAX_ATTEMPTS`, `AWS_RETRY_MODE` | SDK retry behaviour |
| `AWS_PAGER=""` | Disable CLI pager |

---

## Further reading

- AWS CLI v2 reference: https://awscli.amazonaws.com/v2/documentation/api/latest/index.html
- Boto3 documentation: https://boto3.amazonaws.com/v1/documentation/api/latest/index.html
- JMESPath tutorial: https://jmespath.org/tutorial.html
- CDK CLI reference: https://docs.aws.amazon.com/cdk/v2/guide/cli.html
