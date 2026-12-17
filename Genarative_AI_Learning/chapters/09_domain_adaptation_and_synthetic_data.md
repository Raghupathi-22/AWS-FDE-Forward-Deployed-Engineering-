# 09. Domain Adaptation and Synthetic Data

This chapter explains how to adapt GenAI to a real business domain. The main engineering question is always whether the problem needs prompting, retrieval, fine-tuning, or a combination.

## What You Must Understand
- How to choose the right adaptation method.
- Why synthetic data can help and when it can hurt.
- How to build domain datasets that reflect real use cases.
- How adaptation connects to product quality and cost.

## 9.1 Adaptation Decision Matrix
Use prompting when:
- the task is simple
- the behavior is mostly generic

Use RAG when:
- the answer depends on documents, policies, or current information

Use fine-tuning when:
- you need very consistent style or format
- the task is repetitive
- you have enough labeled examples

Use a combination when:
- you need both current facts and consistent output style

## 9.2 Synthetic Data
Synthetic data is generated data used to expand or bootstrap a dataset.

Useful when:
- real labels are expensive
- edge cases are rare
- you need more variety

Risky when:
- generated examples drift from reality
- the base model introduces bias
- no human review exists

## 9.3 Data Quality Rules
Good domain data should be:
- accurate
- consistent
- traceable
- representative of user behavior
- reviewed by a subject expert when possible

## 9.4 Building a Domain Dataset
Steps:
1. Collect real examples.
2. Define the output schema.
3. Clean and label.
4. Add edge cases.
5. Version the dataset.

## 9.5 Real Project Use
Domain adaptation is used in:
- HR assistants
- finance copilots
- support systems
- legal review tools
- healthcare document assistants

Example project logic:
- use RAG for policy or fact lookup
- use fine-tuning for tone or structure
- use prompts for immediate control

## Worked Example
From a leave policy document, generate Q&A pairs, then manually inspect whether the answers are faithful to the source.

## Hands-On Lab
Create 10 synthetic Q&A pairs from one policy document.

```python
synthetic_examples = [
    {"q": "How many leave days?", "a": "24 leave days per year."},
    {"q": "Where to submit leave?", "a": "Use the HR portal."},
]
print(synthetic_examples)
```

Then label each example:
- verified
- synthetic
- needs review

## Common Pitfalls
- Trusting synthetic data blindly.
- Mixing domains in one dataset.
- Not defining schema before generation.

## Interview Questions and Answers
Q1. When is RAG better than fine-tuning?
A1. When the answer depends on information that can change or must be sourced from documents.

Q2. Why is synthetic data useful?
A2. It helps bootstrap datasets and cover rare examples when labeled data is limited.

Q3. Why should domain experts review labels?
A3. Because domain correctness matters more than surface fluency.

## Chapter Summary
Domain adaptation is about choosing the simplest effective method and using data carefully. Good adaptation keeps the system grounded, maintainable, and aligned with business needs.
