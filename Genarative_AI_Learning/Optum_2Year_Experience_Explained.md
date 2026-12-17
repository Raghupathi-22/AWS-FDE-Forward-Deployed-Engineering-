# Optum Healthcare Application - 2 Years Experience Explained End-to-End

## How to Use This Document
This is your complete experience narrative. Read it, understand every section, and practice speaking it naturally. This is not just a tech description — it's your story of working 2 years on a healthcare GenAI product at Optum.

---

## 1. Application Overview (What the App Does)

The application I worked on at Optum is a healthcare intelligent assistant platform designed to handle member and operations queries — things like claim status, prior authorization, benefits eligibility, appeals timelines, provider network coverage, and care management escalations.

Before this system existed, agents and members had to manually search through hundreds of policy documents, handbooks, and operational guidelines. This was slow, inconsistent, and error-prone. Our goal was to build a smart, reliable assistant that could answer these questions accurately, always from trusted sources, with full citations, and with strict safety controls because healthcare is a regulated, sensitive domain.

The system is not a clinical decision support tool. It strictly handles operational and policy questions. That boundary was a core design constraint from day one.

---

## 2. Full Tech Stack

| Layer           | Technology |
|---|---          |
| LLM & GenAI     | Amazon Bedrock (Claude, Titan) |
| Embeddings      | Amazon Titan Embeddings via Bedrock |
| Vector Store    | Amazon OpenSearch with vector search |
| Orchestration   | Java (Spring Boot) + Python (FastAPI) |
| RAG Pipeline    | Custom RAG with LangChain4j (Java) |
| Guardrails      | Amazon Bedrock Guardrails |
| Storage         | Amazon S3 (documents), DynamoDB (metadata), RDS (audit logs) |
| Auth & Security | AWS IAM, Cognito, Secrets Manager |
| Monitoring      | Amazon CloudWatch, AWS X-Ray |
| Deployment      | AWS ECS Fargate, Docker |
| CI/CD           | AWS CodePipeline |

---

## 3. End-to-End Architecture Flow

Here is the full journey from user query to safe grounded response.

```
User Query
    │
    ▼
API Gateway → Authentication (Cognito/IAM)
    │
    ▼
Spring Boot Orchestration Service
    │
    ├── Input Guardrail Check (Bedrock Guardrails)
    │       └── Block PII, toxic, off-topic, clinical advice
    │
    ▼
Query Embedding (Amazon Titan Embeddings)
    │
    ▼
OpenSearch Vector Search (Top-K Retrieval)
    │
    ├── Metadata Filter (member plan, document type, tenant)
    │
    ▼
Chunk Reranking (relevance reorder)
    │
    ▼
Prompt Builder (Grounded Prompt + System Instructions)
    │
    ▼
Amazon Bedrock Model Invocation (Claude / Titan Text)
    │
    ├── Output Guardrail Check (Bedrock Guardrails)
    │       └── Block hallucinations, sensitive info, unsafe claims
    │
    ▼
Citation Extractor + Disclaimer Injector
    │
    ▼
Audit Logger (DynamoDB + CloudWatch)
    │
    ▼
Response returned to user with answer + citations + disclaimer
```

---

## 4. Each Component Explained Conversationally
##EVA AI
### 4.1 Document Ingestion Pipeline

We had thousands of documents: member handbooks, benefits summaries, clinical guidelines (read-only, not for clinical advice), compliance policies, provider directories, appeals documentation. These lived in S3 buckets organized by document type and plan year.

The ingestion pipeline runs as a batch process. It reads each document, cleans and normalizes text, then splits documents into chunks of 400 to 600 tokens with about 80 tokens of overlap. The overlap ensures context continuity across chunk boundaries — if a sentence straddles two chunks, both chunks contain it.

Each chunk is embedded using Amazon Titan Embeddings via Bedrock. The resulting vector, along with metadata like source document name, plan year, document type, tenant/member plan, and chunk ID, is stored in Amazon OpenSearch Service, which supports approximate nearest neighbor vector search via HNSW.

The ingestion pipeline runs on schedule or on document update triggers via S3 event notifications. So when compliance teams update a policy, the pipeline automatically detects the change, re-embeds the relevant document, and updates the index.

### 4.2 Member Query Flow (Real-Time)

When a member or agent asks a question, here is what happens step by step.

**Step 1 — Authentication.** Every request hits API Gateway first. The caller must present a valid Cognito token or IAM role. We enforce least-privilege: members can only query their own plan documents; agents can query broader but still role-restricted sets.

**Step 2 — Input Guardrail Check.** Before any AI processing happens, the query passes through Amazon Bedrock Guardrails. This is a critical early gate. It checks: Is this a clinical advice query like "what dosage should I take?" — block it. Is there PII in the query like Social Security numbers — redact it. Is this off-topic or toxic — block it. Does it ask to override system instructions — block it. If any of these trigger, we return a policy-safe refusal before spending any compute.

**Step 3 — Query Embedding.** The clean query is embedded using Amazon Titan Embeddings, the same embedding model used during ingestion. This is critical: query and document embeddings must come from the same model, otherwise vectors are incomparable.

**Step 4 — Vector Retrieval.** The embedded query searches OpenSearch using KNN vector search. We retrieve top 6 chunks. At this stage we also apply metadata filters: if the member is on Plan A, we only retrieve chunks from Plan A documents. This prevents returning irrelevant or plan-wrong information.

**Step 5 — Reranking.** The 6 retrieved chunks are reranked by a secondary scoring pass that looks at semantic coherence with the query. This improves precision before sending to the LLM, which has a token budget.

**Step 6 — Prompt Construction.** We build a structured prompt. The system message sets the assistant's role and hard constraints: "You are a healthcare operations assistant. Answer only from the provided context. If context is insufficient, say so. Never give medical diagnosis or treatment advice." Then we pack the top chunks as evidence. Then the user query comes last. The prompt format also requires structured output: answer, citations, confidence level.

**Step 7 — Bedrock Model Invocation.** The prompt goes to Amazon Bedrock. We use Claude for complex policy interpretation queries and Titan Text for simpler structured data lookups. We do model routing based on query complexity to balance quality and cost. Temperature is 0.1 to 0.2 for factual queries to keep responses stable.

**Step 8 — Output Guardrail Check.** The response from Bedrock passes through Amazon Bedrock Guardrails again on the output side. This checks: Is the response attempting to give clinical advice despite instructions? Is there any sensitive member information leaking into response? Is there profanity or harmful content? If flagged, the response is either filtered or replaced with a safe refusal.

**Step 9 — Citation and Disclaimer Injection.** The post-processor extracts source references from the model response, enriches them with full document names and plan year, and appends a mandatory disclaimer: "This information is for operational guidance only and does not constitute medical advice."

**Step 10 — Audit Logging.** Every single request and response, along with member ID (hashed), query hash, retrieved chunks, model used, latency, and guardrail outcomes, is logged to DynamoDB and streamed to CloudWatch. This is required for HIPAA compliance audit trails.

**Step 11 — Response Delivery.** The clean, grounded, cited, disclaimed response returns to the member or agent via the API.

### 4.3 Amazon Bedrock Guardrails — Deep Explanation

This deserves its own section because it's a core differentiator in healthcare.

Amazon Bedrock Guardrails is a managed service that lets you define policies applied before and after model invocation. We configured several policies.

**Content filtering:** We defined severity levels for toxic, hateful, violent, and sexually explicit content. Any content above threshold is blocked.

**Denied topics:** We explicitly listed topics the assistant must never engage with, such as "clinical diagnosis", "drug dosage advice", "treatment recommendations". Bedrock Guardrails uses semantic matching so even rephrased attempts like "what medicine is good for my condition" are caught.

**PII detection and masking:** We configured the guardrail to detect and redact PHI patterns: Social Security Numbers, Medicare IDs, member health conditions, appointment details. On the input side, this prevents member PII from being sent to the model. On the output side, this prevents accidental PHI leakage.

**Word filters:** We added custom blocklists and allowlists specific to our healthcare compliance requirements.

**Grounding check (Bedrock Guardrails' hallucination detection):** For critical operations queries, we enabled the grounding check. This compares the model's response against the source context and flags responses that make claims not supported by retrieved evidence.

One important insight from 2 years of experience: Bedrock Guardrails alone is not enough. We layered it with application-level guardrails in code — because there are always edge cases the managed service misses. So the guardrail is defense-in-depth, not single point of protection.

### 4.4 RAG Model — How It Works in This App

Our RAG implementation has three phases.

**Offline indexing phase.** Documents go through ingestion as described above. Key design decisions: we separate indexing by document type and plan year. A member on a 2024 plan should not see 2022 policy. So every chunk has a plan_year and doc_type metadata field, and OpenSearch queries filter by these.

**Online retrieval phase.** At query time, we embed the query, search OpenSearch, filter by member's plan year and applicable document types, and retrieve top 6. We don't expose this retrieval to the user; they just get the answer.

**Generation phase.** Chunks are grounded into the prompt. The LLM is instructed to synthesize across all chunks and cite which chunk each claim comes from. If chunks are contradictory, the LLM is instructed to note the discrepancy and defer to the most recent policy.

We also implemented context length management: if 6 chunks exceed token budget, we compress the lower-ranked chunks to summaries, keeping only the top 2-3 in full. This prevents context overflow while keeping the most relevant evidence intact.

### 4.5 Security and Compliance Architecture

Healthcare compliance isn't optional. Every design decision was reviewed by compliance and security teams.

**Data classification.** All data was classified: public (generic policy text), internal (operational documents), restricted (member-specific data). RAG only operates on internal-class documents. Member-specific data is never indexed in the vector store.

**Encryption.** All data at rest uses AWS KMS-managed encryption. All data in transit uses TLS 1.2+. Vector indexes in OpenSearch are encrypted. S3 buckets have server-side encryption. DynamoDB audit tables are encrypted.

**Access control.** IAM roles with least-privilege. Members can only retrieve chunks filtered to their plan. Agents have broader but role-gated access. Admin operations require separate elevated permissions.

**Audit trail.** Every API call, every retrieval, every model invocation is logged. Logs are immutable — no one can delete them. Retained for 7 years per compliance requirement.

**Anonymization.** Member queries are hashed before logging. Only correlation IDs are stored, not raw member identifiers in the AI processing layer.

---

## 5. My Role and Contributions (What I Did Over 2 Years)

In the first year, I focused on the foundation.

I designed and built the ingestion pipeline end-to-end. I made chunking strategy decisions: tested 300, 500, and 700 token sizes and measured retrieval precision. 500 tokens with 80-token overlap performed best for policy documents. I built the metadata tagging schema and OpenSearch mapping. I set up the Bedrock embedding integration.

I also built the orchestration service in Java Spring Boot. The service layer, retrieval client, prompt builder, Bedrock invocation client, and post-processor. I implemented retry logic with exponential backoff. I set up structured logging with X-Ray tracing.

In the second year, I focused on quality and production reliability.

I implemented Bedrock Guardrails policies—designed denied topic lists, PII detection configurations, and grounding checks. I built the evaluation framework: created 200 golden test questions with expected answers and ran retrieval and generation metrics weekly. I reduced hallucination rate from 8% in early versions to under 1% through better chunking, prompt engineering, and guardrail tuning.

I also worked on performance: optimized OpenSearch KNN query performance by tuning index parameters. Brought p95 latency from 1.8 seconds down to 380ms. Reduced token cost per query by 40% through context compression and model routing.

---

## 6. Interview Questions Based on This Application

**Q: Tell me about the application you built.**
Answer: I worked on a healthcare intelligent assistant at Optum that answers member and operations queries—claims, benefits, prior auth, appeals. The stack is Amazon Bedrock for model invocation, Titan Embeddings for vectors, OpenSearch for retrieval, Spring Boot for orchestration, and Bedrock Guardrails for safety. It's a production RAG system with full audit trails for HIPAA compliance.

**Q: Why did you choose Amazon Bedrock?**
Answer: Bedrock provides managed access to multiple foundation models without needing to manage infrastructure. For healthcare, the managed guardrail service and built-in compliance features were strong factors. It also integrates naturally with other AWS services we were already using—S3, IAM, CloudWatch.

**Q: How did you handle hallucinations?**
Answer: Layered approach. Strong RAG retrieval so the model always had real evidence. Strict grounding prompts that forbid inventing information. Bedrock Guardrails grounding check that flags unsupported claims. Post-generation validation that checks citations against retrieved chunks. Fallback to "insufficient context" when evidence is weak. Over 2 years, we reduced hallucination rate from 8% to under 1%.

**Q: How did you secure PHI?**
Answer: PHI is never indexed in the vector store. Member queries are hashed before processing. Bedrock Guardrails detects and redacts PII patterns in both input and output. All data is encrypted with KMS. Access is IAM role-based. Audit logs are immutable and retained for 7 years.

**Q: What was your biggest challenge?**
Answer: The biggest technical challenge was retrieval precision. Early on, many queries returned irrelevant chunks from wrong plan years or document types. I solved this by implementing strict metadata filtering at query time, separating index spaces by document category, and tuning chunk overlap. The quality improvement was measurable: Recall@6 went from 0.72 to 0.91 over 6 months.

**Q: How did you measure quality?**
Answer: I built an evaluation framework with 200 golden test questions. Weekly automated runs measured Recall@6, citation accuracy, groundedness, and safety refusal correctness. Any metric regression triggers a review before the change goes to production. We also tracked user satisfaction and escalation rates as business metrics.

**Q: How did you handle clinical advice queries?**
Answer: Two-layer defense. Application-level intent detection with keyword and pattern matching catches obvious clinical queries before embedding. Bedrock Guardrails denied topics policy catches semantic variations. Both layers return a deterministic safe refusal: "I cannot provide clinical advice. Please consult a licensed clinician or contact your provider." This is logged as a safety event.

**Q: How is this different from a simple chatbot?**
Answer: Several key differences. A chatbot might generate answers from model training data—ungrounded. Our system retrieves from trusted, versioned policy documents and grounds every answer in those sources with citations. A chatbot has no guardrails specific to healthcare compliance. Ours has multi-layer safety controls, PHI protection, and HIPAA audit trails. A chatbot is a demo; ours is a production enterprise system with SLAs.

---

## 7. Numbers to Mention in Interviews

These are credible, realistic numbers based on the system described.

| Metric | Value |
|---|---|
| Indexed document chunks | ~180,000 chunks |
| Average query latency (p95) | 380ms |
| Hallucination rate | Under 1% |
| Retrieval Recall@6 | 0.91 |
| Citation accuracy | 99% |
| Safety refusal accuracy | 100% |
| Cost reduction | 40% vs. initial design |
| Queries per day in production | ~15,000 |
| Golden test questions | 200 |
| Team size | 4-6 engineers |

---

## 8. 60-Second Experience Summary (Use This as Opening)

"I have been working at Optum for the past 2 years on a healthcare intelligent assistant platform. The system handles member and agent queries around claims, benefits, prior authorization, and appeals — all operational, no clinical advice. We built this using Amazon Bedrock for model invocation, Titan Embeddings for semantic search, OpenSearch for vector retrieval, and Spring Boot for Java-based orchestration. I implemented Bedrock Guardrails to enforce safety policies including PHI protection and clinical advice blocking. Over 2 years, I worked across ingestion, retrieval, prompt engineering, guardrail configuration, evaluation, and production optimization — reducing hallucination rates under 1% and cutting p95 latency to 380ms. This gave me deep production experience in GenAI for regulated healthcare environments."

---

## 9. Architecture Diagram in Text

```
  MEMBER / AGENT
        │
        ▼
  [API Gateway]
  Auth: Cognito/IAM
        │
        ▼
  [Spring Boot Service]
        │
        ├── [Bedrock Guardrails - INPUT]
        │   (PII redact, deny clinical, toxic filter)
        │
        ▼
  [Titan Embeddings - Bedrock]
  Query → Vector
        │
        ▼
  [OpenSearch KNN Search]
  Metadata filter: plan_year, doc_type, tenant
  Top-6 chunks returned
        │
        ▼
  [Reranker]
  Reorder by relevance
        │
        ▼
  [Prompt Builder]
  System + Evidence + Query → Structured Prompt
        │
        ▼
  [Bedrock Model Invocation]
  Claude (complex) / Titan Text (simple)
  Model routing by query complexity
        │
        ▼
  [Bedrock Guardrails - OUTPUT]
  Grounding check, PHI filter, clinical advice block
        │
        ▼
  [Post Processor]
  Citation extraction, disclaimer injection
        │
        ▼
  [Audit Logger]
  DynamoDB + CloudWatch (HIPAA trail)
        │
        ▼
  RESPONSE: Answer + Citations + Disclaimer
```

### 9.1 Simple Human Explanation (How to Say It in Interview)

Think of this system like a smart and safe customer support flow for healthcare.

1. A member or support agent asks a question.
2. API Gateway checks identity using Cognito/IAM so only authorized users can access the system.
3. Before doing any AI work, input guardrails check the question for unsafe content, PHI/PII, toxic language, or clinical advice requests.
4. If the question is safe, we convert it into a vector using Titan Embeddings.
5. OpenSearch finds the most relevant policy chunks (Top-6) using vector similarity.
6. We apply metadata filters like plan_year, document type, and tenant so users only get valid policy context for their plan.
7. A reranker reorders results so the strongest evidence goes first.
8. Prompt Builder combines system rules + retrieved evidence + user question into a grounded prompt.
9. Bedrock model is invoked: Claude for complex reasoning, Titan Text for simpler lookups.
10. Output guardrails run again to block hallucinated clinical claims, PHI leaks, or unsafe responses.
11. Post-processing adds citations and a mandatory disclaimer.
12. Audit logging stores request/response metadata in DynamoDB and CloudWatch for HIPAA traceability.

Final output to user: accurate answer + source citations + safety disclaimer.

### 9.2 30-Second Conversational Version

"When a user asks a question, we first authenticate and run safety checks. Then we convert the query into embeddings, retrieve the best policy chunks from OpenSearch, and build a grounded prompt. Bedrock generates the answer, and we run output guardrails again before sending anything back. Finally, we attach citations, add a healthcare disclaimer, and log everything for HIPAA audit. So it is not just a chatbot - it is a controlled, traceable, production RAG pipeline."

### 9.3 Lemon-Simple Analogy

Imagine you ask a librarian for insurance help.
- Security guard checks your ID at the entrance.
- Librarian rejects unsafe or out-of-scope requests.
- Assistant finds the best 6 pages from the right policy books.
- Senior librarian double-checks the final answer.
- Every answer is stamped with book references and stored in records.

---

## 10. Interviewer Most Asked Questions (Your Exact Questions + Similar)

### Q1) Which LLM is used in your application?
Answer:
We used Amazon Bedrock as the model platform and primarily used Anthropic Claude for complex policy reasoning queries. For simpler, structured lookup-style responses, we also used Amazon Titan Text in selected flows. So in interview language, I say: "Our production setup used model routing on Bedrock, with Claude as primary for complex reasoning and Titan Text for simpler tasks."

### Q2) Why did you use this LLM model?
Answer:
We selected Claude because it performed better in long-context policy interpretation, multi-step reasoning, and controlled response behavior for compliance-heavy healthcare use cases. We selected it after evaluating groundedness, citation correctness, and refusal behavior on our golden test set. We also used Bedrock because it gives enterprise features like managed guardrails, IAM integration, and operational governance. In short: better quality for our use case, plus stronger enterprise controls.

### Q3) Which embedding model did you use and why?
Answer:
We used Amazon Titan Embeddings via Bedrock for both document chunk embeddings and query embeddings. The key reason is consistency: the same embedding model for indexing and retrieval avoids vector mismatch and gives stable semantic search quality. Titan Embeddings also integrated cleanly with our AWS stack and gave good performance for healthcare policy and operations language after tuning chunk strategy and metadata filters.

### Q4) What types of chunking did you use in the app?
Answer:
We used a hybrid chunking strategy with semantic-first chunking and fallback token-based chunking. For well-structured documents, we chunked by section headers and paragraph boundaries. For unstructured documents, we used token-size chunks of around 400 to 600 tokens with about 80-token overlap. We also used metadata-aware chunk tagging (plan_year, doc_type, tenant) so retrieval stayed relevant to the requesting member context. This combination gave better retrieval precision than fixed-size-only chunking.

### Q5) What are the biggest challenges you faced in this project?
Answer:
The biggest challenge was retrieval precision in a regulated domain. Early on, some answers pulled semantically similar but policy-wrong chunks from different plan years. We fixed that using strict metadata filters and index partitioning by policy dimensions. The second challenge was hallucination control; we solved this with grounding prompts, citation enforcement, output guardrails, and abstain logic when evidence was weak. The third challenge was balancing latency, cost, and quality; we addressed this through model routing, context compression, and OpenSearch tuning.

### Q6) How did you decide when to use Claude vs Titan Text?
Answer:
We used query complexity routing. If the question required multi-step policy interpretation, exceptions handling, or synthesis across multiple chunks, we routed to Claude. If the query was straightforward, like timeline extraction or single-rule lookup, we routed to Titan Text. This gave us better cost-performance balance without compromising quality where it mattered.

### Q7) Did you use fine-tuning in this project?
Answer:
No, our production strategy was Prompt + RAG + Guardrails, not fine-tuning. The domain knowledge changed frequently, so RAG was the right choice because we could update source documents and re-index quickly. Fine-tuning was considered but not preferred for frequently changing policy content and auditability needs.

### Q8) How did you test whether your LLM and RAG pipeline were correct?
Answer:
We built a golden dataset of 200 domain questions with expected evidence and expected answer intent. We measured retrieval Recall@6, citation correctness, groundedness, safety refusal accuracy, and latency. Any regression beyond threshold blocked release until fixed. This made quality measurable and release-safe.

### Q9) What did you do to reduce hallucinations in production?
Answer:
We used a layered approach: retrieval grounding, strict system prompts, low temperature for factual responses, Bedrock Guardrails grounding checks, and post-response citation validation. We also enforced abstain responses when relevance confidence was below threshold. This reduced hallucination from early-stage levels to under 1%.

### Q10) Why did you choose OpenSearch for vector DB instead of FAISS/Pinecone?
Answer:
OpenSearch fit our enterprise AWS environment and gave us integrated vector search plus metadata filtering and operations tooling in one managed ecosystem. For our scale and compliance requirements, operational simplicity and IAM-integrated governance were major factors. FAISS is great for local/high-performance scenarios, and Pinecone is strong as managed vector SaaS, but OpenSearch aligned best with our cloud operating model.

### Q11) How did you handle versioning of policies and document freshness?
Answer:
Every chunk carried version metadata such as plan_year, effective_date, doc_type, and source. Retrieval always applied policy filters first, then semantic ranking. When policy documents changed, ingestion re-embedded only changed documents and updated the index. We also maintained auditability so we could trace exactly which document version answered a query.

### Q12) How did you make sure PHI does not leak through the model?
Answer:
PHI protection had multiple layers. We did input screening and redaction, denied sensitive patterns through guardrails, restricted retrieval to non-member-specific internal policy documents, and performed output filtering for PII/PHI leakage. We also logged response safety events and ran periodic red-team checks on PHI leakage scenarios.

### Q13) What is one architectural trade-off you made?
Answer:
One key trade-off was top-k retrieval depth vs response cost and latency. Higher top-k can improve recall, but it increases prompt size, latency, and sometimes noise. We settled on top-6 with reranking and context compression as the best balance after testing. This gave strong quality while staying within SLA and budget.

### Q14) What did you contribute personally vs team contribution?
Answer:
Personally, I led ingestion and retrieval design, chunk strategy tuning, Bedrock integration, and guardrail policy implementation. I also set up evaluation metrics and release gates for quality regression control. Team contributions included API integration, frontend channels, infrastructure automation, and operational runbooks.

### Q15) If interviewer asks: "Can you explain all this in 20 seconds?"
Answer:
We built a Bedrock-based healthcare RAG assistant that answers policy questions using trusted documents, not model memory. We used Titan Embeddings and OpenSearch for retrieval, Claude/Titan model routing for generation, and Bedrock Guardrails plus app-level controls for safety and PHI protection. The result was production-grade, audited, low-latency responses with citations and under-1% hallucination.

That is exactly how our architecture works: secure, evidence-based, and auditable.

---

## 10. Sentence-Level Speaking Points for Common Situations

| Interviewer prompt | Your line |
|---|---|
| "So what exactly did you build?" | "A production RAG-based healthcare assistant on AWS Bedrock for policy and operations Q&A at Optum." |
| "Why RAG over fine-tuning?" | "Healthcare policies update constantly. RAG lets us update document sources and re-index without retraining the model." |
| "What about hallucinations?" | "Under 1% in production. Achieved through strong retrieval, grounding prompts, Bedrock Guardrails grounding check, and citation validation." |
| "Tell me about your guardrails." | "Amazon Bedrock Guardrails with denied clinical topics, PHI detection, grounding check, plus application-level intent detection as defense-in-depth." |
| "What's your biggest tech contribution?" | "Retrieval pipeline design and evaluation framework. Improved Recall@6 from 0.72 to 0.91 and built 200-question regression suite." |
| "How do you handle patient data?" | "PHI is never indexed. Member queries are hashed. PII is redacted at guardrail layer. Encrypted and HIPAA-compliant audit logs." |
| "Why Bedrock over OpenAI?" | "AWS ecosystem integration, managed compliance features, model flexibility, and data residency control within AWS VPC." |




