"""04 - Resilience: retries with exponential backoff + jitter, timeouts, fallback chain, circuit breaker.

LLM APIs fail in normal life: ThrottlingException (too many requests), ServiceUnavailable, slow responses.
  * Retry          - only for TRANSIENT errors (throttling, 5xx, timeouts), never for bad requests (4xx validation).
  * Backoff+jitter - wait 0.1s, 0.2s, 0.4s... plus randomness so 1000 clients do not retry at the same moment.
  * Timeout        - do not let one slow call hold a user (and a thread) for 60 seconds.
  * Fallback chain - primary model -> cheaper/other-region model -> canned answer. Degrade, do not die.
  * Circuit breaker- after N failures stop calling a sick provider for a cool-down (OPEN), then test with
                     one call (HALF_OPEN), and go back to normal (CLOSED) if it works.
Note: boto3 already retries (config: retries={"mode": "adaptive"}); Bedrock cross-region inference profiles
spread load across regions. Your app still needs fallbacks and breakers for the user experience.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import random
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

from common.llm import BaseLLM, LLMResponse, banner, get_llm


class ThrottlingError(Exception): ...
class ServiceUnavailableError(Exception): ...
class ValidationError(Exception): ...


TRANSIENT = (ThrottlingError, ServiceUnavailableError, TimeoutError)


class FlakyProvider(BaseLLM):
    """Simulated provider: fails with the given probability, sometimes very slow. Seeded = repeatable demo."""

    def __init__(self, name: str, fail_rate: float, slow_rate: float = 0.0, seed: int = 1):
        self.model, self.fail_rate, self.slow_rate, self.rng, self.inner = name, fail_rate, slow_rate, random.Random(seed), get_llm()

    def chat(self, messages, **kwargs) -> LLMResponse:
        r = self.rng.random()
        if r < self.fail_rate:
            raise (ThrottlingError if r < self.fail_rate / 2 else ServiceUnavailableError)(f"{self.model} unavailable")
        if self.rng.random() < self.slow_rate:
            time.sleep(0.5)  # a "hanging" call
        resp = self.inner.chat(messages, **kwargs)
        resp.model = self.model
        return resp


def call_with_timeout(fn, timeout_s: float):
    pool = ThreadPoolExecutor(max_workers=1)
    future = pool.submit(fn)
    try:
        return future.result(timeout=timeout_s)
    except FutureTimeout:
        raise TimeoutError(f"no answer within {timeout_s}s") from None
    finally:
        pool.shutdown(wait=False)  # do not wait for the hanging call (in real code also cancel the HTTP request)


def retry(fn, max_attempts=4, base=0.05, cap=1.0, log=print, rng=random.Random(0)):
    """Exponential backoff with FULL jitter: sleep = random(0, min(cap, base * 2**attempt))."""
    for attempt in range(max_attempts):
        try:
            return fn()
        except TRANSIENT as e:
            if attempt == max_attempts - 1:
                raise
            sleep = rng.uniform(0, min(cap, base * 2 ** attempt))
            log(f"      attempt {attempt + 1} failed ({type(e).__name__}); retry in {sleep * 1000:.0f} ms")
            time.sleep(sleep)


class CircuitBreaker:
    def __init__(self, name: str, failure_threshold: int = 3, cooldown_s: float = 1.0):
        self.name, self.threshold, self.cooldown = name, failure_threshold, cooldown_s
        self.state, self.failures, self.opened_at = "CLOSED", 0, 0.0

    def allow(self) -> bool:
        if self.state == "OPEN" and time.time() - self.opened_at >= self.cooldown:
            self._move("HALF_OPEN")      # let ONE test request through
        return self.state != "OPEN"

    def success(self) -> None:
        self.failures = 0
        if self.state != "CLOSED":
            self._move("CLOSED")

    def failure(self) -> None:
        self.failures += 1
        if self.state == "HALF_OPEN" or self.failures >= self.threshold:
            self.opened_at = time.time()
            self._move("OPEN")

    def _move(self, new: str) -> None:
        print(f"      [breaker {self.name}] {self.state} -> {new}")
        self.state = new


class ResilientLLM:
    """Fallback chain: each provider has its own breaker; each call has a timeout and retries."""

    def __init__(self, providers: list[BaseLLM], timeout_s: float = 0.3):
        self.providers, self.timeout = providers, timeout_s
        self.breakers = {p.model: CircuitBreaker(p.model) for p in providers}

    def ask(self, question: str) -> tuple[str, str]:
        msgs = [{"role": "user", "content": question}]
        for p in self.providers:
            br = self.breakers[p.model]
            if not br.allow():
                print(f"      skip {p.model}: circuit OPEN")
                continue
            try:
                resp = retry(lambda: call_with_timeout(lambda: p.chat(msgs, max_tokens=60), self.timeout), max_attempts=2)
                br.success()
                return resp.text, p.model
            except TRANSIENT as e:
                br.failure()
                print(f"      {p.model} failed after retries: {type(e).__name__}")
        return "Our assistant is busy right now. Please try again in a minute.", "static-fallback"


if __name__ == "__main__":
    banner("12-llmops / 04 - Retries, timeouts, fallback chain, circuit breaker")

    print("\n[Step 1] Retry with exponential backoff + jitter on a 60%-failing provider")
    flaky = FlakyProvider("primary-model", fail_rate=0.6, seed=3)
    try:
        r = retry(lambda: flaky.chat([{"role": "user", "content": "What is RAG?"}]), max_attempts=5)
        print(f"    success: {r.text[:70]}")
    except TRANSIENT as e:
        print(f"    gave up: {e}")

    print("\n[Step 2] Timeout: a hanging call is cut after 0.2 s")
    slow = FlakyProvider("slow-model", fail_rate=0.0, slow_rate=1.0)
    t0 = time.perf_counter()
    try:
        call_with_timeout(lambda: slow.chat([{"role": "user", "content": "hi"}]), timeout_s=0.2)
    except TimeoutError as e:
        print(f"    TimeoutError after {time.perf_counter() - t0:.2f}s: {e}")

    print("\n[Step 3] Fallback chain + circuit breakers over 12 requests")
    primary = FlakyProvider("primary(claude-sonnet)", fail_rate=1.0, seed=5)       # provider is down
    secondary = FlakyProvider("secondary(nova-lite)", fail_rate=0.1, slow_rate=0.05, seed=9)
    bot = ResilientLLM([primary, secondary])
    served = {}
    for i in range(1, 13):
        if i == 9:
            print("    ... waiting for cool-down; primary 'recovers' ...")
            time.sleep(1.05)
            primary.fail_rate = 0.0
        print(f"  request {i:>2}:")
        text, by = bot.ask("What is an embedding?")
        served[by] = served.get(by, 0) + 1
        print(f"      -> served by {by}")
    print(f"\n  Served by: {served}")
    print("  Breaker states:", {k: v.state for k, v in bot.breakers.items()})
    print("\n[Lessons] Retries fix blips, breakers stop hammering a sick service, fallbacks keep users served.")
    print("  Log every retry/fallback as a metric; alarm when the fallback rate goes up.")
