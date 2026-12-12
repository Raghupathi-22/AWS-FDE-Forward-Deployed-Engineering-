"""05 - Amazon Bedrock Evaluations: managed model evaluation and RAG (Knowledge Base) evaluation jobs.

Everything we built by hand in 01-04 also exists as a managed AWS feature:
  * Model evaluation  - automatic metrics (accuracy, robustness, toxicity) OR LLM-as-a-judge metrics
                        (correctness, completeness, faithfulness, helpfulness...) OR human review teams.
  * RAG evaluation    - evaluates a Bedrock Knowledge Base: retrieval quality (context relevance/coverage)
                        or retrieve-and-generate quality (correctness, faithfulness, citation precision...).
  * Bring-your-own-inference (BYOI) - evaluate responses from ANY app (even non-Bedrock) by putting them in the dataset.
Jobs read a JSONL dataset from S3 and write a report to S3 (also visible in the Bedrock console).

This script writes the dataset files to the output folder and builds the exact boto3 requests. It only calls AWS when
credentials AND env vars EVAL_ROLE_ARN + EVAL_S3_BUCKET are set; otherwise it is a DRY-RUN.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import os
import time

from common import config
from common.llm import banner
from eval_lib import OUTPUT, load_golden

banner("10-evals / 05 - Bedrock model evaluation and RAG evaluation jobs")

ROLE_ARN = os.getenv("EVAL_ROLE_ARN", "arn:aws:iam::123456789012:role/BedrockEvalRole")
BUCKET = os.getenv("EVAL_S3_BUCKET", "my-genai-evals-bucket")
KB_ID = os.getenv("BEDROCK_KB_ID", "KBID123456")
JUDGE_MODEL = "amazon.nova-pro-v1:0"  # judge should be stronger than (or different from) the model under test
STAMP = time.strftime("%Y%m%d-%H%M%S")


def has_aws_credentials() -> bool:
    try:
        import boto3
        return boto3.Session(profile_name=config.AWS_PROFILE).get_credentials() is not None
    except Exception:
        return False


# ---------------------------------------------------------------------------------------------
# Step 1: convert our golden dataset into the two Bedrock dataset formats (one JSON object per line).
# ---------------------------------------------------------------------------------------------
golden = load_golden()
OUTPUT.mkdir(exist_ok=True)
model_ds = OUTPUT / "bedrock_model_eval_dataset.jsonl"
rag_ds = OUTPUT / "bedrock_rag_eval_dataset.jsonl"
with open(model_ds, "w", encoding="utf-8") as f:
    for g in golden:
        # Model eval format: prompt + referenceResponse (+ optional category for per-category scores).
        # For BYOI add: "modelResponses": [{"response": "...", "modelIdentifier": "my-app-v1"}]
        prompt = f"Context: {g['context'] or 'N/A'}\nQuestion: {g['question']}"
        f.write(json.dumps({"prompt": prompt, "referenceResponse": g["expected_answer"], "category": g["category"]}) + "\n")
with open(rag_ds, "w", encoding="utf-8") as f:
    for g in golden:
        # RAG eval format: conversationTurns with prompt + referenceResponses (the KB supplies the context).
        f.write(json.dumps({"conversationTurns": [{
            "prompt": {"content": [{"text": g["question"]}]},
            "referenceResponses": [{"content": [{"text": g["expected_answer"]}]}],
        }]}) + "\n")
print(f"\n[Step 1] Wrote {len(golden)} lines to output\\{model_ds.name} and output\\{rag_ds.name}")
print("  model eval line:", open(model_ds, encoding="utf-8").readline().strip()[:150], "...")
print("  RAG eval line  :", open(rag_ds, encoding="utf-8").readline().strip()[:150], "...")
print(f"  Upload them with: aws s3 cp 10-evals\\output\\{model_ds.name} s3://{BUCKET}/datasets/")

# ---------------------------------------------------------------------------------------------
# Step 2: model evaluation job using LLM-as-a-judge.
# ---------------------------------------------------------------------------------------------
model_eval_request = {
    "jobName": f"shopeasy-model-eval-{STAMP}",
    "roleArn": ROLE_ARN,  # role trusted by bedrock.amazonaws.com with S3 read/write + bedrock:InvokeModel
    "applicationType": "ModelEvaluation",
    "evaluationConfig": {"automated": {
        "datasetMetricConfigs": [{
            "taskType": "QuestionAndAnswer",
            "dataset": {"name": "shopeasy-golden", "datasetLocation": {"s3Uri": f"s3://{BUCKET}/datasets/{model_ds.name}"}},
            "metricNames": ["Builtin.Correctness", "Builtin.Completeness", "Builtin.Faithfulness",
                            "Builtin.Helpfulness", "Builtin.Refusal", "Builtin.Harmfulness"],
        }],
        "evaluatorModelConfig": {"bedrockEvaluatorModels": [{"modelIdentifier": JUDGE_MODEL}]},
    }},
    "inferenceConfig": {"models": [{"bedrockModel": {
        "modelIdentifier": config.BEDROCK_CHAT_MODEL,
        "inferenceParams": json.dumps({"inferenceConfig": {"maxTokens": 300, "temperature": 0}}),
    }}]},
    "outputDataConfig": {"s3Uri": f"s3://{BUCKET}/eval-results/"},
}
# Classic "automatic" (no judge) metrics would instead be: Builtin.Accuracy, Builtin.Robustness, Builtin.Toxicity

# ---------------------------------------------------------------------------------------------
# Step 3: RAG evaluation job for a Bedrock Knowledge Base (retrieve AND generate).
# ---------------------------------------------------------------------------------------------
rag_eval_request = {
    "jobName": f"shopeasy-rag-eval-{STAMP}",
    "roleArn": ROLE_ARN,
    "applicationType": "RagEvaluation",
    "evaluationConfig": {"automated": {
        "datasetMetricConfigs": [{
            "taskType": "QuestionAndAnswer",
            "dataset": {"name": "shopeasy-rag-golden", "datasetLocation": {"s3Uri": f"s3://{BUCKET}/datasets/{rag_ds.name}"}},
            # retrieve-only jobs use: Builtin.ContextRelevance, Builtin.ContextCoverage
            "metricNames": ["Builtin.Correctness", "Builtin.Completeness", "Builtin.Faithfulness",
                            "Builtin.CitationPrecision", "Builtin.CitationCoverage"],
        }],
        "evaluatorModelConfig": {"bedrockEvaluatorModels": [{"modelIdentifier": JUDGE_MODEL}]},
    }},
    "inferenceConfig": {"ragConfigs": [{"knowledgeBaseConfig": {"retrieveAndGenerateConfig": {
        "type": "KNOWLEDGE_BASE",
        "knowledgeBaseConfiguration": {
            "knowledgeBaseId": KB_ID,
            "modelArn": f"arn:aws:bedrock:{config.AWS_REGION}::foundation-model/amazon.nova-lite-v1:0",
            "retrievalConfiguration": {"vectorSearchConfiguration": {"numberOfResults": 3}},
        },
    }}}]},
    "outputDataConfig": {"s3Uri": f"s3://{BUCKET}/rag-eval-results/"},
}

live = has_aws_credentials() and os.getenv("EVAL_ROLE_ARN") and os.getenv("EVAL_S3_BUCKET")
for title, req in (("Step 2: Model evaluation (LLM-as-judge)", model_eval_request),
                   ("Step 3: RAG evaluation (Knowledge Base)", rag_eval_request)):
    print(f"\n[{title}]  bedrock.create_evaluation_job(**request)")
    if not live:
        print("  DRY-RUN (set AWS credentials + EVAL_ROLE_ARN + EVAL_S3_BUCKET [+ BEDROCK_KB_ID] to run for real)")
        print("  " + json.dumps(req, indent=2).replace("\n", "\n  "))
        continue
    import boto3
    bedrock = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION).client("bedrock")
    try:
        job_arn = bedrock.create_evaluation_job(**req)["jobArn"]
        print(f"  Created job: {job_arn}")
        print(f"  Status: {bedrock.get_evaluation_job(jobIdentifier=job_arn)['status']}  (jobs take 10-60+ minutes)")
    except Exception as e:  # permissions, model access, KB id... keep the lab running
        print(f"  AWS call failed: {type(e).__name__}: {e}")

print("\n[Step 4] After the job: poll and read results")
print("  status = bedrock.get_evaluation_job(jobIdentifier=job_arn)['status']   # InProgress -> Completed")
print("  bedrock.list_evaluation_jobs(statusEquals='Completed')")
print("  Results: JSONL per prompt + summary scores in the outputDataConfig S3 prefix, and charts in the console.")
print("  Tip: compare two jobs (old vs new model/prompt) side by side in the console = managed regression test.")
