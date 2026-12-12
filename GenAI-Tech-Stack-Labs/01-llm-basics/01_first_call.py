"""01 - Your first LLM call.

What you learn:
  * how to send ONE message to an LLM and read the answer
  * what a SYSTEM prompt is and why it changes the answer
  * how to read the "metadata" of every call: tokens, latency, stop reason, cost

Run:  python 01-llm-basics\01_first_call.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import config
from common.llm import banner, get_llm

banner("01 - First LLM call")

# get_llm() reads GENAI_BACKEND (auto | bedrock | openai | ollama | mock).
# To pick a specific model without editing code, run:
#   python 01-llm-basics\01_first_call.py --backend bedrock --model claude-haiku
# or set $env:GENAI_MODEL, or call get_llm(model="nova-pro") in code.
# Your code never changes when you switch backend - this is the "adapter" idea
# that real projects use so they are not locked to one provider.
llm = get_llm()
print(f"Backend class : {type(llm).__name__}")
print(f"Model ID      : {llm.model}\n")

# ---------------------------------------------------------------- Step 1
print("-" * 70)
print("STEP 1: Single call with ONLY a user message")
print("-" * 70)
# A conversation is a LIST of messages. Even one question is a list of one.
messages = [{"role": "user", "content": "What is a token in an LLM?"}]
response = llm.chat(messages)
print("Answer:", response.text)

# ---------------------------------------------------------------- Step 2
print("\n" + "-" * 70)
print("STEP 2: Same question WITH a system prompt")
print("-" * 70)
# The system prompt sets the role, tone and rules for the WHOLE conversation.
# It is sent separately from user messages (Bedrock: "system" field,
# OpenAI: a message with role "system"). Users usually cannot see it.
system_prompt = (
    "You are a friendly AWS tutor for new engineers. "
    "Answer in at most 2 short sentences. Use simple English."
)
response = llm.chat(messages, system=system_prompt, temperature=0.0, max_tokens=200)
print("System prompt:", system_prompt)
print("Answer       :", response.text)

# ---------------------------------------------------------------- Step 3
print("\n" + "-" * 70)
print("STEP 3: Read the metadata - this is what you monitor in production")
print("-" * 70)
# Every provider returns usage numbers. You are BILLED by these tokens,
# so always log them (CloudWatch, Langfuse, etc.).
print(f"model          : {response.model}")
print(f"input_tokens   : {response.input_tokens}   (system + messages you sent)")
print(f"output_tokens  : {response.output_tokens}   (tokens the model wrote)")
print(f"latency_ms     : {response.latency_ms:.1f}   (wall-clock time of the API call)")
print(f"stop_reason    : {response.stop_reason}   (end_turn = model finished normally)")
print(f"cost_usd       : ${response.cost_usd:.8f}  (from common/config.py price table)")

# ---------------------------------------------------------------- Step 4
print("\n" + "-" * 70)
print("STEP 4: What would this same call cost on real models?")
print("-" * 70)
# Cost = input_tokens * input_price + output_tokens * output_price (per 1M tokens).
# Output tokens are usually 4-5x more expensive than input tokens.
for model_id in ["us.amazon.nova-lite-v1:0", "us.anthropic.claude-3-7-sonnet-20250219-v1:0", "gpt-4o-mini"]:
    pin, pout = config.price_for(model_id)
    cost = (response.input_tokens * pin + response.output_tokens * pout) / 1_000_000
    per_million_calls = cost * 1_000_000
    print(f"{model_id:48s} ${cost:.8f} per call  -> ${per_million_calls:,.2f} per 1M calls")

# ---------------------------------------------------------------- Step 5
print("\n" + "-" * 70)
print("STEP 5: The ask() shortcut for quick one-off questions")
print("-" * 70)
# ask() = chat() with one user message, returns only the text.
# Good for scripts; use chat() when you need tokens / cost / tool calls.
print(llm.ask("What is Amazon Bedrock?", system="Answer in one sentence."))

print("\nDone. Next: 02_parameters.py (temperature, top_p, max_tokens).")
