"""06 - A minimal production-style LLM API (stdlib http.server, because FastAPI is not installed).

If FastAPI is installed you would write `@app.post("/chat")` and run uvicorn - same ideas apply.
This server combines the patterns from scripts 01-05:
  POST /chat   -> validate JSON -> A/B prompt from registry (05) -> exact cache (03)
               -> LLM call with retry + circuit breaker (04) -> trace spans (01) -> usage/cost per tenant (02)
  GET  /health -> liveness/readiness for the load balancer (ALB / API Gateway / ECS health checks)
We start it in a background thread on a free port, call it with urllib, print responses, and shut it down.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import importlib
import importlib.util
import json
import threading
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from common.llm import banner, get_llm, resolve_backend

tracing = importlib.import_module("01_tracing_and_logging")
costs = importlib.import_module("02_cost_and_token_tracking")
caching = importlib.import_module("03_caching_exact_and_semantic")
resilience = importlib.import_module("04_retries_fallback_circuit_breaker")
registry = importlib.import_module("05_prompt_registry_and_ab_test")

HERE = Path(__file__).resolve().parent
MAX_MESSAGE_CHARS = 2000


class ChatService:
    def __init__(self):
        self.llm = get_llm()
        self.registry = registry.PromptRegistry(HERE / "data" / "prompts.json")
        self.tracer = tracing.Tracer(HERE / "output" / "api_traces.jsonl")
        self.usage = costs.UsageTracker()
        self.cache = caching.ExactCache(ttl_s=600)
        self.breaker = resilience.CircuitBreaker("llm", failure_threshold=5, cooldown_s=30)
        self.started = time.time()

    def chat(self, user_id: str, tenant: str, message: str) -> dict:
        with self.tracer.span("POST /chat", tenant=tenant, user_id=user_id) as root:
            label = self.registry.variant_for("support_answer", user_id)
            prompt = self.registry.get("support_answer", label=label)
            cache_key_q = f"{tenant}|v{prompt['version']}|{message}"  # tenant + prompt version in the key
            if (cached := self.cache.get(self.llm.model, cache_key_q)) is not None:
                root["attrs"]["cache"] = "hit"
                return {"answer": cached, "prompt_version": prompt["version"], "variant": label, "cached": True}
            if not self.breaker.allow():
                return {"answer": "Service is busy, please retry shortly.", "prompt_version": None, "variant": label, "cached": False}
            msgs = [{"role": "user", "content": self.registry.render(prompt, context=registry.CONTEXT, question=message)}]
            call = self.tracer.traced_llm("support_answer", prompt["version"])(
                lambda: self.llm.chat(msgs, system=prompt["system"], temperature=prompt["temperature"], max_tokens=prompt["max_tokens"]))
            try:
                resp = resilience.retry(call, max_attempts=3, log=lambda *_: None)
                self.breaker.success()
            except Exception:
                self.breaker.failure()
                raise
            self.cache.put(self.llm.model, cache_key_q, resp.text)
            self.usage.record(tenant, "chat", prompt["model"], resp)
            return {"answer": resp.text, "prompt_version": prompt["version"], "variant": label, "cached": False,
                    "tokens": {"input": resp.input_tokens, "output": resp.output_tokens}}


SERVICE = ChatService()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: dict, request_id: str) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("X-Request-Id", request_id)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        rid = uuid.uuid4().hex[:8]
        if self.path == "/health":
            return self._send(200, {"status": "ok", "backend": resolve_backend(), "breaker": SERVICE.breaker.state,
                                    "uptime_s": round(time.time() - SERVICE.started, 2)}, rid)
        self._send(404, {"error": "not found"}, rid)

    def do_POST(self):
        rid = self.headers.get("X-Request-Id") or uuid.uuid4().hex[:8]
        if self.path != "/chat":
            return self._send(404, {"error": "not found"}, rid)
        t0 = time.perf_counter()
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            message, user_id, tenant = body.get("message"), body.get("user_id"), body.get("tenant", "default")
            if not isinstance(message, str) or not message.strip() or not user_id:
                return self._send(400, {"error": "fields 'message' (non-empty string) and 'user_id' are required"}, rid)
            if len(message) > MAX_MESSAGE_CHARS:
                return self._send(413, {"error": f"message longer than {MAX_MESSAGE_CHARS} chars"}, rid)
            result = SERVICE.chat(user_id, tenant, message)
            result.update(request_id=rid, latency_ms=round((time.perf_counter() - t0) * 1000, 1))
            self._send(200, result, rid)
        except json.JSONDecodeError:
            self._send(400, {"error": "body must be JSON"}, rid)
        except Exception as e:  # never leak stack traces to clients; log them instead
            print(f"    [server] request {rid} failed: {type(e).__name__}: {e}")
            self._send(503, {"error": "temporarily unavailable", "request_id": rid}, rid)

    def log_message(self, fmt, *args):  # structured one-line access log instead of the default stderr spam
        print(f"    [access] {self.command} {self.path} -> {args[1] if len(args) > 1 else ''}")


def call(base: str, method: str, path: str, body: dict | None = None, raw: bytes | None = None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


if __name__ == "__main__":
    banner("12-llmops / 06 - Production-style LLM API (/chat, /health)")
    has_fastapi = importlib.util.find_spec("fastapi") is not None
    print(f"\nFastAPI installed: {has_fastapi} -> this lab uses stdlib http.server (zero extra dependencies)")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)  # port 0 = pick any free port
    base = f"http://127.0.0.1:{server.server_address[1]}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print(f"Server running at {base} (background thread)\n")

    tests = [("GET", "/health", None, None),
             ("POST", "/chat", {"user_id": "user-4", "tenant": "acme", "message": "How long does standard shipping take?"}, None),
             ("POST", "/chat", {"user_id": "user-4", "tenant": "acme", "message": "How long does standard shipping take?"}, None),
             ("POST", "/chat", {"user_id": "user-1", "tenant": "globex", "message": "How much does Plus membership cost per year?"}, None),
             ("POST", "/chat", {"tenant": "acme", "message": ""}, None),
             ("POST", "/chat", None, b"this is not json"),
             ("GET", "/admin", None, None)]
    for method, path, body, raw in tests:
        print(f"> {method} {path} {json.dumps(body) if body else (raw.decode() if raw else '')}")
        status, resp = call(base, method, path, body, raw)
        print(f"< {status} {json.dumps(resp)}\n")

    server.shutdown()
    server.server_close()
    thread.join(timeout=2)
    print("Server stopped cleanly.")
    for tenant, a in SERVICE.usage.totals("tenant").items():
        print(f"  usage {tenant}: {a['requests']} LLM calls, {a['in']}+{a['out']} tokens")
    print(f"  traces -> {SERVICE.tracer.log_file.relative_to(HERE.parent)}")
    print("  Production: run behind ALB/API Gateway on ECS Fargate or Lambda, add auth (Cognito/IAM), WAF, autoscaling.")
