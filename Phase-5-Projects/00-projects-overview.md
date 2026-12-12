# Phase 5 — Projects Overview: Building Your FDE Portfolio

> Phase 5 · Projects | Est. time: 2 hours to read; 8–14 weeks to build all projects

---

## Why projects matter for an FDE

Interviewers for FDE roles ask: **"Show me something you built end to end."** Certificates show you studied. Projects show you can ship. A strong FDE portfolio proves five things:

1. You can **turn a vague business brief into a working system**.
2. You can **build on AWS properly** — IaC, IAM least privilege, logging, cost awareness.
3. You can **build GenAI systems that are measured** — evals, not vibes.
4. You can **explain trade-offs** in writing (README, design notes, ADRs).
5. You can **clean up and control cost** — a sign of production maturity.

Each project in this phase is written as a **customer engagement**: a customer brief, requirements, architecture, milestones, testing, cost, cleanup, stretch goals and how to present it. Treat each like a real FDE engagement — write a mini design doc before coding (Module 4.3).

---

## The projects

| # | Project | Core skills | Difficulty | Time |
|---|---------|-------------|-----------|------|
| 1 | Serverless Document Processing Pipeline | S3, EventBridge, Step Functions, Textract, Bedrock, DynamoDB, CDK | ⭐⭐ | 1.5–2 weeks |
| 2 | Enterprise RAG Chatbot | Bedrock KB, vector stores, FastAPI, streaming, citations, access control, evals | ⭐⭐⭐ | 2–3 weeks |
| 3 | Agentic Customer Support | Tool use, Strands/Converse, Lambda tools, guardrails, human handoff | ⭐⭐⭐ | 2 weeks |
| 4 | Text-to-SQL Analytics Assistant | Schema grounding, SQL safety, Athena/Postgres, evaluation | ⭐⭐⭐ | 1.5–2 weeks |
| 5 | Multi-Agent Production Capstone | Multi-agent, MCP, CDK, CI/CD, observability, evals in CI, cost dashboard | ⭐⭐⭐⭐⭐ | 3–4 weeks |

### Recommended order

```
 Project 1 (pipelines + IaC basics)
     │
     ▼
 Project 2 (RAG — the most common enterprise GenAI ask)
     │
     ├──────────────▶ Project 4 (text-to-SQL — structured data)
     ▼
 Project 3 (agents + tools + guardrails)
     │
     ▼
 Project 5 (capstone — combines everything, production-grade)
```

Projects 1–3 are the minimum portfolio. Projects 4–5 differentiate you.

---

## Prerequisites

| Area | Where covered |
|------|---------------|
| Python, virtualenvs, typing, pytest | Phase 1 — Python modules |
| REST APIs, FastAPI | Phase 1 — APIs module |
| Git, GitHub, Docker | Phase 1 |
| IAM, S3, Lambda, VPC, DynamoDB | Phase 2 — AWS core |
| CDK / Terraform, CI/CD | Phase 2 — IaC & CI/CD modules |
| Bedrock, prompting, embeddings, RAG, agents, evals, guardrails | Phase 3 |

### Account setup (do once)

- [ ] Use a **separate AWS account** for learning (AWS Organizations or a fresh account). Never use an employer's account without permission.
- [ ] Enable MFA on root; create an admin via IAM Identity Center; use `aws sso login`.
- [ ] Create an **AWS Budget** with alerts at e.g. USD 10, 25, 50.
- [ ] Choose a region where your target Bedrock models are available (e.g., `us-east-1`, `us-west-2`, or `ap-south-1` — check the model availability page).
- [ ] Enable Bedrock model access for: one Claude Sonnet-class or similar capable model, one small fast model (Haiku-class / Nova Lite / Nova Micro), and Titan Text Embeddings V2 or Cohere Embed.
- [ ] Install: Python 3.12, Node.js LTS (for CDK CLI), AWS CLI v2, CDK (`npm i -g aws-cdk`), Docker.
- [ ] `cdk bootstrap aws://<account>/<region>`

### Model IDs

Model IDs change as new versions release. In code we read them from environment variables/config. Find current IDs with:

```bash
aws bedrock list-foundation-models --region us-east-1 \
  --query "modelSummaries[?contains(modelId,'claude') || contains(modelId,'nova')].modelId"
aws bedrock list-inference-profiles --region us-east-1 --query "inferenceProfileSummaries[].inferenceProfileId"
```

Some newer models must be invoked through an **inference profile ID** (e.g., `us.anthropic...`) instead of the base model ID.

---

## Standard repo structure (use for every project)

```
project-name/
├── README.md                  # the most important file (template below)
├── docs/
│   ├── design.md              # 2-4 page design doc (Module 4.3 style)
│   ├── adr/0001-*.md          # decisions
│   └── architecture.png       # diagram (draw.io export)
├── infra/                     # CDK app (Python)
│   ├── app.py
│   └── stacks/
├── src/                       # application code (Lambdas, API)
├── prompts/                   # versioned prompt templates
├── evals/
│   ├── datasets/*.jsonl
│   └── run_evals.py
├── tests/                     # unit + integration tests
├── scripts/                   # seed data, load test, cleanup
├── .github/workflows/ci.yml
├── pyproject.toml / requirements.txt
└── Makefile                   # make deploy / make test / make eval / make destroy
```

---

## GitHub README template

```markdown
# <Project Name> — <one-line value statement>

> Example: "Serverless pipeline that turns scanned insurance claim documents into
> structured, searchable summaries in under 60 seconds — built on AWS Step Functions,
> Textract and Amazon Bedrock."

![Architecture](docs/architecture.png)

## The problem
<2–4 sentences, written like a customer brief. Who suffers, what it costs.>

## What it does
- <capability 1>
- <capability 2>
- <capability 3>

## Demo
<GIF or 2-min Loom/YouTube link. Show the real flow.>

## Results (measured)
| Metric | Result | How measured |
|--------|--------|--------------|
| Field extraction accuracy | 96% | 50 labelled documents, `evals/run_evals.py` |
| p95 latency | 38 s / document | CloudWatch, 200 docs |
| Cost | ~$0.03 / document | Cost Explorer + token logs |

## Architecture
<Diagram + numbered flow. Link to docs/design.md.>

## Key design decisions
| Decision | Why | Alternative considered |
|----------|-----|------------------------|
| Step Functions over single Lambda | Retries per step, visibility, >15 min jobs | SQS + workers |

## Security
- Least-privilege IAM per function; KMS encryption; no public buckets; Bedrock guardrail.

## How to run
\`\`\`bash
make install && make deploy && make seed && make eval
make destroy   # cleanup
\`\`\`

## Cost to run
<Per-day estimate; cleanup instructions.>

## What I'd do next (production gaps)
- <honest list: VPC endpoints, multi-account, load test, ...>

## What I learned
<3 bullets — interviewers love this.>
```

---

## How to make projects interview-ready

1. **Real-looking data.** Use public datasets (e.g., public insurance/claim form samples you generate, SEC filings, public government documents, open product catalogs). Never use employer/customer data.
2. **Numbers.** Every project needs a results table: accuracy, latency, cost.
3. **A 2-minute demo video.** Many reviewers will not deploy your code.
4. **Design doc + ADRs.** This separates FDE candidates from tutorial-followers.
5. **"Production gaps" section.** Shows maturity: you know what's missing.
6. **Clean commits.** Small, meaningful messages. Not one giant "final" commit.
7. **CI badge** (tests + lint + evals) on README.
8. **Pin to your GitHub profile**, link from LinkedIn and resume with one line of impact each.

### Resume bullet formula

> **Built** <what> **using** <key tech> **that** <measured result>.

- "Built a serverless document-processing pipeline (Step Functions, Textract, Bedrock) that extracts 12 fields from scanned claim forms at 96% accuracy and ~$0.03/document, deployed via CDK with CI evals."
- "Built an enterprise RAG assistant with document-level access control and citations; improved answer correctness from 78% to 91% on a 150-question eval set through hybrid search and re-ranking."

---

## Cost control rules (for all projects)

| Rule | Why |
|------|-----|
| Always `make destroy` (or `cdk destroy`) after a session | OpenSearch Serverless, NAT gateways, Aurora, ECS run 24/7 and cost money |
| Prefer Aurora Serverless v2 with low min ACU, or pgvector in a small RDS for learning | OpenSearch Serverless has a minimum capacity cost |
| Avoid NAT gateways in learning projects | Hourly + per-GB charges; use VPC endpoints or public Lambdas for learning |
| Use small models for development, large for final evals | Token cost |
| Set `maxTokens` | Prevents runaway generation |
| Tag everything `project=<name>` | Cost Explorer by tag |
| Budget alerts | Early warning |

---

## Common mistakes in portfolio projects

| Mistake | Fix |
|---------|-----|
| Tutorial clone with no changes | Add your own requirement twist (access control, evals, cost dashboard) |
| No evals | Add even 30 labelled examples + script |
| Console-created resources | Everything in CDK |
| Secrets in repo | Secrets Manager / env; add `git-secrets` or `gitleaks` pre-commit |
| No cleanup | Destroy scripts; README cost section |
| 3,000-line README | Concise; link to docs |
| Only notebook code | Proper package + tests + IaC |

---

## Project-to-skill mapping

Use this to see which projects build which skills (links to the Module 6.4 skills matrix).

| Skill (6.4 ID) | P1 Docs | P2 RAG | P3 Agent | P4 SQL | P5 Capstone |
|----------------|:-------:|:------:|:--------:|:------:|:-----------:|
| IAM least privilege (B1) | ✅ | ✅ | ✅ | ✅ | ✅✅ |
| Networking / VPC endpoints (B2) | — | optional | — | — | ✅✅ |
| Step Functions / EventBridge / SQS (B5) | ✅✅ | ✅ (ingestion) | ✅ (handoff) | — | ✅ |
| CDK IaC (B6) | ✅✅ | ✅ | ✅ | ✅ | ✅✅ |
| CI/CD (B7) | stretch | stretch | stretch | stretch | ✅✅ |
| Observability (B8) | ✅ | ✅ | ✅ | ✅ | ✅✅ |
| Cost control (B10) | ✅ | ✅ | ✅ | ✅ | ✅✅ |
| Structured output / tool use (C2) | ✅✅ | ✅ | ✅✅ | ✅✅ | ✅ |
| RAG & access control (C4) | — | ✅✅ | ✅ | — | ✅ |
| Document AI (C5) | ✅✅ | ✅ | — | — | ✅ |
| Agents (C6) | — | — | ✅✅ | — | ✅✅ |
| MCP (C7) | — | — | stretch | — | ✅✅ |
| Evals (C9) | ✅ | ✅✅ | ✅✅ | ✅✅ | ✅✅ |
| Guardrails & injection defence (C10) | ✅ | ✅ | ✅✅ | ✅ | ✅ |
| Text-to-SQL (C13) | — | — | — | ✅✅ | optional |
| Design docs & ADRs (D4) | ✅ | ✅ | ✅ | ✅ | ✅✅ |
| Runbooks & handover (D6) | — | — | — | — | ✅✅ |

✅ = practised · ✅✅ = core focus

---

## Weekly build cadence (treat yourself as the customer)

Run every project like a mini engagement:

| Day | Activity | Output |
|-----|----------|--------|
| Monday | Plan: write 3 goals for the week in `docs/status.md` | Weekly plan |
| Tue–Thu | Build in thin vertical slices; commit daily | Working increments |
| Thursday | Run evals; update results table | Numbers |
| Friday | Write a status update (Module 4.5 template) as if to a sponsor; record a 2-min demo | Status + video |

Writing a weekly status for yourself feels strange at first — but it trains the exact habit FDE interviewers look for, and gives you material for your README and interview stories.

---

## Mini design doc template for projects (2 pages)

```markdown
# <Project> — Design (v1)
## 1. Problem & users (customer brief in 3 sentences)
## 2. Goals / non-goals
## 3. Requirements (table: ID, requirement, target)
## 4. Architecture (diagram + numbered flow)
## 5. Key decisions (link ADRs) — options, choice, why
## 6. Security (identity, data, network, guardrails)
## 7. Evaluation plan (datasets, metrics, targets)
## 8. Cost estimate (assumptions, per-unit, levers)
## 9. Risks & open questions
## 10. Milestones
```

Write v1 **before** coding, then update it at the end with what changed and why. The diff between v1 and final is a great interview story ("I expected X; evals showed Y; I changed Z").

---

## 2-minute demo video script

```
0:00–0:15  Problem: who suffers, one number ("adjusters spend 45 min per claim file")
0:15–1:15  Live flow: upload/ask → result → open a citation/evidence → show a "not found"/
           low-confidence case and how it's handled
1:15–1:40  Results table: accuracy, latency, cost per unit (from your evals)
1:40–1:55  Architecture diagram (5 seconds per box, no more)
1:55–2:00  What you'd do next for production
```

Record with any screen recorder; speak slowly; show real numbers. Upload unlisted and link from the README.

---

## Self-review rubric (score each project before publishing)

| Dimension | 1 | 3 | 5 |
|-----------|---|---|---|
| Problem framing | Tutorial title | Clear problem | Customer brief with users, pain and success metrics |
| Working system | Partially runs | Runs end to end | Runs end to end from `make deploy` in a fresh account |
| IaC & security | Console clicks | CDK, some wildcards | CDK, least privilege, encryption, no secrets in repo |
| Evals | None | Small manual check | Dataset + script + results table + iteration history |
| Observability & cost | None | Logs | Dashboard/metrics, cost per unit measured |
| Documentation | Sparse README | README template filled | README + design doc + ADRs + demo video |
| Honesty | Over-claims | Mentions limitations | Clear "production gaps" section |

Aim for **4+ in every row** for Projects 1, 2 and 5.

---

## FAQ

**Q: Can I use a different stack (e.g., Terraform, TypeScript, LangGraph)?**
Yes. The skills matter more than the exact tools. If your target company uses Terraform, use Terraform. Keep the same discipline: IaC, evals, cost, docs.

**Q: How do I get realistic data without customer data?**
Generate synthetic documents (scripts with `reportlab`/`faker`), use public government documents and filings, open datasets, or write your own policy documents. Add realistic messiness: scans, typos, tables, duplicates, outdated versions.

**Q: My AWS bill worries me. What's the minimum-cost path?**
Use pay-per-use services (Lambda, Step Functions, DynamoDB on-demand, S3), small models for development, Aurora Serverless v2 or S3 Vectors instead of OpenSearch Serverless for learning, no NAT gateways, and destroy stacks after each session. Set budgets before starting.

**Q: Should I do all five projects?**
Projects 1, 2 and 5 are the strongest signal. Do 3 and 4 if you have time or if your target roles emphasise agents (3) or analytics (4).

**Q: Can I build these as a team?**
Yes — but in interviews, be precise about what *you* built. A team project with clear personal ownership of components is fine.

---

## Exercises

**Exercise 1.** Write the README "problem" section for Project 2 as a customer brief.

<details>
<summary>Sample answer</summary>

"Employees of a 5,000-person company raise ~1,800 HR and IT policy tickets each month, mostly questions already answered in 400 policy documents spread across SharePoint and PDFs. Each ticket costs about 20 minutes of support time. Employees need instant, trustworthy answers with links to the source policy — and must only see documents their department is allowed to see."
</details>

**Exercise 2.** Write 2 resume bullets for a project you plan to build.

<details>
<summary>Sample answer</summary>

"Built an agentic customer-support assistant (Strands Agents, Bedrock, Lambda tools) handling order lookups and refunds with guardrails and human handoff; resolved 72% of 200 simulated tickets without escalation at $0.004/conversation." / "Built a text-to-SQL assistant over Athena with schema grounding and read-only enforcement, achieving 88% execution accuracy on a 120-question benchmark."
</details>

---

## Further reading

- AWS CDK Developer Guide: https://docs.aws.amazon.com/cdk/v2/guide/home.html
- Amazon Bedrock model support by region: https://docs.aws.amazon.com/bedrock/latest/userguide/models-regions.html
- AWS Budgets: https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html
- AWS Pricing Calculator: https://calculator.aws/
