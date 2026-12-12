"""05 - Amazon Bedrock model customization: fine-tuning and distillation jobs (boto3).

Steps on AWS:
  1. Upload train.jsonl / validation.jsonl (from 02) to S3.
  2. Create an IAM service role that Bedrock can assume, with read access to the data and write access to output.
  3. bedrock.create_model_customization_job(...)  -> FINE_TUNING or DISTILLATION
  4. Poll bedrock.get_model_customization_job(...) until Completed; read training/validation loss metrics in S3.
  5. Deploy the custom model: on-demand custom model deployment (supported models, e.g. Amazon Nova) or
     Provisioned Throughput, then call it with the normal Converse API using the deployment/provisioned ARN.
Runs for real only with AWS credentials AND env vars FT_ROLE_ARN + FT_S3_BUCKET. Otherwise DRY-RUN.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import os
import time

from common import config
from common.llm import banner

banner("13-finetuning / 05 - Bedrock fine-tuning and distillation jobs")

REGION, ACCOUNT = config.AWS_REGION, os.getenv("AWS_ACCOUNT_ID", "123456789012")
BUCKET = os.getenv("FT_S3_BUCKET", "my-genai-finetune-bucket")
ROLE_ARN = os.getenv("FT_ROLE_ARN", f"arn:aws:iam::{ACCOUNT}:role/BedrockCustomizationRole")
STAMP = time.strftime("%Y%m%d-%H%M")


def show(title: str, payload: dict) -> None:
    print(f"\n[{title}]")
    print("  " + json.dumps(payload, indent=2).replace("\n", "\n  "))


# ------------------------------------------------------------------------------------- IAM
trust_policy = {  # who may assume the role: only Bedrock, only from our account, only for customization jobs
    "Version": "2012-10-17",
    "Statement": [{
        "Effect": "Allow",
        "Principal": {"Service": "bedrock.amazonaws.com"},
        "Action": "sts:AssumeRole",
        "Condition": {"StringEquals": {"aws:SourceAccount": ACCOUNT},
                      "ArnEquals": {"aws:SourceArn": f"arn:aws:bedrock:{REGION}:{ACCOUNT}:model-customization-job/*"}},
    }],
}
permissions_policy = {  # least privilege: read training data, write results, nothing else
    "Version": "2012-10-17",
    "Statement": [
        {"Effect": "Allow", "Action": ["s3:GetObject", "s3:ListBucket"],
         "Resource": [f"arn:aws:s3:::{BUCKET}", f"arn:aws:s3:::{BUCKET}/finetune/*"]},
        {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
         "Resource": [f"arn:aws:s3:::{BUCKET}", f"arn:aws:s3:::{BUCKET}/finetune-output/*"]},
    ],
}
show("Step 1a: IAM role trust policy", trust_policy)
show("Step 1b: IAM role permissions policy", permissions_policy)

# ------------------------------------------------------------------------------------- fine-tuning job
finetune_request = {
    "jobName": f"shopeasy-support-ft-{STAMP}",
    "customModelName": f"shopeasy-support-nova-micro-{STAMP}",
    "roleArn": ROLE_ARN,
    "baseModelIdentifier": "amazon.nova-micro-v1:0:128k",  # fine-tunable variant; list with list_foundation_models(byCustomizationType="FINE_TUNING")
    "customizationType": "FINE_TUNING",
    "trainingDataConfig": {"s3Uri": f"s3://{BUCKET}/finetune/train.jsonl"},
    "validationDataConfig": {"validators": [{"s3Uri": f"s3://{BUCKET}/finetune/validation.jsonl"}]},
    "outputDataConfig": {"s3Uri": f"s3://{BUCKET}/finetune-output/"},
    # Hyperparameters are STRINGS and model-specific. Start with defaults; change one thing at a time.
    "hyperParameters": {"epochCount": "2", "batchSize": "1", "learningRate": "0.00001", "learningRateWarmupSteps": "10"},
    "jobTags": [{"key": "project", "value": "shopeasy-support"}],
}
show("Step 2: bedrock.create_model_customization_job - FINE_TUNING", finetune_request)

# ------------------------------------------------------------------------------------- distillation job
distill_request = {
    "jobName": f"shopeasy-support-distill-{STAMP}",
    "customModelName": f"shopeasy-support-distilled-lite-{STAMP}",
    "roleArn": ROLE_ARN,
    "baseModelIdentifier": "amazon.nova-lite-v1:0:300k",   # the small STUDENT model
    "customizationType": "DISTILLATION",
    # Distillation needs only PROMPTS: the teacher writes the answers (or reuse invocation logs, below).
    "trainingDataConfig": {"s3Uri": f"s3://{BUCKET}/finetune/distill_prompts.jsonl"},
    # Alternative: "trainingDataConfig": {"invocationLogsConfig": {"usePromptResponse": True,
    #     "invocationLogSource": {"s3Uri": "s3://<invocation-log-bucket>/..."}}}
    "outputDataConfig": {"s3Uri": f"s3://{BUCKET}/finetune-output/"},
    "customizationConfig": {"distillationConfig": {"teacherModelConfig": {
        "teacherModelIdentifier": f"arn:aws:bedrock:{REGION}::foundation-model/amazon.nova-pro-v1:0",
        "maxResponseLengthForInference": 1000,
    }}},
}
show("Step 3: bedrock.create_model_customization_job - DISTILLATION (teacher Nova Pro -> student Nova Lite)", distill_request)

# Distillation input = prompts only (same conversation schema, but no assistant turn - the teacher answers).
out_dir = Path(__file__).resolve().parent / "output"
out_dir.mkdir(exist_ok=True)
raw = [json.loads(line) for line in open(out_dir.parent / "data" / "raw_support_tickets.jsonl", encoding="utf-8")]
with open(out_dir / "distill_prompts.jsonl", "w", encoding="utf-8") as f:
    for t in raw:
        if len(t["customer_message"]) < 500:
            f.write(json.dumps({"schemaVersion": "bedrock-conversation-2024",
                                "system": [{"text": "You are ShopEasy's friendly support agent."}],
                                "messages": [{"role": "user", "content": [{"text": t["customer_message"]}]}]}) + "\n")
print(f"  Wrote prompts-only distillation file: 13-finetuning\\output\\distill_prompts.jsonl "
      f"({sum(1 for _ in open(out_dir / 'distill_prompts.jsonl', encoding='utf-8'))} prompts; PII-scrub them like in 02!)")

# ------------------------------------------------------------------------------------- run or dry-run
POLL_CODE = """
  while True:
      job = bedrock.get_model_customization_job(jobIdentifier=job_arn)
      print(job["status"])                       # InProgress -> Completed | Failed | Stopped
      if job["status"] in ("Completed", "Failed", "Stopped"):
          break
      time.sleep(300)                            # jobs take ~1-several hours; poll every 5 min (or use EventBridge)
  model_arn = job["outputModelArn"]              # metrics: s3://<bucket>/finetune-output/model-customization-job-<id>/
  # Option A - on-demand (pay per token, supported models such as Nova):
  bedrock.create_custom_model_deployment(modelDeploymentName="shopeasy-support", modelArn=model_arn)
  # Option B - Provisioned Throughput (reserved capacity, billed per hour, no commitment = hourly):
  bedrock.create_provisioned_model_throughput(provisionedModelName="shopeasy-support-pt", modelId=model_arn, modelUnits=1)
  # Then call it like any model:
  runtime.converse(modelId=<deployment-or-provisioned-arn>, messages=[...])"""

session = None
try:
    import boto3
    s = boto3.Session(profile_name=config.AWS_PROFILE, region_name=REGION)
    session = s if s.get_credentials() and os.getenv("FT_ROLE_ARN") and os.getenv("FT_S3_BUCKET") else None
except Exception:
    session = None

if session is None:
    print("\n[DRY-RUN] Need AWS credentials + FT_ROLE_ARN + FT_S3_BUCKET to submit. Nothing was sent to AWS.")
    print('  $env:FT_ROLE_ARN="arn:aws:iam::<acct>:role/<role>"; $env:FT_S3_BUCKET="<bucket>"; $env:AWS_PROFILE="<profile>"')
else:
    bedrock = session.client("bedrock")
    try:
        job_arn = bedrock.create_model_customization_job(**finetune_request)["jobArn"]
        print(f"\n[LIVE] Fine-tuning job created: {job_arn}")
        print(f"  status now: {bedrock.get_model_customization_job(jobIdentifier=job_arn)['status']}")
    except Exception as e:
        print(f"\n[LIVE] create_model_customization_job failed: {type(e).__name__}: {e}")

print("\n[Step 4] Poll the job, then deploy the custom model:" + POLL_CODE)

print("\n[Alternative] Amazon SageMaker AI (JumpStart) - when you need an open model (Llama, Mistral, Qwen...),")
print("  full control of LoRA/QLoRA settings, or your own training script:")
print("    from sagemaker.jumpstart.estimator import JumpStartEstimator")
print('    est = JumpStartEstimator(model_id="meta-textgeneration-llama-3-1-8b-instruct", environment={"accept_eula": "true"})')
print('    est.set_hyperparameters(instruction_tuned="True", epoch="2", lora_r="8")')
print('    est.fit({"training": "s3://<bucket>/finetune/"}); predictor = est.deploy()')
print("  Trade-off: more control and model choice, but you manage instances, scaling and cost (vs. Bedrock managed).")
