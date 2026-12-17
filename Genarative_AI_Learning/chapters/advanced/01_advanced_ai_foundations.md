# Chapter 01 Advanced Guide: AI Foundations for Generative AI

## Why This Chapter Matters
If this chapter is weak, every later chapter feels confusing. This chapter gives the decision-making framework to pick the right AI method in real projects.

## Deep Theory
AI is the broad discipline of machine intelligence. ML is data-driven learning. Deep learning is representation learning with neural networks. Generative AI is a modeling paradigm for synthesizing new outputs from learned distributions.

Key probabilistic view:
- Discriminative modeling: learns decision boundaries and often models P(y|x).
- Generative modeling: models data generation process and often works with P(x) or P(x|c).

## Practical Decision Framework
Use this order in projects:
1. Can deterministic logic solve this? Use rules/SQL first.
2. Need prediction with fixed labels? Use discriminative ML.
3. Need open-ended natural output? Use GenAI.
4. Need enterprise facts? Use GenAI + retrieval + tools + guardrails.

## Real-Time Project Usage
Project: Internal policy assistant.

Architecture:
1. Intent classification.
2. Retrieval from policy docs.
3. LLM answer synthesis.
4. Safety filter and citation requirement.
5. Logging and evaluation.

## Code Pattern
```python
def choose_solution(task_type: str) -> str:
    if task_type in {"deterministic", "reporting"}:
        return "rules_or_sql"
    if task_type in {"classification", "scoring"}:
        return "discriminative_ml"
    return "genai_with_retrieval"
```

## Failure Modes
- Using LLM for deterministic compliance decisions.
- No fallback when model confidence is low.
- No source grounding.

## Interview Q&A
Q1: Why not use GenAI for every problem?
A1: Cost, nondeterminism, hallucinations, and compliance risk make simpler methods better for many tasks.

Q2: What is the minimum production stack for GenAI?
A2: Prompt layer, retrieval/tool layer, safety policy layer, logging, and evaluation.

Q3: What is the key difference between discriminative and generative models?
A3: Discriminative models predict labels; generative models synthesize outputs.

## Implementation Checklist
- Problem framing complete.
- Success metrics defined.
- Safety boundary defined.
- Evaluation baseline prepared.
