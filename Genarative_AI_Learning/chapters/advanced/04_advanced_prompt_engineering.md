# Chapter 04 Advanced Guide: Prompt Engineering in Production

## Why This Chapter Matters
Prompt quality is often the highest-leverage improvement before model changes.

## Advanced Prompt Design
Production prompt template:
1. Role definition.
2. Task objective.
3. Constraints.
4. Output schema.
5. Negative instructions.
6. Failure behavior.

## Prompt Strategies
- Zero-shot for simple tasks.
- Few-shot for strict format tasks.
- Structured prompts for machine-read outputs.
- Self-critique or verification prompt for high-risk outputs.

## Real-Time Project Usage
Project: Meeting-to-action-item pipeline.

Flow:
1. Input transcript.
2. Prompt for extraction into JSON.
3. Validate schema.
4. Route tasks to ticketing tool.

## Code Pattern
```python
prompt = """
Return valid JSON with keys: owner, action, due_date, risk.
If unknown, set null.
Do not return extra text.
"""
print(prompt)
```

## Failure Modes
- Multi-task prompts with conflicting goals.
- Unbounded responses.
- No schema validation after generation.

## Interview Q&A
Q1: What makes a prompt production-grade?
A1: Clear objective, constraints, schema, and testability.

Q2: Why few-shot examples work?
A2: They anchor style and format in-context without retraining.

Q3: Why prompt versioning is required?
A3: Prompt edits change behavior and must be tracked like code.
