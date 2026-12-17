# Accenture Custom Software Engineer - Interview Questions and Model Answers

## How To Use This File
- These answers are written in interview style (about 45-90 seconds each).
- Use STAR format for behavioral answers: Situation, Task, Action, Result.
- Customize examples with your real project names, metrics, and tools.

## Technical Questions and Answers

### 1) How would you design a highly scalable, low-latency Java microservice for a mission-critical flow?
**Model answer:**
I start by defining clear SLOs such as p95 latency, throughput, and error budget. Then I design a stateless Spring Boot service with horizontal scaling behind a load balancer. For low latency, I use connection pooling, async I/O where useful, caching for hot reads, and careful DB indexing. For reliability, I implement timeouts, retries with backoff, circuit breaker, idempotency, and distributed tracing. I also add health checks, autoscaling policies, and performance testing before release. Finally, I monitor p95/p99 latency and tune continuously based on production telemetry.

### 2) What OOD and SOA principles do you apply most in enterprise Java systems?
**Model answer:**
I rely heavily on SOLID and clean boundaries. Single Responsibility keeps classes focused, and Dependency Inversion improves testability and flexibility. In SOA or microservices, I enforce strong contract boundaries, loose coupling, and high cohesion. I avoid shared database anti-patterns and integrate through APIs and events. I also use domain-driven naming so services map to business capabilities, which reduces ambiguity and makes scaling teams easier.

### 3) How do you break a monolith into microservices while avoiding distributed transaction issues?
**Model answer:**
I do it incrementally using the strangler pattern. First, I identify bounded contexts and move one business capability at a time. Instead of distributed ACID transactions, I use eventual consistency with saga orchestration/choreography and idempotent consumers. I also adopt outbox pattern for reliable event publishing. During migration, I maintain contract compatibility and use shadow traffic or canary rollout to validate behavior before full cutover.

### 4) How have you used Spring Boot and React together in production?
**Model answer:**
I used Spring Boot for backend APIs and React for a responsive UI. We standardized API contracts with OpenAPI and DTO validation, and handled auth with JWT and role-based checks. On the frontend, we managed state with React Query and component isolation. We optimized UX with pagination, lazy loading, and robust error handling. CI pipelines ran both backend and frontend tests, and we used versioned deployments to avoid integration regressions.

### 5) How do you design REST APIs for backward compatibility and versioning?
**Model answer:**
I treat API contracts as products. I avoid breaking changes, prefer additive fields, and deprecate in phases with clear timelines. For major contract changes, I use explicit versioning like /v1 and /v2. I also maintain schema validation and contract tests so consumers are protected. Good documentation and change communication are critical, especially across multiple teams and external clients.

### 6) What is your approach to CI/CD on AWS or Azure for Java full-stack apps?
**Model answer:**
I create a pipeline with stages: build, unit test, code quality scan, security scan, package, deploy, and post-deploy verification. For Java, Maven build and test run in CI, then artifacts are containerized and pushed to registry. Deployment uses blue/green or canary with rollback gates. I keep environment-specific config externalized and secrets managed in cloud secret stores. The goal is fast, safe, and repeatable delivery.

### 7) Describe a production incident you debugged in a distributed system.
**Model answer:**
In one incident, checkout API latency spiked and error rates increased. I correlated logs, traces, and metrics, and found a downstream dependency timeout caused retry storms. I mitigated quickly by tightening timeout budgets and reducing retry amplification. Then we added circuit breakers and fallback behavior, and tuned thread pools. Result was stable service and improved p95 latency. We documented an SOP so similar incidents are resolved faster.

### 8) How do you implement unit, integration, and performance testing for Java services?
**Model answer:**
I structure testing as a pyramid. Unit tests cover core logic with JUnit and Mockito. Integration tests validate DB, messaging, and API behavior, often with Testcontainers. Performance testing runs separately using realistic workloads and target SLOs. I add contract tests for APIs and include test gates in CI. This balance gives fast feedback while still validating real-world behavior.

### 9) What resilience patterns do you use and when?
**Model answer:**
I use timeout first, then controlled retries with exponential backoff and jitter for transient failures. Circuit breaker prevents cascading failures when dependencies degrade. Bulkheads isolate resource pools to protect critical paths. Idempotency keys prevent duplicate side effects for retried requests. Combined with observability and clear fallback paths, these patterns significantly improve production stability.

### 10) How do you secure a Java full-stack application end-to-end?
**Model answer:**
I secure across layers: authentication and authorization, secure coding, transport security, and runtime controls. I use OAuth2/JWT with least privilege, validate all inputs, and sanitize outputs. Secrets never go in code, only in managed vaults. I enforce dependency scanning and static analysis in CI, enable audit logging, and apply secure headers and rate limits at gateway. Security is built in from design stage, not patched later.

### 11) When do you choose SQL vs NoSQL?
**Model answer:**
I choose SQL for strong consistency, complex joins, and transactional workflows. I choose NoSQL for high write throughput, flexible schema evolution, and large-scale key/value or document access patterns. In many enterprise systems, a polyglot model works best: SQL for core transactional data and NoSQL for specific high-scale workloads. The key is matching data model to access pattern and SLOs.

### 12) How would you integrate an event bus like Pulsar or Kafka?
**Model answer:**
I define clear event contracts with schema versioning, partition strategy, and key choice based on ordering requirements. Producers publish from outbox to guarantee consistency, consumers are idempotent and handle retries/DLQ. I also monitor consumer lag, throughput, and poison messages. This approach enables decoupled services and better scalability without sacrificing reliability.

### 13) If Snowflake is part of architecture, how do you design service-to-analytics flow?
**Model answer:**
I avoid direct OLTP queries for analytics. Instead, services emit domain events to a streaming layer, and data pipelines transform/load into Snowflake. I use curated models and data quality checks before business reporting. This keeps operational systems fast while providing trustworthy analytical insights. Governance, lineage, and access control are also essential.

### 14) Tell me about a time you led architecture/code reviews and mentored juniors.
**Model answer:**
I led a team delivering a new service where code quality initially varied. I introduced structured review checklists for design, correctness, performance, and security. I paired with junior developers on critical PRs and gave concrete feedback with examples. Over a few sprints, review cycle time improved and defect leakage dropped. Mentoring was effective because it was continuous and practical, not only theoretical.

### 15) How do you balance short-term delivery pressure with long-term architecture quality?
**Model answer:**
I separate must-have delivery from planned technical health. For urgent features, I still enforce minimum quality gates and observability. I capture debt transparently and schedule remediation with impact-based prioritization. I also propose phased designs so we deliver quickly now but avoid costly rewrites later. This keeps business velocity while protecting platform sustainability.

### 16) Give an example where you drove a technical decision across cross-functional teams.
**Model answer:**
We had conflicting preferences for synchronous vs event-driven integration across product and engineering teams. I facilitated decision sessions with clear criteria: latency, reliability, team ownership, and cost. We reviewed trade-offs and selected hybrid architecture with explicit boundaries. By aligning on outcomes and accountability, we avoided prolonged debate and delivered on time.

### 17) How do you measure productivity impact from AI/LLM modernization?
**Model answer:**
I define measurable baselines first: PR cycle time, defect escape rate, MTTR, and developer lead time. Then I run controlled adoption of AI workflows in coding, testing, and documentation. I measure quality-adjusted productivity, not just output volume. If speed improves but defect rate worsens, I adjust usage patterns and governance. The goal is durable business impact, not vanity metrics.

### 18) Where can LLMs safely help in software delivery, and where should they not?
**Model answer:**
LLMs help in boilerplate generation, test case suggestions, refactoring assistance, documentation, and support triage. They should not be blindly trusted for security-sensitive logic, architecture decisions without review, or regulatory interpretations. I treat LLM output as a draft that needs engineering validation. Guardrails, code review, and policy checks are mandatory.

### 19) How do you maintain urgency in agile without sacrificing quality?
**Model answer:**
I use small increments, clear acceptance criteria, and strict definition of done. We optimize for frequent delivery with built-in quality gates, not delayed hardening. I focus teams on high-impact work and remove blockers quickly. Urgency works best when priorities are clear and feedback loops are short.

### 20) How do you explain complex technical choices to non-technical stakeholders?
**Model answer:**
I translate technical options into business outcomes: speed, risk, cost, and customer impact. I avoid jargon and provide clear alternatives with recommendation and rationale. I also communicate trade-offs and timeline implications upfront so decisions are informed. This builds trust and avoids last-minute surprises.

## Behavioral Questions Mapped To Winning Way

### 21) Communicate with Clarity - Tell me about a time your clear communication prevented a delivery risk.
**Model answer:**
In one release, dependencies were unclear across teams and timelines were slipping. I created a one-page dependency map with owners, deadlines, and decision points, then ran short daily syncs. This exposed two hidden blockers early and we resolved them before the release window. The project shipped on time with fewer escalations.

### 22) Act with Urgency - Describe a situation where you had limited time and made the right trade-off.
**Model answer:**
A production issue required fast mitigation during peak traffic. I prioritized a safe rollback plus a minimal patch instead of a full redesign. After stabilizing, we scheduled permanent fixes in the next sprint. This protected customers immediately and still addressed root cause properly.

### 23) Work with Purpose - Give an example where team outcome mattered more than personal preference.
**Model answer:**
I preferred one technical stack, but another option aligned better with team expertise and supportability. I supported the team decision, contributed migration guidelines, and helped accelerate adoption. The result was faster delivery and lower maintenance overhead.

### 24) Drive to Decision - Tell me about a time you cut through prolonged technical debate.
**Model answer:**
Two teams debated architecture for weeks. I proposed a decision framework with deadline, success criteria, and accountable owner. We compared options against criteria and made a time-bound decision. This reduced uncertainty and allowed execution to move forward.

### 25) Own the Outcome - Describe a commitment you made and how you ensured delivery.
**Model answer:**
I committed to improving API reliability before a customer launch. I defined milestones for resilience features, testing, and observability, and tracked weekly metrics. We met launch date with improved error rates and clear runbooks for support. I stayed responsible through post-launch stabilization as well.

## Quick Postman Practice Prompts

### Prompt A
Design and explain an endpoint strategy for backward-compatible API evolution in a multi-team enterprise.

### Prompt B
Explain how you would debug latency regression in a distributed Java service running on cloud.

### Prompt C
Describe an architecture that combines transactional services, event bus, and Snowflake analytics.

## Final Interview Tips
- Add real numbers in answers: latency reduction, cost savings, deployment frequency, MTTR.
- Keep each answer structured: context, action, measurable result.
- For leadership questions, emphasize mentoring, ownership, and decision clarity.
- For AI modernization questions, focus on measurable impact plus governance.
