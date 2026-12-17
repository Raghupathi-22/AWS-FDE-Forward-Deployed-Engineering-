# 17. Capstone Projects and Real-World Builds

This chapter brings the full course together. The goal is to design one complete GenAI solution that is technically sound, easy to explain, and useful in the real world.

## What You Must Understand
- How to combine prompting, retrieval, tools, safety, and deployment.
- How to choose a real business problem.
- How to present architecture and tradeoffs clearly.
- How to prove the system works with evaluation.

## 17.1 What Makes a Good Capstone
A strong capstone has:
- a real user need
- a clear success metric
- a manageable scope
- a working demo
- evaluation and safety notes

## 17.2 Recommended Project Types
1. Enterprise document Q&A assistant with citations
2. Support copilot with tool calling and escalation
3. Research assistant with search, memory, and summaries
4. HR policy assistant with approval workflow

## 17.3 Example Architecture
```text
app/
  api/
  retrieval/
  prompts/
  tools/
  tests/
  monitoring/
```

Typical flow:
1. User asks a question.
2. The system classifies intent.
3. It retrieves supporting documents.
4. It optionally calls tools.
5. It generates a grounded response.
6. It logs and evaluates the outcome.

## 17.4 How to Build the Project
Recommended build order:
1. Define the problem and success metric.
2. Build the data ingestion layer.
3. Add retrieval.
4. Add prompt generation.
5. Add tool use if needed.
6. Add safety and refusal handling.
7. Add tests and evaluation.
8. Deploy and monitor.

## 17.5 Delivery Checklist
- problem statement
- architecture diagram
- prompt design
- retrieval design
- evaluation results
- safety and privacy notes
- demo script

## 17.6 What to Show in the Demo
Your demo should show:
- input
- retrieval or tool call
- final answer
- citations or evidence
- handling of a failure case

## Hands-On Lab
Choose one project and build it end to end.

Suggested features:
- file upload or document ingestion
- semantic search
- grounded answer generation
- refusal for unsafe requests
- logs and test cases

## 17.7 Common Pitfalls
- Making the project too broad.
- Skipping evaluation.
- Not explaining tradeoffs.
- Missing a clear success metric.

## 17.8 Interview Questions and Answers
Q1. What problem does your capstone solve?
A1. It should solve a real user or business problem with a measurable benefit.

Q2. How do you prove it works?
A2. By showing evaluation results, test cases, and a working demo.

Q3. How do you keep it safe and maintainable?
A3. By using guardrails, versioning, logging, and a clear deployment process.

## 17.9 Final Checkpoint
You should be able to build and explain a complete GenAI application from input to output, including retrieval, tool use, safety, and deployment.
