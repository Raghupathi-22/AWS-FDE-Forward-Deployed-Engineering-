"""01 - Raw boto3 Bedrock Converse API: full request / response anatomy.

What you learn:
  * the exact JSON shape of a Converse request (modelId, messages, system,
    inferenceConfig) - the SAME shape works for Nova, Claude, Llama, Mistral...
  * every field of the response (output.message, stopReason, usage, metrics)
  * listing foundation models with the 'bedrock' control-plane client

No AWS credentials? The script runs in DRY-RUN mode: it prints the request
it WOULD send and an example response, then exits 0.

Run:  python 03-bedrock\01_converse_api.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from common import config
from common.llm import banner

banner("03.01 - Bedrock Converse API (raw boto3)")


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


def get_session():
    """Return a boto3 Session if AWS credentials are available, else None."""
    try:
        session = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION)
        creds = session.get_credentials()
        return session if creds and creds.get_frozen_credentials().access_key else None
    except Exception:  # missing profile, expired SSO token, etc.
        return None


# ---------------------------------------------------------------- Step 1
section("STEP 1: Build the Converse request")
request = {
    # A cross-region INFERENCE PROFILE id ("us." prefix) - Bedrock routes the
    # call to any US region with capacity. Plain model ids work for some models.
    "modelId": config.BEDROCK_CHAT_MODEL,
    # system is a LIST of content blocks (you can add cachePoint blocks later).
    "system": [{"text": "You are an AWS solutions architect. Answer in 2 sentences."}],
    # messages: alternate user / assistant, must START with user.
    # content is a LIST of blocks: text, image, document, toolUse, toolResult...
    "messages": [
        {"role": "user", "content": [{"text": "When should I use Amazon Bedrock instead of SageMaker?"}]}
    ],
    # inferenceConfig: common parameters with the SAME names for every model.
    "inferenceConfig": {"maxTokens": 300, "temperature": 0.2},
    # Model-specific extras go here (e.g. {"top_k": 50} for Claude).
    # "additionalModelRequestFields": {},
}
print("client = boto3.client('bedrock-runtime', region_name=%r)" % config.AWS_REGION)
print("client.converse(**request) with request =")
print(json.dumps(request, indent=2))

session = get_session()
if session is None:
    # ------------------------------------------------------------ DRY RUN
    section("DRY-RUN: no AWS credentials found - showing an EXAMPLE response shape")
    example_response = {
        "ResponseMetadata": {"RequestId": "1a2b3c4d-....", "HTTPStatusCode": 200},
        "output": {"message": {"role": "assistant", "content": [{"text": "Use Bedrock when ..."}]}},
        "stopReason": "end_turn",  # or max_tokens | stop_sequence | tool_use | guardrail_intervened
        "usage": {"inputTokens": 31, "outputTokens": 58, "totalTokens": 89},
        "metrics": {"latencyMs": 812},
    }
    print(json.dumps(example_response, indent=2))
    print("\nTo run for real:  aws sso login --profile <profile>")
    print('                  $env:AWS_PROFILE="<profile>"; $env:GENAI_BACKEND="bedrock"')
    sys.exit(0)

# ---------------------------------------------------------------- Step 2 (real)
section("STEP 2: Call Bedrock for real")
# Explicit timeouts + retries: production defaults you should always set.
boto_cfg = Config(retries={"max_attempts": 4, "mode": "adaptive"}, read_timeout=60, connect_timeout=5)
runtime = session.client("bedrock-runtime", config=boto_cfg)
try:
    resp = runtime.converse(**request)
except ClientError as err:
    code = err.response["Error"]["Code"]
    print(f"Bedrock error {code}: {err.response['Error']['Message']}")
    if code == "AccessDeniedException":
        print("Hint: enable model access in the Bedrock console and check IAM bedrock:InvokeModel.")
    sys.exit(0)

# ---------------------------------------------------------------- Step 3 (real)
section("STEP 3: Response anatomy")
message = resp["output"]["message"]
text = "".join(block.get("text", "") for block in message["content"])
print(f"RequestId  : {resp['ResponseMetadata']['RequestId']}  (give this to AWS Support)")
print(f"role       : {message['role']}")
print(f"text       : {text}")
print(f"stopReason : {resp['stopReason']}")
print(f"usage      : {resp['usage']}")
print(f"latencyMs  : {resp['metrics']['latencyMs']}")

# ---------------------------------------------------------------- Step 4 (real)
section("STEP 4: List text models with the 'bedrock' (control plane) client")
# bedrock         = control plane: list models, guardrails, custom models, provisioned throughput
# bedrock-runtime = data plane: converse / invoke_model (the actual inference)
try:
    control = session.client("bedrock", config=boto_cfg)
    models = control.list_foundation_models(byOutputModality="TEXT")["modelSummaries"]
    print(f"{len(models)} text models in {config.AWS_REGION}. First 10:")
    for m in models[:10]:
        print(f"  {m['modelId']:50s} {m['providerName']:10s} {','.join(m.get('inferenceTypesSupported', []))}")
except ClientError as err:
    print(f"Could not list models: {err.response['Error']['Code']} (needs bedrock:ListFoundationModels)")
