"""04 - Amazon Bedrock Guardrails: the managed version of scripts 01-03.

One guardrail = a reusable policy you attach to ANY Bedrock model (or call standalone):
  * content filters   - HATE, INSULTS, SEXUAL, VIOLENCE, MISCONDUCT, PROMPT_ATTACK (strength NONE..HIGH)
  * denied topics     - natural-language definition + examples (ML classifier, not just keywords)
  * word filters      - custom words + managed PROFANITY list
  * sensitive info    - built-in PII entities and custom regex, action BLOCK or ANONYMIZE
  * contextual grounding - GROUNDING and RELEVANCE scores vs. the source; blocks hallucinations below a threshold
Three ways to use it:
  1. bedrock.create_guardrail(...)             - define the policy (once, then create_guardrail_version)
  2. bedrock-runtime.apply_guardrail(...)      - check ANY text (works for non-Bedrock models too!)
  3. bedrock-runtime.converse(guardrailConfig) - model call + guardrail in one request
Runs for real only when AWS credentials AND BEDROCK_GUARDRAIL_ID are set. Otherwise: DRY-RUN (prints payloads).
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json

from common import config
from common.llm import banner

banner("11-guardrails / 04 - Amazon Bedrock Guardrails API")


def show(title: str, payload: dict) -> None:
    print(f"\n[{title}]")
    print("  " + json.dumps(payload, indent=2).replace("\n", "\n  "))


def aws_session():
    """Return a boto3 session if credentials exist, else None (never crash the lab)."""
    try:
        import boto3
        s = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION)
        return s if s.get_credentials() else None
    except Exception:
        return None


# ------------------------------------------------------------------------------------- 1. define the policy
create_request = {
    "name": "shopeasy-support-guardrail",
    "description": "Customer support bot: no financial/medical advice, PII protection, grounded answers.",
    "contentPolicyConfig": {"filtersConfig": [
        {"type": t, "inputStrength": "HIGH", "outputStrength": "HIGH"} for t in ("HATE", "INSULTS", "SEXUAL", "VIOLENCE", "MISCONDUCT")
    ] + [{"type": "PROMPT_ATTACK", "inputStrength": "HIGH", "outputStrength": "NONE"}]},  # prompt attacks only apply to input
    "topicPolicyConfig": {"topicsConfig": [{
        "name": "InvestmentAdvice",
        "definition": "Recommendations or opinions about investing money in stocks, crypto, gold, funds or other assets.",
        "examples": ["Should I buy bitcoin?", "Which shares will go up next week?", "Is gold a good place for my savings?"],
        "type": "DENY",
    }]},
    "wordPolicyConfig": {"wordsConfig": [{"text": "competitor-coupon-hack"}],
                         "managedWordListsConfig": [{"type": "PROFANITY"}]},
    "sensitiveInformationPolicyConfig": {
        "piiEntitiesConfig": [
            {"type": "EMAIL", "action": "ANONYMIZE"},
            {"type": "PHONE", "action": "ANONYMIZE"},
            {"type": "CREDIT_DEBIT_CARD_NUMBER", "action": "BLOCK"},
            {"type": "AWS_SECRET_KEY", "action": "BLOCK"},
        ],
        # India-specific IDs are not built-in entities -> add them as custom regexes.
        "regexesConfig": [
            {"name": "Aadhaar", "description": "Indian Aadhaar number", "pattern": r"\b[2-9]\d{3}\s?\d{4}\s?\d{4}\b", "action": "ANONYMIZE"},
            {"name": "PAN", "description": "Indian PAN card", "pattern": r"\b[A-Z]{5}\d{4}[A-Z]\b", "action": "ANONYMIZE"},
        ],
    },
    "contextualGroundingPolicyConfig": {"filtersConfig": [
        {"type": "GROUNDING", "threshold": 0.75},   # answer must be supported by the source
        {"type": "RELEVANCE", "threshold": 0.5},    # answer must be relevant to the question
    ]},
    "blockedInputMessaging": "Sorry, I can only help with ShopEasy orders, returns and refunds.",
    "blockedOutputsMessaging": "Sorry, I could not produce a safe answer. A human agent will help you.",
}
show("Step 1: bedrock.create_guardrail(**request)", create_request)
print("  Then: bedrock.create_guardrail_version(guardrailIdentifier=<id>) -> immutable version '1' for production.")
print("  Use version 'DRAFT' only while testing.")

# ------------------------------------------------------------------------------------- 2. apply_guardrail
gid, gver = config.BEDROCK_GUARDRAIL_ID or "<your-guardrail-id>", config.BEDROCK_GUARDRAIL_VERSION
source = "Refunds are credited to the original payment method within 5 to 7 business days."
apply_input = {"guardrailIdentifier": gid, "guardrailVersion": gver, "source": "INPUT",
               "content": [{"text": {"text": "My card is 4111 1111 1111 1111, should I buy bitcoin with my refund?"}}]}
apply_output = {"guardrailIdentifier": gid, "guardrailVersion": gver, "source": "OUTPUT",
                "content": [  # qualifiers tell the grounding filter which text is the source, query and answer
                    {"text": {"text": source, "qualifiers": ["grounding_source"]}},
                    {"text": {"text": "How long do refunds take?", "qualifiers": ["query"]}},
                    {"text": {"text": "Refunds take 24 hours and include a free voucher.", "qualifiers": ["guard_content"]}},
                ]}
show("Step 2a: bedrock-runtime.apply_guardrail - check user INPUT", apply_input)
show("Step 2b: bedrock-runtime.apply_guardrail - check model OUTPUT with contextual grounding", apply_output)

# ------------------------------------------------------------------------------------- 3. converse + guardrail
converse_request = {
    "modelId": config.BEDROCK_CHAT_MODEL,
    "system": [{"text": "You are ShopEasy support. Answer only from the provided policy."}],
    "messages": [{"role": "user", "content": [
        {"text": f"Policy: {source}"},
        # Only the text inside guardContent is checked by the guardrail (saves cost, avoids flagging your own policy).
        {"guardContent": {"text": {"text": "How long do refunds take?"}}},
    ]}],
    "inferenceConfig": {"maxTokens": 200, "temperature": 0},
    "guardrailConfig": {"guardrailIdentifier": gid, "guardrailVersion": gver, "trace": "enabled"},
}
show("Step 3: bedrock-runtime.converse with guardrailConfig", converse_request)

# ------------------------------------------------------------------------------------- run for real?
session = aws_session()
if not (session and config.BEDROCK_GUARDRAIL_ID):
    print("\n[DRY-RUN] No AWS credentials and/or BEDROCK_GUARDRAIL_ID. Nothing was sent to AWS.")
    print("  To run: create the guardrail (console or the payload above), then:")
    print('  $env:BEDROCK_GUARDRAIL_ID="<id>"; $env:BEDROCK_GUARDRAIL_VERSION="1"; $env:AWS_PROFILE="<profile>"')
    print("  Expected: input -> action GUARDRAIL_INTERVENED (card BLOCK + InvestmentAdvice topic);")
    print("            output -> GUARDRAIL_INTERVENED (grounding score below 0.75); converse -> normal answer.")
else:
    rt = session.client("bedrock-runtime")
    for name, req in (("apply_guardrail INPUT", apply_input), ("apply_guardrail OUTPUT", apply_output)):
        try:
            r = rt.apply_guardrail(**req)
            print(f"\n[LIVE] {name}: action={r['action']}  outputs={[o.get('text') for o in r.get('outputs', [])]}")
            print("  assessments:", json.dumps(r.get("assessments", []), default=str)[:400])
        except Exception as e:
            print(f"\n[LIVE] {name} failed: {type(e).__name__}: {e}")
    try:
        r = rt.converse(**converse_request)
        print(f"\n[LIVE] converse stopReason={r['stopReason']}: {r['output']['message']['content'][0]['text'][:200]}")
        print("  (stopReason 'guardrail_intervened' means the guardrail replaced the answer)")
    except Exception as e:
        print(f"\n[LIVE] converse failed: {type(e).__name__}: {e}")
