# Chapter 10 Advanced Guide: Fine-Tuning, LoRA, and QLoRA

## Why This Chapter Matters
Fine-tuning can improve consistency and domain behavior, but only when done with disciplined evaluation.

## Fine-Tuning Stack
1. Data curation.
2. Formatting into instruction-response pairs.
3. Train config selection.
4. LoRA/QLoRA adapter training.
5. Evaluation and rollback criteria.

## Parameter-Efficient Tuning
- LoRA: low-rank adaptation matrices.
- QLoRA: quantized base model + LoRA adapters.

## Real-Time Project Usage
Project: Structured extraction model.

Goal:
- generate strict JSON schemas from legal paragraphs.

## Code Pattern
```python
from peft import LoraConfig

cfg = LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05)
print(cfg)
```

## Evaluation Metrics
- format validity rate
- field-level accuracy
- hallucination rate
- latency and memory footprint

## Failure Modes
- Overfitting to narrow patterns.
- No baseline comparisons.
- Ignoring post-deployment drift.

## Interview Q&A
Q1: Why PEFT over full fine-tuning?
A1: Lower cost and faster iteration with strong adaptation performance.

Q2: When is fine-tuning justified?
A2: When prompt+RAG cannot meet consistency requirements.

Q3: What must be measured after tuning?
A3: Quality, schema adherence, safety behavior, and operational cost.
