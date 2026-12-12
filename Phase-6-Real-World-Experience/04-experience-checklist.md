# Module 6.4 — Experience Checklist and 12-Month Experience Accelerator

> Phase 6 · Real-World Experience | Est. time: 4 hours to complete self-assessment; then 12 months of practice

---

## Why this matters

"Three years of experience" is not a number of days. It is a set of **things you can do reliably without help**, plus **evidence** that you have done them. Many people have three years of doing the same thing once a day; others gain "three years" of range in 12–18 months by deliberately doing many different things.

This module gives you:
1. A **skills matrix** of what an FDE with ~3 years of hands-on experience can do.
2. A **1–5 self-assessment** scale with concrete descriptions.
3. The **evidence** to collect for each skill (for your portfolio, resume and interviews).
4. A **12-month experience accelerator plan** that uses this course's projects, case studies and deliberate practice.

---

## Learning objectives

1. Assess your current level across ~60 FDE skills honestly.
2. Identify your top gaps and plan to close them.
3. Collect evidence that proves experience to interviewers.
4. Follow a structured 12-month plan to reach FDE II readiness.

---

## Part 1 — Self-assessment scale

| Level | Name | Description | Typical evidence |
|-------|------|-------------|------------------|
| 1 | Aware | I know what it is; I've read about it | Notes |
| 2 | Guided | I've done it following a tutorial or with help | Tutorial repo |
| 3 | Independent | I can do it alone for a standard case | Own project, working code |
| 4 | Proficient | I handle non-standard cases, debug failures, explain trade-offs | Project with design decisions, incident/debug write-up |
| 5 | Expert / teacher | I can design it for others, review their work, teach it, handle edge cases under pressure | Blog post, talk, reusable module, mentoring |

**Target for "3-year FDE":** Level 4 in core skills, Level 3 in most others, Level 5 in 2–3 areas that make you stand out.

---

## Part 2 — Skills matrix

Fill in **Current** (1–5) and **Target**. Use the **Evidence** column to list links (repos, docs, write-ups).

### A. Engineering foundations

| # | Skill | Target | Evidence to collect | Course link |
|---|-------|--------|---------------------|-------------|
| A1 | Python: clean, typed, tested code; packaging; async basics | 4 | Repo with tests, type hints, CI | Phase 1 Python |
| A2 | REST API design & FastAPI; auth; pagination; errors | 4 | API with OpenAPI docs | Phase 1 APIs |
| A3 | SQL: joins, window functions, query plans | 4 | Text-to-SQL benchmark gold queries | Phase 1 SQL, Project 4 |
| A4 | Git workflow: branches, PRs, reviews, rebase | 4 | Clean commit history, PR descriptions | Phase 1 Git |
| A5 | Linux & shell debugging (logs, processes, networking tools) | 3 | Debug notes | Phase 1 Linux |
| A6 | Docker: multi-stage builds, small images, debugging containers | 4 | Dockerfiles in projects | Phase 1 Docker |
| A7 | Testing: unit, integration, contract, mocking AWS (Stubber/moto) | 4 | Test suites in projects | Projects 1–5 |
| A8 | Data processing: pandas/pyarrow, Parquet, large files | 3 | Data generation & profiling scripts | Project 4 |

### B. AWS cloud

| # | Skill | Target | Evidence | Link |
|---|-------|--------|----------|------|
| B1 | IAM: policies, roles, trust, boundaries, SCPs, debugging AccessDenied | **4** | Least-privilege policies; debug write-up | Phase 2, Module 4.6 |
| B2 | Networking: VPC, subnets, SGs, endpoints, DNS, NAT costs | **4** | VPC-endpoint-only project | Phase 2, Project 5 |
| B3 | Compute: Lambda, ECS Fargate, choosing between them | 4 | Projects 1, 2 | Module 6.3 |
| B4 | Storage/data: S3, DynamoDB modelling, Aurora/RDS basics | 4 | Data models in projects | Phase 2 |
| B5 | Orchestration: Step Functions, EventBridge, SQS patterns | 4 | Project 1 | Phase 2 |
| B6 | IaC: CDK (or Terraform) with multiple stacks/stages | **4** | Project 5 infra | Phase 2 IaC |
| B7 | CI/CD: GitHub Actions/CodePipeline, OIDC, environments, approvals | 4 | Project 5 pipelines | Phase 2 CI/CD |
| B8 | Observability: logs, metrics, EMF, traces, dashboards, alarms | **4** | Dashboards screenshots | Phase 2, Project 5 |
| B9 | Security: KMS, Secrets Manager, encryption, threat modelling | 4 | Threat model doc | Phase 2, Module 4.4 |
| B10 | Cost: estimating, tagging, budgets, anomaly detection, optimisation | 4 | Cost section in each README | Phase 2 cost |
| B11 | Multi-account / landing zone concepts | 3 | Notes, diagram | Phase 2 |

### C. GenAI engineering

| # | Skill | Target | Evidence | Link |
|---|-------|--------|----------|------|
| C1 | Prompt design: system prompts, few-shot, structured output, versioning | **4** | Prompt files + eval deltas | Phase 3 |
| C2 | Bedrock APIs: Converse, streaming, tool use, inference profiles, quotas | **4** | Projects | Phase 3 Bedrock |
| C3 | Embeddings and chunking strategies | 4 | Chunking ADR + eval table | Project 2 |
| C4 | RAG end-to-end: ingestion, retrieval, reranking, citations, access control | **5** | Project 2 + case write-ups | Phase 3 RAG |
| C5 | Document AI: Textract, BDA, layout/table handling | 4 | Project 1 | Phase 3 |
| C6 | Agents: tool design, loops, budgets, frameworks (Strands, LangGraph) | **4** | Project 3 | Phase 3 agents |
| C7 | MCP servers & clients; AgentCore concepts | 4 | Project 5 | Phase 3 MCP/AgentCore |
| C8 | Multi-agent design and when not to use it | 3 | ADR in Project 5 | Module 6.3 |
| C9 | Evals: datasets, metrics, LLM-as-judge calibration, CI gates | **5** | Eval harnesses + gate | Phase 3 evals |
| C10 | Guardrails, prompt injection defence, responsible AI | 4 | Red-team suite results | Phase 3 guardrails |
| C11 | LLMOps: model/prompt versioning, canaries, monitoring, model lifecycle | 4 | Project 5 pipeline | Phase 3 LLMOps |
| C12 | Fine-tuning/distillation: when and how | 3 | Experiment notebook + ADR | Phase 3 fine-tuning |
| C13 | Text-to-SQL and structured data grounding | 4 | Project 4 | — |
| C14 | Cost/latency optimisation for LLM apps (caching, routing, batch) | 4 | Before/after tables | Module 6.3 |

### D. FDE / customer skills

| # | Skill | Target | Evidence | Link |
|---|-------|--------|----------|------|
| D1 | Discovery calls and question bank | 4 | Mock discovery notes | Module 4.2 |
| D2 | Mapping business problems to technical scope and KPIs | 4 | SOW-lite samples | Module 4.2 |
| D3 | Data readiness assessment | 4 | Profiling report | Module 4.2 |
| D4 | Design docs (narrative), ADRs, diagrams | **5** | Design docs in all projects | Module 4.3 |
| D5 | Production readiness, security review prep | 4 | PRR checklist completed for Project 5 | Module 4.4 |
| D6 | Handover, runbooks, training | 4 | Runbooks; recorded walkthrough | Module 4.4 |
| D7 | Exec communication, demos, status updates | 4 | Demo video; sample status emails | Module 4.5 |
| D8 | Expectation management for AI accuracy | 4 | Readout deck with eval numbers | Module 4.5 |
| D9 | Debugging in restricted environments | 4 | Debug write-ups | Module 4.6 |
| D10 | Incident response and blameless postmortems | 4 | Postmortems written | Module 6.2 |
| D11 | Decision-making and trade-off articulation | 4 | ADRs | Module 6.3 |
| D12 | Saying no / scope management | 4 | Examples in STAR stories | Module 4.2 |
| D13 | Pairing & teaching customer engineers | 4 | Mentoring examples | Module 4.4 |
| D14 | Domain knowledge in 1–2 industries (BFSI, healthcare, retail, telecom, manufacturing) | 3 | Industry notes; case study analyses | Module 6.1 |

### E. Professional

| # | Skill | Target | Evidence |
|---|-------|--------|----------|
| E1 | Written English: clear, concise, BLUF | 4 | Blog posts, docs |
| E2 | Spoken English in meetings & presentations | 4 | Recorded talks/demos |
| E3 | Time management across parallel workstreams | 4 | Weekly plans |
| E4 | Learning new services fast (docs → working spike in a day) | 4 | Spike write-ups |
| E5 | Community/visibility: blogs, talks, open-source | 3 | Links |

---

## Part 3 — Self-assessment worksheet

Copy this into a spreadsheet:

| Skill ID | Current (1–5) | Target | Gap | Priority (H/M/L) | Next action | Evidence link | Re-assess date |
|----------|---------------|--------|-----|-------------------|-------------|---------------|----------------|
| B1 | 2 | 4 | 2 | H | Do IAM debugging lab; write 3 AccessDenied debug notes | | +6 weeks |
| C9 | 2 | 5 | 3 | H | Build eval harness for Project 2 with judge calibration | | +8 weeks |

**Prioritise:** gaps in **bold** target skills first (B1, B2, B6, B8, C1, C2, C4, C6, C9, D4) — they appear in almost every FDE interview loop and engagement.

### Honest calibration questions

For each skill you rate 4+, can you answer **yes** to all of these?
- Have I done it without a tutorial?
- Have I debugged a failure in it?
- Can I explain two alternatives and when I'd choose each?
- Could I teach a junior engineer in 30 minutes?

If not, it's a 3.

---

## Part 4 — Evidence portfolio

Interviewers believe evidence. Build a portfolio folder (and public GitHub where appropriate):

| Evidence type | Examples | Count to aim for |
|---------------|----------|------------------|
| Projects with README + design doc + evals | Phase 5 projects | 4–5 |
| ADRs | Across projects | 15+ |
| Eval reports with iteration tables | RAG, agent, text-to-SQL | 3+ |
| Debug write-ups ("field notes") | IAM, VPC, throttling, data quality | 20+ (private notes OK) |
| Postmortems (real or from labs/game days) | Chaos experiments in Project 5 | 3+ |
| Design docs (6-pager style) | Capstone, claims assistant | 2+ |
| Demo videos (2–3 min) | Each project | 3+ |
| Blog posts / LinkedIn articles | "What I learned building X" | 4+ |
| STAR stories | Mapped to LPs (Module 7.4) | 15+ |
| Mock discovery/scoping docs | From Module 4.2 exercises | 3+ |

**Ethics note:** Only claim what you have done. In interviews, describe portfolio work as personal/lab projects, and use real work experience for real stories. The case studies in this phase teach patterns; they are not your experience to claim.

---

## Part 5 — The 12-month experience accelerator

Assumes ~10–15 hours/week alongside a job, or full-time if you're between roles (then compress to ~6 months). Phases 1–3 of this course should be mostly complete (or done in parallel during months 1–3).

### Overview

```
 Month:  1    2    3    4    5    6    7    8    9    10   11   12
         ├────┴────┤    ├────┴────┤    ├────┴────┤    ├────┴────┤
         FOUNDATION     GENAI DEPTH    PRODUCTION     FDE READINESS
         P1 + AWS core  P2 + P3 + P4   P5 capstone    Interviews, visibility,
         IaC habits     evals mastery  ops & incidents real-world practice
```

### Months 1–3: Foundation in "deploy, not demo"

| Week | Focus | Output |
|------|-------|--------|
| 1–2 | Account setup, budgets, CDK bootstrap; Phase 2 IAM + VPC refresh | Learning account with guardrails; IAM debug notes ×3 |
| 3–5 | **Project 1** (document pipeline) | Repo, README, design doc, eval results |
| 6 | Break it on purpose: remove permissions, wrong KMS, throttle | 5 debug write-ups |
| 7–8 | Observability: dashboards, alarms, Logs Insights queries | Dashboard screenshot; saved queries |
| 9–10 | CI/CD with GitHub Actions + OIDC for Project 1 | Pipeline badge |
| 11–12 | Module 4.1–4.3 exercises; write a full design doc for a fictional customer | Design doc #1 |

**Checkpoint (end of month 3):** B1, B3, B5, B6 at Level 3+; one complete project.

### Months 4–6: GenAI depth

| Week | Focus | Output |
|------|-------|--------|
| 13–16 | **Project 2** (enterprise RAG) with access control | Repo; eval iteration table (≥ 4 iterations) |
| 17 | Judge calibration experiment: compare LLM judge with your own grading on 50 items | Write-up: agreement %, fixes |
| 18–20 | **Project 3** (agentic support) incl. red-team suite | Repo; red-team results table |
| 21–23 | **Project 4** (text-to-SQL) | Repo; benchmark by difficulty |
| 24 | Model comparison study: same evals on 3 models; cost/latency/quality table | Blog post #1 |

**Checkpoint (end of month 6):** C1–C6, C9, C10, C13 at Level 3–4; three more projects; first blog post.

### Months 7–9: Production engineering

| Week | Focus | Output |
|------|-------|--------|
| 25–30 | **Project 5** capstone (multi-agent + MCP + CI evals + cost dashboard) | Repo; design doc #2; ADRs ×5+ |
| 31 | Production readiness review of your own capstone (Module 4.4 checklist) | Completed PRR with gaps listed |
| 32 | Game days: 4 failure injections (MCP down, throttling, IAM change, stale data) | 4 postmortems |
| 33 | Load test + cost optimisation (caching, routing, batch) | Before/after table; blog post #2 |
| 34–36 | Runbooks + a recorded 30-min "handover" walkthrough as if to a customer team | Video + runbooks |

**Checkpoint (end of month 9):** B7, B8, B10, C7, C11, C14, D5, D6, D10 at Level 3–4.

### Months 10–12: FDE readiness

| Week | Focus | Output |
|------|-------|--------|
| 37–38 | Re-read all Phase 6 case studies; write your own "what would you do" answers before looking | 40+ field notes |
| 39–40 | Mock discovery: ask a friend to role-play a customer using Module 7.5 scenarios; record | 3 recorded mock sessions + self-review |
| 41–42 | STAR story bank (Module 7.4) from real work + projects | 15+ stories |
| 43–44 | Coding practice (Module 7.2): 3–4 problems/week, plus practical rounds | 30+ problems |
| 45–46 | System design practice (Module 7.3): 5 designs, timed 45 min each | 5 whiteboard photos + write-ups |
| 47 | Public talk or meetup demo (AWS User Group / internal tech talk) | Talk recording |
| 48 | Update resume + LinkedIn (Module 7.1); apply; mock interviews | Applications |

**Checkpoint (end of month 12):** Re-assess the full matrix. Target met in ≥ 80% of skills.

### Ways to get *real* customer-like experience (not just labs)

| Opportunity | How |
|-------------|-----|
| Internal "customer" at your current job | Find a team with a painful manual process; offer a 4-week POC following Modules 4.2–4.4 (with your manager's approval) |
| Non-profits / NGOs | Volunteer to build a small document Q&A or data pipeline (respect their data policies) |
| Hackathons | Treat organisers' problem statements as customer briefs; practise scoping in hours |
| Open-source | Contribute to Strands Agents, MCP servers, CDK constructs, eval tools — real code review experience |
| Freelance small projects | Scoped, written SOW-lite; real stakeholder management |
| AWS community | User groups, Community Builders program; blog posts get feedback from practitioners |

Each real engagement — even small — counts more than another tutorial. Write a mini case study (context, constraints, what went wrong, lessons) after each one, in the format of Module 6.1.

---

## Part 6 — Quarterly review template

```markdown
# Quarter review — Q<n> <year>

## Skills moved (from → to)
| Skill | From | To | Evidence |

## Projects / engagements completed

## Top 3 lessons (field notes)

## What slowed me down

## Next quarter: top 3 skill gaps and actions
| Gap | Action | Hours/week | Done when |

## Visibility: posts, talks, contributions
```

---

## Part 7 — Field notes template

Your field notes file is your "experience database". One entry per lesson. Keep entries short and searchable.

```markdown
### FN-042 — KB ingestion silently failing after KMS change
- Date: 2026-04-12 · Context: RAG POC (lab) · Tags: #bedrock-kb #kms #monitoring
- Symptom: answers outdated; no errors in app logs
- Cause: data bucket re-encrypted with new CMK; KB role lacked kms:Decrypt; job FAILED
- Fix: key policy + IAM; re-ingest
- Prevention: alarm on latest ingestion job status; freshness canary
- Time lost: 3 hours · Would recognise next time by: "started ≠ succeeded"
```

Review your field notes before every new project and every interview loop — they become your STAR stories.

---

## Part 8 — Monthly deliberate-practice drills

Pick one drill per week. Each takes 1–2 hours and targets a skill that usually needs real-world exposure.

| Drill | Skill | How |
|-------|-------|-----|
| "Break it" | Debugging (D9) | Ask a friend to break one thing in your deployed project (IAM, SG, KMS, env var) without telling you; fix it with logs only; write a field note |
| "Explain to an exec" | Communication (D7) | Record a 3-minute explanation of your project for a non-technical sponsor; replay; rewrite; re-record |
| "Spike in a day" | Learning speed (E4) | Pick a new service/feature (e.g., S3 Vectors, BDA, AgentCore Memory); in 4 hours, build a minimal working example + 1-page note |
| "Design under time" | Design (D4) | 45-minute timed design from Module 7.3; compare with the worked answer |
| "Cost cut" | Cost (B10, C14) | Reduce cost per request of one project by 30% without losing more than 1 eval point; write before/after |
| "Postmortem" | Incidents (D10) | Take one Module 6.2 incident; write the full postmortem from memory |
| "Discovery role-play" | Discovery (D1) | 30-minute mock discovery with a friend as customer (Module 7.5 scenarios) |
| "Code review" | Standards | Review an open-source PR in a GenAI repo; leave one useful comment |

---

## Part 9 — Sample completed self-assessment (excerpt)

An example from a backend engineer (2 years Java/Python, new to GenAI), 3 months into this course:

| Skill | Current | Target | Gap | Priority | Next action | Evidence |
|-------|---------|--------|-----|----------|-------------|----------|
| A1 Python | 4 | 4 | 0 | — | Maintain | Work repos |
| B1 IAM | 3 | 4 | 1 | H | IAM debug drills ×4; boundary + SCP lab | FN-003, FN-011 |
| B2 Networking | 2 | 4 | 2 | H | Project 5 private VPC; Reachability Analyzer exercises | — |
| B6 IaC | 3 | 4 | 1 | M | Multi-stage CDK in Project 5 | Project 1 infra |
| C4 RAG | 2 | 5 | 3 | H | Project 2 with 4 eval iterations; blog post | — |
| C9 Evals | 2 | 5 | 3 | H | Eval harness + judge calibration | — |
| D1 Discovery | 1 | 4 | 3 | H | 3 mock discoveries; volunteer POC at work | — |
| D7 Exec comms | 2 | 4 | 2 | M | Monthly recorded demo | — |

Top 3 for next quarter: C9, C4, D1 — chosen because they appear in most FDE interviews and engagements, and the gaps are largest.

---

## Common mistakes on the path

| Mistake | Fix |
|---------|-----|
| Collecting certificates instead of evidence | 1 certification is useful; then build |
| Tutorial loops (finish course → start another) | Every tutorial must end in your own variant + write-up |
| Only building happy paths | Break things on purpose; write debug notes |
| Ignoring writing/speaking practice | Weekly writing; monthly recorded presentation |
| Over-rating yourself | Calibration questions; ask a mentor to review |
| Building in isolation | Share drafts; ask for code reviews; join communities |
| Never measuring | Every project has numbers |

---

## Best practices

1. **Keep a field notes file** — every bug, surprise and lesson, one paragraph each. Search it before every new project.
2. **Timebox learning, then build.** 30% learning, 70% building.
3. **Teach to learn.** Explaining exposes gaps.
4. **Do one "scary" thing per month** — present to a group, debug in an unfamiliar service, write to a senior engineer for feedback.
5. **Re-assess every quarter** with evidence, not feelings.

---

## Exercises

**Exercise 1.** Complete the skills matrix today. Identify your top 5 gaps by (target − current) × importance.

<details>
<summary>Guidance</summary>

Importance: weight bold target skills ×2. Typical top gaps for engineers coming from backend roles: C9 (evals), C4 (RAG depth), D1/D2 (discovery/scoping), D7 (exec communication), B2 (networking). For data scientists: B1, B2, B6, B7 (cloud/IaC/CI), D5.
</details>

**Exercise 2.** Write your first three "field notes" from this course so far.

<details>
<summary>Example</summary>

1. "KB ingestion job 'started' ≠ succeeded — always check job statistics and alarm on failure (Module 6.2, Incident 5)." 2. "Converse/ConverseStream need bedrock:InvokeModel / InvokeModelWithResponseStream permissions; streaming can break while non-streaming works." 3. "Step Functions state payload limit is 256 KB — fetch large text inside the task instead of passing it."
</details>

**Exercise 3.** Draft your personal 12-month plan, adapting the accelerator to your available hours.

<details>
<summary>Guidance</summary>

If you have 6 hours/week, stretch to 18–24 months but keep the order; never skip Project 1, 2, 5 and evals. If full-time, compress months 1–9 into ~5 months and spend more time on real opportunities (internal POC, volunteering).
</details>

---

## Interview questions

**Q1. How have you kept up with the fast-changing GenAI space?**

<details>
<summary>Model answer</summary>

"I have a weekly routine: AWS What's New and Bedrock release notes, one paper or engineering blog, and I try anything relevant in a small spike within a week — for example, I compared prompt caching on and off in my RAG project and measured latency and cost. I keep field notes and write a short post when I learn something non-obvious."
</details>

**Q2. What's your biggest technical gap right now and how are you closing it?**

<details>
<summary>Model answer</summary>

Be honest and specific: "Networking in multi-account landing zones. I understand VPC endpoints and debugged them in my projects, but I haven't operated Transit Gateway with centralised egress. I'm building a two-account lab with a shared-services VPC and documenting the routing and DNS setup; I'll be done in about three weeks."
</details>

**Q3. How do you measure your own growth as an engineer?**

<details>
<summary>Model answer</summary>

"I use a skills matrix with evidence — a skill only counts as proficient if I've done it without a tutorial, debugged it, can explain alternatives, and could teach it. I review quarterly, pick the top three gaps, and plan specific projects to close them."
</details>

---

## Further reading

- AWS Skill Builder: https://skillbuilder.aws/
- AWS Certification paths: https://aws.amazon.com/certification/
- AWS What's New: https://aws.amazon.com/new/
- AWS Machine Learning Blog: https://aws.amazon.com/blogs/machine-learning/
- AWS Community Builders: https://aws.amazon.com/developer/community/community-builders/
