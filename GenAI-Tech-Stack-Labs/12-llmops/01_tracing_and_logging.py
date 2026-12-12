"""01 - Tracing and logging every LLM call.

In production you must be able to answer: "Why was this answer slow / wrong / expensive?"
A TRACE is the story of one user request. It is made of SPANS (steps) in a tree:
    handle_request
      +- retrieve_docs
      +- llm.chat  (prompt v2, 220 in / 40 out tokens, 310 ms, $0.00002)
Each span records: trace_id, span_id, parent_id, name, start, duration, attributes (tokens, cost, model,
prompt version, errors). We write spans as JSON lines - the same idea as OpenTelemetry, AWS X-Ray,
Langfuse and LangSmith, which add nice UIs on top.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import contextvars
import functools
import json
import time
import uuid
from contextlib import contextmanager

from common import config
from common.llm import banner, get_llm

HERE = Path(__file__).resolve().parent
_current = contextvars.ContextVar("current_span", default=None)  # works with threads and asyncio


class Tracer:
    def __init__(self, log_file: Path):
        self.log_file = log_file
        self.log_file.parent.mkdir(exist_ok=True)

    @contextmanager
    def span(self, name: str, **attrs):
        parent = _current.get()
        span = {"trace_id": parent["trace_id"] if parent else uuid.uuid4().hex[:16],
                "span_id": uuid.uuid4().hex[:8], "parent_id": parent["span_id"] if parent else None,
                "name": name, "start": time.time(), "attrs": dict(attrs), "status": "OK"}
        token = _current.set(span)
        t0 = time.perf_counter()
        try:
            yield span
        except Exception as e:
            span["status"], span["attrs"]["error"] = "ERROR", f"{type(e).__name__}: {e}"
            raise
        finally:
            span["duration_ms"] = round((time.perf_counter() - t0) * 1000, 2)
            _current.reset(token)
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(span) + "\n")

    def traced_llm(self, prompt_name: str, prompt_version: str):
        """Decorator for a function that returns an LLMResponse: records model, tokens, cost, latency."""
        def wrap(fn):
            @functools.wraps(fn)
            def inner(*args, **kwargs):
                with self.span("llm.chat", prompt=prompt_name, prompt_version=prompt_version) as s:
                    resp = fn(*args, **kwargs)
                    s["attrs"].update(model=resp.model, input_tokens=resp.input_tokens,
                                      output_tokens=resp.output_tokens, stop_reason=resp.stop_reason,
                                      cost_usd=round(resp.cost_usd, 8))
                    return resp
            return inner
        return wrap


def load_spans(log_file: Path) -> list[dict]:
    return [json.loads(line) for line in open(log_file, encoding="utf-8")]


def print_tree(spans: list[dict], trace_id: str) -> None:
    spans = sorted((s for s in spans if s["trace_id"] == trace_id), key=lambda s: s["start"])
    children: dict = {}
    for s in spans:
        children.setdefault(s["parent_id"], []).append(s)

    def walk(parent_id, depth):
        for s in children.get(parent_id, []):
            keys = ("prompt_version", "model", "input_tokens", "output_tokens", "cost_usd", "docs", "error")
            info = ", ".join(f"{k}={s['attrs'][k]}" for k in keys if k in s["attrs"])
            print(f"  {'   ' * depth}+- {s['name']:<16} {s['duration_ms']:>8.2f} ms  [{s['status']}] {info}")
            walk(s["span_id"], depth + 1)
    walk(None, 0)


if __name__ == "__main__":
    banner("12-llmops / 01 - Tracing and logging LLM calls")
    log_file = HERE / "output" / "traces.jsonl"
    log_file.unlink(missing_ok=True)
    tracer, llm = Tracer(log_file), get_llm()
    docs = {"refund": "Refunds are credited within 5 to 7 business days.", "shipping": "Standard shipping takes 3 to 5 days."}

    @tracer.traced_llm("support_answer", "v2")
    def generate(question: str, context: str):
        return llm.chat([{"role": "user", "content": f"<context>{context}</context>\n<question>{question}</question>"}],
                        system="Answer only from the context.", temperature=0)

    def handle_request(user_id: str, question: str) -> str:
        with tracer.span("handle_request", user_id=user_id, question=question[:60]) as root:
            with tracer.span("retrieve_docs") as s:
                hits = [k for k in docs if k in question.lower()] or list(docs)
                s["attrs"]["docs"] = hits
                time.sleep(0.02)  # pretend vector DB latency
            resp = generate(question, " ".join(docs[h] for h in hits))
            if "fail" in question:
                with tracer.span("call_order_api"):
                    raise TimeoutError("order API timed out after 2s")
            root["attrs"]["answer_chars"] = len(resp.text)
            return resp.text

    print("\n[Step 1] Handling 3 requests (the 3rd one fails on purpose)")
    for uid, q in [("u1", "When will my refund arrive?"), ("u2", "How long does standard shipping take?"), ("u3", "Track my order, fail please")]:
        try:
            print(f"  {uid}: {handle_request(uid, q)[:70]}")
        except TimeoutError as e:
            print(f"  {uid}: ERROR {e} (the trace still records it)")

    spans = load_spans(log_file)
    print(f"\n[Step 2] {len(spans)} spans written to {log_file.relative_to(HERE.parent)}. One raw span:")
    print("  " + json.dumps(next(s for s in spans if s["name"] == "llm.chat"))[:300])

    print("\n[Step 3] Trace trees (what Langfuse / LangSmith / X-Ray show as a waterfall)")
    for tid in dict.fromkeys(s["trace_id"] for s in spans):
        print(f"  trace {tid}")
        print_tree(spans, tid)

    llm_spans = [s for s in spans if s["name"] == "llm.chat"]
    print("\n[Step 4] Quick analytics from the log (like CloudWatch Logs Insights)")
    print(f"  LLM calls: {len(llm_spans)} | errors: {sum(s['status'] == 'ERROR' for s in spans)} | "
          f"total tokens: {sum(s['attrs']['input_tokens'] + s['attrs']['output_tokens'] for s in llm_spans)}")
    pin, pout = config.price_for(config.BEDROCK_CHAT_MODEL)
    toks = [(s["attrs"]["input_tokens"], s["attrs"]["output_tokens"]) for s in llm_spans]
    print(f"  Same traffic on {config.BEDROCK_CHAT_MODEL}: ${sum(i * pin + o * pout for i, o in toks) / 1e6:.6f}")
    print("  Tip: never log full prompts with PII in production - log hashes/redacted text, keep raw data in a locked bucket.")
