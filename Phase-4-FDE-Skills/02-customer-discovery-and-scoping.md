# Module 4.2 — Customer Discovery and Scoping

> Phase 4 · FDE Skills | Est. time: 8 hours

---

## Why this matters

Most failed GenAI projects did not fail because of a bad model. They failed because the team **solved the wrong problem**, or the **right problem with no way to measure success**, or **without the data needed**. Discovery and scoping are where an FDE prevents these failures.

Discovery = understanding the customer's real problem, people, processes, data and constraints.
Scoping = turning that understanding into a small, measurable, achievable first project (usually a 4–8 week POC).

If you get these two right, building is the easy part. If you get them wrong, no amount of good code will save the engagement.

---

## Learning objectives

After this module you will be able to:

1. Run a 60-minute discovery call using a structured playbook.
2. Use a question bank to uncover business pain, users, data, constraints and decision-makers.
3. Convert a vague business problem into a clear technical problem statement.
4. Define measurable success metrics (business KPIs and technical metrics).
5. Assess feasibility and data readiness with a scoring rubric.
6. Scope a 4–8 week POC and write a "SOW-lite".
7. Say "no" (or "not yet") politely and professionally.

---

## Part 1 — Basics: The discovery call

### 1.1 Before the call (preparation: 30–60 minutes)

| Prepare | How |
|---------|-----|
| Company context | Annual report, website, news. What is their business? Which regulations (RBI, IRDAI, HIPAA, GDPR, DPDP Act)? |
| Who is attending | LinkedIn: roles, background. Who is the decision-maker? |
| What the account team knows | Ask your account manager/SA: history, AWS usage, previous projects, politics |
| Hypotheses | Write 3 guesses about likely use cases. You'll test them, not push them. |
| Agenda | Send 24h before. |

**Sample agenda email:**

```text
Subject: Agenda – GenAI discovery session, Thu 11:00 IST

Hi Meera,

Looking forward to Thursday. Proposed agenda (60 min):
1. Introductions (5 min)
2. Your goals and current challenges in claims processing (20 min)
3. Walk-through of the current process, ideally with a real example (15 min)
4. Data and systems involved (10 min)
5. Next steps (10 min)

It would help a lot if someone from the claims operations team who
does the work daily could join for item 3.

Best regards,
Ravi
```

### 1.2 The call structure (60 minutes)

```
 0-5   INTRO       Who we are, why we're here, "our goal today is to understand, not to sell"
 5-25  PROBLEM     Goals, pain, impact, who suffers, what's been tried
25-40  PROCESS     Walk through one real example end to end ("show me")
40-50  DATA/SYS    Where data lives, formats, volumes, access, constraints
50-60  NEXT STEPS  Summarise back, agree follow-ups, owners, dates
```

### 1.3 Golden rules for the call

1. **Listen 70%, talk 30%.** You're there to learn.
2. **Ask "why" and "show me".** "Can you share your screen and show me how you process one claim today?" is the most valuable sentence in discovery.
3. **Quantify.** "How many per day? How long does each take? What does an error cost?"
4. **Don't jump to solutions.** If you say "we can use RAG" in minute 5, you stop learning.
5. **Summarise back.** "Let me check I understood: ..." This catches misunderstandings and shows respect.
6. **Take notes in a shared structure** (template at the end).
7. **Find the people who do the work.** Managers describe the process as it should be; operators describe it as it is.

---

## Part 2 — Intermediate: Question bank

Use these as a menu. Don't ask all of them. Pick 10–15 per call.

### 2.1 Business goals and pain

| # | Question | What you learn |
|---|----------|----------------|
| B1 | What business outcome are you trying to improve this year? | Strategic goal (cost, revenue, risk, CX) |
| B2 | What happens today if nothing changes? | Urgency |
| B3 | Who feels this pain most? How do you know? | Real users, evidence |
| B4 | How do you measure this process today? | Existing KPIs = baseline |
| B5 | What does one error / one delay cost you? | Value of improvement |
| B6 | Have you tried to solve this before? What happened? | Past failures, politics |
| B7 | If this works perfectly, what changes in 6 months? | Vision, success definition |
| B8 | Why now? | Budget, executive push, competitor, regulation |

### 2.2 Users and process

| # | Question |
|---|----------|
| U1 | Who are the end users? How many? What is their skill level? |
| U2 | Walk me through one real case from start to finish. |
| U3 | Which step takes the most time? Which step has the most errors? |
| U4 | What decisions does the user make? Which require judgement? |
| U5 | What tools/screens do they use? |
| U6 | What languages do users and documents use? (English, Hindi, regional, mixed) |
| U7 | Where would an AI suggestion fit in their workflow — inside an existing tool or a new screen? |

### 2.3 Data

| # | Question |
|---|----------|
| D1 | What data is involved? Documents, database tables, emails, call recordings? |
| D2 | Where does it live? (S3, SharePoint, on-prem file server, Oracle, SAP, Salesforce) |
| D3 | Volume? (number of docs, size, growth per month) |
| D4 | Format and quality? (scanned PDFs, handwritten, tables, images) |
| D5 | Who owns the data and who approves access? |
| D6 | Does it contain PII / PHI / financial data? Classification level? |
| D7 | Do we have labelled examples or historical decisions? (gold for evals) |
| D8 | How often does it change? How fresh must answers be? |
| D9 | Are there access permissions per document/user that we must respect? |

### 2.4 Technical environment and constraints

| # | Question |
|---|----------|
| T1 | Which AWS accounts/regions can we use? Landing zone, SCPs? |
| T2 | Is Bedrock enabled? Which models approved by your AI governance? |
| T3 | Data residency requirements? (e.g., data must stay in ap-south-1) |
| T4 | Network: internet egress allowed? VPC endpoints required? |
| T5 | Identity: SSO provider (Azure AD/Entra ID, Okta)? |
| T6 | Integration points: which systems must we read from / write to? APIs available? |
| T7 | Security review process and timeline? |
| T8 | Who will own and run this after go-live? |

### 2.5 Decision and commercial

| # | Question |
|---|----------|
| C1 | Who decides if we go to production? |
| C2 | What evidence will they need? |
| C3 | Is there budget for production run costs? |
| C4 | Any deadlines (board meeting, regulatory date, peak season)? |
| C5 | Who else should we talk to? |

### 2.6 Stakeholder map

Draw this after the first 1–2 calls.

```
                    HIGH INFLUENCE
                         │
   Keep satisfied        │      Manage closely
   - CISO (veto power)   │      - Exec sponsor (COO)
   - Legal/Compliance    │      - Head of Claims (business owner)
 ────────────────────────┼─────────────────────────── HIGH INTEREST
   Monitor               │      Keep informed
   - Procurement         │      - Claims agents (users)
                         │      - IT platform team (future owners)
                    LOW INFLUENCE
```

Note **blockers** (CISO, data owner) early. Meet them in week 1, not week 8.

---

## Part 3 — Intermediate: From business problem to technical problem

### 3.1 The translation ladder

```
Business goal      →  "Reduce claims cost"
Business problem   →  "Adjusters spend 45 min/claim reading 30-page medical reports"
User job           →  "Find diagnosis, treatment, dates, amounts; check against policy coverage"
AI task            →  "Extract fields + summarise + answer coverage questions with citations"
Technical problem  →  "Textract → structured extraction (LLM) → RAG over policy wordings → UI in claims system"
Success metric     →  "Handling time 45 → 20 min; field accuracy ≥95%; adjuster acceptance ≥85%"
```

### 3.2 Common GenAI task patterns

| Business ask | Likely AI pattern | Key risk |
|--------------|-------------------|----------|
| "Search our documents better" | RAG / semantic search | Permissions, stale content |
| "Read these forms automatically" | IDP: Textract + LLM extraction | Scanned quality, handwriting |
| "Answer customer queries" | RAG + agent with tools + handoff | Wrong answers to customers, liability |
| "Summarise calls / meetings" | Transcribe + LLM summary | PII, accuracy of action items |
| "Let business users query data" | Text-to-SQL | Wrong SQL, data security |
| "Write first drafts" (emails, reports) | Generation with templates | Tone, compliance |
| "Classify / route tickets" | LLM classification (or classic ML) | Cheaper non-LLM option may win |
| "Automate the whole process" | Agentic workflow | Too ambitious; start with assistive |

### 3.3 Assistive vs autonomous

Always ask: **Does a human review the output before action?**

| Mode | Example | Accuracy needed | Risk | Good first POC? |
|------|---------|----------------|------|-----------------|
| Assistive (human in loop) | Draft reply, agent edits & sends | 80–90% useful | Low | **Yes** |
| Semi-autonomous | Auto-approve claims < ₹10,000 if confidence high | 98%+ on that slice | Medium | After pilot |
| Autonomous | Bot answers customers directly | Very high + guardrails | High | Rarely first |

Starting assistive makes the project safer, faster to approve, and creates labelled data (human edits) for later.

---

## Part 4 — Intermediate: Success metrics

### 4.1 Three levels of metrics

| Level | Examples | Who cares |
|-------|----------|-----------|
| **Business KPI** | Handling time, cost per case, CSAT, revenue, compliance errors | Exec sponsor |
| **User/adoption** | % users active weekly, % suggestions accepted, edit distance, user rating | Business owner |
| **Technical** | Accuracy/groundedness, retrieval recall@k, latency p95, cost per request, error rate | Engineering |

A good POC has **1–2 business metrics, 1–2 adoption metrics, 3–4 technical metrics**, each with **baseline and target**.

### 4.2 SMART metric examples

| Weak | Strong |
|------|--------|
| "Faster claims" | "Median adjuster handling time for motor claims drops from 45 to 25 minutes for the 20-adjuster pilot group over 4 weeks" |
| "Accurate answers" | "≥ 90% of answers rated correct & grounded on a 150-question eval set reviewed by 2 policy experts" |
| "Good performance" | "p95 end-to-end latency ≤ 8 seconds for questions; ≤ 60 seconds for full document summary" |
| "Cheap" | "Model + infra cost ≤ ₹15 per claim processed at 2,000 claims/day" |

### 4.3 Getting the baseline

No baseline = no proof of improvement. Ways to get it:
- Existing reports (average handling time from the claims system).
- Time-and-motion: watch 5 users process 3 cases each, time it.
- Sample audit: take 100 past cases, measure error rate.

---

## Part 5 — Advanced: Feasibility and data readiness

### 5.1 Feasibility scoring rubric

Score each 1 (bad) – 5 (good). Total < 20 = high risk; 20–27 = workable with mitigations; ≥ 28 = strong candidate.

| Dimension | 1 | 3 | 5 |
|-----------|---|---|---|
| Business value | Nice-to-have | Clear but modest | Large, measurable, sponsor cares |
| Data availability | Unknown / no access | Exists, access pending | Available, sample in hand |
| Data quality | Handwritten, inconsistent | Mixed | Clean digital text/structured |
| Task fit for GenAI | Needs exact math/deterministic | Partly | Language understanding, summarisation, extraction |
| Error tolerance | Zero tolerance, no human review | Some review | Human-in-loop, errors cheap |
| Integration complexity | Legacy, no APIs | Some APIs | Standalone or modern APIs |
| Stakeholder support | No sponsor | Sponsor, weak users | Strong sponsor + champion users |

### 5.2 Data readiness checklist

- [ ] Data sources listed with owners
- [ ] Sample (50–500 items) received and inspected **by you personally**
- [ ] Formats profiled (% scanned, % tables, languages, avg pages)
- [ ] Sensitive data classified; masking/handling agreed
- [ ] Access path agreed (S3 bucket, API, DB read replica)
- [ ] Freshness requirement known (real-time, daily, weekly)
- [ ] Permission model known (who can see which docs)
- [ ] Ground truth exists or can be created (SMEs available for N hours)

### 5.3 Quick data profiling script

Run this on the sample folder in week 1. It tells you the hard truth fast.

```python
"""profile_docs.py - quick profile of a folder of PDFs."""
import sys
from pathlib import Path
from collections import Counter

from pypdf import PdfReader  # pip install pypdf


def profile(folder: str) -> None:
    stats = Counter()
    pages_total = 0
    for pdf in Path(folder).rglob("*.pdf"):
        stats["files"] += 1
        try:
            reader = PdfReader(str(pdf))
            if reader.is_encrypted:
                stats["encrypted"] += 1
                continue
            n = len(reader.pages)
            pages_total += n
            text_chars = sum(len(p.extract_text() or "") for p in reader.pages)
            if text_chars / max(n, 1) < 100:
                stats["likely_scanned"] += 1   # little extractable text -> needs OCR
            if n > 50:
                stats["long_docs_50p+"] += 1
        except Exception as exc:  # corrupted files are common in real data
            stats["errors"] += 1
            print(f"ERROR {pdf.name}: {exc}")
    print(dict(stats))
    print(f"avg pages/file: {pages_total / max(stats['files'], 1):.1f}")


if __name__ == "__main__":
    profile(sys.argv[1])
```

Typical surprise output: `{'files': 500, 'likely_scanned': 210, 'encrypted': 12, 'errors': 7, 'long_docs_50p+': 41}`. Now you know you need Textract, a password-handling plan, and chunking strategy for long documents — **before** you promised a timeline.

---

## Part 6 — Advanced: Scoping a 4–8 week POC

### 6.1 Principles

1. **One use case, one user group, one data source (or two).**
2. **Real data, customer account** (or a clear path to it).
3. **Measurable exit criteria** agreed in writing.
4. **Production-shaped**: IaC, logging, basic security from day 1 — so POC can grow into pilot.
5. **Time-boxed**: fixed timeline, flexible scope.

### 6.2 Sample 6-week POC plan

| Week | Goals | Demo/Output |
|------|-------|-------------|
| 0 (pre) | Access, accounts, Bedrock model access, sample data | Kickoff deck, access checklist done |
| 1 | Thin slice end-to-end on 20 docs; eval set v0 (30 Qs) | Working ugly demo |
| 2 | Full ingest of sample corpus; retrieval tuning; eval v1 (100 Qs) | Retrieval metrics |
| 3 | Generation + citations + guardrails; simple UI | Accuracy report v1 |
| 4 | User testing with 5 users; fix top issues | User feedback summary |
| 5 | Hardening: logging, cost tracking, IAM least privilege | Cost per request report |
| 6 | Final eval, exec readout, go/no-go for pilot | Readout deck + pilot plan |

### 6.3 SOW-lite (template)

A SOW-lite is a 1–2 page agreement. It's not a legal contract; it aligns expectations.

```markdown
# SOW-lite: Claims Document Assistant POC
**Customer:** ABC General Insurance    **Version:** 1.0   **Date:** 2026-01-12

## 1. Objective
Show that a GenAI assistant can reduce motor-claim document review time
by summarising surveyor and hospital reports and answering coverage questions with citations.

## 2. In scope
- Motor claims only; English documents (PDF, scanned + digital)
- Up to 2,000 historical claim files (anonymised) in customer dev account (ap-south-1)
- Summary + 10 key-field extraction + Q&A over policy wordings
- Simple web UI behind customer SSO for 10 pilot adjusters
- Eval set of 150 questions built with 2 claims SMEs

## 3. Out of scope
- Health/property claims; Hindi/regional documents
- Writing back to the core claims system (read-only)
- Automated approval/rejection decisions
- Production SLAs, DR

## 4. Success criteria (exit)
| Metric | Baseline | Target |
| Field extraction accuracy | n/a | ≥ 95% on 10 fields |
| Q&A correct & grounded | n/a | ≥ 90% |
| Review time per claim (pilot users) | 45 min | ≤ 25 min |
| p95 latency (Q&A) | n/a | ≤ 8 s |

## 5. Responsibilities
| Customer | AWS FDE team |
| Data access & anonymisation; 2 SMEs × 4 hrs/week; security reviewer; 10 pilot users | Architecture, build, evals, weekly demos, readout |

## 6. Timeline: 6 weeks from access granted (target start 2026-01-19)
## 7. Assumptions & dependencies
- Bedrock model access approved for Claude models in ap-south-1 (or cross-region inference approved)
- Access to sample data by day 3
## 8. Risks
| Risk | Mitigation |
## 9. Sign-off: <business owner>, <customer tech lead>, <FDE lead>
```

### 6.4 Saying no (or "not yet")

FDEs protect the engagement by saying no to the wrong things. Use the formula:

> **Acknowledge → Reason (with data) → Alternative → Ask**

| Request | Response |
|---------|----------|
| "Can we add Hindi documents too?" | "That's a valuable extension. Our sample shows Hindi docs are 8% of volume and mostly scanned, which needs a different OCR approach and new eval questions — that's ~2 extra weeks. Can we finish English first, prove value, and make Hindi phase 2? I'll add it to the backlog with an estimate." |
| "Let the bot auto-reject fraudulent claims." | "I understand the efficiency goal. Auto-rejection carries regulatory and customer-fairness risk, and we have no labelled fraud data to evaluate it. A safer first step is flagging suspicious claims for human review, which also produces labels we need. Shall we scope that?" |
| "We need 100% accuracy." | "No system — human or AI — is 100%. Today's manual error rate from the audit is ~6%. Let's target being better than today on the measured eval set, with human review for low-confidence cases. Would that meet the business need?" |
| "Can you also build us a data lake?" | "That's a bigger platform programme — outside this POC. I can introduce our data analytics specialists. For this POC we'll read directly from the S3 bucket you already have." |

### 6.5 When to walk away (or pause)

- No executive sponsor and no budget for production.
- No access to real data after 3–4 weeks of trying.
- Task requires near-perfect accuracy with no human review and no tolerance for errors.
- Customer wants a demo only for a board slide with no intent to deploy.

Pausing politely saves your time for customers who will go to production.

---

## Real-world scenario

**Customer:** National retail chain (1,200 stores). **Ask:** "We want a GenAI chatbot for store managers."

**Discovery findings (after 3 calls + 1 store visit):**
- Store managers call a central helpdesk ~8,000 times/month. 60% of calls are about SOPs (returns, refunds, stock transfer, POS errors).
- SOPs are in 340 PDFs and a SharePoint wiki. 30% are outdated duplicates.
- Managers use tablets; many prefer Hindi; network in some stores is poor.
- Helpdesk is outsourced; cost per call ₹110.

**Translation:** Business problem = helpdesk cost + manager time. AI task = RAG Q&A over SOPs with citations, bilingual. Technical risks = outdated duplicates (content quality), Hindi queries, low bandwidth.

**Scoping decisions:**
- POC: 50 stores, English + Hindi questions, answers in the language asked, top 80 SOP documents (cleaned with the ops team — **content cleanup was a customer responsibility in the SOW-lite**).
- Success: 25% reduction in SOP helpdesk calls from pilot stores; ≥ 85% answers correct on 200-question eval (100 English, 100 Hindi/Hinglish).
- Out: POS troubleshooting with live system data (phase 2, needs API integration).

**Result:** POC hit 88% accuracy; calls from pilot stores dropped 31%. The key success factor: the FDE insisted on content cleanup in scope. Without it, the bot would have quoted outdated refund policies.

---

## Templates / checklists

### Discovery notes template

```markdown
# Discovery notes — <Customer> — <Date>
Attendees: <name / role>
## Business goal
## Current process (step by step, with times)
## Pain points (quantified)
## Users (who, how many, skill, language, device)
## Data (source, owner, format, volume, sensitivity, freshness)
## Systems & integration
## Constraints (security, region, network, timeline, budget)
## Decision makers & process
## Hypotheses for use cases (ranked)
## Open questions / follow-ups (owner, date)
```

### Use-case prioritisation matrix

| Use case | Value (1-5) | Feasibility (1-5) | Data ready (1-5) | Risk (1=high,5=low) | Total | Pick? |
|----------|------------|-------------------|------------------|---------------------|-------|-------|
| SOP Q&A for store managers | 4 | 5 | 3 | 4 | 16 | ✅ |
| Demand forecasting with LLM | 4 | 2 | 3 | 3 | 12 | ❌ (classic ML better) |
| Auto-generate product descriptions | 3 | 5 | 4 | 4 | 16 | ✅ phase 2 |

### POC kickoff access checklist

- [ ] AWS dev account ID, IAM role for FDE (federated via customer SSO)
- [ ] Region confirmed; Bedrock model access enabled for required models
- [ ] Service quotas checked (tokens/min, requests/min) for chosen models
- [ ] Sample data location + read permission
- [ ] Git repo location (CodeCommit / GitHub Enterprise / GitLab) and CI tool
- [ ] Network: VPC, subnets, VPC endpoints list approved
- [ ] Slack/Teams channel created; meeting cadence agreed
- [ ] SMEs named with weekly hours

---

## Common mistakes

| Mistake | Consequence | Fix |
|---------|-------------|-----|
| Only talking to managers | Build for imagined process | Shadow real users; "show me" |
| Pitching solutions in discovery | Miss real pain; customer feels sold to | Ask, listen, summarise; solutions later |
| No baseline measured | Can't prove ROI at readout | Measure current state in week 0–1 |
| Scoping 5 use cases in one POC | Nothing finishes well | One use case, done properly |
| Accepting "we'll give data later" | POC on fake data, fails on real | Make data access a precondition with date |
| Ignoring the content quality problem | Bot quotes outdated/conflicting docs | Put content cleanup in scope with owner |
| Success criteria only technical | Exec doesn't care about "F1 = 0.87" | Link to business KPI |
| Not writing the SOW-lite | Scope creep, disputes at readout | 2-page written agreement, signed off |

---

## Best practices / strategies

1. **"Show me one real example"** beats an hour of slides.
2. **Write the success criteria before writing code.** Then re-read them every week.
3. **Profile data yourself in week 1** — don't trust descriptions.
4. **Prefer assistive (human-in-loop) first.** Faster approvals, safer, creates training data.
5. **Fixed time, flexible scope.** Cut features, not deadlines or quality.
6. **Make customer responsibilities explicit** (data, SMEs, access, content cleanup).
7. **Pre-wire the readout.** Before the final exec meeting, walk the business owner through results 1:1 so there are no surprises.
8. **Keep a "parking lot"** of good ideas for phase 2. People feel heard; scope stays protected.

---

## Exercises

**Exercise 1.** A logistics company says: "We want to use GenAI to improve customer service." Write 8 discovery questions you'd ask first.

<details>
<summary>Sample answer</summary>

1. What customer service metric matters most to you this year (CSAT, cost per contact, resolution time)?
2. How many contacts per month, by channel (phone, email, chat, WhatsApp)?
3. What are the top 5 contact reasons? Do you have this breakdown?
4. Can you show me one real email/chat and how the agent handles it?
5. Which systems does the agent use to answer (tracking, CRM, knowledge base)?
6. What does the knowledge base look like and who maintains it?
7. Which languages do customers write in?
8. Who would approve sending AI-generated responses directly to customers vs agent-reviewed?
</details>

**Exercise 2.** Convert this into a SMART success metric: "The AI should make HR faster."

<details>
<summary>Sample answer</summary>

"For the 3 pilot business units (~2,500 employees), HR policy tickets raised in ServiceNow drop by ≥ 30% over 6 weeks versus the previous 6 weeks, while ≥ 85% of assistant answers are rated correct on a 120-question eval set reviewed by HR policy owners."
</details>

**Exercise 3.** Score this use case on the feasibility rubric and decide: A hospital wants an LLM to read discharge summaries (80% scanned, handwritten notes) and auto-code ICD-10 codes for billing, with no human coder review.

<details>
<summary>Sample answer</summary>

Value 5, Data availability 3, Data quality 1 (handwritten scans), Task fit 3 (coding needs precision), Error tolerance 1 (no review, billing/compliance risk), Integration 3, Stakeholder 4 → total 20: borderline/high risk. Recommendation: re-scope to **assistive** coding — suggest top-3 codes with evidence spans for human coders, start with typed (digital) summaries only, measure coder time saved and suggestion acceptance rate.
</details>

**Exercise 4.** The customer's CTO asks, in week 4 of a 6-week POC, to add integration with SAP. Write your response.

<details>
<summary>Sample answer</summary>

"Thanks — SAP integration is the logical next step for production. Adding it now would need RFC/OData access, a new security review and probably 2–3 weeks, which would put our readout at risk. My suggestion: we finish the POC as agreed, and I include an SAP integration design and estimate in the pilot plan we present in week 6. If SAP is essential for the go/no-go decision, we could swap out the UI work to make room — but I'd recommend the first option. Which do you prefer?"
</details>

**Exercise 5.** Write the "In scope / Out of scope" section of a SOW-lite for a text-to-SQL POC for a finance team.

<details>
<summary>Sample answer</summary>

In scope: read-only queries on 12 curated tables in the finance Redshift data mart (GL, AP, AR); English questions; 15 pilot analysts; SQL shown to user before execution; eval set of 100 question/SQL pairs. Out of scope: write/DDL queries; tables outside the curated set; row-level security beyond existing Redshift grants; dashboards/visualisation beyond simple tables; integration with Excel.
</details>

---

## Interview questions

**Q1. Walk me through how you would run a discovery for a new customer.**

<details>
<summary>Model answer</summary>

"I prepare by researching the company, attendees, and the account history, and I send an agenda. In the call I spend most of the time on their goals and pain, and I ask to see one real example of the current process. I quantify: volumes, time per case, error costs. Then I cover data — where it lives, format, sensitivity, access — and constraints like region, security review, and identity. I summarise back what I heard and agree next steps with owners. After the call I write structured notes, a stakeholder map, and a ranked list of use cases with a feasibility score. Usually I need 2–3 sessions including one with end users before scoping."
</details>

**Q2. How do you define success for a GenAI POC?**

<details>
<summary>Model answer</summary>

"Three layers: one or two business KPIs with a measured baseline, like handling time; adoption metrics like acceptance rate of suggestions; and technical metrics — accuracy on an agreed eval set built with SMEs, latency p95, and cost per request. All with targets agreed in writing before building. I also agree what happens if we hit them — for example, go to a pilot with 50 users."
</details>

**Q3. A customer insists on a use case you think won't work. What do you do?**

<details>
<summary>Model answer</summary>

"I first make sure I understand why they want it — sometimes there's a valid driver I missed. Then I explain my concern with evidence: for example, data profiling shows most documents are handwritten, or there's no tolerance for errors. I offer an alternative that gets them toward their goal with lower risk — often an assistive version or a narrower slice. If they still want it, I propose a short, time-boxed feasibility spike with clear kill criteria, so we learn fast without betting the whole engagement."
</details>

**Q4. What's in a good POC scope?**

<details>
<summary>Model answer</summary>

"One use case, one user group, real data in the customer's environment, a fixed timeline of 4–8 weeks, written in/out of scope, measurable exit criteria, named customer responsibilities like SMEs and data access, and a production-shaped build — IaC, logging, security basics — so it can grow into a pilot instead of being thrown away."
</details>

**Q5. How do you assess data readiness?**

<details>
<summary>Model answer</summary>

"I get a real sample early and profile it myself: formats, scanned vs digital, languages, duplicates, document length, sensitivity. I check ownership and the access path, freshness needs, whether per-document permissions exist, and whether we can build ground truth with SMEs. I summarise it as a readiness score with risks — for example, '40% scanned, needs Textract; 12% duplicates; no permission metadata in SharePoint export'."
</details>

**Q6. Tell me about a time you pushed back on scope.**

<details>
<summary>Model answer</summary>

Use STAR. Example: "In a RAG POC, in week 3, the business head asked to add 4 more departments. I showed that our eval set and content cleanup covered only HR, and that adding departments without cleanup would drop accuracy. I proposed finishing HR, measuring, then a templated rollout per department. He agreed; we finished on time at 89% accuracy and the template made the next 4 departments take 1 week each."
</details>

---

## Further reading

- AWS Cloud Adoption Framework for AI/ML: https://docs.aws.amazon.com/whitepapers/latest/aws-caf-for-ai/aws-caf-for-ai.html
- Well-Architected Generative AI Lens: https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html
- Amazon Bedrock User Guide: https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html
- Amazon Textract Developer Guide: https://docs.aws.amazon.com/textract/latest/dg/what-is.html
