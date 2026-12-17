# Interview Preparation: Raghupathi Banoth
Profile: Senior Software Engineer | Java Full Stack | GenAI Engineer | AI/ML
Target: 8+ years experience (see Part 1 for the timeline check, this matters)

---

## Part 0: Resume Review (Read This First)

### 0.1 Critical issue: the "8+ years" claim does not match your dates
Your listed roles:

| Company | Period | Duration |
|---|---|---|
| Cognizant | 27 Feb 2020 - 29 Sep 2022 | ~2 yr 7 mo |
| LTIMindtree | 30 Sep 2022 - 25 Feb 2025 | ~2 yr 5 mo |
| Wipro | 28 Feb 2025 - Present (Dec 2026) | ~1 yr 9 mo |
| **Total** | Feb 2020 - Dec 2026 | **~6 yr 9 mo** |

A recruiter or interviewer will calculate this in seconds. "8+ years" on the resume while the dates show ~6.8 years is the most likely reason for screening rejections, and it damages trust for the rest of the process.

**Fix (choose one):**
1. Change the headline to **"6+ years"** (accurate), and state "8 years" only if you have earlier relevant experience. Add that role with dates (company, title, period) to the resume.
2. If you have pre-2020 experience (internship, earlier job, freelance), add it with dates. Then "8+ years" becomes defensible.
3. Keep the per-skill numbers only where they are true: "8 years Java" is only true if your Java work started before 2019. Reduce to the verifiable period.

The same applies to "5 years AWS", "4 years React", and "3 years GenAI". Each must be provable from dates on your resume. Interviewers ask "when did you first use Lambda?" and check it against the timeline.

### 0.2 Other issues to fix

| # | Issue | Why it hurts | Fix |
|---|---|---|---|
| 1 | No **Education** section | ATS and recruiters filter on degree. Missing = auto-reject in many pipelines. | Add degree, university, year. |
| 2 | Headline lists 4 titles: "Senior SE / Java Full Stack / GenAI Engineer / AI-ML Engineer" | Looks unfocused; ATS keyword match is weaker. | Use one headline: **"Senior Software Engineer | Java & Spring Boot | GenAI (AWS Bedrock, LangChain, RAG)"** |
| 3 | "Senior Software Engineer and Team Lead" at LTIMindtree | Title is fine, but "Team Lead" plus "Senior" with 6 years is a level question. Be ready to defend it. | Keep, and be ready to explain the scope (5 reports, Veracode program). |
| 4 | "Expert in Java 17, Spring Boot..." | "Expert" is an overclaim for interviewers. | Use "Strong hands-on experience in". |
| 5 | LinkedIn line reads "In: - Raghupathi-banoth-a135531a2" | Broken/unclear link. | Use full URL: linkedin.com/in/raghupathi-banoth-a135531a2 |
| 6 | "AWS Certified Generative AI Developer - Professional" | I could not verify this credential name in AWS's current certification list. A wrong cert is a red flag. | Verify on Credly/AWS. Add credential ID and verification link. Remove if not verifiable. |
| 7 | "Amazon Bedrock" appears twice (skills + AI skills); "amazon" lowercase | Repetition, minor. | Keep once in AI section, fix casing. |
| 8 | Typos/spacing: "Microservices,REST", "Prompt    Engineering", "Genarative" (folder name) | Looks careless. | Fix spacing. |
| 9 | Metrics like "30% productivity through AI-assisted engineering" | Vague, hard to defend in interview. | Replace with a concrete measurable item or remove. |
| 10 | No location, work authorization, or current/expected CTC | Recruiters need this to shortlist. | Add location, notice period (see 0.3), and visa status if relevant. |
| 11 | Projects: "Sanction Optum", "Delta Payments" | Client names may be under NDA. | Keep as-is only if your employer allows; otherwise use "US healthcare client" / "payments client". |

### 0.3 Why you may not be getting calls (90-day notice period)
- A **90-day notice** is long. Many recruiters filter out candidates above 30-60 days, especially for contract-to-hire or urgent roles.
- **Fix:**
  - If you are **serving notice** or can negotiate, state the last working day clearly (e.g., "Available from [date]").
  - Ask your current employer for a shorter notice or buyout. Some companies accept 30-60 days.
  - Mention in the first line of your profile/LinkedIn: "Immediate joiner / 30-day notice" (only if true).
  - Apply to roles where your notice period is acceptable (filter job posts that say "immediate joiner" less; target "30-60 days" roles).
- Notice period is **not** the only reason. The date mismatch (0.1) and missing Education (0.2 #1) are more likely to cause silent rejections.

### 0.4 Suggested headline and summary (replace current)
**Headline:** Senior Software Engineer | Java, Spring Boot, Microservices | AWS | GenAI (Bedrock, LangChain, LangGraph, RAG)

**Summary (edit the years to match your real timeline):**
Senior Software Engineer with 6+ years of experience building enterprise Java and cloud-native systems for healthcare and payments. Strong hands-on experience with Java 17, Spring Boot, Microservices, ReactJS, SQL, and AWS (Lambda, Step Functions, API Gateway, S3, IAM). Built GenAI solutions on AWS Bedrock using LangChain, LangGraph, RAG, and FAISS, with guardrails for secure enterprise use. Led a team of 5 engineers and a Veracode remediation program.

---

## Part 1: Interview Process Overview (Expected Rounds)

For a Senior / Lead role with GenAI focus, expect:

| Round | Duration | Focus |
|---|---|---|
| 1. Recruiter / HR screen | 20-30 min | Background, notice period, CTC, location, why leaving |
| 2. Technical round 1 | 60 min | Java, Spring Boot, Microservices, SQL, Hibernate |
| 3. Technical round 2 | 60 min | AWS (Lambda, Step Functions, IAM, API Gateway), system design |
| 4. GenAI / AI round | 45-60 min | RAG, LangChain, LangGraph, FAISS, Bedrock, guardrails, MCP |
| 5. Coding round | 45-60 min | DSA or practical Java/Python coding (live) |
| 6. Frontend / Full stack (if asked) | 30-45 min | ReactJS, state management, performance |
| 7. Managerial / Behavioral | 30-45 min | Team lead, conflict, ownership, failures |
| 8. HR / Offer | 20-30 min | Salary, notice, joining date, offer |

---

## Part 2: Round 1: Recruiter / HR Screen

**Q: Tell me about yourself.**
Answer (about 90 sec):
> I'm a Senior Software Engineer with 6+ years building enterprise Java and cloud applications. At Cognizant I built Spring REST APIs handling 10K+ daily requests and AWS Lambda workflows. At LTIMindtree I led modernization of order management services, automated CI/CD (40% faster releases), and led Veracode remediation (85% reduction in critical findings). I now work at Wipro, where I build GenAI solutions on AWS Bedrock with LangChain, LangGraph, and RAG, which cut manual research effort by 60%. I'm looking for a role where I can combine backend engineering and GenAI.

**Q: Why are you looking to move?**
> Looking for a role with stronger GenAI ownership and product impact (or a bigger scope). Keep it positive. Never criticize your employer.

**Q: What is your notice period?**
> "My notice period is 90 days. My last working day is [date]. I'm happy to discuss whether we can align on an earlier start if the role is urgent."
(Do not lie about notice. Background checks confirm dates.)

**Q: Your experience is 8 years, but I see 2020-2026. Can you clarify?**
This question WILL come if the resume says 8 years. Be ready:
> "My professional experience started in February 2020, so it's about 6.5 years of full-time engineering. [If you have earlier experience: 'Including earlier internship/project work, I have ~8 years of hands-on development.'] I'll correct the resume headline to match."
Be honest. Do not argue.

**Q: What is your current CTC / expected CTC?**
Give a range with research (Glassdoor/levels.fyi, role-based). Example: "Current CTC is X; I'm targeting Y based on the scope (Senior/Lead, GenAI)."

**Q: Are you open to relocation / hybrid / WFH?**
Answer with your real constraints.

---

## Part 3: Round 2: Core Java / Spring Boot / Microservices

### 3.1 Java 17 (expect these)
- **Q: What's new in Java 17 vs Java 8?** Records, sealed classes, pattern matching for `instanceof`, text blocks, switch expressions (preview/standard), `var`.
- **Q: Records vs classes?** Records are immutable data carriers; auto-generate equals/hashCode/toString/accessors. Use for DTOs.
- **Q: Streams: difference between `map` and `flatMap`?** `map` = 1:1 transform; `flatMap` flattens nested streams.
- **Q: `Optional` best practices?** Use as return type, avoid `get()` without check, use `orElseThrow`, `map`, `ifPresent`. Don't use as field/parameter.
- **Q: HashMap internals?** Array of buckets, hash, collisions in linked list, converted to tree when bucket > 8 (Java 8+). Resize at load factor 0.75.
- **Q: `equals` and `hashCode` contract?** Equal objects must have equal hashCodes. Override both together.
- **Q: String vs StringBuilder vs StringBuffer?** Immutable / not thread-safe mutable / synchronized mutable.
- **Q: Checked vs unchecked exceptions?** Checked must be declared or caught; unchecked (RuntimeException) need not be.
- **Q: `volatile` vs `synchronized`?** volatile = visibility, not atomicity. synchronized = mutual exclusion + visibility.
- **Q: `CompletableFuture` usage?** Async composition, `thenApply`, `thenCompose`, `allOf`, timeouts.

### 3.2 Spring Boot
- **Q: How does Spring Boot auto-configuration work?** `@EnableAutoConfiguration` loads `AutoConfiguration.imports` (Boot 2.7+/3.x); conditional annotations (`@ConditionalOnClass`, `@ConditionalOnMissingBean`) decide beans.
- **Q: Bean lifecycle?** Instantiate, populate dependencies, `BeanNameAware`/`ApplicationContextAware`, `@PostConstruct`, init, use, `@PreDestroy`, destroy.
- **Q: `@Component` vs `@Service` vs `@Repository` vs `@Controller`?** Same stereotype; `@Repository` adds exception translation; `@Controller` for MVC; `@RestController` = `@Controller` + `@ResponseBody`.
- **Q: Singleton vs prototype scope?** Singleton = one per container (default). Prototype = new per request. Watch out: singleton injecting prototype needs `ObjectProvider` or proxy.
- **Q: `@Transactional` internals and pitfalls?** Proxy-based. Self-invocation bypasses proxy (no transaction). Default rollback on unchecked exceptions only. Use `readOnly=true` for reads. Propagation: REQUIRED, REQUIRES_NEW, etc.
- **Q: Lazy vs eager loading and N+1 problem?** Lazy default for `@OneToMany`. N+1 fix: `JOIN FETCH`, `@EntityGraph`, batch size.
- **Q: JPA `save()` on existing vs new entity?** `merge` vs `persist`. Spring Data decides by `isNew` (id null / version).
- **Q: How do you secure REST APIs?** Spring Security filter chain, JWT/OAuth2 resource server, method security `@PreAuthorize`, CSRF for browser apps, CORS config.
- **Q: Exception handling?** `@ControllerAdvice` + `@ExceptionHandler`, `ProblemDetail` (RFC 7807) in Spring 6.
- **Q: Validation?** `@Valid`, `@NotNull`, `@Size`, custom validators, group validation.
- **Q: Actuator and observability?** `/actuator/health`, metrics via Micrometer, tracing (OpenTelemetry/Sleuth in older versions).

### 3.3 Microservices (you re-architected monolith; expect depth)
- **Q: How did you split the monolith into microservices?** Domain-driven design: bounded contexts, strangler fig pattern, shared DB avoided, API-first contracts.
- **Q: How do services communicate?** Sync REST/gRPC; async via Kafka/SQS/SNS. Choose based on coupling and latency needs.
- **Q: Distributed transactions?** Saga pattern (choreography or orchestration), compensating actions. 2PC is avoided.
- **Q: Idempotency?** Idempotency keys, dedupe table, upserts. Critical for payments and retries.
- **Q: Circuit breaker, retry, timeout?** Resilience4j: CircuitBreaker, Retry, Bulkhead, RateLimiter. Set timeouts on every call.
- **Q: API gateway vs service mesh?** Gateway = edge (auth, routing, rate limit). Mesh = service-to-service (mTLS, retries, observability). AWS API Gateway in your case.
- **Q: How do you handle versioning of APIs?** URI versioning (`/v1/`), header versioning, backward-compatible changes, consumer-driven contract tests (Pact).
- **Q: Kafka basics?** Topics, partitions, consumer groups, offsets, at-least-once vs exactly-once, DLQ for poison messages.
- **Q: Improved SQL/Hibernate response time by 25%: how?** Typical answer: indexes, removed N+1, projections (DTO), pagination, query plan analysis (EXPLAIN), caching.

### 3.4 SQL / DB
- **Q: Index types and when they hurt?** B-tree default; too many indexes slow writes; composite index column order matters (leftmost prefix).
- **Q: Explain JOIN types.** INNER, LEFT, RIGHT, FULL, CROSS, self join.
- **Q: Isolation levels?** READ UNCOMMITTED, READ COMMITTED, REPEATABLE READ, SERIALIZABLE; anomalies: dirty read, non-repeatable read, phantom.
- **Q: Oracle vs PostgreSQL differences you've used?** Sequences, `NUMBER` vs `NUMERIC`, `ROWNUM` vs `LIMIT`, `FETCH FIRST`.
- **Q: DynamoDB design?** Partition key + sort key design, access patterns first, avoid hot partitions, GSI/LSI, single-table design.

---

## Part 4: Round 3: AWS (5 years claim: expect depth)

- **Q: Lambda cold start and how to reduce it?** Provisioned concurrency, smaller packages, SnapStart (Java), avoid heavy init in handler, reuse connections.
- **Q: Lambda limits?** 15 min timeout, 10 GB memory max, payload 6 MB sync / 256 KB async, ephemeral storage.
- **Q: Step Functions: Standard vs Express?** Standard = long, exactly-once, audit. Express = high volume, at-least-once, cheaper.
- **Q: Step Functions error handling?** `Retry`, `Catch`, state machine timeouts, `waitForTaskToken` for human-in-loop.
- **Q: API Gateway: REST vs HTTP API?** HTTP API cheaper and faster; REST API has more features (usage plans, API keys, WAF integration).
- **Q: IAM: least privilege, role vs user, policy evaluation?** Explicit deny wins; resource-based vs identity-based policies; use IAM roles for Lambda; permission boundaries.
- **Q: VPC for Lambda?** Needed for private resources; NAT for outbound; VPC endpoints for S3/DynamoDB; ENI cold start impact (fixed in newer versions).
- **Q: S3 security and performance?** Bucket policies, encryption (SSE-KMS), presigned URLs, lifecycle rules, prefix partitioning.
- **Q: CloudWatch: logs, metrics, alarms?** Structured logging, metric filters, X-Ray for tracing.
- **Q: How did you achieve SOC2-aligned IAM/VPC controls?** Least privilege policies, security groups, private subnets, encryption at rest/in transit, audit logging with CloudTrail, access reviews.

### 4.1 AWS system design question (common)
**Q: Design a serverless document processing pipeline on AWS.**
Outline:
1. Upload to S3 (presigned URL from API Gateway + Lambda).
2. S3 event -> EventBridge or SQS (buffer, DLQ).
3. Step Functions orchestrates: validate -> extract (Textract) -> classify -> embed -> store vector.
4. Store metadata in DynamoDB; vectors in OpenSearch / FAISS index in S3.
5. Monitoring: CloudWatch alarms, X-Ray, DLQ alerts.
6. Security: IAM least privilege, KMS encryption, VPC endpoints.
7. Scaling: Lambda concurrency limits, SQS batch size, reserved concurrency.

---

## Part 5: Round 4: GenAI / AI (your differentiator; expect strong focus)

This is where your resume gets you selected or rejected. Practice these deeply.

### 5.1 RAG
- **Q: Explain RAG end to end.** Ingest -> chunk -> embed -> index -> retrieve (top-k) -> rerank (optional) -> prompt with context -> generate -> cite sources.
- **Q: How did you chunk documents?** Fixed-size with overlap vs semantic/structure-aware (headings, paragraphs). Mention chunk size tradeoffs (e.g., 500-1000 tokens, 10-20% overlap) and that you tuned it on eval set.
- **Q: What embedding model did you use and why?** Name the model you actually used (e.g., Titan Embeddings on Bedrock). Explain dimension, cost, latency.
- **Q: Why FAISS?** In-memory/local ANN index, fast similarity search, works offline, no managed service cost. Tradeoff: no built-in metadata filtering/persistence like OpenSearch/pgvector.
- **Q: FAISS index types?** Flat (exact), IVF (inverted file, needs training), HNSW (graph, fast recall). `IndexFlatL2`, `IndexFlatIP` (cosine with normalized vectors).
- **Q: How do you reduce hallucinations in RAG?** Grounded prompt ("answer only from context, say 'I don't know'"), citations, low temperature, retrieval quality, output validation, eval with faithfulness metrics.
- **Q: How do you evaluate RAG?** Retrieval: recall@k, MRR, precision@k. Generation: faithfulness, answer relevance, context precision (RAGAS). Human eval for sample.
- **Q: Hybrid search?** BM25 (keyword) + vector; reciprocal rank fusion.
- **Q: How do you handle stale documents?** Versioning, incremental ingest, delete/update by doc ID in index.

### 5.2 LangChain / LangGraph
- **Q: LangChain vs LangGraph?** LangChain = building blocks (chains, retrievers, tools). LangGraph = stateful graph orchestration with cycles, checkpoints, human-in-loop. Good for multi-agent flows.
- **Q: How does your multi-agent LangGraph work?** Nodes = agents/tools; state object passed; conditional edges route; supervisor pattern; termination conditions; max iterations to prevent loops.
- **Q: How did you improve decision turnaround by 35%?** Parallel node execution, caching, smaller models for simple steps, early termination, removing redundant LLM calls.
- **Q: Memory in agents?** Short-term (state/checkpoint), long-term (vector store/DB). Trimming context windows.
- **Q: Tool calling?** Define tool schema (JSON), LLM returns tool call, execute, feed result back. Validate arguments.

### 5.3 AWS Bedrock
- **Q: Why Bedrock?** Managed access to multiple FMs (Claude, Titan, Llama), no infra, IAM integration, data not used for training, VPC/PrivateLink, guardrails built in.
- **Q: Bedrock Knowledge Bases vs custom RAG?** Knowledge Bases = managed ingestion/retrieval. Custom gives control over chunking, reranking, and metadata filters.
- **Q: Bedrock Guardrails?** Content filters, denied topics, PII redaction, word filters, grounding checks. Combine with custom guardrails.
- **Q: Model selection tradeoffs?** Quality vs latency vs cost. Use smaller models for classification, larger for reasoning.
- **Q: Token cost control?** Prompt compression, caching, limit output tokens, choose right model, batch requests.

### 5.4 Guardrails & Safety (you built this: expect detail)
- **Q: What guardrails did you implement?** Prompt injection checks (pattern + LLM-based classifier), content filtering (toxicity, PII), output validation (JSON schema, Pydantic), policy checks.
- **Q: How do you detect prompt injection?** Input sanitization, delimiters, instruction hierarchy, classifier model, least-privilege tools, no secrets in prompt, treat retrieved text as untrusted.
- **Q: How do you handle PII?** Detect (Comprehend/Bedrock Guardrails), redact or tokenize before LLM, audit logs without PII.
- **Q: How do you make output deterministic enough?** JSON mode / structured outputs, schema validation with retry, temperature 0, pydantic parsing.

### 5.5 MCP (Model Context Protocol)
- **Q: What is MCP?** Open protocol to connect LLM apps to tools/data sources via MCP servers. Client (host app) talks to servers exposing tools, resources, prompts.
- **Q: How did you implement MCP server and client?** Describe: server exposes tools (e.g., API calls), client discovers tools, LLM chooses tool, client calls server, result returned to model. Mention auth and error handling.

### 5.6 Prompt engineering
- **Q: Techniques you use?** System/user separation, few-shot examples, chain-of-thought (when appropriate), structured output, role instructions, delimiters.
- **Q: How do you version prompts?** Store in repo/config, version them, A/B test, eval dataset regression.

### 5.7 Python for GenAI
- **Q: Python async, GIL, and when to use multiprocessing?** GIL limits CPU-bound threads; use multiprocessing or native libs; asyncio for I/O-bound LLM calls.
- **Q: How do you handle LLM API rate limits?** Exponential backoff with jitter, token bucket, queueing, retries only on idempotent calls.

### 5.8 GenAI system design
**Q: Design an enterprise document Q&A system for 10,000 users.**
Outline:
1. Ingestion pipeline (async, S3 + SQS + Lambda/ECS workers).
2. Index: OpenSearch Serverless or pgvector; metadata filters for access control (ACL per document).
3. Query path: auth (JWT) -> ACL filter -> retrieve -> rerank -> LLM via Bedrock -> guardrails -> response with citations.
4. Caching: semantic cache for repeated questions.
5. Observability: traces per step (latency, tokens, cost), feedback loop (thumbs up/down).
6. Evaluation: nightly regression on golden dataset.
7. Scale: autoscaling, rate limiting per tenant, cost dashboards.

---

## Part 6: Round 5: Coding Round

Expect 1-2 problems. Practice in Java (or Python if they allow).

**Common problems:**
- Two Sum, Valid Parentheses, Longest Substring Without Repeating Characters
- Merge intervals, top K frequent elements (heap)
- LRU cache (LinkedHashMap or custom)
- Binary search variations
- Reverse a linked list
- Group anagrams
- Implement a rate limiter (token bucket / sliding window)
- Parse nested JSON and flatten
- Java: implement a thread-safe counter / producer-consumer with `BlockingQueue`

**Live coding tips:**
- Clarify input/output and edge cases first.
- State the brute force, then optimize.
- Talk through complexity: time and space.
- Test with examples and one edge case.

**Sample: Rate limiter (token bucket) in Java**
```java
import java.util.concurrent.atomic.AtomicLong;

public class TokenBucket {
    private final long capacity;
    private final double refillPerNanos;
    private double tokens;
    private long lastRefill;

    public TokenBucket(long capacity, double refillPerSecond) {
        this.capacity = capacity;
        this.refillPerNanos = refillPerSecond / 1_000_000_000.0;
        this.tokens = capacity;
        this.lastRefill = System.nanoTime();
    }

    public synchronized boolean tryAcquire() {
        long now = System.nanoTime();
        tokens = Math.min(capacity, tokens + (now - lastRefill) * refillPerNanos);
        lastRefill = now;
        if (tokens >= 1) {
            tokens -= 1;
            return true;
        }
        return false;
    }
}
```

---

## Part 7: Round 6: Full Stack / ReactJS (if asked)

- **Q: How does React rendering and reconciliation work?** Virtual DOM diff, keys in lists, batching, re-render triggers (state/props/context).
- **Q: Hooks: useEffect vs useLayoutEffect vs useMemo vs useCallback?** Effects after paint vs before paint; memoize values/functions to avoid re-computation or child re-renders.
- **Q: State management?** Local state, Context (for low-frequency), Redux/Zustand/React Query (server state).
- **Q: How do you optimize a slow React page?** Code splitting (`React.lazy`), memoization, virtualized lists, avoid prop drilling, debounce inputs, check bundle size.
- **Q: How do you call REST APIs and handle errors?** React Query / fetch with AbortController, error boundaries, retries, loading states.
- **Q: Frontend for a GenAI chat UI?** Streaming responses (SSE/WebSocket), incremental rendering, citations panel, abort on navigation.

---

## Part 8: Round 7: Managerial / Behavioral (STAR format)

Use the **STAR** method: Situation, Task, Action, Result. Keep each answer around 2 minutes.

**Q: Tell me about a time you led a team.** (LTIMindtree, 5 engineers)
> Situation: Order management modernization with 5 engineers and tight deadlines. Task: deliver modernization while keeping production stable. Action: set up weekly design reviews, split work by bounded context, introduced PR checklists and CI gates. Result: maintained 99.9% uptime and reduced release cycle time by 40%.

**Q: Tell me about a production incident.**
Pick a real incident. Explain detection, impact, root cause, fix, and the prevention step (alarm, test, runbook).

**Q: How did you handle the Veracode remediation?** (85% critical reduction)
> Triage findings by severity and exploitability. Group by root cause (e.g., dependency versions, input validation). Fix in batches. Add SAST/SCA gates in CI so new criticals block merges. Track weekly with the security team.

**Q: Conflict with a teammate or stakeholder?**
Use a real example. Show listening, data-driven decision, and outcome.

**Q: A project that failed or missed a deadline?**
Own the mistake. Explain what you learned and what you changed afterward.

**Q: Why GenAI? What is your long-term goal?**
> I moved into GenAI because it changes how enterprises process documents and decisions. I want to build production-grade AI systems with strong guardrails and evaluation, and grow into an architect or AI platform lead.

**Q: Where do you see yourself in 3-5 years?**
Show growth: technical lead / architect, owning AI platform, mentoring.

**Q: Why should we hire you?**
Combine: backend depth (Java/Spring/AWS) + GenAI production experience (RAG, agents, guardrails) + leadership (team of 5, security program).

---

## Part 9: Round 8: HR / Offer

- **Salary negotiation:** Give a range based on research. Anchor high but realistic. Ask for total package breakdown (base, bonus, ESOP, joining bonus).
- **Notice period:** Clarify exact last working day. Ask if they can accommodate buyout.
- **Background verification:** Keep documents ready: offer letters, relieving letters, payslips (last 3 months), Form 16 / Form 26AS, education certificates, ID.
- **Joining date:** Confirm in writing.

**Q: What is your expected CTC?**
> "Based on my current compensation and the scope of this role, I'm targeting X. I'm flexible if the overall package aligns with growth."

**Q: Are you considering other offers?**
> Be honest and general: "Yes, I'm in discussions with a few companies, and I'm prioritizing roles where I can work on GenAI in production."

---

## Part 10: Preparation Checklist (Next 2-3 Weeks)

### Week 1: Fix resume and core Java/Spring
- [ ] Fix years of experience and headline (Part 0)
- [ ] Add Education section
- [ ] Verify AWS certifications on Credly
- [ ] Review Java 17 features, Spring Boot internals, JPA pitfalls
- [ ] Practice 10 coding problems

### Week 2: AWS + System design
- [ ] Lambda, Step Functions, API Gateway, IAM deep dive
- [ ] Practice 2 system design questions (Part 4.1 and 5.8)
- [ ] Be ready to explain your 60% / 35% / 40% / 85% metrics with the exact method

### Week 3: GenAI deep dive (highest priority for your profile)
- [ ] Build or rehearse a small RAG demo (LangChain + FAISS + Bedrock)
- [ ] Explain LangGraph multi-agent flow with a diagram
- [ ] Prepare guardrails explanation with examples
- [ ] Prepare MCP explanation
- [ ] Prepare 3 STAR stories (leadership, incident, conflict)

### Day before any interview
- [ ] Re-read your resume and be ready to defend every number
- [ ] Prepare 3-5 questions for the interviewer (team, tech stack, on-call, growth)
- [ ] Keep your notice period, last working day, and CTC range ready

---

## Part 11: Questions to Ask the Interviewer
- What does a typical sprint look like for this team?
- How is GenAI work evaluated and monitored in production?
- What is the biggest technical challenge this team is facing right now?
- How are architecture decisions made?
- What does success look like in the first 90 days?

---

## Part 12: Quick Revision Sheet (Your Numbers)

| Achievement | Be ready to explain |
|---|---|
| 60% reduction in manual research (Wipro) | Baseline hours vs after, what was automated |
| 35% faster decision turnaround (LangGraph) | Where time was spent and what changed |
| 30% productivity via AI-assisted engineering | Specific tools and measurement method (fix this claim if you cannot measure it) |
| 99.9% uptime (LTIMindtree) | Monitoring, alerting, deployment strategy |
| 40% faster releases (CI/CD) | Before/after pipeline, what was automated |
| 85% reduction in critical vulnerabilities | Tools (SAST/SCA/DAST), triage method, timeline |
| Team of 5 engineers | Your role: lead, reviewer, mentor, or manager |
| 10K+ daily requests (Cognizant) | Architecture, scaling, data stores |
| 25% faster SQL/Hibernate response | Exact query fixes, indexes, EXPLAIN plans |

**Rule:** If you cannot explain a metric in 2 minutes with specifics, remove it from the resume.
