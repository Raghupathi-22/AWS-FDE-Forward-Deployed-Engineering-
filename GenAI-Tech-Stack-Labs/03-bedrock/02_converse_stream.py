"""02 - Bedrock ConverseStream: handling the event stream.

What you learn:
  * converse_stream returns a STREAM of events, not one JSON response
  * event order: messageStart -> contentBlockDelta (many) -> contentBlockStop
    -> messageStop (stopReason) -> metadata (usage + latency)
  * write ONE handler function and reuse it (here it runs on real events or
    on simulated events in dry-run mode)

Run:  python 03-bedrock\02_converse_stream.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import time

import boto3
from botocore.exceptions import ClientError

from common import config
from common.llm import banner

banner("03.02 - Bedrock ConverseStream events")


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


def get_session():
    try:
        session = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION)
        creds = session.get_credentials()
        return session if creds and creds.get_frozen_credentials().access_key else None
    except Exception:  # missing profile, expired SSO token, etc.
        return None


def simulated_stream():
    """Events with the SAME shape that boto3 yields from resp['stream']."""
    yield {"messageStart": {"role": "assistant"}}
    for piece in ["Streaming ", "shows ", "words ", "as ", "soon ", "as ", "they ", "are ", "generated."]:
        time.sleep(0.05)
        yield {"contentBlockDelta": {"delta": {"text": piece}, "contentBlockIndex": 0}}
    yield {"contentBlockStop": {"contentBlockIndex": 0}}
    yield {"messageStop": {"stopReason": "end_turn"}}
    yield {"metadata": {"usage": {"inputTokens": 22, "outputTokens": 9, "totalTokens": 31},
                        "metrics": {"latencyMs": 450}}}


def handle_stream(events) -> dict:
    """Process events one by one. Returns a summary dict."""
    start = time.perf_counter()
    summary = {"text": "", "stop_reason": None, "usage": None, "ttft_ms": None, "events": {}}
    for event in events:
        kind = next(iter(event))  # each event has exactly one key
        summary["events"][kind] = summary["events"].get(kind, 0) + 1
        if kind == "messageStart":
            print(f"[messageStart] role={event[kind]['role']}")
            print("[contentBlockDelta] ", end="", flush=True)
        elif kind == "contentBlockDelta":
            delta = event[kind]["delta"]
            if "text" in delta:
                if summary["ttft_ms"] is None:
                    summary["ttft_ms"] = (time.perf_counter() - start) * 1000
                summary["text"] += delta["text"]
                print(delta["text"], end="", flush=True)
            # delta may instead hold "toolUse" (partial JSON input) when tools are used
        elif kind == "contentBlockStop":
            print("\n[contentBlockStop]")
        elif kind == "messageStop":
            summary["stop_reason"] = event[kind]["stopReason"]
            print(f"[messageStop] stopReason={summary['stop_reason']}")
        elif kind == "metadata":
            summary["usage"] = event[kind]["usage"]
            print(f"[metadata] usage={event[kind]['usage']} metrics={event[kind].get('metrics')}")
        else:
            # Errors can arrive INSIDE the stream (e.g. throttlingException,
            # modelStreamErrorException) even after a successful start.
            print(f"\n[{kind}] stream error: {event[kind]}")
    return summary


# ---------------------------------------------------------------- Step 1
section("STEP 1: The request (same shape as converse)")
request = {
    "modelId": config.BEDROCK_CHAT_MODEL,
    "system": [{"text": "You explain AWS concepts simply."}],
    "messages": [{"role": "user", "content": [{"text": "Why is streaming useful for chatbots?"}]}],
    "inferenceConfig": {"maxTokens": 200, "temperature": 0.3},
}
print("client.converse_stream(**request) with request =")
print(json.dumps(request, indent=2))

# ---------------------------------------------------------------- Step 2
session = get_session()
if session is None:
    section("STEP 2: DRY-RUN (no AWS credentials) - processing SIMULATED events")
    events = simulated_stream()
else:
    section("STEP 2: REAL stream from Bedrock")
    try:
        events = session.client("bedrock-runtime").converse_stream(**request)["stream"]
    except ClientError as err:
        print(f"Bedrock error {err.response['Error']['Code']}: {err.response['Error']['Message']}")
        sys.exit(0)

summary = handle_stream(events)

# ---------------------------------------------------------------- Step 3
section("STEP 3: Summary")
print(f"full text   : {summary['text']}")
print(f"stop_reason : {summary['stop_reason']}")
print(f"usage       : {summary['usage']}   <- only arrives at the END, in 'metadata'")
print(f"TTFT        : {summary['ttft_ms']:.0f} ms" if summary["ttft_ms"] else "TTFT: n/a")
print(f"event counts: {summary['events']}")
print("\nTip: in a web app, forward each delta over WebSocket / Server-Sent Events")
print("(API Gateway WebSocket, Lambda response streaming, or AppSync subscriptions).")
