"""04 - Error handling, retries with backoff + jitter, and a fallback model chain.

What you learn:
  * which Bedrock errors are RETRYABLE (throttling, 5xx) and which are NOT
    (validation, access denied, model not found)
  * botocore's built-in retries: Config(retries={"mode": "adaptive"})
  * exponential backoff with full jitter (why random waits matter)
  * fallback chain: if model A fails, try model B, then C

Fully offline: a SIMULATED flaky client raises real botocore ClientError objects.

Run:  python 03-bedrock\04_error_handling_retries.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import random
import time

from botocore.config import Config
from botocore.exceptions import ClientError

from common.llm import banner

banner("03.04 - Error handling, retries and fallbacks")
random.seed(7)  # repeatable demo output


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


RETRYABLE = {"ThrottlingException", "ServiceUnavailableException", "InternalServerException",
             "ModelNotReadyException", "ModelTimeoutException", "ServiceQuotaExceededException"}
NOT_RETRYABLE = {"ValidationException", "AccessDeniedException", "ResourceNotFoundException",
                 "ModelErrorException"}

# ---------------------------------------------------------------- Step 1
section("STEP 1: botocore retry config (use this on every real client)")
# 'standard' = exponential backoff with jitter for throttling/5xx.
# 'adaptive' = standard + a client-side rate limiter that slows down when
#              throttled (good for batch jobs that hit quotas).
boto_cfg = Config(retries={"max_attempts": 5, "mode": "adaptive"}, connect_timeout=5, read_timeout=120)
print("Config(retries=%s, connect_timeout=%s, read_timeout=%s)"
      % (boto_cfg.retries, boto_cfg.connect_timeout, boto_cfg.read_timeout))
print("usage: boto3.client('bedrock-runtime', config=boto_cfg)")
print("Long answers can take > 60s: raise read_timeout, or use streaming.")


# ---------------------------------------------------------------- simulated client
def make_error(code: str) -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": f"simulated {code}"},
                        "ResponseMetadata": {"HTTPStatusCode": 400}}, "Converse")


class FlakyBedrockClient:
    """Pretends to be bedrock-runtime. 'script' maps modelId -> list of
    outcomes, one per call: an error code string, or 'ok'."""

    def __init__(self, script: dict[str, list[str]]):
        self.script = {k: list(v) for k, v in script.items()}

    def converse(self, modelId: str, **_):
        outcome = self.script[modelId].pop(0) if self.script[modelId] else "ok"
        if outcome != "ok":
            raise make_error(outcome)
        return {"output": {"message": {"content": [{"text": f"Answer from {modelId}"}]}},
                "stopReason": "end_turn", "usage": {"inputTokens": 20, "outputTokens": 5}}


# ---------------------------------------------------------------- Step 2
section("STEP 2: Backoff with full jitter - how long do we wait?")
BASE, CAP = 0.05, 2.0  # seconds (tiny for the demo; real: base 0.5-1s, cap 20-30s)
for attempt in range(5):
    ceiling = min(CAP, BASE * 2 ** attempt)
    print(f"  attempt {attempt + 1}: wait random(0, {ceiling:.2f}s)")
print("  Why random? If 1,000 clients are throttled together and all wait exactly")
print("  1s, they all retry together and get throttled AGAIN ('thundering herd').")


def call_with_retries(client, model_id: str, max_attempts: int = 4, **request):
    for attempt in range(1, max_attempts + 1):
        try:
            return client.converse(modelId=model_id, **request)
        except ClientError as err:
            code = err.response["Error"]["Code"]
            if code in NOT_RETRYABLE:
                print(f"    {model_id}: {code} -> NOT retryable, give up on this model")
                raise
            if attempt == max_attempts:
                print(f"    {model_id}: {code} -> out of retries")
                raise
            wait = random.uniform(0, min(CAP, BASE * 2 ** (attempt - 1)))
            print(f"    {model_id}: {code} (attempt {attempt}) -> retry in {wait:.3f}s")
            time.sleep(wait)


# ---------------------------------------------------------------- Step 3
section("STEP 3: Retry a throttled call until it succeeds")
client = FlakyBedrockClient({"us.amazon.nova-lite-v1:0": ["ThrottlingException", "ThrottlingException", "ok"]})
resp = call_with_retries(client, "us.amazon.nova-lite-v1:0", messages=[])
print("  result:", resp["output"]["message"]["content"][0]["text"])

# ---------------------------------------------------------------- Step 4
section("STEP 4: Fallback model chain")
CHAIN = [
    "us.anthropic.claude-3-7-sonnet-20250219-v1:0",  # best quality - but no model access in this account
    "us.amazon.nova-pro-v1:0",                       # throttled for the whole period
    "us.amazon.nova-lite-v1:0",                      # cheaper fallback - works
]
client = FlakyBedrockClient({
    CHAIN[0]: ["AccessDeniedException"],
    CHAIN[1]: ["ThrottlingException"] * 10,
    CHAIN[2]: ["ServiceUnavailableException", "ok"],
})


def converse_with_fallback(client, chain: list[str], **request):
    for model_id in chain:
        print(f"  trying {model_id}")
        try:
            resp = call_with_retries(client, model_id, **request)
            return model_id, resp
        except ClientError:
            continue  # try the next model in the chain
    raise RuntimeError("All models failed - return a friendly error to the user")


used_model, resp = converse_with_fallback(client, CHAIN, messages=[])
print(f"\n  SUCCESS with {used_model}: {resp['output']['message']['content'][0]['text']}")

section("STEP 5: Checklist")
print("  * ValidationException   -> fix the request (bad params, too many tokens). Never retry.")
print("  * AccessDeniedException -> IAM policy or model access not enabled. Never retry.")
print("  * ThrottlingException   -> retry with backoff; request a quota increase; use")
print("                             cross-region inference profiles to spread load.")
print("  * Log modelId + error code + RequestId; alarm on error rate in CloudWatch.")
print("  * Fallback models may answer differently - test them with the same evals.")
