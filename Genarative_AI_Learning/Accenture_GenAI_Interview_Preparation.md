# Accenture Generative AI Interview Preparation

Use this as a speaking guide for interview practice.
Important: present only work you can genuinely explain with confidence.

## 1) 60-Second Self Introduction (Interview Opening)
"I have strong experience in software and data-focused delivery, and in recent work I have focused on Generative AI solution design. I have worked on prompt engineering, RAG pipelines, evaluation frameworks, and production readiness topics like safety, latency, and cost optimization. I am comfortable with end-to-end flow: data ingestion, embedding and retrieval, orchestration, output validation, monitoring, and continuous improvement."

## 2) Most Expected Accenture GenAI Questions with Strong Answers

### Q1. What is Generative AI, and how is it different from traditional ML?
Answer:
Generative AI creates new content such as text, code, image, and audio. Traditional ML often predicts labels or scores. In practical terms, traditional ML is mostly discriminative, while GenAI is generative and open-ended.

### Q2. Explain Transformers in simple terms.
Answer:
Transformers use attention to decide which parts of input are most relevant for generating the next token. This attention mechanism handles long context better than many older sequence models and scales effectively with data and compute.

### Q3. What is RAG and why use it?
Answer:
RAG means Retrieval-Augmented Generation. Before generating an answer, the system retrieves relevant content from trusted documents. This improves factual grounding, reduces hallucinations, and gives citations.

### Q4. RAG vs Fine-tuning: when to use which?
Answer:
Use RAG when knowledge changes frequently and must stay current. Use fine-tuning when you need consistent behavior, style, or schema adherence. In enterprise systems, usually start with Prompt + RAG, then add fine-tuning only if needed.

### Q5. How do you reduce hallucinations?
Answer:
I combine high-quality retrieval, strict grounded prompts, citation requirement, low-temperature settings for factual tasks, output validation, and abstain behavior when evidence is missing.

### Q6. What is prompt injection and how do you defend?
Answer:
Prompt injection is when untrusted input tries to override system behavior. Defenses include treating retrieved text as data, not instructions; strict tool permissions; content sanitization; and policy checks before tool/action execution.

### Q7. What metrics do you track for a GenAI app?
Answer:
Quality metrics (factuality, citation correctness, format compliance), safety metrics (refusal correctness, policy violations), and operational metrics (latency, token usage, cost/request, error rate).

### Q8. How do you evaluate GenAI systems?
Answer:
I use offline golden test sets plus online monitoring. Every prompt/model/retrieval change goes through regression tests. For critical workflows, I add human review scoring as well.

### Q9. How do you design chunking strategy?
Answer:
Chunk by semantic boundaries like headings and paragraphs, tune size and overlap by document type, then validate retrieval with recall-at-k and answer quality. Chunking is one of the strongest factors in RAG performance.

### Q10. Why vector DB? Which considerations matter?
Answer:
Vector DB enables semantic nearest-neighbor retrieval at scale. Key considerations: index type, metadata filters, access control, freshness/re-indexing, and retrieval latency.

### Q11. How do you control cost in production?
Answer:
I use model routing (small vs large model), context optimization, caching, batched processing for non-urgent requests, and token/latency observability with alerting.

### Q12. What are key GenAI security risks?
Answer:
Prompt injection, data leakage, tool abuse, unsafe outputs, and compliance violations. Mitigation requires layered controls, not prompt-only controls.

### Q13. What is LLMOps?
Answer:
LLMOps is operating GenAI in production with versioning, testing, deployment gates, monitoring, rollback, and governance.

### Q14. When should we use agents?
Answer:
Use agents when tasks need multi-step planning and tool orchestration. Avoid agents for simple deterministic workflows where fixed pipelines are safer and cheaper.

### Q15. How do you ensure enterprise readiness?
Answer:
By implementing security controls, governance, observability, regression testing, role-based access, audit logs, and cost-performance SLOs.

## 3) Project-Specific Interview Script (GenAI)

Use this STAR-style format.

### Project Example 1: Enterprise Policy Assistant (RAG)
Situation:
Employees asked policy questions; responses were slow and inconsistent.

Task:
Build a reliable internal GenAI assistant with citation-based answers.

Actions I took:
1. Defined architecture: ingestion -> chunking -> embeddings -> vector retrieval -> grounded generation.
2. Added metadata filtering (department/source/date) to improve relevance.
3. Implemented prompt template requiring citation and no-answer fallback when context missing.
4. Added evaluation set for top policy questions and tracked quality + latency.
5. Added safety filters and response validation for sensitive queries.

Result:
Improved response consistency, reduced unsupported answers, and enabled traceable policy citations.

How to explain what you did technically:
- I designed retrieval strategy and prompt grounding.
- I tuned chunking and top-k retrieval.
- I set up evaluation and monitoring dashboards.
- I defined fail-safe behavior for low-confidence responses.

### Project Example 2: Support Copilot with Tool Calling
Situation:
Support team needed faster resolution with ticket context.

Task:
Build a copilot that can answer from KB and call ticket tools.

Actions I took:
1. Built intent router for query types (KB-only vs ticket-action).
2. Added tool calling for ticket status lookup and ticket creation.
3. Implemented strict tool schema and argument validation.
4. Added policy checks to prevent unsafe/unauthorized actions.
5. Monitored tool latency, failure rates, and response quality.

Result:
Faster support assistance and better actionability with controlled automation.

How to explain what you did technically:
- I implemented orchestration between retrieval and tool execution.
- I enforced structured outputs and tool-safe boundaries.
- I added observability for tool and model behavior.

## 4) "What did you do exactly?" Ready Answers

### If asked: What was your exact contribution?
Answer:
I worked on solution orchestration and quality engineering: prompt design, retrieval tuning, chunking strategy, evaluation suite, guardrail logic, and production monitoring setup.

### If asked: Did you train models from scratch?
Answer:
No, I focused on application-layer GenAI engineering: RAG architecture, prompt workflows, tool integration, and operational reliability.

### If asked: What was most difficult?
Answer:
Balancing retrieval quality with latency and controlling hallucinations for ambiguous user questions. We solved this using better chunking, metadata filters, reranking, and strict grounded prompts.

## 5) Behavioral + Leadership Questions (Likely)

### Q: Tell me about a challenge in your GenAI project.
Answer structure:
- Problem: retrieval mismatch and inconsistent answers.
- Action: built test set, tuned chunking/retrieval, added guardrails.
- Result: more stable and explainable outputs.

### Q: How do you handle ambiguity in GenAI requirements?
Answer:
I define measurable acceptance criteria early: quality metric, latency target, and safety policy requirements. Then I iterate with pilot users and regression checkpoints.

### Q: How do you collaborate across teams?
Answer:
I work with domain experts for data quality, security/compliance for controls, and product teams for KPI alignment and rollout readiness.

## 6) Rapid Revision Notes for Tonight
1. Memorize Q1-Q15 concise answers.
2. Practice one RAG project story and one tool-calling project story.
3. Draw architecture once on paper and explain it verbally.
4. Prepare 2-minute deep-dive on evaluation + hallucination control.
5. Rehearse confident, clear, short answers.

## 7) High-Impact Closing Statement
"I focus on building reliable GenAI systems, not just demos. My approach is grounded retrieval, safe orchestration, measurable evaluation, and production operations discipline."

## 8) Last-Minute Do and Do Not
Do:
- Keep answers structured: definition -> approach -> tradeoff -> outcome.
- Mention quality, safety, and cost together.
- Give one concrete project example for every major topic.

Do Not:
- Claim model training depth if you cannot explain it.
- Say "prompt engineering alone solves hallucination".
- Ignore evaluation and governance in answers.
