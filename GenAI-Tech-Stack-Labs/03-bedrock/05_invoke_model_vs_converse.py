"""05 - InvokeModel (native, per-model body) vs Converse (one unified shape).

What you learn:
  * InvokeModel sends a model-SPECIFIC JSON body: Claude and Nova look different
  * the responses are also different, so your parsing code changes per model
  * Converse uses ONE shape for all models -> easy model switching
  * when you still need InvokeModel (embeddings, image models, newest features)

Dry-run safe: without AWS credentials it only prints the payloads.

Run:  python 03-bedrock\05_invoke_model_vs_converse.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json

import boto3
from botocore.exceptions import ClientError

from common import config
from common.llm import banner

banner("03.05 - InvokeModel vs Converse")

SYSTEM = "You are a concise assistant."
QUESTION = "Give one benefit of serverless inference."
CLAUDE_ID = "us.anthropic.claude-3-5-haiku-20241022-v1:0"
NOVA_ID = "us.amazon.nova-lite-v1:0"


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


def get_session():
    try:
        session = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION)
        creds = session.get_credentials()
        return session if creds and creds.get_frozen_credentials().access_key else None
    except Exception:  # missing profile, expired SSO token, etc.
        return None


# ---------------------------------------------------------------- native bodies
# Anthropic Claude "Messages API" body. Note snake_case, required
# anthropic_version, system as a plain string, content blocks with "type".
claude_body = {
    "anthropic_version": "bedrock-2023-05-31",
    "max_tokens": 200,
    "temperature": 0.2,
    "system": SYSTEM,
    "messages": [{"role": "user", "content": [{"type": "text", "text": QUESTION}]}],
}

# Amazon Nova body. Note camelCase, schemaVersion, system as a LIST,
# content blocks WITHOUT "type", parameters inside inferenceConfig.
nova_body = {
    "schemaVersion": "messages-v1",
    "system": [{"text": SYSTEM}],
    "messages": [{"role": "user", "content": [{"text": QUESTION}]}],
    "inferenceConfig": {"maxTokens": 200, "temperature": 0.2},
}

# Converse: ONE shape for both. Only modelId changes.
converse_request = {
    "modelId": "<CLAUDE_ID or NOVA_ID>",
    "system": [{"text": SYSTEM}],
    "messages": [{"role": "user", "content": [{"text": QUESTION}]}],
    "inferenceConfig": {"maxTokens": 200, "temperature": 0.2},
}

section("STEP 1: InvokeModel body for Anthropic Claude")
print(f"client.invoke_model(modelId={CLAUDE_ID!r}, body=json.dumps(body),")
print("                    contentType='application/json', accept='application/json')")
print(json.dumps(claude_body, indent=2))
print("Response body -> body['content'][0]['text'], body['usage']['input_tokens'], body['stop_reason']")

section("STEP 2: InvokeModel body for Amazon Nova")
print(f"client.invoke_model(modelId={NOVA_ID!r}, body=json.dumps(body))")
print(json.dumps(nova_body, indent=2))
print("Response body -> body['output']['message']['content'][0]['text'], body['usage']['inputTokens']")

section("STEP 3: Converse request (same for both models)")
print(json.dumps(converse_request, indent=2))
print("Response -> resp['output']['message']['content'][0]['text'], resp['usage']['inputTokens']")

section("STEP 4: Comparison")
rows = [
    ("Request shape", "different per model", "one shape for all"),
    ("Switch model", "rewrite body + parser", "change modelId"),
    ("Tool use", "model-specific format", "unified toolConfig"),
    ("Embeddings / images", "YES (needed)", "no (chat models only)"),
    ("Newest model features", "available first", "via additionalModelRequestFields"),
    ("Streaming", "invoke_model_with_response_stream", "converse_stream"),
]
print(f"  {'':24s}{'InvokeModel':36s}Converse")
for name, a, b in rows:
    print(f"  {name:24s}{a:36s}{b}")

# ---------------------------------------------------------------- real call
session = get_session()
if session is None:
    section("DRY-RUN: no AWS credentials - payloads above are what would be sent")
    sys.exit(0)

section("STEP 5: REAL InvokeModel call")
runtime = session.client("bedrock-runtime")
model_id = config.BEDROCK_CHAT_MODEL
is_claude = "anthropic" in model_id
try:
    resp = runtime.invoke_model(modelId=model_id, body=json.dumps(claude_body if is_claude else nova_body),
                                contentType="application/json", accept="application/json")
    body = json.loads(resp["body"].read())
    text = body["content"][0]["text"] if is_claude else body["output"]["message"]["content"][0]["text"]
    print(f"model : {model_id}\ntext  : {text}\nusage : {body.get('usage')}")
except ClientError as err:
    print(f"Bedrock error {err.response['Error']['Code']}: {err.response['Error']['Message']}")
