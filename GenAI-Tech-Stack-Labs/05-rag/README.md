# 05 — RAG (Retrieval-Augmented Generation)
Answer questions from **your own documents** by retrieving the right chunks and giving them to the LLM, with citations and safe refusals.

## What is it?
RAG = **R**etrieve relevant pieces of your documents, **A**ugment the prompt with them, then let the LLM **G**enerate an answer *only from that context*.

**Analogy:** an open-book exam. The student (LLM) is smart but has not read *your* company policies. RAG is the helper who quickly finds the right pages and puts them on the desk before the student writes the answer — and the student must write "page 12" next to each fact.

## Why use it? / What problem does it solve?
- LLMs do not know your private, recent data (policies updated last week, your product catalogue).
- LLMs **hallucinate** when they do not know; RAG grounds answers in real text and lets you **cite sources**.
- Cheaper and faster to update than fine-tuning: change a document, re-index, done.
- Access control: you decide which documents a user may retrieve.

## When to use / when NOT to use
| Use RAG when... | Do NOT use RAG (or not only RAG) when... |
|---|---|
| Answers live in documents (policies, manuals, contracts, tickets) | The task is about style/format/behaviour — consider prompting or fine-tuning |
| Data changes often | The answer needs calculations over tables — use SQL/tools (text-to-SQL, agents) |
| You need citations and auditability | All your content fits easily in the prompt (a few pages) — just include it |
| Different users may see different documents | You need real-time data (order status) — use tool calling / APIs |

## Key concepts
| Concept | Meaning | AWS mapping |
|---|---|---|
| Ingestion | Load → chunk → embed → store (offline, repeatable) | **Bedrock Knowledge Bases** data source sync (S3, SharePoint, Confluence, Salesforce, web crawler) |
| Retrieval | Find top-k chunks for the question | KB `Retrieve` API; OpenSearch Serverless / Aurora pgvector / S3 Vectors |
| Hybrid search | BM25 keywords + vectors, merged (e.g. RRF) | KB `overrideSearchType: HYBRID`; OpenSearch hybrid query |
| Reranking | Re-score the short list with a stronger model | **Amazon Rerank 1.0**, **Cohere Rerank 3.5** via `bedrock-agent-runtime.rerank` / KB reranking |
| Grounded generation | Prompt with `<context>` + rules + citations | `RetrieveAndGenerate` API, or Converse API with your own prompt |
| Refusal / score threshold | Say "I don't know" when context is weak | Your code + **Bedrock Guardrails contextual grounding check** |
| Query rewriting / multi-query | Fix vague or follow-up questions before retrieval | KB query decomposition (`orchestrationConfiguration`) |
| Evaluation | Measure retrieval + answer quality | **Bedrock Evaluations** (RAG evaluation jobs), RAGAS — see `10-evals` |

## How it works
```
 INGESTION (once / on change)
 data\*.md, *.txt --> chunk_text --> embed --> vector store (+ metadata: source, chunk)

 QUERY (every question)
 user question
     |  (04) rewrite with chat history / generate multiple queries
     v
 retrieve: BM25 + vector (03) --> RRF merge --> rerank --> top-k >= threshold (02)
     |                                                        |
     |                                        nothing good? --+--> "I don't know"
     v
 prompt = system rules + <context>[S1]..[S3]</context> + <question>
     v
 LLM --> answer with [S1] citations --> validate citations --> show sources to user
```

## Files in this lab
| Script | What it teaches |
|---|---|
| `01_basic_rag.py` | The full pipeline: load → chunk → embed → retrieve → `<context>/<question>` prompt → answer with `[S#]` citations |
| `02_rag_with_citations_and_refusal.py` | Retrieval gate (score threshold), "I don't know" rule, citation validation, structured JSON result |
| `03_hybrid_search_and_rerank.py` | Pure-Python **BM25**, vector search, **Reciprocal Rank Fusion**, a simple reranker, dry-run Bedrock `rerank` payload |
| `04_query_rewriting_multi_query.py` | Rewrite follow-ups using chat history; multi-query retrieval + de-duplication |
| `05_bedrock_knowledge_bases.py` | `retrieve` and `retrieve_and_generate` with boto3; DRY-RUN prints payloads when no creds / no `BEDROCK_KB_ID` |
| `06_rag_pipeline_class.py` | Production-style `RAGPipeline` class: config, idempotent ingest, filters, metrics, evaluation-ready records |
| `data\` | 5 company docs: leave, refund, IT security, travel, insurance claims |

## How to run
From the repo root (`GenAI-Tech-Stack-Labs`):
```powershell
python 05-rag\01_basic_rag.py
python 05-rag\02_rag_with_citations_and_refusal.py
python 05-rag\03_hybrid_search_and_rerank.py
python 05-rag\04_query_rewriting_multi_query.py
python 05-rag\05_bedrock_knowledge_bases.py
python 05-rag\06_rag_pipeline_class.py
```
Switch to real Bedrock models (Nova/Claude + Titan embeddings):
```powershell
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
python 05-rag\01_basic_rag.py
```
Run lab 05 against a real Knowledge Base (create one in the console from `05-rag\data` uploaded to S3, then Sync):
```powershell
$env:AWS_PROFILE="<profile>"; $env:BEDROCK_KB_ID="<kb id>"
# optional: $env:BEDROCK_KB_SEARCH_TYPE="HYBRID"; $env:BEDROCK_KB_MODEL_ARN="<model or inference profile ARN>"
python 05-rag\05_bedrock_knowledge_bases.py
```
Note: score thresholds (`0.25`) are tuned for the offline mock embedder — re-tune them for Titan/OpenAI embeddings.

## Sample output
Real output in mock mode (trimmed):
```text
======================================================================
05-rag / 01 - Basic RAG   [backend: mock]
======================================================================
[Step 1-2] Loaded 5 documents -> 21 chunks
QUESTION: How many sick leave days do employees get?
[Step 4] Retrieved chunks:
   S1 score=0.53  leave_policy.md#1  'days to the next calendar year. Any balance above 10 days la...'
   S2 score=0.43  leave_policy.md#0  '# Leave Policy Owner: Human Resources. Last updated: January...'
   S3 score=0.33  leave_policy.md#2  'paid sick leave per year. Sick leave cannot be carried forwa...'
[Step 5] ANSWER: Employees receive 12 days of paid sick leave per year. [S1] A medical certificate from a registered physician is required for sick leave longer than 2 consecutive days. [S3]
QUESTION: How long do refunds to UPI take?
[Step 5] ANSWER: Refunds to credit or debit cards take 5 to 7 business days. [S1] Refunds to UPI and wallets take 1 to 3 business days. [S1]

05-rag / 02 - Citations and refusal   [backend: mock]
Question                                            Result    Citations
Can I carry forward unused sick leave?              ANSWERED          2
Who approves refunds above 1 lakh INR?              ANSWERED          1
What is the dress code for client meetings?         REFUSED           0
What is the CEO's salary?                           REFUSED           0
Are personal laptops allowed for client demos?      REFUSED           0
How many days of paternity leave do fathers get?    ANSWERED          1

05-rag / 03 - Hybrid search and rerank   [backend: mock]
QUERY: How long until my money comes back to my wallet?
  BM25   top-3: refund_policy.md#1(8.8), it_security_policy.md#0(2.8), refund_policy.md#2(0.9)
  Vector top-3: refund_policy.md#2(0.33), refund_policy.md#1(0.29), refund_policy.md#3(0.22)
  RRF    top-3: refund_policy.md#1(0.0325), refund_policy.md#2(0.0323), refund_policy.md#3(0.0315)
  Rerank top-3: refund_policy.md#2(0.28), refund_policy.md#3(0.21), refund_policy.md#1(0.17)
  Best chunk refund_policy.md#2: '...Refunds to UPI and wallets take 1 to 3 business days.'

05-rag / 04 - Query rewriting and multi-query   [backend: mock]
  Follow-up : Can I carry them forward?
  Rewritten : Can I carry them forward? (topic: many sick leave days get)   [fallback rule]
  Top-1 BEFORE: leave_policy.md (score 0.15) 'Employees can carry forward a maximum of 10 unused annual leave days to the'
  Top-1 AFTER : leave_policy.md (score 0.48) '## Sick Leave Employees receive 12 days of paid sick leave per year.'
[B] Multi-query for: What is the daily meal allowance and when are approved travel expense claims paid?
  Total hits 6 -> 4 unique chunks after dedupe:
  ANSWER: Approved travel expense claims are paid with the next monthly salary. The daily meal allowance is 1,200 INR for domestic travel and 50 USD for international travel.

05-rag / 05 - Bedrock Knowledge Bases   [backend: mock]
DRY-RUN mode (missing: AWS credentials, BEDROCK_KB_ID). No AWS call is made.
[1] client = boto3.client('bedrock-agent-runtime')
    client.retrieve(**request) with request =
{
  "knowledgeBaseId": "<YOUR_KB_ID>",
  "retrievalQuery": {
    "text": "How many sick leave days do employees get, and can they be carried forward?"
  },
  "retrievalConfiguration": {
    "vectorSearchConfiguration": {
      "numberOfResults": 5,
      "overrideSearchType": "SEMANTIC",
      "filter": {
        "equals": {
          "key": "department",
          "value": "hr"
        }
      }
    }
  }
}
[3] Parsing a SAMPLE retrieve_and_generate response (same shape as the real one):
   ANSWER: Employees get 12 days of paid sick leave per year. Sick leave cannot be carried forward.
   cited: s3://my-kb-docs/hr/leave_policy.md

05-rag / 06 - RAGPipeline class   [backend: mock]
[1] ingest(): {'added': 21, 'skipped_duplicates': 0, 'total': 21}
    ingest() again (idempotent): {'added': 0, 'skipped_duplicates': 21, 'total': 21}
Q: Is MFA mandatory for VPN?
A: Multi-factor authentication (MFA) is mandatory for email, VPN, the AWS console and all SaaS tools. [S1] ...
   refused=False citations=['it_security_policy#0']
Q: What is the parking policy for visitors?
A: I don't know based on the provided documents.
   metrics={'retrieve_ms': 1.2, 'llm_called': False}
[2] Metadata filter (e.g. a user who may only see some sources), same claim question:
    where source=insurance_claims_process.txt   -> refused=False: Submit the claim within 30 days of discharge. [S1] ...
    where source=it_security_policy.md          -> refused=True: I don't know based on the provided documents.
```
Notice in lab 06 the mock also adds an unrelated travel sentence to the insurance answer — exactly the kind of
faithfulness problem you catch with evaluations (`10-evals`).

## Real-world use cases
- **HR / IT helpdesk bot** for a large Indian IT services company: leave, travel, and security policy Q&A with citations, refusing to guess.
- **Insurance claims assistant:** agents ask "which documents do I need for a reimbursement claim?" and get the SOP paragraph + link.
- **Customer support deflection** for an e-commerce company: answer refund questions from the policy, hand off to a human when the bot says "I don't know".
- **Regulated industries (banks, pharma):** answers must cite the exact policy version — citations + audit logs are mandatory.
- **FDE engagement:** a customer prototype "works on 10 PDFs" but fails at 50,000 — you add hybrid search, reranking, metadata filters, evaluation, and move to Bedrock Knowledge Bases.

## Best practices & common mistakes
- ✅ Put retrieved text in clear tags (`<context>`) and give each chunk a short id to cite (`[S1]`).
- ✅ Tell the model what to do when the answer is missing — and **test** that it refuses.
- ✅ Use a **score threshold** and skip the LLM call when nothing relevant is found (saves money).
- ✅ Validate citations: drop ids you never sent; show source links in the UI.
- ✅ Use **hybrid search** when users type IDs, codes or product names; add **reranking** for precision.
- ✅ Rewrite follow-up questions using chat history before retrieval.
- ✅ Keep ingestion idempotent (content hashes) and store metadata for filtering and permissions.
- ✅ Log question, retrieved chunk ids, answer, latency and tokens → build an evaluation set from real traffic.
- ❌ Sending 20 chunks "just in case" — more noise, more cost, worse answers ("lost in the middle").
- ❌ No evaluation: changing chunk size or prompt without measuring.
- ❌ Ignoring access control: a confidential doc in the index *will* leak eventually.
- ❌ Trusting the model's citations blindly.

## Exercises
1. In `01`, change `k=3` to `k=1` and `k=6`. Which questions get better or worse? *Hint: look at which chunks contain the answer.*
2. In `02`, add a question that is *almost* covered by the documents (e.g. "How many sick days do interns get?"). Does it refuse? Should it?
3. In `03`, change the RRF constant from 60 to 1. How does the fused ranking change? *Hint: small k gives much more weight to rank 1.*
4. In `04`, add a third conversation about insurance ("What documents do I need?" → "And how long does it take?").
5. In `06`, add a `department` metadata field during `ingest()` and a `query(..., where={"department": "hr"})` call; then write the eval records to a JSONL file for `10-evals`.

## Interview questions
1. **What is RAG and why not just fine-tune?** RAG retrieves fresh, private data at query time with citations; fine-tuning changes behaviour/style, is slower to update and does not give sources.
2. **How do you reduce hallucinations in RAG?** Good retrieval (hybrid + rerank), score threshold, strict prompt with refusal rule, citations + validation, Bedrock Guardrails grounding check, and evaluations.
3. **What is Reciprocal Rank Fusion?** A way to merge ranked lists: each doc gets Σ 1/(k + rank); uses ranks, so BM25 and cosine scores need no normalisation.
4. **`Retrieve` vs `RetrieveAndGenerate` in Bedrock Knowledge Bases?** `Retrieve` returns chunks only (you control prompt/model/guardrails); `RetrieveAndGenerate` also generates the answer with citations and manages session context.
5. **A customer says "the bot gives wrong answers". How do you debug?** Separate retrieval from generation: check if the right chunk was retrieved (recall@k); if not, fix chunking/search/query rewriting; if yes, fix the prompt/model. Use a golden set to measure each change.
6. **How do you handle document permissions?** Store ACL metadata per chunk, filter in the vector query using the user's identity (e.g. from Cognito/IAM Identity Center), and never rely on the LLM to hide data.
