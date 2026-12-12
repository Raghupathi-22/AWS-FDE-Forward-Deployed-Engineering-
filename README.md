# AWS Forward Deployed Engineer (FDE): Complete Learning Path

> From **zero** to **3-years-hands-on level** in one place.
> Read in order, do every lab, build every project, and you will think and work like an experienced FDE.

---

## 1. What is an FDE? (in 30 seconds)

A **Forward Deployed Engineer** is a software engineer who **goes to the customer** (physically or virtually),
understands their business problem, and **builds and ships a working production solution**, usually with
**Generative AI on AWS** (Bedrock, RAG, Agents) plus solid cloud engineering.

```
   Software Engineer  +  Solutions Architect  +  Consultant  =  FDE
   (writes real code)    (designs on AWS)        (talks to customers, owns outcome)
```

Read [Phase-4-FDE-Skills/01-the-fde-role.md](Phase-4-FDE-Skills/01-the-fde-role.md) for the full picture.

---

## 2. How this course is organised

| Phase | Folder | What you learn | Approx. time |
|------|--------|----------------|--------------|
| 1 | [Phase-1-Foundations](Phase-1-Foundations/) | Python (basic → advanced), APIs, FastAPI, SQL, NoSQL, Git, Linux, Docker | 6–8 weeks |
| 2 | [Phase-2-AWS-Cloud](Phase-2-AWS-Cloud/) | IAM, VPC, EC2, S3, databases, Lambda, messaging, containers, IaC, CI/CD, observability, security, cost | 8–10 weeks |
| 3 | [Phase-3-GenAI-on-AWS](Phase-3-GenAI-on-AWS/) | LLMs, prompting, Bedrock, embeddings, RAG, advanced RAG, agents, MCP/AgentCore, evals, guardrails, LLMOps, fine-tuning | 8–10 weeks |
| 4 | [Phase-4-FDE-Skills](Phase-4-FDE-Skills/) | The FDE role, discovery, design docs, POC → production, communication, debugging at customer sites | 3–4 weeks (in parallel) |
| 5 | [Phase-5-Projects](Phase-5-Projects/) | 5 portfolio projects, from a serverless pipeline up to a multi-agent production capstone | 8–12 weeks |
| 6 | [Phase-6-Real-World-Experience](Phase-6-Real-World-Experience/) | Case studies, production incidents, decision frameworks, and a skills matrix that simulates years on the job | ongoing |
| 7 | [Phase-7-Interview-Prep](Phase-7-Interview-Prep/) | Interview loop, coding, GenAI system design, Amazon Leadership Principles, customer role-plays, 150+ question bank | 3–4 weeks |
| ★ | [Cheatsheets](Cheatsheets/) | Quick revision: AWS services, Bedrock, CLI/boto3, Python, architecture patterns | anytime |

**Total: about 9–12 months** at 2–3 hours on weekdays plus 5–6 hours on weekends.
If you already know Python and AWS basics, start at Phase 3 and reach for Phase 1/2 when needed.

---

## 3. How every module is structured

Every topic file follows the same pattern so you always know where you are:

1. **Why this matters for an FDE**: the real-world reason to learn it
2. **Learning objectives**: a checklist you tick off
3. **Part 1 Basics → Part 2 Intermediate → Part 3 Advanced / Production**
4. **Real-world FDE scenario**: a customer story showing the topic in action
5. **Common mistakes**: learn from other people's pain
6. **Best practices / strategies**: what 3-year engineers know
7. **Hands-on labs**: easy → hard, with hidden solutions (`<details>`)
8. **Interview questions**: with model answers
9. **Self-check + further reading**

---

## 4. The study method (this is how reading becomes experience)

"3 years of experience" really means you have **seen many problems, made decisions, broken things, and fixed them**.
You can compress that by following this loop for **every** module:

```
 READ  ──►  TYPE the code yourself (never copy-paste)  ──►  BREAK it on purpose
   ▲                                                              │
   │                                                              ▼
 TEACH it (write notes / blog / explain aloud)  ◄──  FIX it and write down what you learned
```

### Rules
1. **Type, don't paste.** Your fingers have to learn too.
2. **Do every lab before opening the solution.** Struggle for at least 30 minutes first.
3. **Break things deliberately.** Remove an IAM permission, kill a container, send a bad prompt. Read the error and fix it. That is real experience.
4. **Keep an "Engineering Journal"** (`journal.md`). After each session write: what I built, what broke, root cause, lesson. Phase 6 shows you the format.
5. **Explain it aloud in English.** FDEs talk to customers all day, and explaining is how you check you really understand.
6. **Ship to GitHub.** Every lab and project goes into a public repo with a clean README.
7. **Clean up AWS resources** after every lab. Set a **billing alarm** on day 1 (Module 2.1).

---

## 5. Weekly plan template

| Day | Activity |
|-----|----------|
| Mon–Thu (2–3 h) | Read 1 module section + type examples + 1 lab |
| Fri (1 h) | Interview questions of the week + journal |
| Sat (4–5 h) | Bigger lab or project milestone |
| Sun (2 h) | Revise with cheatsheets + 1 case study from Phase 6 + rest |

---

## 6. Month-by-month roadmap

| Month | Focus | Milestone / Proof |
|-------|-------|-------------------|
| 1 | Python basics → intermediate, Git, Linux | 3 small Python tools on GitHub |
| 2 | Advanced Python, HTTP/REST, FastAPI, SQL/NoSQL, Docker | Dockerised FastAPI service with tests |
| 3 | AWS fundamentals, IAM, VPC, EC2, S3, databases | **AWS Solutions Architect Associate** prep starts |
| 4 | Lambda, API GW, messaging, containers, IaC (CDK) | Project 1: Serverless document pipeline |
| 5 | CI/CD, observability, security, cost | **Pass SAA-C03**; pipeline deployed via CI/CD |
| 6 | LLM fundamentals, prompting, Bedrock, embeddings | Bedrock chat CLI + streaming API |
| 7 | RAG + advanced RAG + evals | Project 2: Enterprise RAG chatbot with eval report |
| 8 | Agents, MCP, AgentCore, guardrails | Project 3: Agentic customer support |
| 9 | LLMOps, fine-tuning, Phase 4 FDE skills | Project 4: Text-to-SQL assistant + design doc |
| 10 | Capstone project | Project 5: Multi-agent production capstone |
| 11 | Phase 6 case studies + incidents (rework each one) | Journal with 20+ incident write-ups |
| 12 | Phase 7 interview prep + mock interviews | Apply. Optional: **AWS AI Practitioner / ML Engineer Associate** cert |

---

## 7. Full module index

### Phase 1 · Foundations
1. [Python Basics](Phase-1-Foundations/01-python-basics.md)
2. [Python Intermediate](Phase-1-Foundations/02-python-intermediate.md)
3. [Python Advanced](Phase-1-Foundations/03-python-advanced.md)
4. [HTTP & REST APIs](Phase-1-Foundations/04-http-rest-apis.md)
5. [FastAPI Backend](Phase-1-Foundations/05-fastapi-backend.md)
6. [SQL & Databases](Phase-1-Foundations/06-sql-and-databases.md)
7. [NoSQL & Data Modeling](Phase-1-Foundations/07-nosql-and-data-modeling.md)
8. [Git & GitHub](Phase-1-Foundations/08-git-and-github.md)
9. [Linux & Shell](Phase-1-Foundations/09-linux-and-shell.md)
10. [Docker & Containers](Phase-1-Foundations/10-docker-containers.md)

### Phase 2 · AWS Cloud
1. [Cloud & AWS Fundamentals](Phase-2-AWS-Cloud/01-cloud-and-aws-fundamentals.md)
2. [IAM Deep Dive](Phase-2-AWS-Cloud/02-iam-deep-dive.md)
3. [VPC & Networking](Phase-2-AWS-Cloud/03-vpc-networking.md)
4. [Compute: EC2](Phase-2-AWS-Cloud/04-compute-ec2.md)
5. [Storage: S3](Phase-2-AWS-Cloud/05-storage-s3.md)
6. [Databases on AWS](Phase-2-AWS-Cloud/06-databases-on-aws.md)
7. [Serverless: Lambda & API Gateway](Phase-2-AWS-Cloud/07-serverless-lambda-api-gateway.md)
8. [Messaging & Orchestration](Phase-2-AWS-Cloud/08-messaging-and-orchestration.md)
9. [Containers: ECS / EKS](Phase-2-AWS-Cloud/09-containers-ecs-eks.md)
10. [Infrastructure as Code](Phase-2-AWS-Cloud/10-infrastructure-as-code.md)
11. [CI/CD & DevOps](Phase-2-AWS-Cloud/11-cicd-devops.md)
12. [Observability (CloudWatch, X-Ray)](Phase-2-AWS-Cloud/12-observability-cloudwatch.md)
13. [Security on AWS](Phase-2-AWS-Cloud/13-security-on-aws.md)
14. [Cost Optimization](Phase-2-AWS-Cloud/14-cost-optimization.md)

### Phase 3 · GenAI on AWS ⭐ (core of the FDE role)
1. [ML & LLM Fundamentals](Phase-3-GenAI-on-AWS/01-ml-and-llm-fundamentals.md)
2. [Prompt Engineering](Phase-3-GenAI-on-AWS/02-prompt-engineering.md)
3. [Amazon Bedrock](Phase-3-GenAI-on-AWS/03-amazon-bedrock.md)
4. [Embeddings & Vector Databases](Phase-3-GenAI-on-AWS/04-embeddings-and-vector-databases.md)
5. [RAG Fundamentals](Phase-3-GenAI-on-AWS/05-rag-fundamentals.md)
6. [Advanced RAG](Phase-3-GenAI-on-AWS/06-advanced-rag.md)
7. [AI Agents Fundamentals](Phase-3-GenAI-on-AWS/07-ai-agents-fundamentals.md)
8. [Multi-Agent, MCP & AgentCore](Phase-3-GenAI-on-AWS/08-multi-agent-mcp-agentcore.md)
9. [Evaluation of GenAI](Phase-3-GenAI-on-AWS/09-evaluation-of-genai.md)
10. [Guardrails & Responsible AI](Phase-3-GenAI-on-AWS/10-guardrails-and-responsible-ai.md)
11. [LLMOps & Production](Phase-3-GenAI-on-AWS/11-llmops-production.md)
12. [Fine-tuning & SageMaker](Phase-3-GenAI-on-AWS/12-fine-tuning-and-sagemaker.md)

### Phase 4 · FDE Skills
1. [The FDE Role](Phase-4-FDE-Skills/01-the-fde-role.md)
2. [Customer Discovery & Scoping](Phase-4-FDE-Skills/02-customer-discovery-and-scoping.md)
3. [Solution Architecture & Design Docs](Phase-4-FDE-Skills/03-solution-architecture-and-design-docs.md)
4. [Prototype to Production](Phase-4-FDE-Skills/04-prototype-to-production.md)
5. [Communication & Stakeholders](Phase-4-FDE-Skills/05-communication-and-stakeholders.md)
6. [Debugging in Customer Environments](Phase-4-FDE-Skills/06-debugging-in-customer-environments.md)

### Phase 5 · Projects
0. [Projects Overview & Portfolio](Phase-5-Projects/00-projects-overview.md)
1. [Serverless Document Processing Pipeline](Phase-5-Projects/01-serverless-document-processing-pipeline.md)
2. [Enterprise RAG Chatbot](Phase-5-Projects/02-enterprise-rag-chatbot.md)
3. [Agentic Customer Support](Phase-5-Projects/03-agentic-customer-support.md)
4. [Text-to-SQL Analytics Assistant](Phase-5-Projects/04-text-to-sql-analytics-assistant.md)
5. [Multi-Agent Production Capstone](Phase-5-Projects/05-multi-agent-production-capstone.md)

### Phase 6 · Real-World Experience (simulated)
1. [Customer Engagement Case Studies](Phase-6-Real-World-Experience/01-case-studies-customer-engagements.md)
2. [Production Incidents & Postmortems](Phase-6-Real-World-Experience/02-production-incidents-and-postmortems.md)
3. [Decision Frameworks & Trade-offs](Phase-6-Real-World-Experience/03-decision-frameworks-and-tradeoffs.md)
4. [3-Year Experience Checklist](Phase-6-Real-World-Experience/04-experience-checklist.md)

### Phase 7 · Interview Prep
1. [FDE Interview Process](Phase-7-Interview-Prep/01-fde-interview-process.md)
2. [Coding Interview](Phase-7-Interview-Prep/02-coding-interview.md)
3. [GenAI System Design](Phase-7-Interview-Prep/03-system-design-genai.md)
4. [Behavioral: Amazon Leadership Principles](Phase-7-Interview-Prep/04-behavioral-amazon-leadership-principles.md)
5. [Customer Scenario Round](Phase-7-Interview-Prep/05-customer-scenario-round.md)
6. [Mock Interview Question Bank](Phase-7-Interview-Prep/06-mock-interview-question-bank.md)

### Cheatsheets
- [AWS Services](Cheatsheets/aws-services-cheatsheet.md) · [Bedrock & GenAI](Cheatsheets/bedrock-genai-cheatsheet.md) · [CLI & boto3](Cheatsheets/cli-and-boto3-cheatsheet.md) · [Python](Cheatsheets/python-cheatsheet.md) · [Architecture Patterns](Cheatsheets/architecture-patterns-cheatsheet.md)

---

## 8. Certifications (optional but useful)

| Order | Certification | When |
|-------|---------------|------|
| 1 | AWS Certified Cloud Practitioner (optional) | after Module 2.1 if you are new to cloud |
| 2 | **AWS Certified Solutions Architect – Associate** | end of Phase 2 |
| 3 | **AWS Certified AI Practitioner** | mid Phase 3 |
| 4 | AWS Certified Machine Learning Engineer – Associate / GenAI-focused certs | after Phase 3 |

Certificates open doors, but **projects + stories** get you hired as an FDE.

---

## 9. Lab environment setup (do this first)

1. Create an AWS account. Enable **MFA** on root, create an admin user via IAM Identity Center, and **never use root**.
2. Create a **Budget alarm** (for example ₹1,000 / $10 per month) so you get emails before costs grow.
3. Install: Python 3.11+, `uv` or `pip`, Git, Docker Desktop, AWS CLI v2, Node.js (for AWS CDK), VS Code.
4. Run `aws configure sso` (or `aws configure`), then check with `aws sts get-caller-identity`.
5. In the Bedrock console, **enable model access** for Claude, Amazon Nova and Titan Embeddings in your region (for example `us-east-1` or `us-west-2`).
6. Create a GitHub repo `aws-fde-journey` to store all labs and your `journal.md`.

> 💰 **Cost rule:** Delete what you create. NAT Gateways, OpenSearch Serverless collections, SageMaker endpoints and provisioned throughput are the usual surprise bills, and each module warns you about them.

---

## 10. Progress tracker

Copy this into your `journal.md` and tick as you go:

```
Phase 1  [ ]1.1 [ ]1.2 [ ]1.3 [ ]1.4 [ ]1.5 [ ]1.6 [ ]1.7 [ ]1.8 [ ]1.9 [ ]1.10
Phase 2  [ ]2.1 [ ]2.2 [ ]2.3 [ ]2.4 [ ]2.5 [ ]2.6 [ ]2.7 [ ]2.8 [ ]2.9 [ ]2.10 [ ]2.11 [ ]2.12 [ ]2.13 [ ]2.14
Phase 3  [ ]3.1 [ ]3.2 [ ]3.3 [ ]3.4 [ ]3.5 [ ]3.6 [ ]3.7 [ ]3.8 [ ]3.9 [ ]3.10 [ ]3.11 [ ]3.12
Phase 4  [ ]4.1 [ ]4.2 [ ]4.3 [ ]4.4 [ ]4.5 [ ]4.6
Phase 5  [ ]P1 [ ]P2 [ ]P3 [ ]P4 [ ]P5
Phase 6  [ ]Case studies [ ]Incidents [ ]Decisions [ ]Skills matrix ≥ 4/5
Phase 7  [ ]Process [ ]Coding [ ]Design [ ]LPs [ ]Customer round [ ]Mock bank
Certs    [ ]SAA-C03 [ ]AI Practitioner [ ]MLA/GenAI
```

**Start here → [Phase-1-Foundations/01-python-basics.md](Phase-1-Foundations/01-python-basics.md)**
