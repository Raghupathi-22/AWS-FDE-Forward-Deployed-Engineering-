# 04. Prompt Engineering

This chapter explains how to write prompts that produce repeatable and useful outputs. Prompt engineering is one of the fastest ways to improve GenAI quality before you move to retrieval or fine-tuning.

## What You Must Understand
- How prompt structure changes model behavior.
- When to use zero-shot, one-shot, and few-shot prompting.
- How to design prompts for structured output.
- How prompt patterns map to real project workflows.

## 4.1 Prompt Building Blocks
A production-grade prompt often includes:
- role
- task
- context
- rules
- output format
- failure behavior

If any part is missing, the model may produce inconsistent results.

## 4.2 Zero-Shot, One-Shot, Few-Shot
- Zero-shot: only instructions.
- One-shot: one example showing the expected answer.
- Few-shot: several examples to teach style or schema.

Examples are especially helpful when the task requires:
- exact labels
- consistent tone
- repeatable schemas
- extraction from messy input

## 4.3 System and User Prompts
- System prompt: stable behavior, policy, role, and guardrails.
- User prompt: the immediate task or question.

In a real application, the system prompt should be treated like code:
- version it
- test it
- protect it

## 4.4 Structured Output
Structured output is essential when code consumes the response.

Common formats:
- JSON
- bullet lists with exact keys
- markdown tables
- CSV-like text

Rules that improve reliability:
- output only the requested format
- do not add extra commentary
- define missing-value behavior
- specify valid values for every field

## 4.5 Prompt Patterns Used in Projects
Common patterns include:
- summarization with length limits
- classification with strict labels
- extraction from documents
- transformation from informal to formal language
- policy-aware refusal
- prompt + retrieval + answer

## Worked Example
Convert meeting notes into JSON.

```python
prompt = """
You are a project coordinator.
Task: Convert the notes into JSON with keys: owner, action, due_date, priority.
Rules:
- Output only JSON.
- If a field is unknown, use null.
- Keep action short.

Notes:
The team will review the API on Friday. Priya will prepare the draft and Sam will validate tests.
"""
print(prompt)
```

## 4.6 How to Use in Real Projects
Prompt engineering is used in:
- customer support assistants
- summarization pipelines
- document extraction systems
- code-generation assistants
- triage and routing systems

Typical production flow:
1. Receive user input.
2. Normalize and classify.
3. Build a prompt with instructions and context.
4. Call the LLM.
5. Validate the output.
6. Retry or repair if needed.

## 4.7 Hands-On Lab
Write three prompts for the same task:
1. too vague
2. structured
3. production-grade with constraints

Compare results for:
- accuracy
- formatting
- completeness
- automation readiness

## 4.8 Common Pitfalls
- Mixing too many tasks into one prompt.
- Not defining output format.
- Assuming the model will infer requirements.
- Not handling failure cases.

## 4.9 Interview Questions and Answers
Q1. What makes a prompt reliable?
A1. Clear instructions, strong constraints, consistent format requirements, and examples when needed.

Q2. Why are few-shot prompts useful?
A2. They teach the model the exact style or format needed for the task.

Q3. What should go in the system prompt?
A3. Stable rules, safety behavior, and the assistant’s role should go in the system prompt.

## 4.10 Chapter Summary
Prompt engineering is the fastest lever for controlling GenAI behavior. The best prompts are specific, structured, testable, and designed for downstream use.
