"""03 - Caching LLM responses: exact-match cache + semantic cache.

Many users ask the same things. Calling the LLM again costs money and ~1 second each time.
  * Exact cache    - key = hash(model + prompt version + normalised question). Safe, but misses paraphrases.
  * Semantic cache - embed the question; if a cached question is similar enough (cosine >= threshold),
                     reuse its answer. Catches paraphrases, but a LOW threshold returns WRONG answers
                     ("cancel my order" != "cancel my membership"). Tune the threshold with labelled data.
Production options: ElastiCache (Redis/Valkey) for exact, a vector index (ElastiCache vector search,
OpenSearch, MemoryDB) for semantic, plus Bedrock prompt caching to cut cost of long repeated prefixes.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hashlib
import re
import time

from common import config
from common.embeddings import cosine, get_embedder
from common.llm import banner, get_llm

PROMPT_VERSION = "support_answer:v2"   # part of the key: a new prompt must not reuse old answers
SIMULATED_LLM_MS, SIMULATED_CACHE_MS = 900, 5


class ExactCache:
    def __init__(self, ttl_s: float = 3600):
        self.ttl, self.store = ttl_s, {}

    @staticmethod
    def key(model: str, question: str) -> str:
        norm = " ".join(question.lower().split())  # case + whitespace only; punctuation still matters
        return hashlib.sha256(f"{model}|{PROMPT_VERSION}|{norm}".encode()).hexdigest()

    def get(self, model: str, question: str):
        hit = self.store.get(self.key(model, question))
        return hit["answer"] if hit and time.time() - hit["t"] < self.ttl else None

    def put(self, model: str, question: str, answer: str) -> None:
        self.store[self.key(model, question)] = {"answer": answer, "t": time.time()}


class SemanticCache:
    def __init__(self, threshold: float, embedder=None):
        self.threshold, self.embedder, self.entries = threshold, embedder or get_embedder(), []

    def get(self, question: str):
        vec = self.embedder.embed(question)
        best = max(self.entries, key=lambda e: cosine(vec, e["vec"]), default=None)
        if best and cosine(vec, best["vec"]) >= self.threshold:
            return best
        return None

    def put(self, question: str, answer: str, intent: str) -> None:
        self.entries.append({"question": question, "answer": answer, "intent": intent, "vec": self.embedder.embed(question)})


class CachedLLM:
    """Look-aside cache: check exact -> semantic -> call LLM and store the result."""

    def __init__(self, llm, context: str, semantic_threshold: float | None):
        self.llm, self.context = llm, context
        self.exact = ExactCache()
        self.semantic = SemanticCache(semantic_threshold) if semantic_threshold else None
        self.stats = {"exact": 0, "semantic": 0, "wrong": 0, "llm": 0, "tokens": 0, "ms": 0}

    def ask(self, question: str, intent: str) -> tuple[str, str]:
        model = self.llm.model
        if (ans := self.exact.get(model, question)) is not None:
            self.stats["exact"] += 1
            self.stats["ms"] += SIMULATED_CACHE_MS
            return ans, "EXACT HIT"
        if self.semantic and (hit := self.semantic.get(question)):
            self.stats["semantic"] += 1
            self.stats["ms"] += SIMULATED_CACHE_MS + 20  # embedding call
            wrong = hit["intent"] != intent              # we know the true intent in this demo
            self.stats["wrong"] += wrong
            return hit["answer"], f"SEMANTIC HIT{' (WRONG!)' if wrong else ''} ~ '{hit['question']}'"
        r = self.llm.chat([{"role": "user", "content": f"<context>{self.context}</context>\n<question>{question}</question>"}],
                          system="Answer only from the context in one sentence.", temperature=0)
        self.stats["llm"] += 1
        self.stats["tokens"] += r.input_tokens + r.output_tokens
        self.stats["ms"] += SIMULATED_LLM_MS
        self.exact.put(model, question, r.text)
        if self.semantic:
            self.semantic.put(question, r.text, intent)
        return r.text, "MISS -> LLM"


CONTEXT = ("Refunds are credited within 5 to 7 business days. The shipping charge is Rs 40 below Rs 499. "
           "To reset your password click Forgot Password. You can cancel an order from My Orders before it ships. "
           "Plus membership can be cancelled anytime from Settings.")
STREAM = [("How long do refunds take?", "refund"), ("What is the shipping charge?", "ship"),
          ("How do I reset my password?", "pwd"), ("How do I cancel my order?", "cancel_order"),
          ("How long do refunds take?", "refund"), ("how long do refunds take", "refund"),
          ("What is the shipping fee?", "ship"), ("I forgot my password, how do I reset it?", "pwd"),
          ("How can I cancel an order?", "cancel_order"), ("How do I cancel my membership?", "cancel_member"),
          ("How many days does a refund take?", "refund"), ("What is the shipping charge?", "ship"),
          ("How do I reset my password?", "pwd"), ("When will I get my money back?", "refund"),
          ("How much does delivery cost?", "ship")]

if __name__ == "__main__":
    banner("12-llmops / 03 - Exact and semantic caching")
    llm = get_llm()

    print("\n[Step 1] Request stream with exact + semantic cache (threshold 0.75)")
    cache = CachedLLM(llm, CONTEXT, semantic_threshold=0.75)
    for i, (q, intent) in enumerate(STREAM, 1):
        ans, how = cache.ask(q, intent)
        print(f"  {i:>2}. {q:<42} {how}")

    print("\n[Step 2] Compare strategies on the same stream")
    pin, pout = config.price_for(config.BEDROCK_CHAT_MODEL)
    print(f"  {'strategy':<24} {'LLM calls':>9} {'exact':>6} {'semantic':>9} {'WRONG':>6} {'hit rate':>9} {'total ms':>9}")
    for name, thr in [("no cache", "none"), ("exact only", None), ("exact+semantic 0.75", 0.75), ("exact+semantic 0.45", 0.45)]:
        c = CachedLLM(llm, CONTEXT, semantic_threshold=thr if thr != "none" else None)
        if thr == "none":
            c.exact.get = lambda *a: None  # disable the cache completely
        for q, intent in STREAM:
            c.ask(q, intent)
        s = c.stats
        print(f"  {name:<24} {s['llm']:>9} {s['exact']:>6} {s['semantic']:>9} {s['wrong']:>6} "
              f"{(s['exact'] + s['semantic']) / len(STREAM):>9.0%} {s['ms']:>9}")

    s = cache.stats
    saved_calls = s["exact"] + s["semantic"]
    avg_tokens = s["tokens"] / max(1, s["llm"])
    print(f"\n[Step 3] Savings with threshold 0.75: {saved_calls}/{len(STREAM)} LLM calls avoided, "
          f"~{saved_calls * (SIMULATED_LLM_MS - SIMULATED_CACHE_MS) / 1000:.1f}s latency saved.")
    print(f"  At 1M requests/month and the same hit rate on {config.BEDROCK_CHAT_MODEL}: "
          f"~${saved_calls / len(STREAM) * 1e6 * avg_tokens * (pin + pout) / 2 / 1e6:.2f}/month saved (tokens x avg price).")
    print("\n[Lessons]")
    print("  * Threshold 0.45 answered 'cancel my membership' with the 'cancel my order' answer -> WRONG answer.")
    print("  * Put model + prompt version in the key; set a TTL; never cache answers that contain user-specific data.")
    print("  * Cache per tenant (namespace) so one customer never sees another customer's answer.")
