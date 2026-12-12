# Module 7.4 — Behavioral Interviews and Amazon Leadership Principles

> Phase 7 · Interview Prep | Est. time: 10 hours

---

## Why this matters

At Amazon and AWS, **every interviewer** in the loop asks behavioural questions mapped to the Leadership Principles (LPs) — even in coding and design rounds. Many other companies (AI labs, startups, consultancies) use similar behavioural questions: "Tell me about a time you…". For FDE roles, behavioural answers are especially important because the job is about **judgement, ownership and customer relationships**.

A strong technical candidate with weak, vague stories often gets rejected. A well-prepared candidate with clear, specific, data-backed stories stands out.

> **Honesty rule:** The sample answers in this module are **models of structure and tone**, set in realistic FDE situations. In your interviews, use **your own real experiences** — from jobs, internships, college projects, open-source, volunteering, or the projects you built in Phase 5. Interviewers probe deeply; invented stories collapse under follow-up questions and are unethical.

---

## Learning objectives

1. Understand all 16 Amazon Leadership Principles in simple terms, with FDE examples.
2. Structure answers with STAR (and its improved version, STAR+L).
3. Build a story bank of 15–20 stories covering all LPs.
4. Handle follow-up probing confidently.

---

## Part 1 — The STAR method

| Letter | Meaning | Share of answer | Tips |
|--------|---------|-----------------|------|
| **S** — Situation | Context: where, when, who, scale | ~10% | 2–3 sentences. Enough context, no more |
| **T** — Task | Your responsibility / the goal / the challenge | ~10% | Make the stakes clear |
| **A** — Action | What **you** did, step by step, and why | **~60%** | "I", specifics, decisions, trade-offs, obstacles |
| **R** — Result | Outcome with numbers; impact on customer/business | ~15% | Quantify; include what happened later |
| **(L)** — Learning | What you learned / do differently now | ~5% | Shows growth |

**Length:** 2–3 minutes spoken. Practise with a timer.

### Common STAR mistakes

| Mistake | Fix |
|---------|-----|
| "We did…" throughout | Say "I" for your actions; "the team" for others |
| Long situation, short action | Flip it: action is the main part |
| No numbers | Prepare metrics: %, time, ₹/$, users, errors |
| Hypothetical answers ("I would…") | They asked "Tell me about a time" — give a real time |
| Story where you were a passenger | Choose stories where you drove decisions |
| Blaming others | Describe facts neutrally; focus on your response |
| Perfect hero stories only | Include failures and what you learned — interviewers ask for them |

### Handling follow-up probes

Interviewers dig: "Why did you choose that?", "What did your manager say?", "What data did you have?", "What would you do differently?", "What was the hardest part?" Prepare 2 levels deeper than your story.

---

## Part 2 — The 16 Leadership Principles (in simple terms)

| # | Principle | Simple meaning | What it looks like for an FDE |
|---|-----------|---------------|-------------------------------|
| 1 | **Customer Obsession** | Start from the customer and work backwards; earn and keep their trust | Shadowing users; solving the real need, not the literal ask; recommending a cheaper option |
| 2 | **Ownership** | Act on behalf of the whole company and the long term; never say "that's not my job" | Unblocking dependencies; fixing problems outside your scope; designing for the team who will run it |
| 3 | **Invent and Simplify** | Find new, simpler ways; don't be limited by "not invented here" | Replacing a complex pipeline with a managed service; reusable modules |
| 4 | **Are Right, A Lot** | Strong judgement; seek diverse views; work to disconfirm your beliefs | Validating with evals/spikes; changing mind when data says so |
| 5 | **Learn and Be Curious** | Always learning; curious about new possibilities | Learning a new service in days; reading release notes; experimenting |
| 6 | **Hire and Develop the Best** | Raise the bar in hiring; coach and develop others | Mentoring customer engineers and juniors; interview participation |
| 7 | **Insist on the Highest Standards** | Continually raise the bar; don't ship defects; fix problems for good | Evals in CI; refusing to demo with fake data; postmortems |
| 8 | **Think Big** | Bold direction that inspires results; think beyond the immediate | Turning one POC into a reusable platform for many teams |
| 9 | **Bias for Action** | Speed matters; many decisions are reversible; calculated risk | Building a spike in a day instead of debating for a week |
| 10 | **Frugality** | Accomplish more with less; constraints breed resourcefulness | Cutting model cost via routing/caching; not over-engineering |
| 11 | **Earn Trust** | Listen, speak candidly, treat others respectfully; be self-critical | Admitting mistakes quickly; honest RAG status; delivering on promises |
| 12 | **Dive Deep** | Operate at all levels; stay close to details; audit often | Reading raw logs/OCR output; finding the true root cause |
| 13 | **Have Backbone; Disagree and Commit** | Respectfully challenge decisions; once decided, commit fully | Pushing back on unsafe scope; then supporting the final decision |
| 14 | **Deliver Results** | Focus on key inputs; deliver with quality and on time; rise to setbacks | Hitting go-live despite blockers; prioritising ruthlessly |
| 15 | **Strive to be Earth's Best Employer** | Create a safe, productive, growth-oriented, fun, inclusive environment | Supporting teammates; blameless culture; inclusive meetings |
| 16 | **Success and Scale Bring Broad Responsibility** | Be humble and thoughtful about secondary effects; do better for customers, communities, the world | Responsible AI: bias, privacy, safety of AI decisions; sustainability |

(Read the official wording — link in Further reading. Use the official names in interviews.)

### LPs most tested for FDE roles

1. Customer Obsession · 2. Ownership · 3. Dive Deep · 4. Bias for Action · 5. Deliver Results · 6. Earn Trust · 7. Have Backbone; Disagree and Commit · 8. Learn and Be Curious · 9. Invent and Simplify · 10. Are Right, A Lot

Below: **two sample STAR answers for each of these ten**, then shorter guidance for the other six.

---

## Part 3 — Sample STAR answers (FDE situations)

### 1. Customer Obsession

**Q: Tell me about a time you went beyond what the customer asked for to meet their real need.**

**Story 1A — "They asked for a chatbot; they needed meeting prep."**
- **S:** At a private bank, the CIO asked for "a GenAI chatbot for relationship managers". I was the engineer assigned for the 8-week POC.
- **T:** Deliver something RMs would actually use, within 8 weeks.
- **A:** Instead of building the chatbot immediately, I spent the first week with 5 RMs, including sitting in on two client-meeting preparations. I timed their workflow: ~40 minutes per meeting collecting information from 4 systems. Questions they'd ask a chatbot were mostly "what's this client's portfolio and which products fit". I proposed to the CIO a different first deliverable: a one-page client briefing generated before each meeting, with a chat follow-up for questions. He was sceptical, so I mocked the briefing with real (approved) data for 3 clients and showed it to RMs in front of him. Then we built it: CRM API integration, product catalogue RAG, and a template the RMs co-designed.
- **R:** Prep time dropped from ~40 to ~10 minutes for 20 pilot RMs; 93% of briefings rated usable with minor edits; rollout approved for 400 RMs. The CIO later said the briefing, not the chat, was what convinced the business.
- **L:** Now I always ask to watch the work before agreeing on the solution.

**Story 1B — "Recommending the cheaper option."**
- **S:** A logistics customer wanted to fine-tune a model to classify 15,000 support emails a day into 22 categories.
- **T:** I was asked to scope the fine-tuning project.
- **A:** I first checked their historical labelled data and ran a quick spike: a small model with a good prompt and 3 examples per category reached 94% accuracy on 1,000 labelled emails; the fine-tuning plan would have cost more upfront, needed ongoing retraining and an extra 6 weeks. I presented both options with cost, accuracy, and time, and recommended the prompt-based approach, with fine-tuning as a later option if accuracy plateaued.
- **R:** Live in 3 weeks instead of ~9; monthly cost significantly lower than the fine-tuning estimate; accuracy 95% after adding examples for two weak categories. The customer extended the engagement to a second use case.
- **L:** Customer obsession sometimes means doing less, more cheaply.

### 2. Ownership

**Q: Tell me about a time you took on something outside your area of responsibility.**

**Story 2A — "The VPC endpoint nobody owned."**
- **S:** During a POC in a customer's AWS account, our Lambda couldn't reach Bedrock — the account had no internet egress and no Bedrock VPC endpoint. The network team said it was the app team's job; the app team said it was networking.
- **T:** Pilot was 3 weeks away; this blocked everything.
- **A:** I wrote the exact requirement: endpoint service name, subnets, security group rules, private DNS, endpoint policy — as a ready-to-apply Terraform snippet in their module format. I found the change-approval owner through the project sponsor, joined their weekly change board to explain it in 5 minutes, and meanwhile kept building against a sandbox account so we lost no time. I also added a connectivity test to our pipeline to catch similar issues.
- **R:** Endpoint approved in 4 days instead of their typical 3 weeks; pilot started on time. The network team reused my snippet for two other Bedrock projects.
- **L:** Clear, ready-to-use requests remove most organisational friction.

**Story 2B — "Owning a production incident at 11 PM."**
- **S:** Two weeks after handover of a claims pipeline, I saw (in the shared channel) that the customer's on-call engineer was struggling with a throttling storm at month-end. Officially, I was no longer on the project.
- **T:** Help without taking over — the customer team needed to own it.
- **A:** I joined the call, asked questions that guided them to the cause (three retry layers multiplying, plus unlimited Lambda concurrency), suggested setting reserved concurrency as an immediate mitigation, and let their engineer apply it. Next day I co-wrote the postmortem and added a runbook section and a "calls per document" alarm.
- **R:** Mitigated in 40 minutes; backlog cleared by morning; no repeat in the next quarter. The customer's platform lead asked our team to review two other workloads.
- **L:** Handover isn't the end of ownership; but the goal is to make them stronger, not dependent.

### 3. Dive Deep

**Q: Tell me about a time you had to dig into details to find the root cause of a problem.**

**Story 3A — "Wrong totals weren't extraction errors."**
- **S:** Health-claims bill processing: 18% of bills had a wrong payable total in pilot. The team assumed OCR/extraction quality and wanted to try a bigger model.
- **T:** Find the real cause before spending on a bigger model.
- **A:** I compared extracted line items against ground truth for 100 bills: line-level accuracy was 97.8%, so extraction wasn't the main issue. The errors were in the **sum** — the model was adding 200+ line items. I also found that tables spanning pages lost headers, shifting columns. I changed the design: the model extracts and classifies line items; Python computes totals; a reconciliation check compares the sum with the printed grand total; and I wrote table-continuation logic with tests on 40 formats.
- **R:** Payable accuracy rose from 82% to 96.5%; bills with incomplete extraction were flagged automatically (7%) instead of silently wrong.
- **L:** Measure each stage separately before changing the model.

**Story 3B — "25% failures that weren't random."**
- **S:** After a release, 25% of pipeline executions failed with AccessDenied on Bedrock; the rest succeeded.
- **T:** Restore service and find the cause.
- **A:** I rolled back the model config via a feature flag first (mitigation in 2 minutes). Then I read the full error text — "explicit deny in a service control policy". The release had switched to a cross-region inference profile; requests routed to other regions hit the organisation's region-deny SCP. I confirmed by correlating failures with the destination region in the logs. With compliance, we confirmed residency required in-region processing, so we instead requested a quota increase and added SQS smoothing.
- **R:** Zero failures after rollback; long-term fix in a week; an integration test now runs in an account with production-equivalent SCPs.
- **L:** Partial failures usually point to routing or environment differences — read the full error.

### 4. Bias for Action

**Q: Tell me about a time you made a decision quickly without complete information.**

**Story 4A — "Spike instead of a debate."**
- **S:** In a design review, the customer's architects debated for two meetings whether OpenSearch or pgvector would give better retrieval for their legal documents.
- **T:** Decide within the week to stay on schedule.
- **A:** I proposed a 2-day spike with a decision rule: same 100-question eval set, both stores via Bedrock KB, compare hit@5 and latency; if within 3 points, choose the cheaper and more familiar option. I built both overnight with IaC so the comparison was fair. Since it was a reversible decision (re-indexing takes hours), I argued we shouldn't spend more time.
- **R:** Hybrid search on OpenSearch scored 9 points higher because of exact legal citations ("Section 34(2)"); decision made on day 3; the architects adopted the "spike with a decision rule" pattern.
- **L:** Reversible decisions deserve experiments, not meetings.

**Story 4B — "Shipping a mitigation before the full fix."**
- **S:** A RAG assistant at a retail bank quoted an outdated interest rate; compliance was alarmed.
- **T:** Stop further wrong answers immediately while investigating.
- **A:** Within an hour I added a denied-topic rule for interest-rate questions with a message linking to the official rates page — a reversible, low-risk change — and informed compliance. Then I investigated (ingestion jobs had been failing silently for weeks due to a KMS permission change), fixed it, added freshness alarms, and moved rates to a live API tool.
- **R:** No more wrong rate answers after hour one; topic re-enabled in 3 days with the API-based approach; compliance closed the issue.
- **L:** First stop the bleeding with a safe, reversible action.

### 5. Deliver Results

**Q: Tell me about a time you delivered a project under a tight deadline or despite setbacks.**

**Story 5A — "Go-live despite a security finding."**
- **S:** Four weeks before a regulatory-driven go-live date, the security review found that model invocation logs contained unmasked personal data.
- **T:** Fix the issue without missing the date.
- **A:** I split the work: I implemented guardrail PII masking before logging and shortened retention, while a colleague purged existing logs with security's approval. I re-prioritised the backlog with the business owner — two UI features moved after go-live — and set up daily 15-minute check-ins with security to close questions fast. I wrote the updated data-flow document within 48 hours.
- **R:** Security re-approved in 9 days; go-live on the original date; the two deferred features shipped 3 weeks later.
- **L:** Cut scope, not quality, and make reviewers part of the solution.

**Story 5B — "Recovering a failing POC."**
- **S:** I joined a POC in week 4 of 6; accuracy was 68% against an 85% target, and the customer was losing confidence.
- **T:** Reach the target by the readout or give an honest recommendation.
- **A:** I built an eval harness on day 1 (it didn't exist — they'd tested by hand), categorised failures: 60% were retrieval misses due to scanned PDFs with no text. I added OCR fallback and hierarchical chunking, and asked the customer's SMEs to fix 30 contradictory documents. I reported progress daily with numbers.
- **R:** 87% at readout; pilot approved. More importantly, the eval harness became the team's standard.
- **L:** Without measurement, a POC can't be steered.

### 6. Earn Trust

**Q: Tell me about a time you made a mistake. How did you handle it?**

**Story 6A — "My config caused an outage."**
- **S:** I changed an S3 bucket policy in a customer's dev account to tighten access, and it broke their nightly KB sync for two days before anyone noticed.
- **T:** Fix it and rebuild trust.
- **A:** As soon as I found it, I told the customer's tech lead directly, before anyone else discovered it: what I changed, why, the impact, and the fix. I restored access, re-ran ingestion, and added an alarm on ingestion failures. I also proposed that bucket policy changes go through their pipeline with a review, including mine.
- **R:** Fixed within an hour of discovery; the tech lead appreciated the transparency and later asked me to review their other bucket policies.
- **L:** Admit fast, fix fast, prevent — trust grows from how you handle mistakes.

**Story 6B — "Honest Amber status."**
- **S:** Mid-pilot, I saw that Bedrock quota approval might not arrive in time for the planned 50-user expansion.
- **T:** Report status honestly without causing panic.
- **A:** I changed our weekly status from Green to Amber two weeks before the risk could hit, with three options: start with 30 users, queue non-urgent work, or delay a week. I recommended starting with 30 and escalated the quota request through our account team.
- **R:** The sponsor chose 30 users; quota arrived 6 days later; expansion completed. The sponsor told my manager that the early warning was why they trusted our team's dates.
- **L:** Amber early is better than Red late.

### 7. Have Backbone; Disagree and Commit

**Q: Tell me about a time you disagreed with a customer or senior leader.**

**Story 7A — "No auto-rejection of claims."**
- **S:** A claims head wanted the AI to automatically reject suspicious claims in the pilot.
- **T:** Protect the customer from regulatory and fairness risk while keeping the efficiency goal.
- **A:** I explained respectfully, with data: we had no labelled fraud data to evaluate accuracy, auto-rejection affects policyholders directly, and the compliance team hadn't reviewed it. I proposed "flag for review" with evidence, which would also generate labels. He still wanted auto-rejection, so I asked to include compliance in a 30-minute decision meeting. Compliance agreed with flagging.
- **R:** We shipped flagging; after 3 months, flagged-claim reviews created 2,000 labels and a measured precision of 71% — confirming auto-rejection would have wrongly rejected many genuine claims.
- **L:** Disagree with data and a constructive alternative; escalate to the right decision-maker, not around people.

**Story 7B — "Disagree and commit on the framework."**
- **S:** My team lead chose a heavy agent framework for a project; I preferred plain boto3 for simplicity and handover.
- **T:** Voice my view, then support the decision.
- **A:** I wrote a one-page comparison: debugging, dependency risk, customer team skills. The lead agreed on the risks but chose the framework because two other teams were standardising on it. I committed fully: I wrote wrappers that isolated framework-specific code and documented debugging tips for the customer team.
- **R:** Handover went smoothly; when the framework had a breaking change later, the wrappers made the upgrade a one-day task.
- **L:** Commitment means making the chosen path succeed, including mitigating the risks you raised.

### 8. Learn and Be Curious

**Q: Tell me about something you learned recently and applied.**

**Story 8A — "Learning Textract tables in a weekend."**
- **S:** A customer's critical documents were table-heavy hospital bills; I hadn't used Textract's table features.
- **T:** Assess feasibility in one week.
- **A:** I read the developer guide and samples, wrote a script on 20 real bills (approved), learned the block relationships (TABLE → CELL → WORD), and discovered multi-page table issues. I documented my findings in a 2-page note with accuracy numbers.
- **R:** Feasibility confirmed in 4 days; the note became the team's reference for table extraction.

**Story 8B — "Measuring prompt caching."**
- **S:** When prompt caching became available for our model, the team assumed it would cut costs but no one had measured.
- **T:** Decide whether to adopt it.
- **A:** I ran an experiment on 1,000 replayed requests with and without caching on the stable system-prompt prefix and measured latency and token billing.
- **R:** TTFT improved noticeably and input cost dropped meaningfully for long-prompt flows; we enabled it for three services and shared the method in our team's wiki.

### 9. Invent and Simplify

**Q: Tell me about a time you simplified a complex process or system.**

**Story 9A — "From 11 Lambdas to one workflow."**
- **S:** A document pipeline had 11 Lambdas chained by SQS, with retries implemented differently in each; failures were hard to trace.
- **T:** Make it reliable and debuggable before scaling 5×.
- **A:** I redesigned it as a Step Functions workflow with 5 tasks, centralised retry/backoff, a Map state for pages, and a single status table. I migrated incrementally behind a flag.
- **R:** Failed-document investigation time went from ~1 hour to ~5 minutes (visual execution history); code reduced by ~40%; scaled to 5× volume without changes.

**Story 9B — "Reusable eval harness."**
- **S:** Every engagement on my team built its own ad-hoc eval scripts.
- **T:** Reduce repeated work.
- **A:** I extracted a small library: JSONL datasets, pluggable graders (exact match, LLM judge with calibration), HTML report, CI integration. Documented with a 10-minute video.
- **R:** Adopted by 4 engagements within two months; setting up evals went from ~3 days to half a day.

### 10. Are Right, A Lot

**Q: Tell me about a time your judgement was proven right — or wrong.**

**Story 10A — "Choosing a smaller model, backed by data."**
- **S:** Stakeholders wanted the largest model for everything "to be safe".
- **T:** Balance quality and cost.
- **A:** I ran evals for each pipeline step on 3 models. Classification with a small model was within 0.4 points of the largest; extraction needed the capable model. I proposed a split and set alarms on per-step quality metrics as a safety net.
- **R:** Cost per document dropped substantially with no measurable quality loss over 3 months.

**Story 10B — "Being wrong and changing course."**
- **S:** I believed fixed-size chunking would be fine for a policy corpus.
- **T:** Hit the accuracy target.
- **A:** Evals showed multi-section answers were failing. I tested hierarchical chunking against my original choice, and it won by 7 points. I updated the ADR, explaining the evidence.
- **R:** Target met; the team now tests chunking strategies early.
- **L:** Strong opinions, weakly held — the eval decides.

---

## Part 4 — Guidance for the other six LPs

| LP | Story ideas from FDE work | Sample question |
|----|---------------------------|-----------------|
| Hire and Develop the Best | Mentored a customer engineer who became system owner; onboarded a junior; ran brown-bag sessions | "Tell me about a time you helped someone grow." |
| Insist on the Highest Standards | Refused to demo on fake data; added evals to CI that blocked a regression; insisted on runbooks before go-live | "Tell me about a time you raised the bar on quality." |
| Think Big | Turned a single RAG POC into a reusable platform pattern used by multiple departments | "Tell me about a time you proposed a bold idea." |
| Frugality | Cut LLM cost via routing/caching; removed NAT costs with endpoints; avoided over-engineered multi-agent design | "Tell me about a time you did more with less." |
| Strive to be Earth's Best Employer | Created blameless postmortem culture; supported a struggling teammate; made meetings inclusive across time zones | "How have you made your team a better place to work?" |
| Success and Scale Bring Broad Responsibility | Flagged bias risk in an AI screening use case; designed privacy-preserving logging; human-in-loop for high-impact decisions | "Tell me about a time you considered the wider impact of your work." |

---

## Part 5 — Building your story bank

### Story inventory template

| # | Short title | Situation (1 line) | Result (numbers) | LPs it can cover |
|---|-------------|--------------------|------------------|-----------------|
| 1 | VPC endpoint unblock | POC blocked by no egress | Pilot on time; snippet reused | Ownership, Deliver Results, Earn Trust |
| 2 | Totals computed in code | 18% wrong totals | 82% → 96.5% | Dive Deep, Invent and Simplify |
| … | | | | |

**Target:** 15–20 stories; each LP covered by at least 2; each story usable for 2–3 LPs. Include at least 3 **failure** stories and 2 **conflict** stories.

### Story sources if you have limited work experience

- College/team projects (conflict, delivery under deadline)
- Phase 5 projects (dive deep into a bug, invent and simplify, frugality via cost optimisation)
- Internships, hackathons, open-source contributions (code review disagreements)
- Volunteering, teaching, organising events

Be clear about the context ("in a personal project…") — that's fine.

---

## Part 6 — Question bank (by LP)

| LP | Questions |
|----|-----------|
| Customer Obsession | Tell me about a time you handled a difficult customer. · When did you push back on a customer request because it wasn't in their interest? · How did you find out what customers really needed? |
| Ownership | Tell me about a time you took ownership beyond your role. · When did you make a long-term decision at short-term cost? · Tell me about something you fixed that wasn't your responsibility. |
| Invent and Simplify | Tell me about the most innovative thing you've done. · When did you simplify a process? |
| Are Right, A Lot | Tell me about a decision you made with incomplete data. · When were you wrong? What did you learn? |
| Learn and Be Curious | What's something you learned recently? · Tell me about a time you learned a new technology quickly. |
| Hire and Develop the Best | Tell me about mentoring someone. · How do you give tough feedback? |
| Insist on the Highest Standards | Tell me about a time you weren't satisfied with "good enough". · When did you refuse to ship something? |
| Think Big | Tell me about a time you proposed something much bigger than asked. |
| Bias for Action | Tell me about a calculated risk you took. · When did you act without waiting for approval? |
| Frugality | Tell me about a time you delivered with limited resources. · How did you reduce cost? |
| Earn Trust | Tell me about a mistake you made. · How did you build trust with a sceptical stakeholder? |
| Dive Deep | Tell me about the hardest bug you've debugged. · When did data contradict your intuition? |
| Have Backbone; Disagree and Commit | Tell me about a disagreement with your manager. · When did you commit to a decision you disagreed with? |
| Deliver Results | Tell me about your most significant achievement. · Tell me about a time you missed a deadline. |
| Earth's Best Employer | How have you supported a teammate's growth or wellbeing? |
| Success and Scale… | Tell me about a time you considered ethical/societal implications of a technical decision. |

**FDE-specific behavioural questions:**
- Tell me about a time requirements were very unclear. What did you do?
- Tell me about a time you had to explain a technical concept to a non-technical executive.
- Tell me about a project that failed. Why?
- Tell me about working in an environment where you had limited access/permissions.
- Tell me about a time you had to say no to a customer.

---

## Real-world scenario

**Candidate answer (weak):**
> "In my project, we had a problem with the chatbot giving wrong answers. We looked at it and improved the prompts and it got better. The client was happy."

**Problems:** "we", no specifics, no numbers, no root cause, no learning.

**Same story (strong):**
> "**S:** In an HR-policy assistant for 4,000 employees, two weeks after launch, thumbs-down feedback rose to 22%. **T:** I owned quality, so I needed to find out why and fix it within the sprint. **A:** I pulled 60 thumbs-down conversations and categorised them. 45% were about leave policies, and in most of those the assistant quoted the 2024 policy — both versions were indexed with no version metadata. I added `effective_date` and `status` metadata, excluded superseded documents in the retrieval filter, and added 40 version-sensitive questions to our eval set so it couldn't regress. I also agreed with HR that they would mark superseded documents in SharePoint. **R:** Thumbs-down fell to 8% in two weeks; leave-policy correctness on evals went from 71% to 94%. **L:** I now ask about document versions in every discovery."

---

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Memorising scripts word-for-word | Memorise structure + key numbers; speak naturally |
| Reusing the same story for every question | Build 15–20 stories |
| Only success stories | Prepare failure stories with real learning |
| Not knowing the LP names | Learn them; it helps you map questions |
| Vague results | Every story has a number or concrete outcome |
| Criticising former colleagues | Neutral facts, focus on your actions |
| Going over 4 minutes | Practise with a timer; offer to go deeper |

---

## Best practices

1. **Write every story** in STAR+L format, then practise aloud.
2. **Tag each story** with 2–3 LPs.
3. **Prepare "the second level"** — why, alternatives, what others thought.
4. **Pause before answering** — "Let me think of the best example" is fine.
5. **Ask for clarification** if the question is ambiguous.
6. **Use data** — even estimates ("about 30%").

---

## Exercises

**Exercise 1.** Build your story inventory: list 20 situations from your experience, then map to LPs.

<details>
<summary>Guidance</summary>

Prompts to remember situations: biggest bug; a time you were blocked; a disagreement; a mistake; something you learned fast; a time you helped someone; something you simplified; a deadline; feedback you received; a time you said no; a failure; a customer/user interaction that changed your design.
</details>

**Exercise 2.** Write a STAR+L answer for "Tell me about a time you failed." Keep it under 2.5 minutes spoken.

<details>
<summary>Guidance</summary>

Choose a real failure with meaningful impact (not "I worked too hard"). Own it ("I didn't validate the data early"), show what you did to recover, give the result, and show what you do differently now (concrete habit change).
</details>

**Exercise 3.** Convert this weak answer to STAR: "I disagreed with my manager about using microservices but we did it anyway and it was fine."

<details>
<summary>Sample answer</summary>

S: Team planned to split a 3-person project's API into 6 microservices. T: I was responsible for infrastructure and worried about ops overhead. A: I wrote a one-page comparison (deployment complexity, latency, team size), proposed a modular monolith with clear boundaries, and discussed it with my manager. He preferred microservices for future team growth. I committed: built a shared CDK construct and CI template so each service was consistent, and set up tracing to reduce debugging pain. R: Six services launched on time; deployment of a new service took 30 minutes with the template; when the team grew to 9 people the separation paid off. L: Disagree with data; once decided, reduce the risks you raised.
</details>

---

## Interview questions (practice set)

Practise these aloud with your own stories:

1. Tell me about a time you had to deliver a project with unclear requirements.
2. Describe a situation where you had to learn a new technology in a very short time.
3. Tell me about a time you received critical feedback. What did you do?
4. Tell me about a time you had to convince a stakeholder to change direction.
5. Tell me about a time you had to balance speed and quality.
6. Tell me about a time you helped a customer team become self-sufficient.
7. Tell me about a decision you made that you later regretted.
8. Tell me about a time you identified a risk others missed.
9. Tell me about a time you worked with a difficult colleague.
10. Tell me about the most complex technical problem you solved for a customer.

<details>
<summary>How interviewers evaluate your answers</summary>

They look for: a specific real situation; your personal actions and reasoning; trade-offs and judgement; measurable results; self-awareness and learning; and alignment with the LP being tested. They also judge "level": scope of impact, complexity, and influence on others. A 3-year FDE story typically shows ownership of an end-to-end workstream, influence on customer decisions, and handling ambiguity.
</details>

---

## Further reading

- Amazon Leadership Principles (official): https://www.amazon.jobs/content/en/our-workplace/leadership-principles
- Amazon interview preparation: https://www.amazon.jobs/content/en/how-we-hire/interview-prep
- AWS Responsible AI: https://aws.amazon.com/ai/responsible-ai/
