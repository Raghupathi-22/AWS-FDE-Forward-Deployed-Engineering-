"""02 - Cost and token tracking per tenant and per feature, with budget alerts.

LLM cost = input_tokens x input_price + output_tokens x output_price (prices are per 1M tokens).
In a multi-tenant SaaS (or a big enterprise with many teams) you must know WHO spends WHAT on WHICH feature,
to do chargeback, find waste, and stop runaway bills before the invoice arrives.

Here we simulate a day of traffic, take REAL token counts from the LLM responses, price them with
common.config.PRICES_PER_MILLION, aggregate, project the monthly bill and raise budget alerts.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import random
from collections import defaultdict
from dataclasses import dataclass

from common import config
from common.llm import banner, get_llm

# Model routing per feature: use the cheapest model that is good enough for the job.
FEATURE_MODEL = {
    "classify": "us.amazon.nova-micro-v1:0",
    "chat": "us.amazon.nova-lite-v1:0",
    "summarize": "us.anthropic.claude-3-5-haiku-20241022-v1:0",
}
PROMPTS = {
    "classify": "Classify this ticket as refund, delivery or account: My parcel has not arrived yet.",
    "chat": "<context>Refunds are credited within 5 to 7 business days. Standard shipping takes 3 to 5 days.</context>"
            "<question>How long do refunds take?</question>",
    "summarize": "Summarize this chat:\n\n" + "Customer says the parcel is late. Agent apologises and checks the order. "
                 "The courier lost the parcel. Agent offers a replacement or a refund. Customer picks the refund. " * 3,
}
MONTHLY_BUDGET_USD = {"acme": 100.0, "globex": 40.0, "initech": 5.0}
TRAFFIC_MULTIPLIER = 500  # our simulated day is small; multiply to look like real production volume


@dataclass
class UsageEvent:
    tenant: str
    feature: str
    model: str
    input_tokens: int
    output_tokens: int

    @property
    def cost(self) -> float:
        pin, pout = config.price_for(self.model)
        return (self.input_tokens * pin + self.output_tokens * pout) / 1_000_000


class UsageTracker:
    def __init__(self):
        self.events: list[UsageEvent] = []

    def record(self, tenant: str, feature: str, model: str, resp) -> None:
        self.events.append(UsageEvent(tenant, feature, model, resp.input_tokens, resp.output_tokens))

    def totals(self, key: str) -> dict:
        agg = defaultdict(lambda: {"requests": 0, "in": 0, "out": 0, "cost": 0.0})
        for e in self.events:
            a = agg[getattr(e, key)]
            a["requests"] += 1
            a["in"] += e.input_tokens
            a["out"] += e.output_tokens
            a["cost"] += e.cost
        return dict(agg)


def print_report(title: str, totals: dict) -> None:
    print(f"\n{title}")
    print(f"  {'name':<46} {'reqs':>6} {'in tok':>9} {'out tok':>8} {'cost/day $':>11} {'cost/month $':>13}")
    for name, a in sorted(totals.items(), key=lambda kv: -kv[1]["cost"]):
        day = a["cost"] * TRAFFIC_MULTIPLIER
        print(f"  {name:<46} {a['requests']:>6} {a['in']:>9} {a['out']:>8} {day:>11.4f} {day * 30:>13.2f}")


if __name__ == "__main__":
    banner("12-llmops / 02 - Cost and token tracking, budgets and alerts")
    llm, tracker, rng = get_llm(), UsageTracker(), random.Random(7)

    print("\n[Step 1] Simulating one day of traffic (3 tenants x 3 features)...")
    tenant_weights = {"acme": 0.6, "globex": 0.3, "initech": 0.1}
    feature_weights = {"chat": 0.6, "classify": 0.3, "summarize": 0.1}
    responses = {f: llm.chat([{"role": "user", "content": p}], temperature=0) for f, p in PROMPTS.items()}
    for _ in range(300):
        tenant = rng.choices(list(tenant_weights), weights=list(tenant_weights.values()))[0]
        feature = rng.choices(list(feature_weights), weights=list(feature_weights.values()))[0]
        # Same prompt per feature -> reuse the response (token counts) to keep the demo fast.
        tracker.record(tenant, feature, FEATURE_MODEL[feature], responses[feature])
    print(f"  Recorded {len(tracker.events)} usage events. Token counts per call:")
    for f, r in responses.items():
        pin, pout = config.price_for(FEATURE_MODEL[f])
        print(f"    {f:<10} in={r.input_tokens:<4} out={r.output_tokens:<4} model={FEATURE_MODEL[f]}  price in/out per 1M=${pin}/${pout}")

    print_report("[Step 2] Cost by TENANT (for chargeback / pricing plans)", tracker.totals("tenant"))
    print_report("[Step 3] Cost by FEATURE", tracker.totals("feature"))
    print_report("[Step 4] Cost by MODEL", tracker.totals("model"))

    print("\n[Step 5] Budget alerts (projected month vs budget)")
    for tenant, a in tracker.totals("tenant").items():
        month = a["cost"] * TRAFFIC_MULTIPLIER * 30
        used = month / MONTHLY_BUDGET_USD[tenant]
        level = "CRITICAL - throttle or switch to cheaper model" if used >= 1 else "WARNING - notify owner" if used >= 0.8 else "ok"
        print(f"  {tenant:<8} projected ${month:>7.2f} / budget ${MONTHLY_BUDGET_USD[tenant]:>6.2f} = {used:>5.0%}  -> {level}")

    print("\n[Step 6] What-if: move 'summarize' from Claude 3.5 Haiku to Nova Lite")
    s = tracker.totals("feature")["summarize"]
    old = s["cost"]
    pin, pout = config.price_for("us.amazon.nova-lite-v1:0")
    new = (s["in"] * pin + s["out"] * pout) / 1e6
    print(f"  ${old * TRAFFIC_MULTIPLIER * 30:.2f}/month -> ${new * TRAFFIC_MULTIPLIER * 30:.2f}/month "
          f"({1 - new / old:.0%} cheaper). Run your evals (10-evals) before switching!")
    print("\n  On AWS: tag requests with tenant/feature (Bedrock application inference profiles + cost allocation tags),")
    print("  publish CloudWatch metrics (InputTokenCount/OutputTokenCount), and set AWS Budgets alarms.")
