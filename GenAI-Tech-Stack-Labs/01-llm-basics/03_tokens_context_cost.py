"""03 - Tokens, context window budgeting and cost estimation.

What you learn:
  * what tokens look like and the "1 token ~ 4 characters" rule
  * how to plan (budget) the context window: system + history + documents + answer
  * how to compare model prices and project a customer's MONTHLY bill

Run:  python 01-llm-basics\03_tokens_context_cost.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import re

from common import config
from common.llm import banner, get_llm

# Windows consoles may not support Hindi characters; show \u escapes instead of crashing.
sys.stdout.reconfigure(errors="backslashreplace")
banner("03 - Tokens, context window and cost")


def section(title: str) -> None:
    print("\n" + "-" * 70 + f"\n{title}\n" + "-" * 70)


def toy_tokenize(text: str) -> list[str]:
    """A TOY tokenizer to build intuition. Real models use BPE / SentencePiece
    vocabularies, so real counts differ. Long words are split into 4-char pieces."""
    pieces = []
    for word in re.findall(r"\w+|[^\w\s]", text):
        pieces.extend(word[i:i + 4] for i in range(0, len(word), 4))
    return pieces


def approx_tokens(text: str) -> int:
    return max(1, round(len(text) / 4))  # quick English rule of thumb


# ---------------------------------------------------------------- Step 1
section("STEP 1: What do tokens look like?")
samples = [
    "Hello world!",
    "Amazon Bedrock supports serverless inference.",
    "ORD-1234 refund_status=PENDING",
    "नमस्ते, आप कैसे हैं?",  # Hindi: non-English text often uses MORE tokens per word
]
for text in samples:
    toks = toy_tokenize(text)
    print(f"{text!r}")
    print(f"   toy tokens ({len(toks)}): {toks}")
    print(f"   chars/4 estimate: {approx_tokens(text)}")
# For exact counts use the provider: Bedrock returns usage.inputTokens in every
# response (and has a CountTokens API for some models); OpenAI has tiktoken.

# Real measured usage from the current backend:
llm = get_llm()
r = llm.chat([{"role": "user", "content": samples[1]}])
print(f"\nBackend reports input_tokens={r.input_tokens} for sample 2 (model={r.model})")

# ---------------------------------------------------------------- Step 2
section("STEP 2: Context window budget for a RAG chatbot")
# The context window is the MAX tokens (input + output) a model can handle in one call.
# If you overflow it the call fails, and long prompts cost more and run slower.
context_window = 128_000  # e.g. Amazon Nova Lite = 300K, Claude 3.x = 200K, gpt-4o = 128K
budget = {
    "system prompt": 800,
    "chat history (last 10 turns)": 4_000,
    "retrieved documents (5 chunks x 800)": 4_000,
    "user question": 200,
    "reserved for the answer (max_tokens)": 1_000,
}
used = sum(budget.values())
for part, toks in budget.items():
    print(f"  {part:40s} {toks:>8,} tokens")
print(f"  {'TOTAL':40s} {used:>8,} tokens  ({used / context_window:.1%} of {context_window:,})")
print("  Lesson: a big window does NOT mean you should fill it. Fewer, better tokens")
print("  = lower cost, lower latency, and often BETTER answers ('lost in the middle').")

# ---------------------------------------------------------------- Step 3
section("STEP 3: Price of ONE request (2,000 input + 300 output tokens)")
in_tok, out_tok = 2_000, 300
print(f"  {'model':48s} {'$/1M in':>8s} {'$/1M out':>9s} {'$/request':>11s}")
for model_id, (pin, pout) in config.PRICES_PER_MILLION.items():
    cost = (in_tok * pin + out_tok * pout) / 1_000_000
    print(f"  {model_id:48s} {pin:>8.3f} {pout:>9.2f} {cost:>11.6f}")
print("  (Approximate prices - always check the AWS Bedrock pricing page.)")

# ---------------------------------------------------------------- Step 4
section("STEP 4: Monthly cost projection for a customer use case")
# Typical FDE task: the customer asks "what will this cost per month?"
use_case = {
    "name": "Retail support chatbot (RAG)",
    "conversations_per_day": 20_000,
    "turns_per_conversation": 4,
    "input_tokens_per_turn": 2_500,   # system + history + retrieved chunks + question
    "output_tokens_per_turn": 250,
    "days_per_month": 30,
}
calls = use_case["conversations_per_day"] * use_case["turns_per_conversation"] * use_case["days_per_month"]
in_total = calls * use_case["input_tokens_per_turn"]
out_total = calls * use_case["output_tokens_per_turn"]
print(f"  Use case        : {use_case['name']}")
print(f"  LLM calls/month : {calls:,}")
print(f"  Tokens/month    : {in_total / 1e6:,.0f}M input + {out_total / 1e6:,.0f}M output")
for model_id in ["us.amazon.nova-micro-v1:0", "us.amazon.nova-lite-v1:0", "us.amazon.nova-pro-v1:0",
                 "us.anthropic.claude-3-5-haiku-20241022-v1:0", "us.anthropic.claude-3-7-sonnet-20250219-v1:0"]:
    pin, pout = config.price_for(model_id)
    monthly = (in_total * pin + out_total * pout) / 1_000_000
    print(f"  {model_id:48s} ${monthly:>12,.2f} / month")
print("  Cost levers: smaller model, shorter prompts, prompt caching, fewer chunks,")
print("  batch inference (~50% cheaper) for offline jobs, model routing (cheap model first).")

print("\nDone. Next: 04_streaming_and_chat_memory.py")
