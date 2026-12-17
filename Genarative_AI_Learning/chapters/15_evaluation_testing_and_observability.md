# 15. Evaluation, Testing, and Observability

This chapter teaches how to measure whether a GenAI system actually works. Good evaluation is a product capability, not a last-minute test.

## What You Must Understand
- Why GenAI evaluation is harder than normal ML evaluation.
- What to measure for different use cases.
- How to build regression tests for prompts and retrieval.
- Why observability is required in production.

## 15.1 Why Evaluation Is Hard
GenAI outputs can be:
- open-ended
- context dependent
- subjective
- sensitive to prompt wording

That means classic accuracy is often not enough.

## 15.2 What to Measure
Depending on the use case, measure:
- factual correctness
- format compliance
- citation quality
- refusal correctness
- hallucination rate
- latency
- token cost

## 15.3 Golden Test Sets
Golden sets are curated prompts with expected outcomes.

Use them to catch regressions when you change:
- prompts
- retrieval logic
- model versions
- tool behavior

## 15.4 Observability
Good logs usually include:
- request id
- prompt version
- model version
- retrieval results
- tool calls
- final output
- latency and tokens

## 15.5 How to Use in Real Projects
In a project, evaluation should run in two places:
- offline before release
- online after deployment

You want to compare:
- baseline prompt versus new prompt
- old retrieval pipeline versus new retrieval pipeline
- model version A versus model version B

## Worked Example
If a new prompt suddenly changes the tone or output schema, regression tests should catch it before users do.

## Hands-On Lab
Build a small test suite that checks output format and answer quality.

```python
def check_answer(text):
    return "yes" if len(text) > 0 else "no"

print(check_answer("sample answer"))
```

Extend it to check:
- JSON validity
- refusal phrase presence
- citation presence

## 15.6 Common Pitfalls
- Measuring only accuracy.
- No prompt versioning.
- No trace logs.
- Ignoring latency and cost.

## 15.7 Interview Questions and Answers
Q1. Why is accuracy alone not enough?
A1. Because many GenAI tasks have multiple valid answers and need format, grounding, safety, and latency checks too.

Q2. What is a golden test set?
A2. A set of curated inputs with expected outputs used for regression testing.

Q3. What should you log for observability?
A3. Prompt version, model version, retrieval results, tool calls, latency, token usage, and final output.

## 15.8 Chapter Summary
Evaluation and observability make GenAI maintainable. Without them, you cannot know whether changes improved or damaged the system.
