# Module 7.5 — The Customer Scenario Round

> Phase 7 · Interview Prep | Est. time: 10 hours (practice in pairs if possible)

---

## Why this matters

The customer scenario (also called "case", "role-play", "deployment scenario" or "decomposition") round is **unique to FDE-style roles**. The interviewer plays a customer — often vague, sometimes sceptical — and you must:

1. Discover the real problem through good questions,
2. Propose a sensible solution and architecture,
3. Identify risks and trade-offs,
4. Lay out a realistic plan,
5. Communicate clearly to the "customer" throughout.

Many strong engineers fail this round by jumping straight to architecture. Candidates who behave like real FDEs — curious, structured, honest — do very well.

---

## Learning objectives

1. Use a repeatable structure for 45–60 minute scenario rounds.
2. Ask discovery questions that uncover pain, data, constraints and success metrics.
3. Propose architecture at the right level of detail for the audience.
4. Handle curveballs (budget cuts, security objections, unrealistic expectations).
5. Practise with five fully worked scenarios.

---

## Part 1 — How the round works

### 1.1 What interviewers assess

| Dimension | Strong signal | Weak signal |
|-----------|---------------|-------------|
| Discovery | Asks about users, process, pain, data, constraints, success | Asks only technical questions, or none |
| Structure | Clear agenda; summarises; moves through phases | Wanders; random order |
| Business sense | Links solution to KPIs; considers cost and ROI | Tech for tech's sake |
| Technical depth | Sound architecture; knows trade-offs; realistic about AI | Buzzwords; over-engineering |
| Risk awareness | Data quality, security, accuracy, adoption, change management | Assumes everything works |
| Communication | Plain language; checks understanding; handles pushback calmly | Jargon; defensive |
| Judgement | Narrow first scope; says no to bad ideas | Promises everything |

### 1.2 The structure (60 minutes)

```
 0–3   OPEN        Thank, set agenda: "I'd like to understand your goals and current process,
                   then propose an approach and a plan. Does that work?"
 3–20  DISCOVER    Business goal → users & process → pain (quantified) → data → constraints →
                   success definition → decision process
 20–23 PLAYBACK    "Let me summarise what I heard…" — confirm; get corrections
 23–40 PROPOSE     Options (1–3) → recommended approach → simple architecture → how it handles
                   accuracy/safety → what's out of scope
 40–50 RISKS/PLAN  Top risks + mitigations; phased plan (POC → pilot → prod) with metrics
 50–60 Q&A / CLOSE Handle objections; agree next steps
```

Keep the interviewer in "customer mode". Use whiteboard/diagram when proposing, but **keep it simple** for business personas; go deeper if they say "I'm the CTO".

### 1.3 Discovery question menu (short version)

| Area | Go-to questions |
|------|----------------|
| Goal | "What outcome matters most this year?" "Why now?" |
| Users | "Who does this work today? How many? What tools?" |
| Process | "Can you walk me through one real case from start to finish?" |
| Pain | "Where is the most time spent? Where do errors happen? What do they cost?" |
| Data | "Where does the information live? Format? Volume? Who owns it? Sensitive?" |
| Constraints | "Security/regulatory requirements? Cloud/region? Existing systems?" |
| Success | "If this works, what number changes? By how much?" |
| Decision | "Who decides to go to production? What would they need to see?" |
| History | "Have you tried to solve this before? What happened?" |

Full bank: Module 4.2.

---

## Part 2 — Five worked scenarios

Each scenario shows: the prompt, a model dialogue (key exchanges), playback, proposal, risks, plan, a curveball, and what the interviewer is looking for.

---

### Scenario 1 — Bank: AML alert investigation

**Interviewer (as Head of Financial Crime Ops, mid-size bank):**
> "Our transaction monitoring system creates thousands of AML alerts a month. Most are false positives. My analysts are drowning. Can AI fix this?"

#### Discovery (model dialogue)

> **You:** Thanks. To make sure we solve the right problem, may I ask some questions first? How many alerts per month, and how many analysts?
> **Customer:** About 12,000 alerts, 40 analysts. Around 95% are closed as false positives.
>
> **You:** How long does an analyst spend on an alert today, and where does that time go?
> **Customer:** 25–40 minutes. They pull customer KYC, 90 days of transactions, previous alerts, sometimes adverse media, then write a narrative justifying closure or escalation.
>
> **You:** Which part is most painful?
> **Customer:** Gathering data from five systems and writing the narrative. Regulators look at the narratives.
>
> **You:** What's the backlog or SLA situation?
> **Customer:** We're at ~3 weeks backlog. Regulator expects timely review.
>
> **You:** Who makes the final decision on an alert — and would you be comfortable with AI closing alerts automatically?
> **Customer:** Analysts decide. Auto-closing… my compliance head would never agree right now.
>
> **You:** Understood. What data systems are involved? APIs available?
> **Customer:** Core banking, KYC system, the monitoring tool, case management. Some have APIs; core banking via a data warehouse with a 1-day delay.
>
> **You:** Constraints — cloud usage approved? Data residency?
> **Customer:** We're on AWS in Mumbai region. Data can't leave India.
>
> **You:** How would you measure success in 6 months?
> **Customer:** Backlog cleared, time per alert down, and narratives at least as good as today's.
>
> **You:** Last one: has the bank tried anything before?
> **Customer:** A vendor ML model to score alerts — analysts didn't trust it because it couldn't explain scores.

#### Playback

> "Let me summarise: 12,000 alerts/month, 40 analysts, 25–40 minutes each, mostly spent collecting data from 5 systems and writing regulator-facing narratives. 95% close as false positives. Analysts must make the decisions; explainability matters because the previous model wasn't trusted. Data stays in ap-south-1. Success = backlog cleared, time per alert down, narrative quality maintained. Did I miss anything?"

#### Proposal

> "I'd suggest an **analyst copilot**, not an auto-closer. For each alert, it automatically assembles a case file — customer profile, transaction summary with patterns, prior alerts, adverse media hits — and drafts a narrative with every statement linked to evidence. The analyst reviews, edits and decides. This targets the biggest time sink and keeps humans in control, which your compliance team needs."

```
 Alert created ─▶ EventBridge ─▶ Step Functions "BuildCaseFile"
     ├─ KYC API          ├─ Txn summary (Athena/Redshift SQL, computed stats in code)
     ├─ Prior alerts      └─ Adverse media search (approved provider)
     ▼
 Bedrock (in-region model): draft narrative from structured facts only, with evidence refs
     ▼
 Case management UI: case file + draft + "evidence" links → analyst decides & edits
     ▼
 Analyst edits logged → quality metrics + eval set
```

Key design points:
- **Numbers computed in SQL/code** (totals, velocities, counterparties), LLM only writes narrative from those facts.
- Evidence links for every sentence (explainability — answers the past trust issue).
- In-region model and VPC endpoints; KMS; audit trail.
- Later phase (with compliance): risk-based prioritisation of the queue, not auto-closure.

#### Risks & mitigations

| Risk | Mitigation |
|------|-----------|
| Narrative errors reach regulators | Analyst review mandatory; factual statements must cite evidence; validator blocks uncited numbers |
| Data access delays (5 systems) | Start with 3 systems with APIs; warehouse data T-1 acceptable for 90-day history |
| Analysts don't trust it | Co-design narrative template with 3 senior analysts; show evidence; measure edit rate |
| Regulatory concerns about AI | Model risk management review early; documentation of AI use; human decision |

#### Plan

| Phase | Duration | Scope | Exit metric |
|-------|----------|-------|-------------|
| POC | 6 weeks | 2 alert types (most common), 5 analysts, historical alerts | Draft narrative acceptable with minor edits ≥ 80%; case-file assembly time < 2 min |
| Pilot | 8 weeks | 15 analysts, live alerts | Time per alert −40%; QA review of narratives ≥ current quality |
| Production | 3 months | All alert types, 40 analysts | Backlog cleared; MRM sign-off |

#### Curveball

> **Customer:** "This sounds slow. My CEO wants 50% of alerts auto-closed by AI next quarter."
>
> **You:** "I understand the pressure. Auto-closing needs (1) a model with measured accuracy on your historical decisions, (2) compliance and possibly regulator comfort, (3) explainability. A path that gets there safely: the copilot gives immediate time savings, and every analyst decision creates labelled data. In parallel we can run a **shadow** prioritisation model on historical alerts to measure how often it would correctly close alerts. If, say, a low-risk segment shows very high agreement with analysts, we bring that evidence to compliance for a controlled auto-close pilot with sampling. I'd rather show your CEO measurable savings next quarter than a risky promise."

**What the interviewer looks for:** human-in-loop judgement in a regulated setting; numbers in code; respectful pushback with a path forward.

---

### Scenario 2 — Hospital chain: patient enquiry assistant

**Interviewer (Chief Digital Officer, 12-hospital chain):**
> "Our call centre gets 50,000 calls a month. We want an AI chatbot on our website and WhatsApp for patients."

#### Discovery highlights

- Call reasons (customer shares rough breakdown): appointments 40%, doctor availability 15%, billing/insurance 15%, reports 10%, general info (timings, location, packages) 15%, clinical questions 5%.
- Systems: hospital information system (HIS) with appointment API; doctor schedules in HIS; health packages on website CMS.
- Languages: English, Hindi, Marathi.
- Constraints: no medical advice; patient data privacy; WhatsApp Business API via existing provider.
- Success: call volume −25%, appointment bookings via digital +30%, CSAT maintained.
- Emergency handling: must route emergencies to the ambulance number immediately.

#### Playback & proposal

> "The biggest volume is transactional — appointments and doctor availability — plus general information. Clinical questions are a small share and risky. I'd propose an assistant that (1) answers general information from approved content, (2) books/reschedules appointments via the HIS API after OTP verification, (3) shows doctor availability, and (4) **never gives medical advice** — it routes clinical questions to a nurse line and detects emergencies immediately."

```
 WhatsApp/Web ─▶ API GW ─▶ Assistant service
   ├─ Emergency detector (keywords + classifier) ──▶ immediate ambulance number + human alert
   ├─ Guardrail: denied topic "medical advice/diagnosis" → nurse line handoff
   ├─ Intent router (small model)
   │    ├─ Info → RAG over approved CMS content (multilingual)
   │    ├─ Appointment → agent tools: search_doctor, get_slots, book (OTP-verified patient)
   │    └─ Billing → status lookup tool or handoff
   └─ Handoff to call-centre agent with summary
```

#### Risks

| Risk | Mitigation |
|------|-----------|
| Medical advice / harm | Denied topics in guardrails, refusal templates reviewed by medical director, red-team tests |
| Missed emergencies | High-recall emergency detection (rules + model), tested on 300 examples incl. Hindi/Marathi; err on side of escalation |
| Privacy | OTP verification before any patient-specific data; minimal data in logs |
| HIS API limits | Caching doctor schedules; rate limiting |
| Language quality | Eval sets per language with native-speaker review |

#### Plan

POC (6 weeks): info + appointment booking in English/Hindi on web for 2 hospitals. Pilot: WhatsApp + Marathi + 6 hospitals. Production: all hospitals; call-volume tracking.

#### Curveball

> **Customer:** "Patients will definitely ask about symptoms. Can't it just give basic advice like 'take paracetamol'?"
>
> **You:** "I understand patients want quick help. But even 'basic' advice carries clinical and legal risk without knowing allergies, conditions or severity. A safer, still helpful approach: the assistant says it can't give medical advice, offers to book a teleconsultation slot or connects to the nurse line immediately, and gives emergency guidance if red-flag symptoms appear. If your medical director wants approved symptom-checker content later, that's a separate clinical governance decision with their sign-off."

---

### Scenario 3 — Manufacturer: quality incident analysis

**Interviewer (VP Quality, auto-components manufacturer):**
> "We have thousands of quality incident reports (8D reports) in PDFs and Excel. When a new defect happens, engineers spend days searching for similar past incidents. We want AI to help."

#### Discovery highlights

- 15,000 8D reports over 10 years; 60% PDF (some scanned), 40% Excel; mix of English and some German (from a European plant).
- Fields: part number, defect type, root cause, corrective actions, supplier, plant, date.
- Users: 120 quality engineers in 4 plants.
- Pain: finding similar past incidents and their root causes; 2–3 days per new incident.
- Success: time to first containment action −50%; repeat defects −20% (longer-term).
- Constraint: some reports mention customer names (OEMs) — confidential; access by plant/customer program.

#### Proposal

> "Two parts: (1) **structure the history** — extract key fields from all 8D reports into a searchable table (this alone is valuable for analytics), and (2) a **similar-incident finder + Q&A**: an engineer describes a new defect; the system retrieves similar past incidents using hybrid search over descriptions plus filters on part family and plant, and summarises root causes and actions that worked, with links."

```
 Batch: 8D PDFs/Excel ─▶ Textract (scans) ─▶ LLM structured extraction (fields) ─▶ validation ─▶
        incidents table (Aurora/Athena) + vector index (descriptions, root causes) with access metadata
 Online: engineer query + filters ─▶ hybrid retrieval (OpenSearch) ─▶ rerank ─▶ LLM summary of
        patterns with citations ─▶ UI with incident cards
```

Points to mention: German reports → multilingual embeddings or translate during ingestion; access control by program; analytics dashboard (Pareto of root causes) as quick win.

#### Risks

Extraction quality on old scanned reports (sample audit); inconsistent terminology (synonym glossary from quality team); confidentiality (metadata filters); adoption (integrate into their QMS link).

#### Plan

Spike (2 weeks): extract 300 reports, measure field accuracy. POC (6 weeks): 1 plant, 3,000 reports, 15 engineers; measure search success on 50 historical "new incident" cases where the right similar incident is known. Pilot: all plants.

#### Curveball

> **Customer:** "Can the AI tell us the root cause of the new defect directly?"
>
> **You:** "It can suggest **hypotheses** based on similar past incidents — e.g., 'In 7 similar cases, root causes were die wear (4) and material hardness (3)' — with links. But the root cause must be confirmed by your engineers through the 8D process. Presenting AI hypotheses as conclusions risks wrong containment actions. We can measure how often the true root cause appears in the top-3 suggestions as a quality metric."

---

### Scenario 4 — Media company: video archive search

**Interviewer (CTO, regional TV network):**
> "We have 20 years of news footage — 400,000 hours. Journalists can't find clips. We want 'Google for our archive'."

#### Discovery highlights

- Storage: on-prem tape + some S3; ~30% digitised (120,000 hours in S3).
- Metadata: minimal (date, programme name).
- Languages: Telugu, Hindi, English.
- Users: 300 journalists/editors; need clips within minutes during breaking news.
- Success: time to find a clip from hours → minutes; reuse of archive content +X%.
- Budget sensitive: processing 120k hours is expensive.

#### Proposal

> "Start with the digitised 120k hours, and prioritise by value — e.g., last 5 years and top programmes first. Build an enrichment pipeline: speech-to-text, scene/shot detection, on-screen text, face/celebrity or known-person recognition **only if your legal/policy team approves**, and LLM-generated summaries and topics per segment. Index everything for hybrid search with time-coded results, so a journalist searches 'flood in Vijayawada 2020 CM visit' and gets clips with timestamps."

```
 S3 video ─▶ Step Functions (Distributed Map) ─▶ Transcribe (te/hi/en) ─▶ segmenting (shots/scenes)
          ─▶ optional: Rekognition (text in video, labels) / Bedrock Data Automation for video
          ─▶ LLM: segment summaries, topics, entities (batch inference)
          ─▶ OpenSearch: segments (transcript, summary, entities, time-codes, embeddings)
 UI: search → segment results with thumbnails & time-coded preview (proxy video via CloudFront)
```

Cost discussion (essential): processing cost scales with hours; propose tiering (recent/high-value first), batch inference, smaller models for summaries, estimate cost per hour and present a phased budget.

#### Risks

Transcription quality for Telugu/dialects (measure WER on sample); face recognition legal/ethical concerns (policy decision, opt-in only); cost overrun (phase gates); rights management (some footage licensed — metadata).

#### Curveball

> **Customer:** "Processing everything will take forever. Can't we just do it when someone searches?"
>
> **You:** "On-demand processing would make each search take minutes to hours — not usable during breaking news. A hybrid works: pre-process the most valuable 20–30% (recent years, top programmes), which likely covers most searches — we can check this against your journalists' past requests. For the rest, offer 'deep search' that queues processing for a date range and notifies when ready. Over time, the queue itself tells us what to process next."

---

### Scenario 5 — State government: citizen grievance routing

**Interviewer (Secretary, IT Department, state government):**
> "Our grievance portal receives 200,000 complaints a month in English, Telugu, Hindi and Urdu. Routing to the right department takes days. Many are misrouted. Can AI help?"

#### Discovery highlights

- 80+ departments; routing done by 60 operators manually.
- Misrouting ~20% → bounces add 5–7 days.
- Historical data: 2 years of grievances with final department (labels!) — ~4.8M records.
- Channels: web portal, mobile app, call centre transcripts.
- Constraints: government cloud policies (data in India, empanelled cloud services), audit, RTI implications (decisions must be explainable), accessibility.
- Success: routing time from days → hours; misrouting < 8%.

#### Proposal

> "This is primarily a **classification** problem with lots of labelled history. I'd compare: (a) a classic ML classifier / fine-tuned multilingual model on the 4.8M labelled records — likely accurate, fast and cheap at 200k/month; (b) an LLM with department descriptions and few-shot examples — good for rare departments and explanations. A practical design: classifier for top departments with high confidence; LLM for low-confidence or rare categories, which also produces a short explanation; operators review low-confidence cases."

```
 Grievance ─▶ language detection ─▶ (optional) translation for operator view
          ─▶ Classifier (fine-tuned multilingual model on SageMaker or Bedrock custom model)
               ├─ confidence ≥ threshold → auto-route + explanation snippet
               └─ else → LLM (dept descriptions + similar past cases) → suggestion → operator review
          ─▶ Department queue; feedback on misroutes → retraining data
```

#### Risks

Label noise in historical data (misrouted cases labelled with final dept — fine, but check bounced records); class imbalance (rare departments); language/dialect variety; explainability for audit (store top features/similar cases and model version); fairness (check accuracy by language and district).

#### Plan

Data analysis (2 weeks): label quality, class distribution. POC (6 weeks): train classifier, LLM fallback, offline evaluation by language/department; operator review UI for 2 districts. Pilot: 10 districts, measure misrouting and time-to-route. Production: statewide.

#### Curveball

> **Customer:** "A vendor says their GenAI chatbot will handle all grievances end-to-end, including replying to citizens. Why are you proposing something less ambitious?"
>
> **You:** "Replying to citizens on behalf of departments involves policy commitments and legal accountability, and each department owns the resolution. Routing is the bottleneck you described — 20% misrouting adds 5–7 days. Fixing routing gives measurable improvement in weeks, with low risk, and builds the data and trust needed for next steps like drafting acknowledgement replies for officers to approve. I'd suggest evaluating any vendor claim on your own historical data with the same metrics."

---

## Part 3 — Handling common curveballs

| Curveball | Strategy | Sample response opener |
|-----------|----------|------------------------|
| "We need 100% accuracy." | Reframe with baseline + safeguards | "What's the error rate today? Let's aim to beat that, with human review for uncertain cases…" |
| "Budget is cut by half." | Re-scope, keep value | "Let's focus on the single highest-volume use case and use smaller models where evals allow…" |
| "Security says no cloud AI." | Understand concern; show controls | "Can I understand the specific concerns? Data residency, training on data, access…" |
| "Our competitor did it in 2 weeks." | Clarify what "it" is; demo vs production | "A demo in 2 weeks is realistic — we can do that too. Production with your data and security usually takes…" |
| "Just use ChatGPT." | Neutral; requirements decide | "Depending on your data policies and integration needs… the key questions are…" |
| "Can you start tomorrow?" | Enthusiasm + preconditions | "Yes, with three things in place: data access, a sponsor, and SME time…" |
| Interviewer goes silent | Check in | "Before I go further, does this direction make sense for you?" |

---

## Part 4 — Evaluation rubric (use for self-assessment and mock practice)

| Dimension | 1 (weak) | 3 (good) | 5 (excellent) |
|-----------|----------|----------|---------------|
| Discovery | < 3 questions, technical only | 8–10 questions across areas | Uncovers hidden constraint or real pain; quantifies |
| Playback | None | Summarises | Summarises + confirms success metric + gets correction |
| Solution fit | Generic "chatbot + RAG" | Fits stated pain | Fits pain, constraints, and org reality; phased |
| Technical soundness | Hand-wavy | Sound architecture | Sound + trade-offs + what's computed in code vs LLM |
| Risk & safety | Not mentioned | Lists risks | Specific mitigations, human-in-loop, eval plan |
| Plan & metrics | None | POC timeline | POC → pilot → prod with exit criteria and owners |
| Communication | Jargon, rambling | Clear | Adapts to persona; calm under pushback; concise |

Record mock sessions and score yourself. Aim for 4+ on each dimension.

---

## Real-world scenario: what a strong candidate did differently

In a mock round, the interviewer (as an insurance COO) said: "We want AI for claims." Two candidates:

- **Candidate A** immediately drew a RAG architecture with OpenSearch, Bedrock, Lambda and a chatbot UI, and talked for 15 minutes. When asked "how will this reduce our claim costs?", they had no answer.
- **Candidate B** asked 10 questions in 12 minutes and found that the COO's real pain was **leakage** (overpayments on garage estimates) — not speed. B proposed an estimate-review assistant comparing garage line items against parts price lists and past claims, with flags for adjusters; computed comparisons in code; LLM extracted line items and wrote explanations. B proposed measuring leakage on 500 historical claims as POC exit criteria.

B got a strong hire. The architecture was simpler — but it solved the right problem.

---

## Exercises

**Exercise 1.** Practise Scenario 1 with a friend playing the customer. Your friend should use the dialogue answers and add one curveball of their choice. Record and score with the rubric.

<details>
<summary>Tips for the friend playing the customer</summary>

Only answer what's asked; be vague if the candidate's question is vague; push back once on cost and once on accuracy; at the end ask "So what should I tell my CEO?" — the candidate should give a 30-second executive summary.
</details>

**Exercise 2.** Write discovery questions (10) for: "An airline wants AI to handle flight disruption rebooking."

<details>
<summary>Sample answer</summary>

1) How many disruptions/passengers affected per month? 2) Which channels do passengers use today? 3) What does the current rebooking process look like, step by step? 4) What systems (PSS/reservation, inventory, loyalty) and APIs exist? 5) Which rebooking rules/policies apply (fare class, partner airlines, compensation regulations)? 6) What decisions require an agent vs are rule-based? 7) What's the cost per manual rebooking and the CSAT impact? 8) Peak load during major disruptions (weather events)? 9) What would success look like — % self-serve rebookings, time to rebook? 10) Who approves passenger-facing automation (legal, ops)?
</details>

**Exercise 3.** Give a 30-second executive summary for Scenario 5.

<details>
<summary>Sample answer</summary>

"We'll cut grievance routing time from days to hours by using your 2 years of routed grievances to train a multilingual classifier, with an AI assistant suggesting departments for uncertain cases and operators reviewing those. In a 6-week POC on two districts, we'll measure misrouting — target under 8% versus about 20% today — before scaling statewide. Citizens get faster resolution; operators focus on hard cases; every routing decision is auditable."
</details>

---

## Interview questions

**Q1. How do you approach a customer who says "We want to use AI" but can't say for what?**

<details>
<summary>Model answer</summary>

"I treat it as discovery. I ask about their business goals for the year, the most time-consuming or error-prone processes, and where customers or employees complain. I ask to see one process in detail. Then I list 3–5 candidate use cases and score them with the customer on value, feasibility, data readiness, and risk, and propose starting with one narrow, measurable use case."
</details>

**Q2. In a scenario round, how do you decide how technical to be?**

<details>
<summary>Model answer</summary>

"I read the persona. For a business leader, I explain the solution in terms of their process and outcomes, with a very simple diagram, and mention technical choices only when they affect risk, cost, or time. If they say they're the CTO or ask deeper questions, I go into architecture, trade-offs, and security. I check in: 'Would it help if I went deeper into how the data flows?'"
</details>

**Q3. What do you do if you don't know the customer's domain at all?**

<details>
<summary>Model answer</summary>

"I say so honestly and use it as a reason to ask good questions: 'I haven't worked in maritime logistics — help me understand how a shipment exception is handled today.' Domain knowledge comes from the customer; my value is structuring the problem and knowing what's feasible with the technology. After the meeting I'd read up on regulations and terminology."
</details>

---

## Further reading

- AWS Cloud Adoption Framework for AI: https://docs.aws.amazon.com/whitepapers/latest/aws-caf-for-ai/aws-caf-for-ai.html
- Working backwards (Amazon's PR/FAQ approach): https://www.aboutamazon.com/news/workplace/an-insider-look-at-amazons-culture-and-processes
- Bedrock Guardrails: https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html
- Amazon Transcribe supported languages: https://docs.aws.amazon.com/transcribe/latest/dg/supported-languages.html
