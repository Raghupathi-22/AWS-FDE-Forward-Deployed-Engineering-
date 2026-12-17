# Chapter 03 Advanced Guide: Transformers and LLM Internals

## Why This Chapter Matters
You need model internals to tune latency, quality, and cost tradeoffs correctly.

## Deep Theory
Transformer block components:
- Token embeddings + positional encoding.
- Multi-head self-attention.
- Feed-forward network.
- Residual connections + normalization.

LLM generation is autoregressive decoding over token probabilities.

## Practical Inference Controls
- Temperature controls randomness.
- Top-p controls nucleus sampling.
- Max tokens bounds cost and verbosity.
- Stop sequences enforce response boundaries.

## Real-Time Project Usage
Project: Controlled support reply generator.

Flow:
1. Build constrained prompt.
2. Use low temperature for consistency.
3. Enforce JSON schema.
4. Validate output.

## Code Pattern
```python
from transformers import pipeline

gen = pipeline("text-generation", model="gpt2")
out = gen("Summarize this ticket:", max_new_tokens=80, temperature=0.2, do_sample=True)
print(out[0]["generated_text"])
```

## Failure Modes
- High temperature in compliance workflows.
- Overlong context with irrelevant content.
- No guardrails on output format.

## Interview Q&A
Q1: Why did transformers scale better than RNNs?
A1: Better parallelism and stronger long-range dependency handling via attention.

Q2: Why can LLMs hallucinate despite high fluency?
A2: They optimize next-token plausibility, not guaranteed factual truth.

Q3: When should you lower temperature?
A3: Extraction, compliance, and deterministic workflows.
