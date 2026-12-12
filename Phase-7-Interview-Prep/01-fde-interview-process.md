# Module 7.1 — The FDE Interview Process

> Phase 7 · Interview Prep | Est. time: 4 hours

---

## Why this matters

FDE interviews are different from standard software engineering interviews. You will be tested on **coding**, **system design**, and **behaviour** like any SWE — but also on **customer skills**: can you run a discovery conversation, handle ambiguity, explain trade-offs to a non-technical person, and ship under real constraints?

Knowing the format lets you prepare the right way, avoid surprises, and present your experience in the language interviewers look for.

> **Note:** Processes vary by company and change over time. This module describes **common patterns** seen across FDE-style roles (forward deployed engineer, solutions engineer with build focus, AI deployment engineer, GenAI specialist builder, customer engineer). Always read the specific job description and ask your recruiter about the loop.

---

## Learning objectives

1. Describe typical FDE interview loops and what each round assesses.
2. Build a preparation plan matched to the loop.
3. Write a resume and LinkedIn profile tuned for FDE roles.
4. Understand India and global market considerations.
5. Handle recruiter conversations professionally.

---

## Part 1 — Typical interview loops

### 1.1 Common structure

```
 1. Recruiter screen (20–30 min)
      ▼
 2. Technical phone/video screen (45–60 min): coding OR technical deep-dive
      ▼
 3. (Sometimes) Take-home or practical exercise (2–6 hours, or live 60–90 min)
      ▼
 4. Final loop / "onsite" (virtual or in-person): 4–6 interviews, 45–60 min each
      ├─ Coding (practical > puzzle, but DSA still appears)
      ├─ System design (often GenAI-flavoured)
      ├─ Customer scenario / case role-play
      ├─ Behavioural (at Amazon: Leadership Principles in every round)
      ├─ Technical deep-dive on a past project
      └─ Hiring manager conversation
      ▼
 5. Debrief / hiring committee → offer
```

### 1.2 What each round assesses

| Round | What they want to see | How to prepare |
|-------|----------------------|----------------|
| Recruiter screen | Motivation, communication, basic fit, logistics | 2-min pitch; "why FDE"; know your constraints |
| Coding | Clean, working code; problem decomposition; testing; talking while coding | Module 7.2; practise out loud |
| Practical coding | Real-world tasks: APIs, parsing, retries, data processing | Module 7.2 Part 3; Phase 5 projects |
| System design | Requirements gathering, architecture, trade-offs, scale, security, cost, evals | Module 7.3 |
| Customer scenario | Discovery questions, scoping, handling ambiguity, communicating trade-offs | Module 7.5; Modules 4.2, 4.5 |
| Behavioural | Ownership, customer obsession, dealing with conflict/failure, bias for action | Module 7.4 (STAR + LPs) |
| Project deep-dive | Depth: did you actually build it? Decisions, failures, numbers | Know your projects cold |
| Hiring manager | Motivation, growth, team fit, working style (travel, customer time) | Research the team |

### 1.3 Patterns by company type

| Company type | Typical emphasis |
|-------------|------------------|
| **AWS / Amazon** teams (e.g., specialist builder / GenAI innovation-style roles) | Leadership Principles in every interview (behavioural questions in each round), plus coding and design; a "Bar Raiser" interviewer from outside the team; strong focus on customer obsession and ownership; writing skills valued |
| **AI labs** (OpenAI, Anthropic and similar) — forward deployed / applied AI roles | Strong coding (practical), LLM application depth (evals, prompting, agents), customer scenario, often a take-home or project; mission/values alignment |
| **Palantir-style** FDE / Deployment Strategist | Problem decomposition, "decomposition interview" (break a vague problem into parts), coding, learning ability, customer case |
| **Startups** building AI products | Practical build exercise (often take-home), product sense, speed, breadth |
| **Consulting/SI** AI engineering roles | Client scenarios, delivery, architecture, certifications sometimes valued |

### 1.4 What interviewers say they look for in FDE candidates

1. **Can code for real** — not just glue; clean and correct.
2. **Comfort with ambiguity** — asks good questions, makes reasonable assumptions, states them.
3. **Customer empathy** — talks about users and business impact, not only tech.
4. **Ownership** — "I" statements with concrete actions; follows through.
5. **Learning speed** — picks up new tools quickly; evidence of breadth.
6. **Communication** — structured, concise, adapts to audience.
7. **Judgement** — knows when *not* to use AI or complex architectures.

---

## Part 2 — Preparation plan

### 2.1 Eight-week plan (10–12 hours/week)

| Week | Coding (Module 7.2) | Design (7.3) | Behavioural (7.4) | Customer (7.5) | Other |
|------|--------------------|--------------|-------------------|----------------|-------|
| 1 | Arrays/hashing, two pointers (8 problems) | Read framework | List 20 situations from your career | Read 7.5 | Resume draft |
| 2 | Sliding window, stacks (8) | Design #1 RAG (timed) | Write 5 STAR stories | Scenario 1 aloud | LinkedIn update |
| 3 | BFS/DFS (6) + practical: log parser | Design #2 support agent | 5 more stories | Scenario 2 | Project deep-dive prep |
| 4 | Heaps, intervals (6) + rate limiter | Design #3 doc processing | Map stories to LPs | Scenario 3 | Mock interview #1 |
| 5 | DP basics (6) + API retries | Design #4 LLM gateway | Practise aloud, 2 min each | Scenario 4 | Apply to roles |
| 6 | Mixed (8) | Design #5 search/reco | Weak-LP stories | Scenario 5 | Mock #2 |
| 7 | Timed mocks (4) | Redo weakest design | Polish | Role-play with friend | Mock #3 |
| 8 | Light review | Light review | Rehearse top 10 stories | Review | Rest before loop |

### 2.2 Project deep-dive preparation

For each project on your resume, prepare answers to:

| Question | Your notes |
|----------|-----------|
| What problem, for whom, what impact (numbers)? | |
| Architecture: draw it in 2 minutes | |
| Your specific contribution (vs team) | |
| Top 3 decisions and alternatives considered | |
| Hardest bug/failure and how you solved it | |
| How you measured quality (evals) | |
| Cost and how you controlled it | |
| What you would do differently | |
| What happens at 10× scale | |

**Warning:** Interviewers will dig 3–4 levels deep ("Why that chunk size? How did you know? What did the eval show? What else did you try?"). Only list what you can defend.

### 2.3 Mock interviews

- Practise **out loud**. Thinking silently is a different skill.
- Record yourself. Watch for: long silences, filler words, not stating assumptions, not testing code.
- Use peers, mentors, or communities. Swap roles: being the interviewer teaches you what good answers look like.

---

## Part 3 — Resume for FDE roles

### 3.1 Principles

1. **1 page** for < 5 years experience; 2 pages max otherwise.
2. **Impact first**: every bullet = action + technology + measurable result.
3. **Customer-facing signals**: "worked directly with", "led discovery", "presented to", "trained".
4. **Production signals**: "deployed", "in production", "serving N users", "reduced cost by X%".
5. **GenAI specifics**: evals, RAG, agents, guardrails — with numbers.
6. **ATS-friendly**: simple layout, standard headings, no tables/images for key text, PDF.

### 3.2 Template

```text
NAME
City, India · email · phone · linkedin.com/in/... · github.com/...

SUMMARY (2–3 lines)
Software engineer with 3 years building and deploying cloud and GenAI applications on AWS.
Shipped RAG and document-AI systems used by 1,200+ employees; experienced in customer
discovery, CDK/IaC, evaluation pipelines and production operations.

EXPERIENCE
Software Engineer — Company, City                                    Mon YYYY – Present
• Led discovery with the claims operations team and delivered a document-extraction pipeline
  (Step Functions, Textract, Bedrock) processing 3,000 docs/day; cut manual entry time 60%.
• Built evaluation harness (250 labelled cases, LLM-judge calibrated to 87% human agreement)
  integrated into CI; blocked 4 regressions before production.
• Reduced LLM cost per request 45% via model routing and prompt caching while keeping
  accuracy within 1 point.
• Wrote design docs and runbooks; trained 6 platform engineers who now own the system.

Associate Engineer — Company, City                                   Mon YYYY – Mon YYYY
• ...

PROJECTS (if experience is light, put this above Experience)
Enterprise RAG Assistant — github.com/...
• Document-level access control via metadata filters; correctness 74% → 88% over 4 eval iterations.
Multi-Agent Vendor Due-Diligence (capstone) — github.com/...
• Orchestrator + 4 specialist agents over MCP; CDK, CI eval gates, cost dashboard.

SKILLS
Languages: Python, SQL, TypeScript (basic) · AWS: Bedrock, Lambda, ECS, Step Functions, S3,
DynamoDB, Aurora, OpenSearch, IAM, VPC, CloudWatch, CDK · GenAI: RAG, agents (Strands),
MCP, evals, guardrails · Tools: Docker, GitHub Actions, FastAPI, pytest

CERTIFICATIONS (optional)
AWS Certified Solutions Architect – Associate (YYYY) · AWS Certified ... (YYYY)

EDUCATION
B.Tech, Computer Science — College, YYYY
```

### 3.3 Weak vs strong bullets

| Weak | Strong |
|------|--------|
| "Worked on chatbot using LLMs" | "Built HR policy assistant on Bedrock KB serving 4,000 employees; answer correctness 89% on 150-question eval; HR tickets −28% in pilot" |
| "Responsible for AWS infrastructure" | "Migrated 14 console-built resources to CDK with CI/CD (GitHub Actions + OIDC); deployment time 2 h → 12 min" |
| "Good communication skills" | "Presented weekly demos to Head of Operations; wrote design doc approved by CISO in one review" |
| "Knowledge of prompt engineering" | "Reduced JSON parse failures from 7% to 0.2% by moving to tool-use structured output" |

### 3.4 Resume red flags

- Buzzword lists without evidence ("LangChain, LlamaIndex, AutoGen, CrewAI, …" with no projects).
- Claims you can't defend in a deep-dive.
- Only tutorials/courses as projects.
- Long paragraphs; tiny font; 3+ pages.
- Spelling/grammar errors (use a checker; ask someone to review).

---

## Part 4 — LinkedIn and online presence

| Element | Tip |
|---------|-----|
| Headline | "Software Engineer · GenAI on AWS (Bedrock, RAG, Agents) · Building production AI systems" — not just "Engineer at X" |
| About | 4–6 lines: what you build, for whom, proof (numbers), what you're looking for |
| Featured | Pin 2–3 project repos, a demo video, a blog post |
| Experience | Same impact bullets as resume (shorter) |
| Activity | Post monthly: lessons learned, project write-ups, short "today I learned" notes — practical, not hype |
| Recommendations | Ask 2–3 colleagues/managers; ideally one mentioning customer/stakeholder work |
| GitHub | Pinned repos with good READMEs (Phase 5 template); contribution graph doesn't need to be perfect |

**Writing posts as a non-native speaker:** short sentences, one idea per paragraph, a diagram or screenshot, one concrete number. Authenticity beats polish.

---

## Part 5 — India and global market notes

### 5.1 India

- Many global companies (cloud providers, AI companies, SaaS firms, global capability centres — GCCs) hire GenAI/customer-facing engineering roles in Bengaluru, Hyderabad, Pune, Chennai, Gurugram/Noida and Mumbai. The exact title may not be "FDE" — search for: *Forward Deployed Engineer, Solutions Engineer, Customer Engineer, AI Engineer (customer-facing), Specialist Solutions Architect – GenAI, Prototyping Architect / Engineer, Delivery/Professional Services Consultant (AI/ML), Applied AI Engineer*.
- Indian IT services companies and SIs are building GenAI practices with client-facing builder roles — good stepping stones to gain customer exposure.
- Startups (including AI-first startups) often offer the broadest FDE-like experience.
- Notice periods (often 30–90 days) matter to employers — be clear and honest about yours.
- Compensation varies widely by company type, level and city; research using multiple current sources and conversations with people in similar roles. This course does not quote numbers because they change quickly and vary greatly.

### 5.2 Global / remote

- Many FDE roles require **travel to customer sites** and overlap with customer time zones. Clarify expectations (percentage travel, time zones).
- Work authorisation/visa requirements vary by country and company; ask early.
- Remote roles from India for global companies exist but are competitive; strong public evidence (projects, writing, open source) helps.
- English communication is assessed implicitly in every round — practice spoken explanations.

### 5.3 Signals that help in any market

| Signal | Why |
|--------|-----|
| Production experience (even small) | FDE = deployment |
| Customer/stakeholder-facing experience | Core of the role |
| Public portfolio with evals and numbers | Proof of depth |
| AWS certifications (Associate/Professional, ML/AI specialty-type) | Useful filter at some companies; not sufficient alone |
| Writing samples (design docs, blogs) | Amazon-style and many AI companies value writing |
| Domain knowledge (BFSI, healthcare, etc.) | Many FDE teams align to industries |

---

## Part 6 — Recruiter conversations

### 6.1 Your 2-minute pitch

Structure: **Present → Past → Proof → Future.**

> "I'm a software engineer with three years of experience, currently at X, where I build GenAI applications on AWS. Before that I worked on backend APIs and data pipelines. Recently I led a document-AI project with our claims team — I ran discovery with the operations staff, built the pipeline with Step Functions, Textract and Bedrock, and we cut manual entry time by 60%. I enjoy working directly with users and owning things end to end, which is why the FDE role excites me: building real deployments with customers, not just demos."

### 6.2 Questions to ask the recruiter

- What does the interview loop look like? How many rounds, what types?
- Is there a take-home? Time expectation?
- Which language for coding rounds? Online editor or IDE?
- What level is this role? What does success look like in the first 6 months?
- How much customer-facing time and travel?
- Which customers/industries does the team focus on?

### 6.3 Handling compensation questions

- Research ranges beforehand from multiple sources.
- If asked for expectations early, it's acceptable to say: "I'd like to learn more about the role and level first; I'm sure we can find a number that works if it's the right fit." Or give a researched range if pressed.
- Be honest about current compensation if asked and if legally/locally appropriate; you can also focus the discussion on expectations for the new role.

---

## Real-world scenario

**Candidate:** Ananya, 3 years as a backend engineer at a fintech in Bengaluru, 6 months on a GenAI internal tool. Applying for an FDE-style role at a global AI company.

**Initial resume:** "Developed microservices in Java/Spring", "Worked on LLM chatbot", "Skills: Python, Java, AWS, LangChain, OpenAI, Docker, Kubernetes, Kafka, React".

**After coaching:**
- Rewrote the LLM bullet: "Built internal compliance-policy assistant (Bedrock, RAG, FastAPI) used by 600 employees; designed 120-question eval set with compliance team; correctness 71% → 90% via hierarchical chunking and query rewriting."
- Added a customer-facing signal: "Ran 6 discovery sessions with compliance analysts; reduced scope from 'all policies' to top-3 policy families for the first release."
- Added 2 Phase 5 projects with READMEs and demo videos.
- Prepared 12 STAR stories, mapped to LPs.
- Practised 4 customer scenarios aloud with a friend.

**Outcome:** Passed recruiter screen and technical screen; in the final loop, the customer scenario round went best because she naturally asked about users, data, and success metrics before proposing architecture. Coding was average but acceptable. Offer received.

**Lesson:** The FDE-specific rounds (customer scenario, project deep-dive) are where well-prepared candidates stand out. Don't spend 100% of prep on LeetCode.

---

## Templates / checklists

### Day-before checklist

- [ ] Loop schedule, interviewer names/roles (if shared)
- [ ] Tech check: camera, mic, internet backup (phone hotspot), quiet room, charger
- [ ] Coding environment tested (online editor link, language)
- [ ] Whiteboard tool for design (or paper + camera)
- [ ] Top 10 STAR stories reviewed (not memorised word for word)
- [ ] Project architecture diagrams practised (2 minutes each)
- [ ] 2–3 questions for each interviewer
- [ ] Water, sleep

### Questions to ask interviewers

- "What does a typical engagement look like on this team — length, team size, customer involvement?"
- "What's a recent deployment you're proud of, and what made it hard?"
- "How does field feedback flow back into the product?"
- "What separates great FDEs from good ones here?"
- "How is success measured in the first year?"

---

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Only practising DSA | Balance: coding 35%, design 25%, behavioural 20%, customer 20% |
| Jumping into solutions in design/customer rounds | Ask clarifying questions first (2–5 min) |
| "We did..." throughout | Say "I" for your actions; credit the team separately |
| No numbers in stories | Prepare metrics for every story |
| Over-claiming GenAI expertise | Depth over breadth; be honest about what you haven't done |
| Silent coding | Narrate approach, trade-offs, test cases |
| Not asking questions at the end | Always have 2–3 thoughtful questions |
| Negative talk about current employer | Neutral, forward-looking |

---

## Best practices

1. **Treat the interview as a customer engagement**: discover what they need (job description, recruiter info), scope your preparation, demo your value.
2. **Prepare stories before questions.** A good story answers many questions.
3. **State assumptions out loud.**
4. **Close each answer** with a result or a summary.
5. **Follow up** with a short thank-you note to the recruiter.

---

## Exercises

**Exercise 1.** Write your 2-minute pitch and record it. Count filler words.

<details>
<summary>Guidance</summary>

Use Present → Past → Proof → Future. Aim for < 5 fillers ("um", "basically", "actually"). Include one number and one customer-facing example.
</details>

**Exercise 2.** Rewrite three bullets from your current resume using action + tech + result.

<details>
<summary>Example</summary>

"Handled AWS Lambda functions" → "Built 12 event-driven Lambda functions (Python, SQS, DynamoDB) processing 1.2M events/day with 99.95% success; added DLQ alarms that cut failed-event detection time from 1 day to 5 minutes."
</details>

**Exercise 3.** For your strongest project, answer the 9 deep-dive questions in Part 2.2 in writing.

<details>
<summary>Guidance</summary>

If you can't answer "what would you do differently" or "what happens at 10× scale", spend an hour thinking it through — those are the questions that separate levels.
</details>

---

## Interview questions

**Q1. Why do you want to be a Forward Deployed Engineer?**

<details>
<summary>Model answer</summary>

"Three reasons. First, I'm happiest when I see the people using what I build — in my last project, sitting with claims processors changed my design completely. Second, I like breadth: one week infra and IAM, the next week evals and prompts, the next a demo to a business head. Third, in GenAI right now the hardest problems are in deployment — data, security, evaluation, adoption — and that's exactly what FDEs own."
</details>

**Q2. What's the difference between an FDE and a solutions architect, in your view?**

<details>
<summary>Model answer</summary>

"Both are customer-facing and need strong architecture and communication skills. An SA typically covers many customers, advising on architecture and best practices. An FDE goes deep with fewer customers and personally builds and deploys the solution — writes the code, the infrastructure, the evals, and hands it over. Success for an FDE is a system running in production."
</details>

**Q3. Walk me through a project on your resume.**

<details>
<summary>Model answer structure</summary>

1) Problem + users + impact numbers (30 s). 2) Architecture drawn quickly (60 s). 3) Your role (15 s). 4) Two key decisions with alternatives (60 s). 5) Hardest problem and how you solved it (45 s). 6) Results + what you'd do differently (30 s). Then invite questions: "Happy to go deeper on any part — evals, infrastructure or the data pipeline."
</details>

**Q4. Are you comfortable with travel and customer-facing work?**

<details>
<summary>Model answer</summary>

Answer honestly with specifics: "Yes — I've presented to business stakeholders weekly and I enjoy on-site work. I can travel up to about X% (state your real constraint). I'd like to understand the usual pattern for this team."
</details>

**Q5. "In GenAI, the hardest problem is deployment — data, security, evaluation, adoption." How would you solve these?**

> This is a very common FDE question. The interviewer wants to see that you know a demo is not a product, and that you have a **plan for each blocker**, not only opinions. Answer in this order: *short spoken answer → one concrete example per area → how you measure success.*

<details>
<summary>Model answer — the 90-second spoken version</summary>

"I agree. The model is usually the easy part. I treat deployment as four gates, and I don't go to production until each one is passed.

**Data:** I start with the data, not the model. In week one I check where the data lives, who owns it, how clean and fresh it is, and whether we are allowed to use it. Then I build an ingestion pipeline with quality checks and metadata, such as owner, date and access level, so retrieval stays correct and up to date.

**Security:** I design it in from day one. That means least-privilege IAM, private networking with VPC endpoints, encryption with KMS, PII redaction, guardrails against prompt injection, and document-level access control so a user can only get answers from documents they are allowed to see. I involve the customer's security team early, so the review is not a surprise at the end.

**Evaluation:** Before building a lot, I create a golden dataset of 50 to 200 real questions with the business experts. I measure faithfulness, relevance and refusal behaviour, and I run these tests on every change, like unit tests. That lets us say 'accuracy went from 71% to 89%' instead of 'it feels better'.

**Adoption:** I treat users as part of the system. I find a real champion in the business, start with a small pilot group, show sources and citations so people trust the answers, add a human fallback, collect thumbs up/down feedback, and train the team. I track usage and time saved, not only accuracy.

In my experience, projects fail on adoption and data far more often than on model quality."
</details>

<details>
<summary>Deep dive — what you actually do for each gate</summary>

### Gate 1 — Data

| Problem | What you do | AWS / tools |
|---------|-------------|-------------|
| Data is scattered (SharePoint, S3, email, databases) | Inventory sources, owners and formats in week 1; start with ONE high-value source | S3, AWS Glue, Bedrock Knowledge Bases connectors |
| Data is messy (scanned PDFs, tables, duplicates, old versions) | Parse, clean, dedupe; keep only the latest version; test chunking on real documents | Amazon Textract, Lambda, Step Functions |
| Data goes stale | Scheduled or event-driven re-sync; store `last_updated`; show the date in answers | S3 events, EventBridge, KB sync jobs |
| Unclear who may use it | Get written approval; classify data (public / internal / confidential / regulated) | Macie, Lake Formation, tagging |
| No ground truth | Ask business experts to write and approve the golden questions | Spreadsheet → JSONL |

**Rule:** "Garbage in, confident garbage out." Fix retrieval quality before touching prompts or models.

### Gate 2 — Security and compliance

| Risk | Control |
|------|---------|
| Over-broad access | Least-privilege IAM roles per service; no long-lived keys; separate dev/stage/prod accounts |
| Data leaving the network | VPC endpoints / PrivateLink for Bedrock and S3; no public internet path |
| Sensitive data in prompts or logs | PII redaction (Bedrock Guardrails, Comprehend); mask logs; set log retention |
| Encryption | KMS customer-managed keys at rest, TLS in transit |
| User sees documents they should not | Store ACL metadata with each chunk; filter at retrieval by the user's identity (Cognito / IAM Identity Center groups) |
| Prompt injection and jailbreaks | Guardrails, delimit untrusted text, no powerful tools without approval, validate output |
| Regulation (HIPAA, PCI, GDPR, India DPDP / RBI localisation) | Pick the right region, sign the needed agreements, keep an audit trail (CloudTrail, Bedrock invocation logs) |
| Surprise at the end | Hold a **security review in week 1–2**, share the architecture and threat model early |

**Rule:** Security is a design input, not a final checklist. Late security reviews kill projects.

### Gate 3 — Evaluation

1. **Define "good"** with the business: correct, grounded in sources, polite, refuses when unsure. Pick 3–5 metrics.
2. **Build the golden dataset** (50–200 real questions, including tricky and unanswerable ones).
3. **Measure the parts separately:** retrieval (hit rate, MRR, context recall) and generation (faithfulness, relevance, correctness). This tells you *where* the problem is.
4. **Automate:** run evals in CI on every prompt, model or chunking change; fail the build if quality drops.
5. **Use LLM-as-judge plus humans:** a judge model scores at scale; experts review a sample to check the judge.
6. **Keep evaluating in production:** sample real conversations, track thumbs up/down, refusals and cost, and alert on drift.

**Rule:** If you can't measure it, you can't improve it, and you can't convince a skeptical customer.

### Gate 4 — Adoption

| Problem | What you do |
|---------|-------------|
| "We don't trust AI" | Show citations, let users open the source, say "I don't know" honestly, start with low-risk tasks |
| No business owner | Find a champion who owns the KPI; agree success numbers up front (time saved, tickets deflected) |
| Users keep old habits | Put the tool inside the tools they already use (Slack, Teams, CRM); run a small pilot, then widen |
| Fear of job loss | Position it as an assistant that removes boring work; involve users in design and testing |
| Nobody maintains it after you leave | Write runbooks, train the customer's engineers, give them dashboards and an on-call path |
| Quality complaints | Feedback buttons, weekly review of bad answers, quick fixes shown back to users |

**Rule:** A system nobody uses has zero value, however accurate it is.

### How the four gates fit together

```
 Week 1-2      Week 2-4          Week 3-6            Week 5-8+
 ┌────────┐   ┌────────────┐   ┌──────────────┐   ┌───────────────┐
 │ DATA   │──►│ SECURITY   │──►│ EVALUATION   │──►│ ADOPTION      │
 │ audit  │   │ review +   │   │ golden set + │   │ pilot users + │
 │ + pipe │   │ controls   │   │ CI evals     │   │ feedback loop │
 └────────┘   └────────────┘   └──────────────┘   └───────────────┘
      └──────────── all four keep running after launch ───────────┘
```
In practice these run in parallel; the order shows what must be *started* first.

### A short example to tell the interviewer

"For an insurance client's claims assistant, the first problem was data: 40% of the policy documents were scanned PDFs, and old versions were mixed in with new ones. I added a Textract step and kept only the latest version. For security, I stored a `region` and `role` tag on each chunk and filtered at retrieval, so adjusters only saw documents for their own region. For evaluation, two senior adjusters wrote 120 questions; faithfulness started at 71% and reached 91% after fixing chunking and adding a reranker. For adoption, we piloted with 15 adjusters, added citations, and a weekly review of thumbs-down answers. After six weeks, average time to answer a policy question fell from about 12 minutes to 3."

*(Replace the numbers with a real project of yours. Never invent results in a real interview.)*
</details>

<details>
<summary>Likely follow-up questions</summary>

- **"Which of the four is hardest?"** — "Usually data and adoption, because they depend on people and processes, not only code. Evaluation is the one I invest in first, because it tells me where the other problems are."
- **"What if the customer won't give you data access?"** — "I start with a small, approved sample or synthetic data, and use that time to agree the access process with their security team. I show a thin working slice so they can see the value and the controls."
- **"What if accuracy is only 80% and they want 99%?"** — "I find out what the cost of an error is. Then I narrow the scope, add citations and human review for high-risk cases, and measure by category. Some tasks can be 99% with rules and retrieval; others need a person in the loop."
- **"How do you stop the pilot from dying?"** — "A named business owner, clear success metrics, a small group of motivated users, a weekly feedback review, and a handover plan from day one."
- **"What do you do first on day one?"** — "Meet the users and the data owner, define the success metric, and ask for the security contact. Those three conversations decide most of the outcome."
</details>

> **Practise:** Say the 90-second version aloud, record yourself, and keep it under two minutes. Then prepare your own real example for each gate. Related modules: [Prototype to Production](../Phase-4-FDE-Skills/04-prototype-to-production.md), [Evaluation of GenAI](../Phase-3-GenAI-on-AWS/09-evaluation-of-genai.md), [Guardrails & Responsible AI](../Phase-3-GenAI-on-AWS/10-guardrails-and-responsible-ai.md), [Security on AWS](../Phase-2-AWS-Cloud/13-security-on-aws.md).

---

## Further reading

- Amazon Leadership Principles: https://www.amazon.jobs/content/en/our-workplace/leadership-principles
- Amazon interview tips: https://www.amazon.jobs/content/en/how-we-hire/interview-prep
- AWS Certification: https://aws.amazon.com/certification/
- Amazon's writing culture (working backwards): https://www.aboutamazon.com/news/workplace/an-insider-look-at-amazons-culture-and-processes
