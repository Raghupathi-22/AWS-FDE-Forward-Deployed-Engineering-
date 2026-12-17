# Chapter 15 Advanced Guide: Evaluation, Testing, and Observability

## Why This Chapter Matters
Without evaluation and observability, GenAI changes become guesswork.

## Evaluation Design
- Offline benchmark suites.
- Golden prompt regression sets.
- Human rubric scoring.
- Online metrics and A/B comparison.

## Operational Telemetry
Track:
- request_id
- prompt_version
- model_version
- retrieval hits
- tool calls
- latency
- token usage
- failure class

## Real-Time Project Usage
Project: Production LLM gateway monitoring.

Key dashboards:
- answer quality trend
- hallucination incident rate
- cost per request
- latency percentile distribution

## Code Pattern
```python
def log_metric(name: str, value: float) -> dict:
    return {"metric": name, "value": value}

print(log_metric("latency_ms", 320.5))
```

## Failure Modes
- No regression tests for prompt changes.
- Measuring only user satisfaction without technical metrics.
- Missing traceability for incidents.

## Interview Q&A
Q1: Why golden datasets matter?
A1: They detect regressions quickly when prompts/models/retrieval change.

Q2: What is a strong GenAI KPI set?
A2: Quality, safety, latency, cost, and reliability together.

Q3: Why observability first-class?
A3: It enables debugging, governance, and continuous optimization.
