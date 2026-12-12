# Module 4.1 — The Forward Deployed Engineer Role

> Phase 4 · FDE Skills | Est. time: 6 hours

---

## Why this matters

You can know Python, AWS and Bedrock very well and still fail as a Forward Deployed Engineer (FDE). Why? Because the FDE job is not "write code from a ticket". The FDE job is: **go to a customer, understand a messy business problem, and ship a working solution into their production environment** — while managing people, politics, security reviews and unclear data.

Palantir made this role famous. Their engineers sat inside government and enterprise customers and built software on top of the Palantir platform. Today companies like OpenAI, Anthropic, Scale AI, Databricks and AWS teams (for example GenAI Innovation Center-style teams and specialist builder teams) hire FDEs or similar roles because **GenAI projects fail when nobody owns the last mile**. A model demo is easy. A system that 3,000 claims agents use every day, that passes the bank's security review, that costs less than the business value it creates — that is hard. FDEs own that last mile.

This module explains what the job really is, so you can prepare for the right things in Phases 4–7.

---

## Learning objectives

After this module you will be able to:

1. Describe what an FDE does in a typical day, week and engagement.
2. Explain clearly how an FDE differs from a Software Engineer (SWE), Solutions Architect (SA), consultant, and ML engineer.
3. Draw the engagement lifecycle from first call to handover.
4. Describe a typical FDE career ladder and what changes at each level.
5. Apply the FDE mindset — ownership, bias for action, "deploy, not demo" — to real situations.
6. Answer the interview question "Why do you want to be an FDE?" with a strong, specific answer.

---

## Part 1 — Basics: What is an FDE?

### 1.1 One-line definition

> An FDE is a **software engineer who works directly with customers** to turn the company's platform (for us: AWS + Bedrock + GenAI) into **a deployed, valuable solution** for that customer.

Three words matter:

| Word | Meaning |
|------|---------|
| **Engineer** | You write real code. Production code. Infrastructure as code. Tests. Not only slides. |
| **Forward** | You sit "forward" — close to the customer, often inside their Slack/Teams, sometimes on-site. |
| **Deployed** | Success = it runs in production and people use it. Not "the POC looked nice". |

### 1.2 A day in the life (typical)

Here is a realistic day for an FDE at mid-level (2–3 years), working on a GenAI claims assistant for an insurance company in Pune, with the AWS team in Bengaluru.

| Time (IST) | Activity |
|-----------|----------|
| 09:30 | Check CloudWatch dashboard and overnight eval run. Groundedness dropped from 0.91 to 0.86. Note it. |
| 10:00 | Daily stand-up with customer's engineering team (15 min). Share: "eval drop, investigating". |
| 10:20 | Investigate: a new batch of policy PDFs was ingested with scanned pages, Textract returned empty text for 40 pages. Write a fix: detect empty pages and route to OCR fallback. |
| 12:00 | Pair with customer engineer (Ravi) on the CDK stack — he will own it after handover, so he types, you guide. |
| 13:00 | Lunch |
| 14:00 | Call with the customer's security team: they want to know where prompts are logged and for how long. Explain model invocation logging, retention 30 days, KMS encryption. Promise a one-page data-flow document by Thursday. |
| 15:00 | Write the data-flow doc. |
| 16:30 | Internal sync with your AWS team: share learnings ("Textract scanned PDF issue — this will happen at every insurer"). Propose a reusable module. |
| 17:15 | Send end-of-day update to customer project lead in Slack (3 bullets: done, next, blockers). |
| 17:30 | Review a pull request from customer engineer. |

Notice: **coding is ~40–50% of the day**. The rest is communication, debugging, documents, and teaching. This is normal.

### 1.3 A week in the life

| Day | Typical focus |
|-----|--------------|
| Monday | Weekly planning with customer. Agree top 3 goals for the week. |
| Tue–Thu | Build, debug, pair, review. Security/data meetings as needed. |
| Thursday | Demo of the week's progress to customer stakeholders (15–30 min). |
| Friday | Written weekly status. Internal knowledge-sharing: write a field note, update reusable assets. |

### 1.4 The engagement lifecycle

Most FDE engagements follow this shape. Durations vary, but 4–12 weeks for a POC/pilot and 3–6 months to full production is common.

```
 ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
 │ 1. DISCOVERY │──▶│ 2. SCOPING   │──▶│ 3. BUILD POC │──▶│ 4. PILOT     │──▶│ 5. PRODUCTION│──▶│ 6. HANDOVER  │
 │ 1-2 weeks    │   │ 1 week       │   │ 3-6 weeks    │   │ 4-8 weeks    │   │ 4-12 weeks   │   │ 2-4 weeks    │
 └──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘
  Understand pain    Success metrics    Thin slice,       Real users,       Hardening:        Runbooks,
  Meet stakeholders  Data readiness     real data,        real data,        security, load,   training,
  Map processes      SOW-lite           evals from day 1  feedback loop     cost, DR, on-call customer owns it
        │                                                                                         │
        └───────────────────────── Expansion: new use cases, new teams ◀──────────────────────────┘
```

Details are in modules 4.2 (discovery/scoping), 4.3 (design), 4.4 (prototype to production).

### 1.5 What FDEs deliver (artifacts)

| Phase | Artifact |
|-------|----------|
| Discovery | Discovery notes, stakeholder map, problem statement |
| Scoping | Success criteria, SOW-lite, data readiness report |
| Design | Design doc, ADRs, architecture diagram, threat model |
| Build | Code repo, IaC (CDK/Terraform), CI/CD pipeline, eval suite |
| Pilot | Eval reports, user feedback summary, cost report |
| Production | Production readiness review, runbooks, dashboards, alarms |
| Handover | Training sessions, recorded walk-throughs, ownership matrix |

---

## Part 2 — Intermediate: FDE vs other roles

### 2.1 Comparison table

| Dimension | FDE | Software Engineer (product) | Solutions Architect (SA) | Consultant (Big 4 / SI) | ML Engineer |
|-----------|-----|-----------------------------|--------------------------|-------------------------|-------------|
| Main customer | One or few external customers at a time | Internal product team, millions of users | Many customers (10–50 accounts) | One client per project | Internal teams / models |
| Writes production code? | **Yes, a lot** | Yes, a lot | Some (samples, POCs) | Sometimes; often manages others | Yes (training, serving pipelines) |
| Owns deployment to customer prod? | **Yes / co-owns** | Owns own service | Rarely | Sometimes | Owns model deployment |
| Time with customer | 40–60% | <5% | 50–70% | 60–80% | <10% |
| Depth vs breadth | Deep on one problem, broad stack | Deep on one codebase | Broad across many services | Broad, process-focused | Deep on models/data |
| Success measured by | Solution in prod, adoption, business impact, platform consumption | Features shipped, reliability | Customer adoption, architecture quality, revenue influence | Billable delivery, client satisfaction | Model quality, latency, cost |
| Typical artifacts | Code + IaC + design doc + runbook | Code + design doc | Reference architectures, workshops | Slides, reports, delivery plans | Training pipelines, model cards |
| Ambiguity level | **Very high** | Medium | High | Medium-high | Medium |

### 2.2 Short descriptions

**FDE vs SWE.** A product SWE builds one product for many users. The requirements usually come from a PM. An FDE builds a solution for one customer, and must discover the requirements personally. A SWE can say "that is not in the spec". An FDE must find the spec.

**FDE vs SA.** An SA advises many customers: reviews architectures, runs workshops, writes reference samples. An SA rarely sits in a customer's repo for 8 weeks. An FDE goes deep with fewer customers and builds the thing. Many FDEs come from SA backgrounds and many SAs move into FDE roles — the skills overlap heavily in communication.

**FDE vs consultant.** A consultant (Accenture, Deloitte, TCS, Infosys etc.) is paid by the hour/project and often delivers through a team. An FDE is usually from the product/platform company, the goal is customer success on the platform, and the FDE personally builds. Consultants are often strong at process; FDEs must be strong at engineering.

**FDE vs ML engineer.** An ML engineer focuses on models: training, fine-tuning, feature pipelines, serving. An FDE uses models (often through APIs like Bedrock) and focuses on the full system: data ingestion, retrieval, APIs, UI, security, monitoring, cost. FDEs need "enough ML" — understand evals, embeddings, fine-tuning trade-offs — but not to train foundation models.

### 2.3 What makes FDE hard

1. **You do not control the environment.** Customer AWS accounts have SCPs, no internet egress, approval processes, and old systems (see Module 4.6).
2. **Requirements are vague.** "We want AI for claims" is not a requirement (see Module 4.2).
3. **Many stakeholders.** CIO, business owner, security, data team, legal, end users — each wants different things (see Module 4.5).
4. **GenAI is probabilistic.** You must explain to a business owner why it is 92% accurate and what happens in the other 8% (see Module 4.5).
5. **Context switching.** One week you write CDK, next week you present to a CXO, then you debug a VPC endpoint.

### 2.4 Skills map

```
                       ┌──────────────────────────────┐
                       │      FDE SKILL STACK          │
                       └──────────────────────────────┘
  TECHNICAL (60%)                         HUMAN (40%)
  ├─ Python, APIs, SQL (Phase 1)           ├─ Discovery & scoping (4.2)
  ├─ AWS core, IaC, CI/CD (Phase 2)        ├─ Writing: design docs, emails (4.3, 4.5)
  ├─ GenAI: Bedrock, RAG, agents (Phase 3) ├─ Presenting & demos (4.5)
  ├─ Debugging in restricted envs (4.6)    ├─ Expectation management (4.5)
  ├─ Production readiness (4.4)            ├─ Teaching customer teams (4.4)
  └─ Evals & measurement                   └─ Judgement: when to say no (4.2)
```

---

## Part 3 — Advanced: Career ladder and mindset

### 3.1 A typical career ladder

Titles differ by company. This is a generic, realistic ladder.

| Level | Typical experience | Scope | What you are trusted with |
|-------|-------------------|-------|---------------------------|
| FDE I / Associate | 0–2 yrs | One workstream inside an engagement | Build features with guidance; debug; write parts of design docs |
| FDE II | 2–4 yrs | **Owns an engagement end-to-end** (with a senior reviewing) | Run discovery, design, build, handover; present to customer directors |
| Senior FDE | 5–8 yrs | Several engagements or one very large/complex one | Lead teams of FDEs; executive relationships; create reusable assets; shape product roadmap from field feedback |
| Staff / Principal FDE | 8+ yrs | A vertical (e.g., financial services) or a platform capability | Define how the org does engagements; influence product strategy; handle highest-risk customers |
| FDE Manager | Varies | People + portfolio of customers | Hiring, staffing, coaching, business outcomes |

This course targets **FDE II level** — about 3 years of hands-on experience. The key test of FDE II: *Can we send you alone to a customer, and will a working system come back?*

### 3.2 The FDE mindset

#### Ownership
You own the outcome, not the task. If the customer's network team is slow to open a VPC endpoint, you do not write "blocked" and wait. You find who approves it, write the exact request for them (CIDR, port, service name), follow up, and meanwhile build the parts that are not blocked.

> **Bad:** "Blocked on network team since Monday."
> **Good:** "VPC endpoint for bedrock-runtime pending with network team (ticket NET-4412, approver: Suresh). I sent the exact config on Monday and followed up today; he promised Wednesday. Meanwhile I'm testing against a sandbox account so we lose no time. Risk: if not done by Friday, demo moves to Tuesday."

#### Bias for action
Many decisions are reversible ("two-way doors"). Choose a model, a chunk size, a framework — and move. Measure, then change. Spend deep thinking only on one-way doors: data residency, security model, which team owns what long-term.

#### Deploy, not demo
A demo on your laptop with 10 hand-picked documents proves almost nothing. FDEs push to "real":

| Demo thinking | Deploy thinking |
|---------------|-----------------|
| 10 clean PDFs | 50,000 real PDFs, including scanned, rotated, password-protected |
| Your AWS account | Customer's account, with their SCPs, VPC, KMS keys |
| You type the questions | Real users type real questions, with typos and Hinglish |
| "It looks right" | Eval set of 200 questions with measured accuracy |
| Runs once | Runs 10,000 times a day, with alarms when it breaks |
| You fix it | Customer team can fix it at 2 AM with a runbook |

#### Customer obsession with judgement
Do what the customer **needs**, which is not always what they **ask**. If they ask for a fine-tuned model but a RAG system solves it cheaper and faster, say so — with data.

#### Leave things better
Every engagement should produce something reusable: a CDK construct, an eval harness, a field note. This is how FDE teams scale.

#### Learn and be curious
The GenAI landscape changes monthly. New models, new Bedrock features (e.g., AgentCore, Knowledge Base options, prompt caching). An FDE reads release notes weekly.

### 3.3 How FDEs are measured

| Metric type | Examples |
|-------------|----------|
| Outcome | Use case live in production; users active weekly; business KPI moved (e.g., claim handling time −30%) |
| Platform | AWS consumption from the workload; number of production workloads |
| Customer | Customer satisfaction; executive sponsor willing to be a reference |
| Leverage | Reusable assets created; field feedback that improved the product |
| Speed | Time from kickoff to first production traffic |

---

## Real-world scenario

**Customer:** A mid-size Indian private bank. **Ask from CIO:** "We want a GenAI assistant for our relationship managers."

**Week 1 (Discovery).** The FDE (you) meets the RM head, 5 RMs, the IT team, and the CISO. You learn RMs spend ~40 minutes before each HNI client meeting collecting info from 4 systems (CRM, core banking, product catalogue PDFs, past emails). The real pain is **meeting prep**, not "chat".

**Week 2 (Scoping).** You agree on a narrow POC: "Generate a 1-page client briefing from CRM + product docs, in < 30 seconds, reviewed by RM." Success metric: prep time from 40 min → 10 min for 20 pilot RMs; 90% of briefings rated "usable with minor edits". Out of scope: emails (privacy review needed), sending anything to the client.

**Weeks 3–6 (POC).** You build: Lambda + Step Functions to pull CRM data via the bank's internal API (through a private API Gateway), a Bedrock Knowledge Base on product PDFs, Claude on Bedrock for briefing generation, guardrails for PII. You build a 100-item eval set with 3 RMs.

**Surprise.** The CRM API is rate-limited to 5 requests/second and returns XML. You write a caching layer and convert XML → JSON. This "boring" work takes 40% of the POC time. That's normal.

**Weeks 7–12 (Pilot).** 20 RMs use it. Feedback: briefings too long; they want "talking points" at the top. You change the prompt and template; usable rate goes from 78% → 93%.

**Months 4–6 (Production).** Security review, load test, runbooks, handover to bank's platform team. 400 RMs onboarded.

**Your takeaway:** The FDE's value was not the prompt. It was finding the real pain, scoping narrowly, solving the CRM integration, measuring, and handing over cleanly.

---

## Templates / checklists

### Template: Engagement one-pager (keep it updated weekly)

```markdown
# Engagement: <Customer> — <Use case>
**Exec sponsor:** <name, title>     **Customer tech lead:** <name>
**FDE(s):** <names>                 **Start:** <date>   **Target prod:** <date>

## Problem (1–2 sentences, business language)
## Success metrics (measurable)
| Metric | Baseline | Target | Current |
## Scope (in / out)
## Architecture (link to design doc)
## Current phase: Discovery / Scoping / POC / Pilot / Prod / Handover
## Top 3 risks + mitigation
## Decisions log (link to ADRs)
## Next 2 weeks
```

### Checklist: "Am I acting like an FDE this week?"

- [ ] I shipped something to a shared environment (not only local).
- [ ] I measured something (eval, latency, cost) and shared numbers.
- [ ] I talked to at least one end user, not only managers.
- [ ] I unblocked a dependency myself instead of waiting.
- [ ] I wrote down a decision and its reason.
- [ ] The customer team learned something they can now do without me.
- [ ] I captured one reusable learning for my own team.

---

## Common mistakes

| Mistake | Why it hurts | Better approach |
|---------|-------------|-----------------|
| Acting like a ticket-taker ("tell me what to build") | Customer often doesn't know; project drifts | Lead discovery; propose options with trade-offs |
| Building in your own account for too long | Surprises at the end: SCPs, VPC, KMS | Get into the customer's dev account in week 1–2 |
| Optimising the prompt before measuring | No proof anything improved | Build eval set first, then iterate |
| Hero mode — doing everything yourself | Customer can't run it after you leave | Pair, document, let them drive |
| Over-promising AI accuracy | Trust collapses at first wrong answer | Set expectations with numbers and human-in-loop |
| Ignoring security until the end | Go-live delayed by months | Meet security in week 1; share data flow early |
| Treating "soft skills" as optional | Great tech, failed engagement | Practise writing and presenting like code |
| Not writing decisions down | Same debate every week; new people confused | ADRs and decisions log |

---

## Best practices / strategies

1. **Get to real data in week one.** Ask for a sample of 50–100 real documents/records on day 1 (under NDA and proper approvals).
2. **Thin vertical slice.** Build end-to-end (ingest → model → UI) badly first, then improve every layer. Do not perfect one layer.
3. **Evals from day one.** Even 20 questions with expected answers is better than zero.
4. **Weekly demos.** Show working software every week. It builds trust and catches misunderstanding early.
5. **Write more than you think.** A short written update prevents long meetings.
6. **Find your champion.** One customer engineer who cares. Invest in them; they become the owner.
7. **Keep a "field notes" doc.** Every weird issue → a note. After 3 years this is your superpower.
8. **Respect the customer's process.** Change advisory boards and security reviews exist for reasons. Work with them early, not around them.

---

## Exercises

**Exercise 1.** List 5 differences between an FDE and an SA, using a real situation (e.g., a customer wants RAG over internal wiki).

<details>
<summary>Sample answer</summary>

1. SA runs a 2-hour architecture workshop and shares a reference architecture; FDE builds the actual pipeline in the customer's account.
2. SA covers 20+ customers so spends ~2 hours/week on this one; FDE spends full-time for 6–8 weeks.
3. SA's output is guidance and maybe a sample repo; FDE's output is production code, IaC, runbooks.
4. SA hands over after design; FDE stays through pilot and production hardening.
5. FDE debugs the wiki export format, permissions mapping, and VPC endpoints personally; SA advises on approach.
</details>

**Exercise 2.** Rewrite this status update with an ownership mindset: *"Waiting for data team to give S3 access. Can't proceed."*

<details>
<summary>Sample answer</summary>

"S3 read access to `s3://acme-claims-raw` is pending with data team (request DATA-221, owner: Priya). I sent the exact IAM policy JSON on Tuesday and she confirmed review on Thursday. Meanwhile I'm building the pipeline using 30 anonymised sample files the claims team shared, so the code will be ready the moment access arrives. If not granted by Thursday EOD, I'll ask our sponsor (Anil) to help prioritise."
</details>

**Exercise 3.** A customer asks you to build a "ChatGPT for the whole company" in 4 weeks. Using the "deploy, not demo" mindset, what would you do?

<details>
<summary>Sample answer</summary>

Do not accept as stated. Run discovery to find 1–2 high-value, narrow use cases (e.g., HR policy Q&A for 5,000 employees). Scope a 4-week POC on that one use case with real HR documents, an eval set of ~100 questions, SSO login, and a pilot group of 50 employees. Define success (e.g., 85% correct answers, 30% fewer HR tickets in the pilot group). Explain that "ChatGPT for everything" is a platform programme built after first use cases prove value.
</details>

**Exercise 4.** Classify as one-way or two-way doors: (a) choosing Claude Sonnet vs Haiku, (b) storing customer data in a non-Indian region, (c) chunk size 512 vs 1024, (d) which team owns the system after handover, (e) using LangChain vs plain boto3.

<details>
<summary>Sample answer</summary>

(a) Two-way — swap model ID, re-run evals. (b) One-way-ish — regulatory/data residency; needs legal/compliance approval and is hard to undo once data has moved. (c) Two-way — re-index. (d) One-way-ish — organisational; must agree early. (e) Mostly two-way but gets costlier over time; decide early with reason in an ADR.
</details>

**Exercise 5.** Draw the engagement lifecycle from memory and write one key artifact for each stage.

<details>
<summary>Sample answer</summary>

Discovery → notes + stakeholder map; Scoping → success criteria + SOW-lite; POC → working thin slice + eval report; Pilot → user feedback + cost report; Production → readiness review + runbooks + dashboards; Handover → training + ownership matrix.
</details>

---

## Interview questions

**Q1. What does a Forward Deployed Engineer do, in your own words?**

<details>
<summary>Model answer</summary>

"An FDE is a software engineer who works directly with customers to get real value from the platform in production. In practice that means: running discovery to find the real problem, scoping a small first win, designing and building the solution in the customer's environment — code, infrastructure, evals — and then hardening it and handing it over so the customer team can run it. The key difference from a normal SWE role is that the requirements are not given to you; you discover them, and success is measured by adoption and business impact, not by features shipped."
</details>

**Q2. Why do you want to be an FDE instead of a product SWE?**

<details>
<summary>Model answer</summary>

Make it personal and specific. Example: "In my last project I built an internal document search tool. The part I enjoyed most was sitting with the operations team, seeing that they searched by policy number not by keywords, and changing the design. I like the loop of talking to users, building fast, and seeing the impact in days. I also like breadth — infra, APIs, GenAI, and people. An FDE role gives me that loop every day, and in GenAI right now the hardest problems are in deployment, not in demos."
</details>

**Q3. Tell me how you would handle a customer who keeps changing requirements every week.**

<details>
<summary>Model answer</summary>

"First I'd find out why — usually it means the success criteria were never clear, or different stakeholders want different things. I'd go back to the written success metrics and scope, and bring the sponsor and the stakeholders together for 30 minutes to agree priorities. New requests go to a visible backlog with impact/effort, and anything that changes timeline I make explicit: 'we can add this, and the pilot moves one week, or we swap it for X'. Weekly demos help, because changes appear earlier and smaller."
</details>

**Q4. What does "deploy, not demo" mean to you?**

<details>
<summary>Model answer</summary>

"It means a POC is only useful if it moves toward production. So from week one I use real data, the customer's account and network constraints, an eval set, IaC rather than console clicks, and logs/metrics. The demo is a checkpoint, not the goal. Many GenAI POCs die because they were built on clean data in a sandbox and the gap to production was never measured."
</details>

**Q5. How is success measured for an FDE?**

<details>
<summary>Model answer</summary>

"Primary: the solution is in production and used — weekly active users, the business KPI it was meant to move (e.g., handling time), and stability. Secondary: the customer team can own it, the customer would act as a reference, platform consumption grows, and I left reusable assets and product feedback for my own team."
</details>

**Q6. Describe a time you had to learn a new technology very quickly to deliver something.**

<details>
<summary>Model answer</summary>

Use STAR (see Module 7.4). Example: "Situation: customer needed Textract for handwritten forms, I had never used it. Task: show extraction accuracy in 1 week. Action: read the docs and AWS samples on day 1, built a small script on 20 real forms on day 2, measured field accuracy, found handwriting dates failed, added a validation + human review step. Result: 94% field-level accuracy with review routing for the rest; customer approved the pilot."
</details>

---

## Glossary of FDE terms

| Term | Meaning |
|------|---------|
| POC | Proof of concept — short build to prove feasibility on real data |
| Pilot | Real users, limited scope, measuring business impact |
| SOW / SOW-lite | Statement of work — written scope, responsibilities, success criteria |
| Exec sponsor | Senior customer leader who owns the outcome and budget |
| Champion | Customer person who actively pushes the project and will own it |
| Readout | Formal presentation of results and the go/no-go decision |
| PRR | Production readiness review |
| Runbook | Step-by-step guide to handle an alarm or operation |
| Handover | Transfer of ownership to the customer team |
| Field notes | Your personal record of lessons from real engagements |
| Two-way door | Reversible decision — decide fast |
| One-way door | Hard-to-reverse decision — think carefully, involve the right people |

---

## Further reading

- AWS Generative AI Innovation Center: https://aws.amazon.com/ai/generative-ai/innovation-center/
- Amazon Leadership Principles: https://www.amazon.jobs/content/en/our-workplace/leadership-principles
- AWS Well-Architected Framework: https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
- AWS Well-Architected Generative AI Lens: https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html
