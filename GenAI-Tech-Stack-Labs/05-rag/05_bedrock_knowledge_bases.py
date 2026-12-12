"""05 - Amazon Bedrock Knowledge Bases (managed RAG)

Labs 01-04 built RAG by hand. Bedrock Knowledge Bases does the same steps
as a MANAGED service:
  S3 docs --(sync job: parse, chunk, embed)--> vector store (OpenSearch Serverless,
  Aurora pgvector, S3 Vectors...) --> Retrieve / RetrieveAndGenerate APIs.

Two runtime APIs (boto3 client "bedrock-agent-runtime"):
  retrieve               -> returns chunks + scores + source URIs (YOU call the LLM)
  retrieve_and_generate  -> retrieves AND generates an answer with citations

Needs: AWS credentials + env var BEDROCK_KB_ID. Otherwise this lab runs as a
DRY-RUN and prints the exact requests it would send.

Run:  python 05-rag\05_bedrock_knowledge_bases.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import os

from common import config
from common.llm import banner

banner("05-rag / 05 - Bedrock Knowledge Bases")

KB_ID = os.getenv("BEDROCK_KB_ID", "")
# RetrieveAndGenerate needs a model ARN. A foundation-model ARN works in most regions;
# for cross-region inference profiles use the inference-profile ARN instead.
MODEL_ARN = os.getenv(
    "BEDROCK_KB_MODEL_ARN",
    f"arn:aws:bedrock:{config.AWS_REGION}::foundation-model/amazon.nova-lite-v1:0",
)
QUESTION = "How many sick leave days do employees get, and can they be carried forward?"


def has_aws_credentials() -> bool:
    try:
        import boto3

        creds = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION).get_credentials()
        return creds is not None and creds.get_frozen_credentials().access_key is not None
    except Exception:
        return False


HAS_CREDS = has_aws_credentials()
DRY_RUN = not KB_ID or not HAS_CREDS
# Optional metadata filter. Keys come from <file>.metadata.json files next to your
# docs in S3. In dry-run we show an example; in real mode it is used only if you set it.
DEPARTMENT = os.getenv("BEDROCK_KB_DEPARTMENT", "hr" if DRY_RUN else "")

# ---------------------------------------------------------------------------
# Request 1: Retrieve. Use it when you want full control of the prompt/model
# (your own guardrails, prompt template, model choice, streaming...).
# ---------------------------------------------------------------------------
retrieve_request = {
    "knowledgeBaseId": KB_ID or "<YOUR_KB_ID>",
    "retrievalQuery": {"text": QUESTION},
    "retrievalConfiguration": {
        "vectorSearchConfiguration": {
            "numberOfResults": 5,
            # SEMANTIC = vectors only. HYBRID = vectors + keywords (OpenSearch / Aurora stores only).
            "overrideSearchType": os.getenv("BEDROCK_KB_SEARCH_TYPE", "SEMANTIC"),
        }
    },
}
if DEPARTMENT:
    retrieve_request["retrievalConfiguration"]["vectorSearchConfiguration"]["filter"] = {
        "equals": {"key": "department", "value": DEPARTMENT}}

# ---------------------------------------------------------------------------
# Request 2: RetrieveAndGenerate. One call = retrieval + prompt + answer + citations.
# $search_results$ is where Bedrock injects the retrieved chunks.
# ---------------------------------------------------------------------------
PROMPT_TEMPLATE = (
    "You are an HR policy assistant. Answer ONLY from the search results below. "
    "If the answer is not there, say you don't know.\n\n$search_results$\n\n$output_format_instructions$"
)
rag_request = {
    "input": {"text": QUESTION},
    "retrieveAndGenerateConfiguration": {
        "type": "KNOWLEDGE_BASE",
        "knowledgeBaseConfiguration": {
            "knowledgeBaseId": KB_ID or "<YOUR_KB_ID>",
            "modelArn": MODEL_ARN,
            "retrievalConfiguration": retrieve_request["retrievalConfiguration"],
            "generationConfiguration": {
                "promptTemplate": {"textPromptTemplate": PROMPT_TEMPLATE},
                "inferenceConfig": {"textInferenceConfig": {"temperature": 0.0, "maxTokens": 512}},
            },
        },
    },
    # For follow-up questions, pass "sessionId": <id from the previous response>.
}


def print_retrieve_results(resp: dict) -> None:
    for i, r in enumerate(resp.get("retrievalResults", []), start=1):
        uri = r.get("location", {}).get("s3Location", {}).get("uri", "?")
        print(f"   {i}. score={r.get('score', 0):.3f}  {uri}")
        print(f"      {r['content']['text'][:120]}...")


def print_rag_results(resp: dict) -> None:
    print(f"   ANSWER: {resp['output']['text']}")
    for c in resp.get("citations", []):
        for ref in c.get("retrievedReferences", []):
            print(f"   cited: {ref.get('location', {}).get('s3Location', {}).get('uri', '?')}")
    print(f"   sessionId (reuse for follow-ups): {resp.get('sessionId')}")


if DRY_RUN:
    missing = [n for n, ok in [("AWS credentials", HAS_CREDS), ("BEDROCK_KB_ID", bool(KB_ID))] if not ok]
    print(f"\nDRY-RUN mode (missing: {', '.join(missing)}). No AWS call is made.\n")
    print("[1] client = boto3.client('bedrock-agent-runtime')")
    print("    client.retrieve(**request) with request =")
    print(json.dumps(retrieve_request, indent=2))
    print("\n[2] client.retrieve_and_generate(**request) with request =")
    print(json.dumps(rag_request, indent=2))

    # Show how the code would PARSE a response, using a sample in the real shape.
    sample = {
        "output": {"text": "Employees get 12 days of paid sick leave per year. Sick leave cannot be carried forward."},
        "citations": [{"retrievedReferences": [{"location": {"type": "S3", "s3Location": {"uri": "s3://my-kb-docs/hr/leave_policy.md"}}}]}],
        "sessionId": "sample-session-123",
    }
    print("\n[3] Parsing a SAMPLE retrieve_and_generate response (same shape as the real one):")
    print_rag_results(sample)
    print("\nTo run for real:")
    print("  1. Console > Bedrock > Knowledge Bases > Create: S3 data source (upload 05-rag\\data),")
    print("     Titan Text Embeddings v2, vector store = S3 Vectors or OpenSearch Serverless. Then Sync.")
    print("  2. aws sso login --profile <profile>")
    print('  3. $env:AWS_PROFILE="<profile>"; $env:BEDROCK_KB_ID="<kb id>"; python 05-rag\\05_bedrock_knowledge_bases.py')
    sys.exit(0)

# ---------------------------------------------------------------------------
# REAL mode
# ---------------------------------------------------------------------------
import boto3  # noqa: E402

client = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION).client("bedrock-agent-runtime")
try:
    print(f"\n[1] retrieve() on KB {KB_ID}")
    print_retrieve_results(client.retrieve(**retrieve_request))
    print("\n[2] retrieve_and_generate()")
    print_rag_results(client.retrieve_and_generate(**rag_request))
except Exception as e:  # show a helpful message instead of a stack trace
    print(f"\nAWS call failed: {type(e).__name__}: {e}")
    print("Check: KB id and region, model access enabled, the metadata filter key exists, IAM permissions")
    print("(bedrock:Retrieve, bedrock:RetrieveAndGenerate, bedrock:InvokeModel).")
sys.exit(0)
