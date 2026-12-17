# 16. Deployment, LLMOps, and Cloud

This chapter explains how to ship and operate GenAI applications in production. The hard part is not making one good answer; it is making thousands of answers reliable, auditable, and affordable.

## What You Must Understand
- How GenAI serving differs from standard app serving.
- What LLMOps includes.
- How to design cloud-friendly deployment architecture.
- How to control latency, cost, and drift.

## 16.1 Production Concerns
Production systems must handle:
- latency
- availability
- rate limits
- security
- cost
- retries and fallbacks

## 16.2 Serving Patterns
Common serving patterns:
- direct API call to an LLM provider
- internal model gateway
- serverless wrapper around prompts and tools
- containerized inference service

## 16.3 LLMOps
LLMOps is the operational discipline for GenAI systems.

You should version:
- prompts
- retrieval settings
- tool schemas
- datasets
- model names
- evaluation results

## 16.4 Cloud Architecture
Cloud deployments often include:
- API gateway
- application service
- vector database
- object storage for documents
- logging and observability
- access controls and secrets management

## 16.5 Cost Control
Cost optimization techniques:
- cache repeated prompts or retrieval results
- use smaller models when possible
- limit context size
- stream responses
- batch non-urgent tasks

## 16.6 How to Use in Real Projects
Deployment choices depend on the workload:
- interactive chat: low latency and streaming
- batch summarization: throughput and cost
- retrieval-heavy assistants: search latency and index freshness
- enterprise workflows: auditability and access control

## Worked Example
Wrap a model call in a small service and log response time.

```python
from time import perf_counter

start = perf_counter()
result = "model output"
print(result)
print(f"latency={perf_counter() - start:.3f}s")
```

## Hands-On Lab
Design a deployment checklist with:
- security
- scaling
- logging
- rollback
- access control

## 16.7 Common Pitfalls
- Shipping without monitoring.
- No version control for prompts.
- No dev/prod separation.
- Ignoring model and retrieval drift.

## 16.8 Interview Questions and Answers
Q1. What is LLMOps?
A1. It is the operational discipline for deploying, versioning, testing, monitoring, and governing GenAI systems.

Q2. Why should prompts be versioned?
A2. Because prompt changes can change output behavior just like code changes can.

Q3. What are the main production risks in GenAI systems?
A3. Latency, cost, hallucination, drift, security, and unreliable tool behavior.

## 16.9 Chapter Summary
Deployment is where GenAI becomes a real service. Strong operational controls are what keep it useful after the demo ends.
