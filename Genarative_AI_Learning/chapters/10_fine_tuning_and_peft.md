# 10. Fine-Tuning and PEFT

This chapter explains how to change model behavior through supervised fine-tuning and parameter-efficient methods. Fine-tuning is powerful, but it is only worth doing when prompting and RAG cannot achieve the required consistency.

## What You Must Understand
- What supervised fine-tuning and instruction tuning do.
- How PEFT, LoRA, and QLoRA reduce compute cost.
- When fine-tuning is the right solution.
- Why evaluation before and after training is mandatory.

## 10.1 What Fine-Tuning Does
Fine-tuning updates model weights so the model behaves more like your target task.

Use cases:
- consistent structured output
- domain-specific wording
- extraction and classification
- format adherence

## 10.2 Full Fine-Tuning vs PEFT
- Full fine-tuning updates all or most parameters.
- PEFT updates a small set of parameters while keeping the base model mostly frozen.

Why PEFT matters:
- lower compute cost
- smaller memory footprint
- easier experimentation
- faster iteration cycles

## 10.3 LoRA and QLoRA
- LoRA adds low-rank matrices to adapt the base model.
- QLoRA combines quantization with LoRA to reduce memory use further.

These methods are practical when you want domain adaptation without full-scale training infrastructure.

## 10.4 Instruction Tuning
Instruction tuning teaches the model to follow task-oriented prompts.

Your dataset should clearly define:
- instruction
- context if needed
- expected answer format
- failure behavior if applicable

## 10.5 When Fine-Tuning Helps
Fine-tuning helps when you need:
- repeatable schema output
- domain-specific tone
- consistent extraction behavior
- policy-aware responses
- a smaller model adapted to your domain

## 10.6 Evaluation Before and After
Always measure:
- task accuracy
- format compliance
- hallucination rate
- latency
- cost

You need a baseline model before training so you can prove the improvement.

## Worked Example
If your assistant must always return JSON, fine-tuning can improve schema adherence, but validation code is still required.

## Hands-On Lab
Prepare a 20-example instruction dataset.

```python
from peft import LoraConfig

config = LoraConfig(r=8, lora_alpha=16, lora_dropout=0.1)
print(config)
```

Add for each example:
- instruction
- context
- target output
- notes on edge cases

## 10.7 How to Use in Real Projects
Fine-tuning is common in:
- support response normalization
- controlled style generation
- document extraction
- classification tasks
- domain-specific copilots

Workflow:
1. Collect baseline data.
2. Train with a small, high-quality dataset.
3. Evaluate against the baseline.
4. Deploy with monitoring.
5. Roll back if quality drops.

## 10.8 Common Pitfalls
- Fine-tuning too early.
- Poor or inconsistent labels.
- No baseline comparison.
- No post-training validation.

## 10.9 Interview Questions and Answers
Q1. Why is PEFT cheaper than full fine-tuning?
A1. It updates only a small number of parameters instead of retraining most of the model.

Q2. What kinds of tasks benefit most from fine-tuning?
A2. Repetitive tasks that require consistent style, format, or domain behavior.

Q3. Why is evaluation mandatory before deployment?
A3. Because fine-tuning can improve one behavior while damaging another, so you need objective comparison.

## 10.10 Chapter Summary
Fine-tuning is for consistency and specialization. PEFT makes it practical, but data quality, baselines, and evaluation determine whether it is actually worth the effort.
