# Module 6.1 — Case Studies: Customer Engagements

> Phase 6 · Real-World Experience | Est. time: 10 hours

---

## How to use this module

These case studies **simulate experience**. They are composites based on the kinds of problems FDEs meet repeatedly in enterprise GenAI work. Names and companies are fictional; the technical details are realistic.

For each case:
1. Read **Context** and **Constraints**, then **stop** and write how you would approach it (5 minutes).
2. Read **What went wrong** and try to guess the root cause before reading the **Investigation**.
3. Do the **"What would you do?"** exercises before opening the answers.
4. Add the lessons to your own "field notes" document. After this module you should have ~40 lessons.

Experienced FDEs are not smarter — they have **seen more failure patterns**. This module gives you those patterns.

---

## Case 1 — Private bank: KYC document verification

### Context

*Shreya Bank* (mid-size private bank, 9 million customers) opens ~25,000 accounts per month. For each, the operations team verifies KYC documents: PAN card, address proof (masked Aadhaar, passport, driving licence, utility bill), and photograph. 180 operations staff in Mumbai and Chennai check that names, dates of birth and addresses are **consistent across documents and the application form**. Average time: 11 minutes per application; backlog 3 days; error rate on audit 2.4%.

The bank wanted a GenAI assistant that pre-checks each application and highlights mismatches, so staff only review flagged items.

### Constraints

| Constraint | Detail |
|-----------|--------|
| Regulation | RBI KYC Master Direction; data localisation — processing and storage in India |
| Region | `ap-south-1` only; SCP denies other regions |
| Aadhaar | Must only handle **masked** Aadhaar (first 8 digits hidden); full Aadhaar numbers must never be stored |
| Network | No internet egress; VPC endpoints only |
| Decision | Humans decide; AI can only flag |
| Timeline | 8-week POC to pilot |

### Solution (as first built)

```
Application form (JSON from LOS) + document images (S3)
   → Textract AnalyzeID (PAN, DL, passport) + AnalyzeDocument (utility bills)
   → Bedrock (Claude, in-region): "Extract name, DOB, address from each document; compare with
      application; return mismatches as JSON"
   → DynamoDB → Ops review screen (green / amber / red)
```

POC results on 500 historical applications: 94% agreement with human checkers. Pilot approved.

### What went wrong

**Week 2 of pilot.** The compliance team sampled 200 "green" (auto-consistent) applications and found 9 where names did **not** match on the documents, but the assistant said they matched. One example: PAN said "MOHD IRFAN SHAIKH", application said "MOHAMMED IRFAN SHAIKH", Aadhaar said "Mohd. Irfan Shaik". The assistant output:

```json
{"name_match": true, "normalised_name": "MOHAMMED IRFAN SHAIKH"}
```

Compliance said: *"Mohd vs Mohammed may be acceptable under our policy, but Shaikh vs Shaik is a spelling mismatch that needs a declaration. Your tool is 'correcting' names. That is not allowed."*

**Week 3.** The CISO's team found full 12-digit Aadhaar numbers in the Bedrock model invocation logs S3 bucket. Some customers had uploaded **unmasked** Aadhaar copies.

### Investigation

1. **Pulled the 9 false "green" cases** and the exact prompts/outputs from invocation logs.
   - In all 9, the model returned a *normalised* name and compared normalised forms. The prompt said "compare names, ignoring minor differences". The model's idea of "minor" did not match the bank's policy.
2. **Read the bank's name-matching policy** (an internal 6-page circular). It had specific rules: salutations ignorable; "Mohd/Md/Mohammed" equivalent; initials expansion allowed only for South Indian naming patterns with supporting document; **any letter-level spelling difference in surname → mismatch requiring declaration**.
3. **Aadhaar leak:** Textract and the LLM processed whatever image was uploaded. The bank's upstream system was supposed to mask, but 3.1% of uploads were unmasked. Invocation logging captured full prompts including OCR text.

### Root cause

1. **Policy logic delegated to the LLM.** "Ignore minor differences" is ambiguous; the bank's rules are precise and deterministic.
2. **Assumed upstream data hygiene.** No check that Aadhaar was masked; logging captured raw text.

### Fix

| Problem | Fix |
|---------|-----|
| Name matching | LLM used **only for extraction** (name fields as printed, character-exact). Matching done by a **deterministic rules engine** implementing the circular: token normalisation table (Mohd/Md/Mohammed), salutation removal, initials rules, Levenshtein distance on surname = 0 required. Output includes rule ID that fired. |
| Explanation | LLM writes a one-line human explanation *from the rule output* ("Surname differs by one letter: SHAIKH vs SHAIK — declaration needed (Rule N-4)") |
| Aadhaar | Pre-processing step: regex + Textract detect 12-digit Aadhaar patterns (with Verhoeff checksum to reduce false positives); if unmasked → **mask the image region** (bounding box from Textract) before any further processing; flag "unmasked Aadhaar received" to ops |
| Logs | Invocation logging to S3 kept only after Guardrails sensitive-information filter masking + 90-day retention; app logs store field names and match results, never raw values |
| Cleanup | Purged affected log objects with CISO approval; documented as a security incident; notified per bank process |

After fixes: false-green rate on a fresh 1,000-sample audit = 0.2% (vs human baseline 2.4%). Throughput: staff reviewed only amber/red (31% of applications). Time per application fell from 11 to 4.5 minutes on average.

### Lessons

1. **If the customer has written rules, implement them in code.** Use the LLM for messy perception (reading, extracting), not for policy decisions.
2. **"Ignore minor differences" is a requirements smell.** Ask "who defines minor?" and get the document.
3. **Never trust upstream data hygiene** for sensitive data. Detect and handle it at your boundary.
4. **Invocation logs are a data store.** Apply the same classification, masking, retention and access controls as the source data.
5. **Compliance sampling in pilot is a gift.** Ask for it explicitly; it finds what your eval set missed.

### What would you do?

**Q1.** The ops head says: "The rules engine flags too many cases. Can the AI decide which flags are 'probably fine'?" How do you respond?

<details>
<summary>Answer</summary>

Don't let AI override policy. Analyse the flags: which rules fire most and why? Perhaps 40% are "initials" cases where policy allows expansion with a supporting document already present — that's a rules-engine improvement (check for the supporting document), agreed with compliance. For genuinely ambiguous cases, the AI can **prioritise** the queue (likely-fine first) or pre-fill the reason, but the human still decides. Any rule change must be approved by compliance in writing.
</details>

**Q2.** How would you design the eval set for this system after the incident?

<details>
<summary>Answer</summary>

Stratified by name-pattern categories from the policy (salutations, Mohd variants, initials, surname spelling, transliteration variants, order swaps, missing middle names), with at least 30 cases each, labelled by compliance (not ops). Include unmasked-Aadhaar images to test masking. Metrics: false-green rate (most important — compliance risk), false-red rate (efficiency), masking recall = 100%. Run in CI on every rules/prompt change.
</details>

---

## Case 2 — General insurer: health claims bill processing

### Context

*Kavach General Insurance* processes 60,000 cashless and reimbursement health claims per month. Hospital bills are 5–40 pages: room charges, pharmacy, lab, procedures, consumables — as tables, often spanning multiple pages. Claims processors check bills against policy limits (room rent cap, non-payable consumables list, co-pay) and compute the payable amount.

FDE engagement goal: extract line items, classify them (payable / non-payable / capped), and propose a payable amount with explanation for processor review.

### Constraints

- IRDAI guidelines on claims settlement; standard list of non-payable items.
- 14 hospital bill formats from top-50 network hospitals = 60% of volume; long tail of ~4,000 hospitals.
- Month-end and post-monsoon peaks (2.5× normal volume).
- Processors evaluated on turnaround time (TAT).

### Solution (as first built)

Step Functions: Textract `AnalyzeDocument` (TABLES) → Lambda converts tables to Markdown → Bedrock model: "Extract all line items, classify per policy (policy wording and non-payable list in prompt), compute total payable" → review UI.

### What went wrong

1. **Totals wrong in 18% of bills** in the pilot, even when the line items were extracted correctly. Example: 212 pharmacy line items; model's sum was ₹1,84,350, actual ₹1,86,950.
2. **Tables split across pages** were treated as separate tables; header row missing on page 2+ → columns shifted (quantity read as rate).
3. **Month-end:** `ThrottlingException` storm. Step Functions retried each failed Bedrock call 6 times with 2 s fixed interval; Lambda SDK also retried 4 times → up to 24 attempts per call. Throttling got worse; 7,000 claims stuck; TAT breached.

### Investigation

1. For the 18% wrong totals: compared model-extracted line items against ground truth → 97.8% line-level accuracy. The **arithmetic** was wrong, not extraction. LLMs are not reliable calculators over hundreds of numbers.
2. Split tables: inspected Textract output — each page's table is a separate `TABLE` block; continuation pages often lack a header. The Markdown converter didn't merge them.
3. Throttling: CloudWatch `InvocationThrottles` spiked at 09:30 on the 30th; Logs Insights showed the same `claim_id` invoking the model up to 22 times in 5 minutes. Retry settings at **two layers** multiplied.

### Root cause

- Arithmetic delegated to the LLM.
- Missing table-continuation logic (a data engineering problem, not an AI problem).
- Uncoordinated retry policies + no traffic smoothing; synchronous fan-out at month-end.

### Fix

| Issue | Fix |
|-------|-----|
| Totals | LLM extracts and classifies line items into a JSON schema (description, qty, rate, amount, category, payable_flag, reason). **Python computes** totals, caps (room rent proportional deduction), co-pay. Reconciliation check: sum(line amounts) vs bill's printed "Grand Total" (extracted separately); mismatch > ₹10 → flag "extraction incomplete" |
| Split tables | Merge consecutive-page tables when column count matches and page N+1 table starts at top of page with no header-like row; carry header forward. Unit tests with 40 real-format samples |
| Classification | Non-payable list as a lookup table + LLM only for ambiguous items ("Romsons IV set" → consumable?), with confidence |
| Throttling | Single retry owner: Step Functions (exponential backoff 2→4→8→16 s with full jitter, max 5); SDK retries set to `standard` with 2 attempts; SQS queue + Lambda **reserved concurrency** to cap concurrent model calls to quota; quota increase requested 6 weeks before next peak; non-urgent reimbursement claims processed via **batch inference** overnight |

After: payable-amount accuracy (within ₹1) 96.5%; flagged 7% for reconciliation mismatch; month-end handled without breach.

### Lessons

1. **Never let the LLM do arithmetic** that matters. Extract → compute in code → reconcile.
2. **Reconciliation checks** (sum vs printed total) are cheap and catch extraction gaps.
3. **Document structure problems look like AI problems.** Inspect raw OCR output.
4. **Retries multiply across layers.** Pick one owner. Add jitter. Cap concurrency to quota.
5. **Plan quotas for peaks** — insurance, retail and tax have known peak calendars.

### What would you do?

**Q1.** Claims head asks to "auto-approve claims where AI-computed payable matches hospital-claimed amount". What do you propose?

<details>
<summary>Answer</summary>

Start with a narrow, measurable slice: cashless claims from top-14 hospital formats, amount < ₹50,000, reconciliation passed, all items high-confidence, no non-payable items. Run in **shadow mode** for 4–6 weeks: AI decision recorded, human still decides; measure agreement. If agreement ≥ 99.5% and audit sample confirms, propose auto-approval for that slice with post-payment audit sampling, regulatory/compliance sign-off, and a kill switch.
</details>

**Q2.** How do you detect a new hospital format that breaks extraction, before processors complain?

<details>
<summary>Answer</summary>

Track per-hospital metrics: reconciliation-mismatch rate, low-confidence rate, processor edit rate. Alarm when a hospital's mismatch rate exceeds e.g. 10% over 20 bills, or when a new hospital ID appears with >5 bills. Route those to a "format review" queue and add samples to the eval set.
</details>

---

## Case 3 — Multi-specialty hospital: discharge summary drafting

### Context

*Sanjeevani Hospitals* (5 hospitals, 2,400 beds). Junior doctors spend 30–45 minutes writing each discharge summary from progress notes, lab results, medication charts and procedure notes. Discharges are delayed by 2–4 hours waiting for summaries; bed turnover suffers.

Goal: draft the discharge summary for the treating doctor to review and sign.

### Constraints

- Patient health data — strict confidentiality, hospital's own data protection policy, and DPDP Act obligations.
- EMR is an on-prem vendor system; data available via an HL7 FHIR API (Patient, Encounter, Observation, MedicationRequest, DocumentReference) behind the hospital's firewall; Direct Connect to AWS.
- Progress notes: 40% typed in EMR, 60% handwritten and scanned.
- Doctors will not use another app; they live in the EMR.

### Solution (as first built)

Lambda pulls all notes for an encounter → Textract for scanned pages → Bedrock model writes the full summary (diagnosis, course in hospital, procedures, discharge medications, follow-up) → PDF shown in a separate web app.

### What went wrong

1. **Medication errors.** In pilot review of 150 drafts by senior doctors: 11 drafts had a discharge medication dose different from the final prescription (e.g., "Metoprolol 50 mg BD" instead of "25 mg BD"). The scanned handwritten chart had "25" that OCR read as "50" in one case; in others, the model picked a dose from an earlier day after the dose was changed.
2. **Abbreviation ambiguity.** "MS" in a cardiology note interpreted as "multiple sclerosis" instead of "mitral stenosis" once.
3. **Adoption: 12%.** Doctors had to log in to a separate app, copy-paste into the EMR. They stopped after week 1.

### Investigation

- For medication errors: traced each to source. 4 were OCR errors on handwriting; 7 were **temporal** — the model used a dose mentioned on day 2 that was changed on day 4. The notes were concatenated without clear dates in a few cases (scanned pages lacked date headers).
- Checked the FHIR API: `MedicationRequest` resources had the **structured, current discharge prescriptions** entered by doctors in the pharmacy module — reliable and available.
- Adoption: shadowed 3 doctors for a shift. They discharge patients between rounds, on shared workstations, with 2 minutes per summary to review. Separate app + login = no.

### Root cause

- Using unstructured, noisy sources for data that existed in **structured, authoritative** form.
- No temporal ordering in the context.
- Workflow integration ignored; discovery skipped end-user shadowing.

### Fix

| Issue | Fix |
|-------|-----|
| Medications | Discharge medications pulled **directly from FHIR MedicationRequest (status=active, intent=order, category=discharge)** and rendered by a template — the LLM never writes medication names or doses |
| Labs | Key labs from FHIR Observation with values/units rendered by code; LLM refers to them ("HbA1c improved; see lab table") |
| Narrative | LLM drafts only narrative sections (presenting complaint, course in hospital), with notes ordered by timestamp and labelled `[Day 3 — 2026-03-14 — Progress note — Dr. X]` |
| Abbreviations | Department-specific abbreviation glossary in prompt (cardiology: MS = mitral stenosis) + instruction to expand only if unambiguous, else keep abbreviation |
| Integration | Draft written back to the EMR as a **DocumentReference in "preliminary" status** via FHIR; appears in the doctor's existing discharge screen; doctor edits and signs in EMR |
| Safety | Every narrative sentence carries hidden source references; "show sources" toggle in EMR viewer; senior doctor audit of 5% |

Results after 8 weeks: adoption 78% of discharges in pilot wards; median doctor time on summary 9 minutes; zero medication discrepancies in 400 audited summaries (by design); narrative accuracy rated "acceptable with minor edits" 91%.

### Lessons

1. **Use the most authoritative structured source for critical facts.** LLMs should fill the gaps between structured data, not replace it.
2. **Order and label time** in clinical/legal/financial contexts. Models don't infer chronology reliably from shuffled text.
3. **Domain glossaries** reduce ambiguity cheaply.
4. **Adoption is designed, not hoped for.** Shadow users; integrate into the tool they already use.
5. In safety-critical domains, design so that **certain errors are impossible**, not just unlikely.

### What would you do?

**Q1.** The hospital CMO wants to extend to auto-generating ICD-10 codes for billing. What are your first three questions?

<details>
<summary>Answer</summary>

1) Who reviews codes today (certified coders?) and what's their current accuracy/turnaround — baseline? 2) Will AI codes be suggestions to coders or submitted directly to insurers (financial/regulatory risk)? 3) Do we have historical encounters with final validated codes to build an eval set (and is that data permitted for this use)? Also: coding guidelines version, specialties in scope.
</details>

**Q2.** A doctor complains the summaries are "too long and generic". How do you approach it?

<details>
<summary>Answer</summary>

Collect 20 examples with the doctor's edited final versions; compute what they delete/add (diff analysis). Likely: remove boilerplate, prefer bullet format, department-specific templates. Create per-department templates with the senior doctors, set length targets, A/B for 2 weeks measuring edit distance and time to sign. Add the edited finals to the eval set as references.
</details>

---

## Case 4 — Fashion & lifestyle retailer: semantic product search

### Context

*TrendKart* (online fashion, 1.8M SKUs, 25M monthly users). Search used keyword BM25 in self-managed Elasticsearch. 22% of searches returned zero or poor results — especially Hinglish and descriptive queries: "kaala kurta for shaadi", "shoes for office that don't hurt", "gift for 10 year old girl". Leadership asked for "AI search".

Success metric: search conversion rate (search → add-to-cart) +5% relative; zero-result rate −50%; p95 search latency ≤ 300 ms.

### Constraints

- Peak traffic 4,000 searches/second during sales (Diwali, End of Season Sale).
- p95 latency budget 300 ms **end-to-end** for search API.
- Catalog changes 50,000 SKUs/day (prices, stock).
- A/B testing infrastructure exists; every change must win an A/B test.

### Solution (as first built)

Replaced BM25 with pure vector search: product title+description+attributes embedded with a multilingual embedding model (Bedrock), stored in Amazon OpenSearch Service k-NN index; query embedded at search time; top-100 → existing ranker.

Offline evaluation on 2,000 labelled queries: NDCG@10 up 18%. A/B test launched at 10% traffic.

### What went wrong

1. **A/B result after 7 days: conversion −3.1%** (statistically significant). Zero-result rate fell 80% — but users clicked less.
2. Queries like "nike air max 270" returned similar-looking shoes from other brands above the exact product. Size-specific queries ("jeans 32 waist") returned out-of-stock or wrong sizes.
3. p95 latency 410 ms during an evening peak: the embedding API call added 60–150 ms with spikes.

### Investigation

1. Segmented A/B results by query type (using a simple classifier): **navigational/brand queries** (38% of traffic, highest conversion) −11%; **descriptive/Hinglish queries** (17%) +14%; others flat.
2. Offline eval set over-represented descriptive queries (labellers found them more interesting). Head queries were under-weighted versus real traffic distribution.
3. Vector search doesn't honour exact tokens (brand, model number, size) — embeddings capture "meaning" and blur exact identifiers.
4. Latency: query embedding on every request; no caching; the top 10,000 queries are ~45% of traffic.

### Root cause

- Replacing lexical with semantic instead of **combining** them.
- Eval set not representative of the traffic mix (and not weighted by business value).
- Model call in the hot path without caching.

### Fix

| Issue | Fix |
|-------|-----|
| Retrieval | **Hybrid search**: BM25 + k-NN combined with OpenSearch's hybrid query and normalization processor (min-max + weighted arithmetic mean); weights tuned per query class |
| Query understanding | Small LLM (offline, batch) generates structured interpretations for the **top 200k queries** daily: `{"category":"kurta","color":"black","occasion":"wedding","gender":null}` cached in DynamoDB/ElastiCache; for long-tail queries, a lightweight rules + NER fallback in the hot path — LLM not called synchronously |
| Filters | Extracted size/colour/brand applied as filters/boosts; in-stock boost |
| Latency | Query-embedding cache (Redis) for head queries (hit rate 61%); embedding model hosted for low latency where needed; timeouts → fall back to BM25 only |
| Evaluation | Eval set re-sampled from **real query logs weighted by traffic**; metrics per query segment; A/B decided on conversion, not NDCG alone |

Second A/B: conversion +4.2% overall (brand queries flat, descriptive +16%, Hinglish +21%); zero-results −62%; p95 240 ms. Rolled out with per-segment monitoring.

### Lessons

1. **Hybrid beats pure vector** for product search with identifiers (brands, model numbers, sizes).
2. **Offline metrics must match the online traffic mix.** Segment results by query type.
3. **Keep LLMs out of the hot path** when latency budgets are tight; precompute for head queries.
4. **A/B tests are the truth** in consumer products. Offline wins can be online losses.
5. Always have a **fallback** (BM25 only) when the AI component is slow.

### What would you do?

**Q1.** Marketing wants a conversational shopping assistant ("Help me plan an outfit for a Goa trip") in the app. How do you scope a first version?

<details>
<summary>Answer</summary>

Separate surface from search: a chat entry point that converts conversation into structured search intents (categories, attributes, budget) and calls the **existing hybrid search** + shows product carousels. Limit to 3 use cases (occasion outfits, gifting, size/fit questions). Guardrails: no promises on delivery/price beyond catalog data. Success: assisted conversion and session engagement on 5% traffic A/B. Latency target per turn ~2–3 s is acceptable in chat (different from search).
</details>

**Q2.** How would you keep the vector index fresh with 50,000 catalog changes per day?

<details>
<summary>Answer</summary>

Change data capture from catalog DB (e.g., DynamoDB Streams / Debezium / events) → queue → embedding workers (batch embed in chunks, retry) → bulk upsert into OpenSearch. Only re-embed when text fields change; price/stock updates are field updates without re-embedding. Monitor lag (event time → index time) with an alarm (e.g., > 15 minutes). Full re-index with alias swap when the embedding model changes.
</details>

---

## Case 5 — Telecom operator: call-centre summarisation and QA

### Context

Fictional operator *SamparkTel*: 200,000 support calls/day across 6 languages (Hindi, English, Tamil, Telugu, Bengali, Marathi — often code-mixed). Agents spend 90 seconds after each call writing notes ("after-call work", ACW). A QA team manually scores 2% of calls against a 25-point rubric.

Goals: (1) auto-generate call summaries and disposition codes to cut ACW; (2) score 100% of calls for QA.

### Constraints

- Calls recorded as **stereo** (agent and customer on separate channels) in the contact-centre platform; exported to S3 hourly.
- Telecom regulations on customer data; recordings contain account numbers, sometimes payment info.
- Budget: leadership asked for cost per call < ₹1 all-in.
- Summary must appear in CRM within 60 seconds of call end (for repeat callers).

### Solution (as first built)

Transcribe (batch, automatic language identification, speaker diarization) → Bedrock (Sonnet-class): summary + disposition + QA rubric scoring in one prompt → CRM.

### What went wrong

1. **Cost.** At 200k calls/day × ~6 min avg, transcription + a large model reading full transcripts → projected cost ~3× budget.
2. **Latency.** Batch transcription jobs queued during peaks; summaries arrived 4–20 minutes after call end; repeat callers' agents saw nothing.
3. **Wrong attributions.** "Customer agreed to pay ₹499 by Friday" when the agent said it. Diarization swapped speakers in ~4% of calls.
4. **QA inconsistency.** Same call scored twice → different scores on 6 of 25 rubric items in 30% of re-runs. QA team lost trust.

### Investigation

- Cost breakdown per call: transcription ~45%, LLM ~50%, rest 5%. LLM input averaged 9,000 tokens (full transcript + 25-point rubric + instructions).
- Checked audio: stereo with agent on left, customer on right → diarization was unnecessary; **channel identification** gives perfect speaker separation.
- QA rubric items like "Agent showed empathy" (subjective) varied most. Temperature was 0.7 (copied from a demo). Single prompt asked for 25 judgements + summary at once.

### Root cause

- One expensive model doing everything for every call, regardless of need.
- Ignored the audio format (stereo) → avoidable diarization errors.
- Subjective rubric + high temperature + no calibration → inconsistent scores.

### Fix

| Issue | Fix |
|-------|-----|
| Speaker errors | Transcribe **channel identification**; agent/customer labels exact |
| Latency for summaries | Transcription via real-time streaming from the contact-centre audio stream for calls flagged "repeat-caller risk"; summaries for others within 5 min acceptable (agreed with ops) |
| Cost | Split tasks: summary + disposition with a **small/fast model** (evals showed 95% disposition accuracy vs 96% for large) — critical; QA scoring moved to **batch inference** overnight (lower price) |
| Prompt size | Removed filler (greetings/hold music segments) using simple rules; transcript tokens −22% |
| QA consistency | Rubric rewritten with QA team into **observable behaviours** ("Agent used customer's name at least once", "Agent summarised resolution before closing"); each item scored with evidence quote + timestamp; temperature 0; 5 items per call per prompt in parallel groups; calibration against 300 human-scored calls; items with agreement < 80% removed from automated scoring and kept for humans |
| Trust | QA dashboard shows evidence quotes; agents can dispute a score → human review → dispute outcomes tracked as eval data |

After: cost per call within budget; summary accepted without edit 82%; ACW down from 90 s to 35 s; QA score test-retest consistency 97% item-level; human-AI agreement 88% on calibrated items.

### Lessons

1. **Look at the raw input format** (stereo audio!) before using fancy AI to recover information you already have.
2. **Decompose tasks** and use the cheapest model that meets each task's eval bar.
3. **Batch inference** for anything not needed in real time.
4. **Subjective rubrics produce inconsistent LLM judgements.** Rewrite into observable criteria with evidence.
5. Measure **consistency** (test-retest), not only accuracy, for judging tasks.

### What would you do?

**Q1.** The union representing agents objects to "AI surveillance" via 100% QA scoring. How do you handle it as the FDE?

<details>
<summary>Answer</summary>

This is a business/HR decision, but the FDE should support it with design options: use AI QA for coaching (agent sees own scores + evidence first), not for automated penalties; human review before any disciplinary use; transparent rubric; dispute mechanism; aggregate team-level reporting. Bring these options to the sponsor and HR; don't take sides, but make the trade-offs clear and document the decision.
</details>

**Q2.** How do you verify the small model is "good enough" for dispositions?

<details>
<summary>Answer</summary>

Labelled set of ~1,000 calls stratified by disposition (including rare codes), by language, by call length. Compare small vs large: overall accuracy, per-class recall for important rare codes (e.g., "port-out request", "complaint escalation"), and cost/latency. Choose small if overall within 1–2 points and critical classes meet thresholds; else route only uncertain/rare cases to the large model (cascade).
</details>

---

## Case 6 — Heavy equipment manufacturer: field service manuals assistant

### Context

*Vajra Industrial* makes compressors and turbines installed in 3,000 customer plants. 900 field technicians troubleshoot equipment using 40,000 pages of manuals: service procedures, wiring diagrams, torque tables, part lists, with multiple revisions per model. Technicians call senior engineers when stuck; first-time-fix rate is 71%.

Goal: a mobile assistant that answers technicians' questions ("torque for cylinder head bolts on VC-450 rev C", "error E-17 after restart") with page references and diagrams.

### Constraints

- Plants often have weak connectivity (basements, remote sites).
- Manuals are PDFs exported from a PLM system; many pages are diagrams/tables.
- **Safety-critical** values (torques, pressures, lockout/tagout procedures).
- Equipment serial number determines the applicable manual revision.

### Solution (as first built)

Bedrock Knowledge Base over all PDFs (default parsing, fixed-size chunks), Sonnet-class model, mobile web app.

### What went wrong

1. **Wrong revision values.** A technician got the torque value from revision B (85 Nm) while the unit (manufactured 2024) required revision D (95 Nm). He noticed only because the bolt "felt wrong" and called a senior engineer. Escalated as a **safety near-miss**.
2. Questions about diagrams ("Which terminal does the blue wire connect to on the control board?") got confident but wrong answers — text extraction lost the diagram.
3. Technicians in basements got timeouts; the app was useless where they needed it most.

### Investigation

- Retrieval inspection: for the torque question, top-5 chunks included torque tables from revisions B, C and D — nearly identical text. No revision metadata in the index. The model picked one.
- PLM export contained revision and "applicable serial range" in the PDF metadata and title page, but the ingestion didn't capture it.
- Diagrams: default text parsing produced only labels like "J4", "BLU", "GND" scattered in chunks.
- Connectivity: logs showed 35% of sessions with requests > 20 s or failed; correlated with specific plant locations.

### Root cause

- Missing **applicability metadata** (model + revision + serial range) and no filtering by the technician's actual equipment.
- Text-only parsing of a visual-heavy corpus.
- Ignored the physical environment of users.

### Fix

| Issue | Fix |
|-------|-----|
| Revision | Ingestion pipeline reads PLM metadata → each chunk tagged `model`, `revision`, `serial_from`, `serial_to`; the app asks for (or scans QR code of) the **equipment serial** first; retrieval filter limits to the applicable revision only |
| Safety values | For numeric safety-critical answers (torque, pressure, clearances): answer must quote the exact table row and show the **page image**; if the applicable revision has no match → "Not found in your unit's manual revision; contact engineering" (no fallback to other revisions) |
| Diagrams | Advanced parsing using a foundation model parser for pages with figures/tables (Bedrock KB parsing option), plus storing page images; answers show the page image so technicians look at the actual diagram |
| Connectivity | Offline pack per equipment model: top 200 FAQs + key procedures cached on device; queued questions sync when online; lighter responses (text first, images on tap) |
| Feedback | "Did this fix it?" button + senior engineer review queue for 👎 |

After 3 months: zero wrong-revision answers in 2,000 audited safety-value answers; first-time-fix rate 71% → 79%; calls to senior engineers −34%.

### Lessons

1. **Applicability metadata (version/revision/region/product) is the #1 RAG failure in enterprises.** Ask about versions in discovery.
2. **Filter by the user's context** (their equipment, their country, their policy) before retrieval.
3. For safety-critical numbers, **show the source verbatim** and refuse when uncertain.
4. Visual documents need visual parsing — and showing the page image is often better than describing it.
5. Design for the **physical world** your users are in.

### What would you do?

**Q1.** The quality head asks: "Can you guarantee it will never give a wrong torque value?" How do you answer?

<details>
<summary>Answer</summary>

Be honest: no system can guarantee zero errors, but we can make wrong-revision answers structurally impossible (filter by serial-applicable revision), require verbatim table rows with page images for safety values, refuse when not found, audit continuously (sample of safety answers reviewed weekly), and keep technicians' existing verification procedures (torque specs on the work order). Show audit numbers. Offer to restrict safety-value answers to "show the page" mode only if they prefer.
</details>

**Q2.** How would you build the eval set for this assistant?

<details>
<summary>Answer</summary>

Work with senior engineers: 300 questions across categories — safety values (with serial numbers spanning revision boundaries — the critical test), troubleshooting codes, procedures, diagram questions, and "not in manual" questions. Ground truth includes the exact page and revision. Metrics: revision-correctness (must be 100%), answer correctness, page citation accuracy, refusal correctness. Include questions in technicians' real phrasing (collect from call logs to senior engineers).
</details>

---

## Case 7 (bonus) — Logistics company: email triage that nobody used

### Context and outcome (short)

A logistics company asked for an AI to classify and draft replies to 15,000 customer emails/day. The FDE built a strong system (93% classification accuracy, good drafts) in 5 weeks. **Usage after launch: 9%.**

**Why:** The support team's KPI was "emails closed per hour". Reviewing an AI draft in a separate pane took longer than their own copy-paste macros for the top 10 email types (which were 70% of volume). Nobody had measured how agents actually worked.

**Fix:** For the top 10 types, the AI selected the right macro and filled variables (AWB number, delivery date from the tracking API) — one-click send. Free-form drafts only for the remaining 30%. Usage rose to 71%; handle time −38%.

**Lesson:** The best AI output is the one that fits the user's fastest existing path. **Measure the workflow, not just the model.**

---

## Summary: patterns across cases

| Pattern | Cases |
|---------|-------|
| Policy/math/critical facts in code, LLM for perception & language | 1, 2, 3 |
| Use authoritative structured sources before unstructured | 3, 5 |
| Applicability/version metadata + user-context filtering | 4, 6 |
| Inspect raw inputs (OCR output, audio format, tables) | 2, 5, 6 |
| Workflow integration determines adoption | 3, 7 |
| Eval set must mirror real traffic and risk | 1, 4, 6 |
| Cost/latency: smallest model, batch, cache, keep out of hot path | 4, 5 |
| Retry/quota planning for known peaks | 2 |
| Logs are sensitive data stores | 1 |

---

## Exercises (synthesis)

**Exercise 1.** Write 10 "field notes" (one sentence each) from this module that you'd want to remember in your first FDE engagement.

<details>
<summary>Sample answer</summary>

1. Ask for the written policy behind every "rule" the AI must follow. 2. Never let the LLM sum numbers that matter. 3. Check if structured data already has the fact. 4. Ask "which version applies to this user?" for every document set. 5. Inspect raw OCR/ASR output before tuning prompts. 6. Shadow users for a shift. 7. One retry owner, with jitter. 8. Treat invocation logs as sensitive data. 9. Segment A/B results by query type. 10. Measure consistency for any LLM judging task.
</details>

**Exercise 2.** Pick one case and write a one-page "pre-mortem": before the project starts, list 8 ways it could fail and the mitigation for each.

<details>
<summary>Sample answer (Case 6)</summary>

1) Wrong revision → serial-based filtering. 2) Diagrams lost → visual parsing + page images. 3) No connectivity → offline packs. 4) Technicians don't trust it → show sources, senior engineer champions. 5) Manuals outdated in PLM → freshness sync + alarms. 6) Safety incident liability → legal review, "verify against work order" UX. 7) Cost of image-heavy parsing → parse once, cache. 8) Eval set unrealistic → collect real questions from support call logs.
</details>

---

## Interview questions

**Q1. Tell me about a time a GenAI system you built gave wrong answers in production. What did you do?**

<details>
<summary>Model answer</summary>

Use a structure like Case 6 (if you have your own, use it — this module helps you recognise patterns): "Situation: assistant gave a torque value from the wrong manual revision — a safety near-miss. Task: fix it and restore trust fast. Action: pulled the retrieved chunks, found revisions weren't in metadata; added PLM-based applicability metadata, required equipment serial input, filtered retrieval, required verbatim page images for safety values, and built a revision-boundary eval set. Result: zero wrong-revision answers in 2,000 audited cases; first-time-fix improved from 71% to 79%."
</details>

**Q2. How do you decide what logic goes into the LLM vs into code?**

<details>
<summary>Model answer</summary>

"If the logic is precise, written down, numerical, or has compliance consequences — policy rules, arithmetic, permissions, limits — it goes into code, where it's deterministic and testable. LLMs handle perception and language: reading messy documents, extracting fields, classifying fuzzy inputs, drafting explanations. A common pattern is LLM extracts → code decides → LLM explains."
</details>

**Q3. Your offline evals improved but the A/B test lost. What happened and what do you do?**

<details>
<summary>Model answer</summary>

"Usually the eval set doesn't represent real traffic or the metric doesn't reflect user value. I'd segment the A/B by query or user type to find where we lost, re-sample the eval set from real logs weighted by traffic and value, and fix the losing segment — often by combining the new approach with the old one, like hybrid search — then re-test."
</details>

---

## Further reading

- Amazon Textract AnalyzeID and tables: https://docs.aws.amazon.com/textract/latest/dg/how-it-works.html
- Amazon Transcribe channel identification: https://docs.aws.amazon.com/transcribe/latest/dg/channel-id.html
- OpenSearch hybrid search: https://docs.aws.amazon.com/opensearch-service/latest/developerguide/hybrid-search.html
- Bedrock KB parsing options: https://docs.aws.amazon.com/bedrock/latest/userguide/kb-advanced-parsing.html
- Bedrock batch inference: https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html
- HL7 FHIR overview: https://www.hl7.org/fhir/overview.html
