# Chapter 09 Advanced Guide: Domain Adaptation and Synthetic Data

## Why This Chapter Matters
Domain adaptation determines whether your system works in your business context or only in demos.

## Adaptation Strategy
1. Prompt-only baseline.
2. Add retrieval for domain facts.
3. Add fine-tuning only if necessary.
4. Add synthetic data for edge coverage with review.

## Synthetic Data Governance
- Tag synthetic versus human-labeled records.
- Run quality scoring before training.
- Enforce domain expert review for critical tasks.

## Real-Time Project Usage
Project: HR assistant adaptation.

Dataset includes:
- user question
- policy context
- expected answer
- refusal examples

## Code Pattern
```python
examples = [
    {"source": "synthetic", "q": "leave balance query", "a": "Use HR portal"},
    {"source": "verified", "q": "carryover limit", "a": "10 days"},
]
print(examples)
```

## Failure Modes
- Training on unverified synthetic answers.
- Data leakage from evaluation set.
- Mixing incompatible domains.

## Interview Q&A
Q1: Why not fine-tune first?
A1: Prompting and RAG are cheaper, faster, and easier to iterate.

Q2: What makes synthetic data dangerous?
A2: It can amplify model bias and introduce non-factual patterns if unreviewed.

Q3: How to validate adaptation quality?
A3: Domain test sets, human review, and regression benchmarking.
