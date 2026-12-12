# Module 4.5 — Communication and Stakeholders

> Phase 4 · FDE Skills | Est. time: 7 hours

---

## Why this matters

As an FDE, your code only matters if people **trust it, fund it, and use it**. Trust is built through communication: clear updates, good demos, honest answers about what AI can and cannot do, and calm handling of difficult moments.

Many strong Indian engineers are held back not by technical skill but by communication habits: long unclear emails, hesitation to disagree with senior people, over-promising to please the customer, or presenting technical details to executives who wanted one number. These are learnable skills. This module gives you patterns, templates and phrases you can use tomorrow.

---

## Learning objectives

After this module you will be able to:

1. Adapt your message for executives, managers, engineers and end users.
2. Plan and deliver demos that lead to decisions.
3. Write effective status updates, emails and Slack/Teams messages.
4. Handle difficult customers and conflict professionally.
5. Set and manage expectations about AI accuracy and limitations.
6. Present trade-offs so stakeholders can decide.
7. Use clear, simple, professional English as a non-native speaker.

---

## Part 1 — Basics: Know your audience

### 1.1 Audience table

| Audience | What they care about | How long they give you | Format | Avoid |
|----------|---------------------|------------------------|--------|-------|
| CXO / exec sponsor | Business impact, risk, cost, timeline, decision needed | 2–5 minutes | 1 slide / 5 bullets; numbers | Jargon, architecture details |
| Business owner (e.g., Head of Claims) | Their team's workload, KPIs, change management | 15–30 min | Demo + results table | "Embeddings", "tokens" |
| Security / compliance | Data flow, controls, evidence | 30–60 min | Data-flow diagram, written answers | Vague reassurance ("it's secure") |
| Engineers (customer) | How it works, how to run it, code quality | As long as needed | Code, diagrams, docs | Hand-waving |
| End users | "Does it make my job easier? How do I use it?" | 5–10 min | Short demo, FAQ | Theory |

### 1.2 Bottom Line Up Front (BLUF)

Start with the conclusion. Then details.

> ❌ "So we tried chunk sizes of 512 and 1024 and also tried re-ranking and the eval set had 200 questions and we noticed ... so overall it's better."
>
> ✅ "**Accuracy improved from 84% to 91%. We're on track for the pilot on 16 March.** The main change was adding re-ranking. Details below."

### 1.3 The same update, three audiences

**Situation:** Retrieval accuracy dropped after new documents were added; you fixed it.

| To | Message |
|----|---------|
| Exec | "Quality dipped briefly on Tuesday after new policy documents were loaded; fixed same day. No user impact beyond 2 hours. We added an automatic check so this is caught before users see it." |
| Business owner | "Between 10:00 and 12:00 Tuesday, about 15% of answers about the new 2026 policy were missing citations. Cause: the new PDFs were scans without text. Fixed by adding OCR. We added a check that blocks loading documents with empty text." |
| Engineers | "Ingestion job `kb-sync-0211` ingested 37 image-only PDFs → empty chunks. Added Textract fallback in `ingest/extract.py` when `chars_per_page < 100`, plus a CI eval gate on the 2026 policy question subset. PR #142." |

---

## Part 2 — Intermediate: Demos that win

### 2.1 Demo principles

1. **Start with the user's pain**, not your architecture. "Today Priya spends 45 minutes on this file. Watch."
2. **Use real data** (approved, anonymised if needed). Customers can tell when data is fake.
3. **Tell a story with 3 moments:** the "wow" (it works), the "trust" (citations, confidence), the "honest" (a limitation + how it's handled).
4. **Show numbers** after the demo: eval results, time saved, cost per unit.
5. **End with a decision/ask.** "We propose moving to a 50-user pilot on 16 March. Do we have your go-ahead?"
6. **Rehearse** — twice. Check network, VPN, SSO tokens, screen resolution.
7. **Have a backup recording** in case live demo fails.

### 2.2 Demo script template (15 minutes)

```
0:00  Context (1 min): problem, baseline numbers, who uses it.
1:00  Live demo, happy path (5 min): one real claim → summary → Q&A with citation click-through.
6:00  Trust moment (2 min): low-confidence field highlighted; user corrects it; "not found" answer.
8:00  Results (3 min): table of metrics vs targets; 2 user quotes.
11:00 Cost & next steps (2 min): cost/claim; pilot plan.
13:00 Ask + questions (2 min).
```

### 2.3 Handling a demo failure live

Stay calm. Say: *"This is exactly why we test — let me switch to the recording, and I'll check what happened right after this meeting."* Then **follow up in writing** the same day with the cause. A calm recovery can build more trust than a perfect demo.

### 2.4 Never do in a demo

- Show only cherry-picked questions and claim "it always works".
- Live-code or change prompts in front of executives.
- Show raw JSON or terminal to business users.
- Promise dates or features you haven't checked with your team.

---

## Part 3 — Intermediate: Written communication

### 3.1 Weekly status update template

```markdown
**Claims Assistant — Weekly update — Week 5 (10 Feb 2026)**
**Overall: 🟢 On track** for pilot start 16 Mar

**Highlights**
- Extraction accuracy 96.1% (target 95%) on 300-claim eval set
- Security review: data-flow doc submitted; 2 of 9 questions open

**Next week**
- Close security questions (owner: Ravi, due 14 Feb)
- Load test at 2× peak (owner: Sneha, due 17 Feb)

**Risks / blockers**
- 🟡 Bedrock quota increase request pending (raised 3 Feb). If not approved by 20 Feb, pilot capped at 30 users. Ask: Anil to escalate via account team.

**Decisions needed**
- Approve 1-year retention for invocation logs (Compliance — by 14 Feb)
```

Rules: **RAG status honest** (Red/Amber/Green). Green that turns Red suddenly destroys trust. Amber early is professional.

### 3.2 Email structure

```
Subject: [Action needed by Fri] Approve VPC endpoint for Bedrock — Claims Assistant

Hi Suresh,

Could you please approve the VPC interface endpoint for Bedrock runtime
in account 1234-5678-9012 by Friday 14 Feb? It is the last blocker for
our pilot on 16 March.

Details:
- Service: com.amazonaws.ap-south-1.bedrock-runtime
- VPC: vpc-0abc (claims-dev), subnets: private-a, private-b
- Security group: allow 443 from sg-0app only
- Private DNS: enabled

Change request: CHG-20931 (attached).
Happy to join a 10-minute call if useful.

Thanks,
Ravi
```

Rules:
- **Subject says the action and deadline.**
- First sentence = the ask.
- Details as bullets.
- One email = one topic.

### 3.3 Slack/Teams etiquette

| Do | Don't |
|----|-------|
| Write the full question in one message: "Hi Priya, the KB sync failed at 10:05 with `AccessDenied` on `s3://kb-docs`. Did the bucket policy change today?" | "Hi" … (wait) … "are you there?" |
| Use threads | Reply in channel to every message |
| Post resolutions: "Fixed — bucket policy restored. RCA in thread." | Leave issues hanging |
| Use code blocks for errors | Screenshots of text (not searchable) |
| Respect time zones and off-hours | Ping customers at 11 PM unless incident |

### 3.4 Meeting notes (send within 2 hours)

```markdown
**Meeting:** Security review prep · 10 Feb · Attendees: ...
**Decisions:** 1) Invocation logs retained 1 year in S3 with KMS. 2) PII masked by guardrail before logging.
**Actions:** | Action | Owner | Due |
**Open questions:**
```

---

## Part 4 — Advanced: Managing expectations around AI accuracy

### 4.1 Core message

Generative AI is **probabilistic**. It will sometimes be wrong. Your job is to make that **visible, measured and safe** — not to hide it.

### 4.2 How to explain accuracy to non-technical people

| Instead of | Say |
|-----------|-----|
| "F1 is 0.91" | "On 200 real questions checked by your experts, 182 answers were correct and backed by the right document." |
| "It hallucinates sometimes" | "About 1 in 20 answers had a mistake. In each case the citation helped the user spot it. We're working to reduce this to 1 in 30." |
| "It's 95% accurate" (vague) | "95% of fields were extracted correctly. Dates and amounts were 99%; garage names were 88% because of handwriting — those are highlighted for review." |

### 4.3 Compare to the human baseline

Always ask: "How accurate is the current process?" Human processes also have errors (audit samples often show 3–8% error rates in manual data entry). The goal is "better than today, with safeguards", not "perfect".

### 4.4 Design for being wrong

Explain the safety design, not only the accuracy:
- Citations so users can verify.
- Confidence highlighting.
- Human approval for actions.
- "I don't know" when retrieval finds nothing.
- Feedback button → weekly review → improvements.

### 4.5 Expectation-setting script (start of engagement)

> "I want to set expectations early. This assistant will be very useful, but not perfect. In similar projects, assistants like this reach roughly 85–95% correct answers on well-curated documents, depending on data quality. We will measure it on your own questions before anyone relies on it. Users will always see the source document, and the assistant will not take decisions. If accuracy on a type of question is too low, we'll either fix it or switch that type off. Does that work for you?"

---

## Part 5 — Advanced: Presenting trade-offs

Stakeholders should decide on trade-offs that affect business; you should present options clearly.

### 5.1 Options format

```markdown
**Decision: How to handle month-end peak (3× normal traffic)**

| Option | Cost | User impact | Effort | Risk |
|--------|------|-------------|--------|------|
| A. On-demand + queueing | Lowest | Summaries delayed up to 20 min at peak | 2 days | Low |
| B. Provisioned throughput for peak days | +₹X/month | No delay | 3 days | Commitment cost |
| C. Smaller model at peak | Low | Slightly lower summary quality (−2% eval) | 2 days | Quality dip |

**Recommendation: A**, because summaries are not needed in real time (adjusters open files next morning in 70% of cases). Revisit if peak grows.
```

Always give **a recommendation** — executives expect your expert opinion — but leave the decision to them.

### 5.2 Saying "I don't know"

> "I don't know yet. I'll check with the Bedrock service team and reply by tomorrow 5 PM."

This is professional. Guessing is not.

---

## Part 6 — Advanced: Difficult customers and conflict

### 6.1 Common difficult situations

| Situation | Approach |
|-----------|----------|
| Angry exec after a wrong answer in a board demo | Apologise for impact (not excuses), explain cause briefly, show fix and prevention, offer to re-demo |
| Customer engineer resists ("We don't need AWS people, we can build it") | Respect their expertise; make them the owner; pair; give credit publicly |
| Constant scope changes | Back to written success criteria; backlog with impact; sponsor prioritises |
| Stakeholders disagree (business wants speed, security wants delay) | Bring them together; frame risk and options; escalate to sponsor with a clear decision memo |
| Customer asks you to do something against policy (e.g., copy prod data to your laptop) | Say no clearly, explain why, offer a compliant alternative |
| Customer blames AWS for their own config issue | Stay factual; share evidence; focus on fixing, not blame |

### 6.2 The LEAP pattern for hard conversations

- **L**isten fully. Don't interrupt.
- **E**mpathise: "I understand this was embarrassing in front of the board."
- **A**cknowledge facts: "The answer quoted the 2023 policy; that's our ingestion gap."
- **P**lan: "Here's what we fixed, how we'll prevent it, and when I'll show you."

### 6.3 Disagreeing with seniors (cultural note)

Many engineers from hierarchical work cultures find it hard to disagree with senior customers. In FDE work, **respectful disagreement is expected** (Amazon LP: "Have Backbone; Disagree and Commit").

Phrases:
- "Can I share a concern before we decide?"
- "I see it differently, and here's the data."
- "I may be missing something — what's driving the 4-week deadline?"
- "I'll commit to this decision. I want to note the risk so we can watch it."

---

## Part 7 — English tips for non-native speakers

### 7.1 Indian-English phrases to replace in global business writing

| Avoid | Use instead | Why |
|-------|-------------|-----|
| "Kindly do the needful" | "Please approve the request by Friday" | Specific action |
| "Please revert" | "Please reply" | "Revert" means "go back" globally |
| "I have a doubt" | "I have a question" | "Doubt" sounds like distrust |
| "Prepone the meeting" | "Move the meeting earlier" | Not understood outside India |
| "Do one thing…" | "Could you please…" | Clearer |
| "PFA" | "Please find attached" / "I've attached" | Abbreviation unclear |
| "Same is attached" | "The report is attached" | Natural |
| "Discuss about" | "Discuss" | Grammar |
| "Today morning" | "This morning" | Natural |
| "Out of station" | "Travelling" / "Out of office" | Clearer |
| "Updation" | "Update" | Not standard |

### 7.2 Useful phrases

| Purpose | Phrase |
|---------|--------|
| Clarify | "Just to confirm I understood: you need X by Y, correct?" |
| Buy time | "Good question — let me check and come back to you by 4 PM." |
| Push back | "I understand the goal. My concern is X. Could we consider Y?" |
| Bad news | "I need to flag a risk early: ..." |
| Ask for help | "Could you help me understand how the approval process works?" |
| Close meeting | "To summarise: we agreed A and B. Next steps: ..." |
| Interrupt politely | "Sorry to jump in — can I add one point on cost?" |

### 7.3 Speaking tips

- **Slow down.** Fast speech + accent = hard to follow on calls.
- **Short sentences.** One idea each.
- **Signpost:** "Three points. First... Second... Third..."
- **Pause** after numbers.
- Practise: record a 2-minute explanation of your project; listen back; repeat. Do this weekly.
- Prefer **plain words**: "use" not "utilise", "help" not "facilitate", "start" not "commence".

---

## Real-world scenario

**Context:** A telecom customer's Chief Customer Officer (CCO) saw the call-summary assistant demo. During the demo, the assistant summarised a call and wrote "Customer agreed to upgrade plan" — but the customer had actually refused. The CCO said: "If it makes up things like this, we can't use it."

**What the FDE did (same day):**
1. Stayed calm in the meeting: "You're right — that's a serious error. Let me investigate and get back to you by tomorrow noon with the cause and fix."
2. Investigation: the transcript had poor diarization (speaker labels swapped) for that call, so "yes I'll upgrade" was attributed to the customer when the agent said "yes I'll upgrade your request to my supervisor".
3. Next day email (BLUF):

> **Subject: Call summary error from Tuesday's demo — cause and fix**
>
> Hi Anjali, the wrong "agreed to upgrade" summary was caused by speaker labels being swapped in the transcript for that call (agent vs customer). We tested 300 calls: speaker labels were wrong in 4%. Fixes: (1) we now use channel identification (agent and customer are on separate audio channels in your system), which removed the swaps in all 300 test calls; (2) summaries of "commitments" now include the exact quote with timestamp so agents can verify. Accuracy of the "outcome" field is now 97% on 300 calls (was 91%). I'd like to show you the updated version in 15 minutes this week — would Thursday 4 PM work?

4. Re-demo with the CCO's own chosen calls. Project approved for pilot.

**Lesson:** Fast, honest, specific follow-up with data turned a failure into trust.

---

## Templates / checklists

### Exec readout (5 slides max)

1. Problem & goal (with baseline)
2. What we built (one simple picture + 30-second video)
3. Results vs targets (table)
4. Cost & risks
5. Recommendation & decision needed

### Pre-meeting checklist

- [ ] Purpose of meeting in one sentence
- [ ] Desired outcome (decision? feedback? information?)
- [ ] Agenda sent
- [ ] Right people invited (decision-maker present?)
- [ ] Demo rehearsed; backup recording
- [ ] Notes-taker assigned

---

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Starting with architecture for executives | Start with problem, impact, decision |
| Over-promising ("it will be 99% accurate") | Promise measurement, not numbers |
| Always reporting Green | Honest RAG; Amber early |
| Long emails without a clear ask | Ask in first line; subject has action + date |
| Hiding bad news until it's a crisis | Flag risks early with mitigation |
| Not following up after meetings | Notes within 2 hours |
| Saying "yes" to everything to be polite | Use acknowledge → reason → alternative |
| Using jargon with business users | Use their vocabulary |

---

## Best practices / strategies

1. **Write it down.** After every important conversation, send a short summary.
2. **No surprises.** Stakeholders should hear bad news from you first, early.
3. **Pre-wire key meetings** with the decision-maker 1:1.
4. **Numbers + one story** beats many adjectives.
5. **Make others look good** — credit the customer team publicly.
6. **Practise English deliberately**, like you practise coding.
7. **Over-communicate during incidents**, with fixed update times ("next update at 3:30 PM").

---

## Exercises

**Exercise 1.** Rewrite: "Hi team, as discussed please do the needful regarding the access issue and revert asap. PFA the logs."

<details>
<summary>Sample answer</summary>

"Subject: [Action needed today] S3 read access for KB sync role

Hi Priya, could you please add `s3:GetObject` and `s3:ListBucket` on `arn:aws:s3:::acme-kb-docs` for role `kb-sync-role` today? The nightly sync failed with AccessDenied (log excerpt below). The exact policy JSON is attached. Thanks, Ravi"
</details>

**Exercise 2.** Write a BLUF status message to an exec: you're 1 week late because security review found an issue with log retention.

<details>
<summary>Sample answer</summary>

"Pilot start moves from 16 to 23 March (1 week). Reason: security review asked us to mask personal data in AI logs before storing them. The fix is built and in testing; security re-review is booked for 18 March. No change to cost or scope. I'll confirm on 18 March."
</details>

**Exercise 3.** A business user says, "The AI gave a wrong answer, I don't trust it anymore." Write your reply.

<details>
<summary>Sample answer</summary>

"Thank you for reporting this — it really helps. Could you share the question? I'll check why it happened. The assistant can sometimes be wrong; that's why every answer shows the source document — please click the citation to check before using an answer. We review every reported mistake weekly and add it to our tests so it doesn't repeat. I'll update you by Thursday on this one."
</details>

**Exercise 4.** Present 2 options for handling Hindi queries, with a recommendation, in a table.

<details>
<summary>Sample answer</summary>

| Option | Effort | Quality | Cost |
| A. Use a multilingual model and multilingual embeddings directly | 1 week | Good for Hindi/Hinglish; need eval set | Similar |
| B. Translate query to English → answer → translate back | 1 week | Translation errors on domain terms | +translation cost/latency |
Recommendation: A, validated with 100 Hindi/Hinglish eval questions; fall back to B only if A < target.
</details>

---

## Interview questions

**Q1. How would you explain a hallucination problem to a non-technical executive?**

<details>
<summary>Model answer</summary>

"I'd say: 'The assistant sometimes writes something that sounds correct but isn't supported by your documents. On your 200 test questions, this happened in about 6 cases. We've designed for it: every answer shows its source, users verify before acting, it says "I don't know" when it can't find support, and we review every reported mistake weekly. Our goal is fewer errors than the current manual process, with checks in place.'"
</details>

**Q2. Tell me about a time you had to deliver bad news to a customer.**

<details>
<summary>Model answer</summary>

STAR: "Situation: two weeks before pilot, load test showed Bedrock quota would cap us at 30 of 50 users. Task: inform sponsor and keep pilot on track. Action: I told the sponsor the same day with numbers, three options (delay, cap users, queue non-urgent work), and my recommendation to start with 30 and add 20 when quota arrived; I also escalated the quota request via the account team. Result: sponsor chose the recommendation, quota arrived in 6 days, pilot expanded in week 2; sponsor later said the early warning built trust."
</details>

**Q3. How do you run a demo for an executive audience?**

<details>
<summary>Model answer</summary>

"Short and story-driven: start with the user's pain and a baseline number, show the happy path on real data, then show a trust moment — citations, confidence, how errors are handled — then results versus targets, cost, and finish with a specific ask. I rehearse and keep a recording as backup."
</details>

**Q4. A customer engineer is hostile and says your solution is over-engineered. What do you do?**

<details>
<summary>Model answer</summary>

"I'd meet them 1:1 and ask what specifically feels over-engineered — they may be right. I'd walk through the reasons with the requirements and ADRs. Where they have a simpler approach that meets the requirements, I'd adopt it and credit them. Long-term they will own the system, so their buy-in matters more than my preference."
</details>

**Q5. How do you write a good status update?**

<details>
<summary>Model answer</summary>

"BLUF with an honest RAG status, highlights with numbers, next steps with owners and dates, risks with mitigation and the specific help I need, and decisions needed. Short enough to read in a minute, consistent format every week."
</details>

---

## Further reading

- Amazon Leadership Principles: https://www.amazon.jobs/content/en/our-workplace/leadership-principles
- Bedrock Guardrails (for explaining safety controls): https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html
- AWS Responsible AI: https://aws.amazon.com/ai/responsible-ai/
