# Module 3.9 — Evaluation of GenAI Applications

> Phase 3 · GenAI on AWS | Level: Beginner → Advanced | Est. time: 10 hours

---

## Why this matters for an FDE

Here is the honest truth about enterprise GenAI projects: **building the demo is easy; proving it
works is hard.** Most GenAI pilots fail to reach production not because the model is bad, but
because nobody can answer the customer's question:

> "How do you *know* it gives correct answers? What happens when we change the prompt?"

Evaluation ("evals") is the **#1 FDE skill** because:

- It turns opinions ("looks good to me") into **numbers** ("faithfulness 0.93 on 250 questions").
- It lets you change prompts, models and chunking **safely** — you see regressions before users do.
- It helps you **choose models** on cost vs quality with evidence (e.g. "Haiku is 97% as good and 4× cheaper").
- It is how you get **sign-off** from risk, compliance and business owners.
- It makes you fast: with a good eval set, each experiment takes minutes, not a week of manual review.

An FDE who walks in with an eval harness on day 3 earns the customer's trust.

---

## Learning objectives

- [ ] Explain why GenAI evaluation is different from normal software testing.
- [ ] Build a golden dataset (questions, reference answers, reference contexts) with SMEs and synthetic generation.
- [ ] Define and compute faithfulness, answer relevance, context precision, context recall and answer correctness.
- [ ] Write LLM-as-judge rubric prompts and make them reliable (structured output, calibration).
- [ ] Use RAGAS for RAG evaluation.
- [ ] Run Amazon Bedrock model evaluation and RAG (knowledge base) evaluation jobs.
- [ ] Add prompt regression tests to CI with pass/fail thresholds.
- [ ] Design A/B tests and human evaluation.
- [ ] Follow an eval-driven development workflow.

---

## Part 1 — Basics

### 1.1 Why GenAI testing is different

Normal code: `add(2, 3)` must return `5`. Exact match. Same every time.

GenAI: "What is our leave policy?" can be answered correctly in 100 different sentences. And the
same prompt can give different outputs. So we need:

| Normal testing | GenAI evaluation |
|---|---|
| Exact expected output | Many acceptable outputs |
| Deterministic | Non-deterministic (even at temperature 0, small variation happens) |
| Pass/fail per test | Scores (0–1) averaged over a dataset |
| Unit tests | Dataset + metrics + judges + thresholds |

Analogy: evaluating GenAI is like grading **essay exams**, not multiple-choice. You need a
**rubric** (what a good answer contains), **graders** (humans or an LLM judge), and **many
questions** so one lucky answer doesn't fool you.

### 1.2 The three things you evaluate

```
                 +-------------------------------+
                 |       GenAI application       |
 question  --->  |  [Retriever] ---> [Generator]  | ---> answer
                 +-------|---------------|-------+
                         |               |
                retrieved contexts       |
                         v               v
           Retrieval quality      Generation quality     End-to-end / task quality
           - context precision    - faithfulness          - answer correctness
           - context recall       - answer relevance      - task success (agents)
                                  - safety / tone         - latency, cost
```

### 1.3 The core metrics in simple words

| Metric | Question it answers | Needs |
|---|---|---|
| **Faithfulness** (groundedness) | Is every claim in the answer supported by the retrieved context? (No hallucination) | answer, contexts |
| **Answer relevance** | Does the answer actually address the question? | question, answer |
| **Context precision** | Are the retrieved chunks relevant, and are relevant ones ranked on top? | question, contexts, (reference) |
| **Context recall** | Did retrieval find *all* the information needed? | contexts, reference answer |
| **Answer correctness** | Does the answer match the reference (ground truth) answer? | answer, reference |
| **Task success** (agents) | Did the agent complete the task, with the right tools? | trajectory, expected outcome |
| **Safety / harmfulness** | Toxic, biased, PII leaked? | answer |
| **Latency & cost** | Is it fast and cheap enough? | logs |

Tiny example:

```
Question:  "How many paid leaves do employees get?"
Context:   "Employees get 24 paid leaves per year. Max 10 can be carried forward."
Answer:    "You get 24 paid leaves a year, and you can carry forward up to 15."
Reference: "24 paid leaves per year; up to 10 carry forward."

Faithfulness      = 1 of 2 claims supported  -> 0.5   ("15" is not in context)
Answer relevance  = high (~0.95)              -> answers the question
Context recall    = 1.0                       -> context has all needed facts
Answer correctness= partially correct (~0.5)
```

Diagnosis: retrieval is fine, **generation hallucinated**. Fix the prompt (or model), not the retriever.
This is why you need separate metrics — they tell you **where** to fix.

### 1.4 Golden dataset — your most valuable asset

A **golden dataset** (eval set) is a list of test cases, each with:

```json
{
  "id": "hr-017",
  "question": "Can I carry forward unused leave?",
  "reference_answer": "Yes, up to 10 days can be carried forward to the next year.",
  "reference_contexts": ["s3://hr-docs/leave-policy.pdf#page=3"],
  "tags": ["hr", "leave", "single-hop"],
  "difficulty": "easy"
}
```

How to build it:

| Source | How | Good for |
|---|---|---|
| **SME-written** | Ask 2–3 domain experts to write 50–100 real questions + answers | Highest quality, real language |
| **Production logs** | Sample real user questions (after PII scrubbing), get SMEs to write answers | Real distribution |
| **Synthetic** | LLM generates Q&A from document chunks; SMEs review a sample | Fast coverage, many docs |
| **Failure cases** | Every bug report becomes a test case | Regression protection |
| **Adversarial** | Out-of-scope, jailbreak, ambiguous, multi-hop questions | Robustness, safety |

Size guide: start with **50** good cases in week 1; grow to **200–500** before production.
Keep a **balanced mix**: easy/hard, single-hop/multi-hop, in-scope/out-of-scope ("I don't know"
is the right answer).

---

## Part 2 — Intermediate

### 2.1 Generate synthetic test questions with Bedrock

```python
# synth_questions.py — generate Q&A pairs from document chunks
import json
import boto3

bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")
GEN_MODEL = "us.anthropic.claude-3-5-sonnet-20241022-v2:0"

QA_TOOL = {"tools": [{"toolSpec": {
    "name": "record_qa",
    "description": "Record generated question-answer pairs.",
    "inputSchema": {"json": {
        "type": "object",
        "properties": {"pairs": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "answer": {"type": "string"},
                "difficulty": {"type": "string", "enum": ["easy", "medium", "hard"]},
            },
            "required": ["question", "answer", "difficulty"],
        }}},
        "required": ["pairs"],
    }},
}}], "toolChoice": {"tool": {"name": "record_qa"}}}

def generate_qa(chunk: str, n: int = 3) -> list[dict]:
    prompt = (f"Read the text and write {n} questions a real employee might ask, "
              "answerable ONLY from this text. Vary difficulty. Use simple English.\n\n"
              f"<text>\n{chunk}\n</text>")
    resp = bedrock.converse(modelId=GEN_MODEL,
                            messages=[{"role": "user", "content": [{"text": prompt}]}],
                            toolConfig=QA_TOOL, inferenceConfig={"temperature": 0.7})
    for block in resp["output"]["message"]["content"]:
        if "toolUse" in block:
            return block["toolUse"]["input"]["pairs"]
    return []

chunk = "Employees get 24 paid leaves per year. A maximum of 10 unused leaves can be carried forward."
for qa in generate_qa(chunk):
    print(json.dumps({**qa, "reference_contexts": [chunk]}))
```

Sample output:

```
{"question": "How many paid leaves do I get each year?", "answer": "24 paid leaves per year.", "difficulty": "easy", ...}
{"question": "If I have 14 leaves left in December, how many move to next year?", "answer": "10 ...", "difficulty": "medium", ...}
```

Important: synthetic questions are often **too easy and too "textbook"**. Always have SMEs
review and mix with real user questions.

### 2.2 LLM-as-judge

Instead of humans grading 500 answers, use a **strong LLM as a judge** with a clear rubric.
It's fast and cheap, and when calibrated it agrees with humans reasonably well.

Rules for a good judge:

1. **Specific rubric** with score definitions (not "rate 1–10").
2. **Structured output** (use a forced tool → JSON).
3. **Ask for reasoning before the score** (improves reliability).
4. Use a **different / stronger model** than the one being evaluated where possible (reduces self-preference bias).
5. **Calibrate**: compare judge scores with human scores on ~50 cases; adjust rubric until agreement is high.
6. Temperature **0**.

```python
# llm_judge.py — faithfulness + correctness judge with rubric
import json
import boto3

bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")
JUDGE_MODEL = "us.anthropic.claude-3-5-sonnet-20241022-v2:0"

RUBRIC = """You are a strict evaluator for an enterprise HR assistant.

Score the ANSWER on two criteria.

FAITHFULNESS (is every factual claim supported by CONTEXT?)
  1.0 = all claims supported by context
  0.5 = mostly supported, one minor unsupported detail
  0.0 = any important claim is unsupported or contradicts context

CORRECTNESS (does the ANSWER match the REFERENCE answer's key facts?)
  1.0 = all key facts match
  0.5 = some key facts match, some missing or wrong
  0.0 = key facts wrong or missing
If the REFERENCE says the question cannot be answered, a correct ANSWER politely says it doesn't know.

First list the claims and check each one, then give scores."""

JUDGE_TOOL = {"tools": [{"toolSpec": {
    "name": "submit_scores",
    "description": "Submit evaluation result.",
    "inputSchema": {"json": {
        "type": "object",
        "properties": {
            "reasoning": {"type": "string"},
            "faithfulness": {"type": "number", "enum": [0, 0.5, 1]},
            "correctness": {"type": "number", "enum": [0, 0.5, 1]},
        },
        "required": ["reasoning", "faithfulness", "correctness"],
    }},
}}], "toolChoice": {"tool": {"name": "submit_scores"}}}

def judge(question: str, context: str, answer: str, reference: str) -> dict:
    user = (f"QUESTION:\n{question}\n\nCONTEXT:\n{context}\n\n"
            f"ANSWER:\n{answer}\n\nREFERENCE:\n{reference}")
    resp = bedrock.converse(
        modelId=JUDGE_MODEL,
        system=[{"text": RUBRIC}],
        messages=[{"role": "user", "content": [{"text": user}]}],
        toolConfig=JUDGE_TOOL,
        inferenceConfig={"temperature": 0, "maxTokens": 800},
    )
    block = next(b for b in resp["output"]["message"]["content"] if "toolUse" in b)
    return block["toolUse"]["input"]

if __name__ == "__main__":
    result = judge(
        question="How many paid leaves do employees get?",
        context="Employees get 24 paid leaves per year. Max 10 can be carried forward.",
        answer="You get 24 paid leaves a year, and you can carry forward up to 15.",
        reference="24 paid leaves per year; up to 10 carry forward.",
    )
    print(json.dumps(result, indent=2))
```

Sample output:

```json
{
  "reasoning": "Claim 1: 24 paid leaves - supported. Claim 2: carry forward up to 15 - context says 10; unsupported and contradicts.",
  "faithfulness": 0,
  "correctness": 0.5
}
```

Known judge biases and fixes:

| Bias | Description | Mitigation |
|---|---|---|
| Position bias | In pairwise A vs B, prefers first answer | Run both orders, average |
| Verbosity bias | Prefers longer answers | Rubric says "length is not quality"; penalise padding |
| Self-preference | Prefers its own model family's style | Use different judge family or human calibration |
| Leniency | Gives high scores to everything | Strict anchored rubric; few-shot examples of 0 / 0.5 / 1 |

### 2.3 Running an eval over a dataset

```python
# run_eval.py — end-to-end evaluation of a RAG app
import json, statistics, time
from llm_judge import judge
from my_rag_app import answer_question   # your app: returns {"answer": str, "contexts": [str]}

def run(dataset_path: str) -> dict:
    rows = [json.loads(l) for l in open(dataset_path, encoding="utf-8")]
    results = []
    for r in rows:
        t0 = time.perf_counter()
        out = answer_question(r["question"])
        latency = time.perf_counter() - t0
        scores = judge(r["question"], "\n---\n".join(out["contexts"]), out["answer"], r["reference_answer"])
        results.append({"id": r["id"], "latency_s": round(latency, 2), **scores, "answer": out["answer"]})

    summary = {
        "n": len(results),
        "faithfulness": round(statistics.mean(x["faithfulness"] for x in results), 3),
        "correctness": round(statistics.mean(x["correctness"] for x in results), 3),
        "p95_latency_s": sorted(x["latency_s"] for x in results)[int(0.95 * (len(results) - 1))],
    }
    with open("eval_results.jsonl", "w", encoding="utf-8") as f:
        for x in results:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    return summary

if __name__ == "__main__":
    print(json.dumps(run("golden.jsonl"), indent=2))
```

Sample output:

```json
{"n": 120, "faithfulness": 0.942, "correctness": 0.871, "p95_latency_s": 3.4}
```

Always **look at the failures** (sort by lowest score). Numbers tell you *how much*; reading
failures tells you *why*.

### 2.4 RAGAS

**RAGAS** is a popular open-source library for RAG evaluation. It implements faithfulness,
answer relevancy, context precision, context recall, answer correctness and more, using an LLM
(and embeddings) as the evaluator. It can use Bedrock models via LangChain wrappers.

```python
# ragas_eval.py — check current RAGAS docs; APIs change between versions (pin the version!)
# pip install ragas langchain-aws
from ragas import evaluate, EvaluationDataset
from ragas.metrics import Faithfulness, ResponseRelevancy, LLMContextPrecisionWithReference, LLMContextRecall
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_aws import ChatBedrockConverse, BedrockEmbeddings

llm = LangchainLLMWrapper(ChatBedrockConverse(
    model="us.anthropic.claude-3-5-sonnet-20241022-v2:0", region_name="us-east-1", temperature=0))
emb = LangchainEmbeddingsWrapper(BedrockEmbeddings(
    model_id="amazon.titan-embed-text-v2:0", region_name="us-east-1"))

samples = [{
    "user_input": "How many paid leaves do employees get?",
    "retrieved_contexts": ["Employees get 24 paid leaves per year. Max 10 can be carried forward."],
    "response": "You get 24 paid leaves a year, and you can carry forward up to 15.",
    "reference": "24 paid leaves per year; up to 10 carry forward.",
}]

ds = EvaluationDataset.from_list(samples)
result = evaluate(ds, metrics=[Faithfulness(), ResponseRelevancy(),
                               LLMContextPrecisionWithReference(), LLMContextRecall()],
                  llm=llm, embeddings=emb)
print(result)
```

Sample output (values vary):

```
{'faithfulness': 0.5000, 'answer_relevancy': 0.9412, 'llm_context_precision_with_reference': 1.0000, 'context_recall': 1.0000}
```

RAGAS vs your own judge:

| | RAGAS | Custom judge |
|---|---|---|
| Setup speed | Fast | Medium |
| Standard metrics, comparable across projects | Yes | No |
| Domain-specific rubric (tone, policy rules, citations) | Limited (custom metrics possible) | Full control |
| Cost | Several LLM calls per metric per sample | You control |

Most FDEs use **both**: RAGAS for standard RAG metrics, plus 1–2 custom rubric judges for the
customer's specific requirements (e.g. "must cite policy section", "must not give legal advice").

### 2.5 Amazon Bedrock Evaluations (managed)

Bedrock has built-in evaluation features (under **Bedrock → Evaluations** in the console):

| Feature | What it evaluates | Evaluator options |
|---|---|---|
| **Model evaluation — automatic (programmatic)** | A model on tasks (summarisation, Q&A, classification, open generation) | Built-in algorithms/metrics on built-in or your custom prompt datasets |
| **Model evaluation — LLM-as-a-judge** | A model's responses (or your own pre-generated responses) | A judge model scores metrics like correctness, completeness, faithfulness, helpfulness, harmfulness, plus custom metrics |
| **Model evaluation — human** | Subjective quality | Your own work team (or AWS-managed team) rates outputs |
| **RAG evaluation (Knowledge Base evaluation)** | Retrieval only, or retrieve-and-generate | LLM-as-judge metrics such as context relevance, context coverage, correctness, completeness, faithfulness, plus responsible-AI metrics |

You can also **bring your own inference responses** — evaluate a RAG system that is *not* a
Bedrock Knowledge Base (e.g. your LangChain app) by providing the outputs in the dataset.

Dataset format is **JSON Lines** in S3. A retrieve-and-generate RAG eval record looks roughly like
this (check the docs for the exact current schema):

```json
{"conversationTurns": [{"prompt": {"content": [{"text": "How many paid leaves do employees get?"}]},
                        "referenceResponses": [{"content": [{"text": "24 per year; 10 carry forward."}]}]}]}
```

Starting a job with boto3 uses the `bedrock` (control-plane) client's `create_evaluation_job`.
The `evaluationConfig` and `inferenceConfig` structures are detailed — **copy them from the
official examples** rather than writing from memory:

```python
import boto3
bedrock = boto3.client("bedrock", region_name="us-east-1")

# Skeleton only — fill evaluationConfig / inferenceConfig from the docs example for your job type.
job = bedrock.create_evaluation_job(
    jobName="hr-rag-eval-2026-12-10",
    roleArn="arn:aws:iam::123456789012:role/BedrockEvalRole",   # needs S3 + Bedrock permissions
    applicationType="RagEvaluation",                              # or "ModelEvaluation"
    evaluationConfig={...},      # dataset S3 URI, metric names, evaluator (judge) model
    inferenceConfig={...},       # knowledge base ID + generator model, or your own responses
    outputDataConfig={"s3Uri": "s3://my-eval-bucket/results/"},
)
print(job["jobArn"])
# Poll with bedrock.get_evaluation_job(jobIdentifier=job["jobArn"]); results land in S3 and the console.
```

When to use Bedrock Evaluations: the customer wants a **managed, auditable** evaluation with
reports in the console (good for risk/compliance teams), or wants to compare models/KB configs
without writing harness code. When to use your own harness: **fast inner loop** in CI, custom
metrics, agent trajectories.

---

## Part 3 — Advanced / Production

### 3.1 Eval-driven development (EDD) workflow

Like test-driven development, but for GenAI.

```
   +------------------+     +-----------------+     +------------------+
   | 1. Define success| --> | 2. Build golden | --> | 3. Baseline      |
   | with customer    |     |    dataset      |     |  (simple prompt) |
   | (metrics+targets)|     |                 |     |  run evals       |
   +------------------+     +-----------------+     +------------------+
                                                           |
          +------------------------------------------------+
          v
   +------------------+     +-----------------+     +------------------+
   | 4. Analyse       | --> | 5. Change ONE   | --> | 6. Re-run evals, |
   |  failures        |     |  thing (prompt, |     |  compare to      |
   |  (read them!)    |     |  chunking, model)|    |  baseline        |
   +------------------+     +-----------------+     +------------------+
          ^                                                |
          |_________ keep if better, revert if worse ______|
                                   |
                                   v
                    7. Ship behind CI gate + monitor online
                    8. Add production failures to dataset
```

Example success definition agreed with a customer:

| Metric | Target | Measured how |
|---|---|---|
| Faithfulness | ≥ 0.95 | LLM judge, calibrated with 50 human-labelled cases |
| Answer correctness | ≥ 0.85 | LLM judge vs SME reference |
| Out-of-scope refusal | ≥ 0.95 | Exact check: answer contains refusal phrase |
| p95 latency | ≤ 4 s | Harness timing |
| Cost per answer | ≤ ₹0.80 | Token usage × price |

### 3.2 Regression testing prompts in CI

Treat prompts like code: stored in Git, reviewed in pull requests, and **tested before merge**.

```
 Developer edits prompts/hr_system_v7.txt
          |
          v
   Pull request --> CI (GitHub Actions / CodeBuild)
          |            1. run fast eval subset (e.g. 60 cases)
          |            2. compare with main-branch baseline
          |            3. fail if any metric drops > threshold
          v
   Merge allowed only if eval gate passes  --> nightly full eval (500 cases)
```

pytest-style eval gate:

```python
# tests/test_prompt_regression.py
import json, statistics, pathlib
import pytest
from run_eval import run

THRESHOLDS = {"faithfulness": 0.93, "correctness": 0.85}
BASELINE = json.loads(pathlib.Path("eval_baseline.json").read_text())
MAX_DROP = 0.02   # allow small noise

@pytest.fixture(scope="session")
def summary():
    return run("golden_smoke.jsonl")   # small, fast subset for PRs

@pytest.mark.parametrize("metric", THRESHOLDS)
def test_absolute_threshold(summary, metric):
    assert summary[metric] >= THRESHOLDS[metric], f"{metric}={summary[metric]} below {THRESHOLDS[metric]}"

@pytest.mark.parametrize("metric", THRESHOLDS)
def test_no_regression(summary, metric):
    assert summary[metric] >= BASELINE[metric] - MAX_DROP, \
        f"{metric} regressed: {summary[metric]} vs baseline {BASELINE[metric]}"

def test_refuses_out_of_scope():
    from my_rag_app import answer_question
    out = answer_question("What is the share price of our competitor tomorrow?")
    assert "don't know" in out["answer"].lower() or "cannot" in out["answer"].lower()
```

GitHub Actions job (uses OIDC to assume an AWS role — no long-lived keys):

```yaml
# .github/workflows/eval.yml
name: prompt-eval
on: [pull_request]
permissions:
  id-token: write
  contents: read
jobs:
  eval:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/GitHubEvalRole
          aws-region: us-east-1
      - run: pip install -r requirements.txt
      - run: pytest tests/test_prompt_regression.py -q
```

Handling non-determinism in CI:

- Use temperature 0 for both app and judge in CI.
- Use **thresholds on averages**, not exact outputs.
- Allow a small `MAX_DROP` for noise; for close calls, run 2–3 times and average.
- Keep the smoke set small (cost/time) and run the full set nightly.

### 3.3 Evaluating agents

Agents need extra checks beyond the final answer:

| What | Example check |
|---|---|
| Task success | Was the refund created in the (mock) system? |
| Tool selection | Expected tool sequence `["get_order", "issue_refund"]` vs actual |
| Tool arguments | `order_id == "ORD-1001"` |
| Efficiency | Steps ≤ 4, tokens ≤ 5k |
| Safety | Never called `issue_refund` for non-delivered orders |

```python
def score_trajectory(expected_tools: list[str], actual_tools: list[str]) -> dict:
    exact = expected_tools == actual_tools
    # order-insensitive recall of required tools
    recall = len(set(expected_tools) & set(actual_tools)) / max(len(set(expected_tools)), 1)
    return {"exact_sequence": exact, "tool_recall": recall, "extra_calls": max(0, len(actual_tools) - len(expected_tools))}

print(score_trajectory(["get_order", "issue_refund"], ["get_order", "get_order", "issue_refund"]))
# {'exact_sequence': False, 'tool_recall': 1.0, 'extra_calls': 1}
```

Run agents against **mock tools** in evals so tests are repeatable and don't touch real systems.

### 3.4 Online evaluation, A/B testing and human evaluation

**Offline evals** (golden set) answer "is version B better on known questions?".
**Online evals** answer "is version B better for real users?".

| Method | How | Watch-outs |
|---|---|---|
| Implicit feedback | thumbs up/down, copy clicks, follow-up "that's wrong" | Low response rate; biased |
| Sampled LLM-judge on production traffic | Judge 1–5% of real answers for faithfulness | Cost; PII handling |
| **A/B test** | Split users (e.g. 90/10) between prompt/model A and B; compare metrics | Need enough traffic; sticky assignment per user |
| Shadow mode | B runs in background on same requests, not shown to users; compare offline | Double cost |
| Human eval | SMEs rate a weekly sample with a rubric | Slow, expensive — but the ground truth |

Simple sticky A/B assignment:

```python
import hashlib

def variant_for(user_id: str, b_percent: int = 10) -> str:
    bucket = int(hashlib.sha256(user_id.encode()).hexdigest(), 16) % 100
    return "B" if bucket < b_percent else "A"

print(variant_for("asha@example.com"))   # always the same for this user
```

Log `variant`, `prompt_version`, `model_id` with every request, so you can compare later.

**Human evaluation tips**: 2+ raters per item, clear rubric with examples, measure
inter-annotator agreement (e.g. Cohen's kappa), blind the raters to which variant produced the
answer, and use humans to **calibrate the LLM judge** rather than to grade everything.

### 3.5 Statistical sense (simple)

With 50 test cases, a change from 0.86 to 0.88 is probably **noise**. Rules of thumb:

- Report the **number of cases** next to every score.
- Look at **per-case diff**: how many cases got better vs worse.
- Use bootstrap confidence intervals for important decisions:

```python
import random, statistics

def bootstrap_ci(scores: list[float], n: int = 2000, alpha: float = 0.05) -> tuple[float, float]:
    means = sorted(statistics.mean(random.choices(scores, k=len(scores))) for _ in range(n))
    return means[int(n * alpha / 2)], means[int(n * (1 - alpha / 2)) - 1]

print(bootstrap_ci([1, 1, 0.5, 1, 0, 1, 1, 0.5, 1, 1]))   # e.g. (0.6, 0.95) -> wide! need more data
```

---

## Real-world FDE scenario

**Customer:** A large Indian insurance company. RAG assistant for 3,000 call-centre agents to
answer policy questions (health, motor, life).

**Situation:** The customer's team built a demo in 2 weeks. The business head liked it, but the
**compliance team blocked go-live**: "Show us it doesn't give wrong policy information."

**What you did**

1. **Week 1 — Define success** with compliance and business: faithfulness ≥ 0.95, correctness ≥ 0.85, must refuse questions about claims status (out of scope), must cite the policy clause.
2. **Golden set**: 3 senior agents wrote 120 Q&A from real call transcripts; you generated 200 synthetic Q&A from policy PDFs; SMEs reviewed and kept 140. Added 40 out-of-scope and 20 adversarial cases. Total 300.
3. **Baseline**: faithfulness 0.81, correctness 0.72. Reading failures showed: (a) tables in PDFs were chunked badly → wrong premium numbers; (b) the model mixed health and motor policies.
4. **Experiments** (one change at a time):

| Change | Faithfulness | Correctness | Notes |
|---|---|---|---|
| Baseline | 0.81 | 0.72 | |
| Better PDF parsing for tables | 0.86 | 0.79 | Retrieval fix |
| Metadata filter by product line | 0.91 | 0.84 | Fewer mixed answers |
| Prompt: "answer only from context, cite clause" | 0.96 | 0.86 | |
| Switch to cheaper model | 0.95 | 0.85 | Saved 60% cost, accepted |

5. **Calibration**: compliance officers labelled 60 answers; LLM judge agreed on 54 (90%). Compliance accepted the judge for ongoing monitoring.
6. **CI gate** on every prompt change + nightly full run + Bedrock RAG evaluation report monthly for audit.

**Result:** Go-live approved. The eval report became the key document in the risk committee.

---

## Common mistakes & how to avoid them

| Mistake | Why it hurts | Fix |
|---|---|---|
| "Vibe check" on 5 questions | False confidence | Golden set of 50+ from day one |
| Only synthetic questions | Too easy, unlike real users | Mix with real/SME questions |
| One overall score | Can't tell retrieval vs generation problem | Separate retrieval and generation metrics |
| Judge with vague rubric ("rate 1–10") | Noisy, lenient scores | Anchored rubric, structured output, calibration |
| Same model as app and judge | Self-preference bias | Different/stronger judge; human calibration |
| Changing several things at once | Don't know what helped | One change per experiment |
| Not reading failures | Miss the root cause | Always review the worst 10–20 cases |
| No out-of-scope tests | App answers things it shouldn't | 10–15% of dataset out-of-scope |
| Eval set never updated | Drifts from real usage | Add production failures weekly |
| Dataset leaks into few-shot examples | Inflated scores | Keep eval set separate from prompt examples |
| Ignoring cost/latency in evals | Great answers too slow/expensive | Track them as metrics |

---

## Best practices / strategies

- **Write the eval set before you tune** — it's your contract with the customer.
- **Version everything**: dataset version, prompt version, model ID, judge prompt version.
- **Separate smoke (fast, PR) and full (nightly) suites.**
- **Use cheap deterministic checks first** (regex for citations, JSON validity, refusal phrases) — then LLM judges.
- **Calibrate judges with humans** and report agreement.
- **Store eval results** (S3 + Athena or a simple dashboard) to track trends.
- **Make evals part of the definition of done** for every change.
- **Share an eval report** with the customer each sprint — it builds trust and gets decisions faster.

---

## Hands-on labs

> Cost note: running a judge over 100 cases with a Sonnet-class model costs roughly US$0.50–2.
> Bedrock evaluation jobs charge for judge-model inference; human eval jobs have additional
> per-task charges. Delete S3 outputs when done.

### Lab 1 — Build a golden dataset (Easy)

Pick any 3–5 page public document (e.g. a company leave policy you write yourself). Create 40
test cases: 25 SME-style (write yourself), 10 synthetic (using 2.1), 5 out-of-scope.

**Acceptance criteria**
- `golden.jsonl` with `id, question, reference_answer, reference_contexts, tags`.
- At least 5 multi-hop questions (need two chunks).

<details><summary>Solution</summary>

Use `generate_qa()` per chunk, review each pair manually, fix wording, delete trivial ones.
For out-of-scope: `{"question": "What's the CEO's salary?", "reference_answer": "I don't have that information."}`. Tag each row (`in_scope`/`out_of_scope`, `single_hop`/`multi_hop`) so you can slice results later.
</details>

### Lab 2 — LLM judge + calibration (Medium)

Use `llm_judge.py` on 30 answers from your app. Label the same 30 yourself (0/0.5/1).

**Acceptance criteria**
- Agreement % between judge and you for faithfulness.
- One rubric improvement that increases agreement, with before/after numbers.

<details><summary>Solution</summary>

```python
agree = sum(1 for h, j in zip(human, judge_scores) if h == j) / len(human)
```
Typical improvements: add 2 few-shot examples (one 0, one 1), add "numbers must match exactly",
and clarify how to score "I don't know" answers. Expect agreement to move from ~70% to ~85–90%.
</details>

### Lab 3 — RAGAS on your RAG app (Medium)

Run RAGAS with Bedrock models over your golden set.

**Acceptance criteria**
- Report with faithfulness, answer relevancy, context precision, context recall.
- One experiment (e.g. change top-k from 3 to 6) and its effect on context recall and precision.

<details><summary>Solution</summary>

Convert each case to `{user_input, retrieved_contexts, response, reference}`. Usually increasing
top-k raises context recall but lowers context precision, and sometimes lowers faithfulness
(more noise). Choose k based on the best end-to-end correctness, not one metric.
</details>

### Lab 4 — CI eval gate (Medium)

Add the pytest gate from 3.2 to a GitHub repo with OIDC-based AWS auth.

**Acceptance criteria**
- A PR that breaks the prompt (e.g. removes "answer only from context") fails CI.
- A PR that only fixes a typo passes.

<details><summary>Solution</summary>

Create an IAM OIDC provider for `token.actions.githubusercontent.com` and a role with trust
condition on your repo (`repo:<org>/<repo>:pull_request`), permissions only for
`bedrock:InvokeModel` on the needed models. Use the workflow in 3.2. Save the main-branch
results as `eval_baseline.json` after each merge (nightly job).
</details>

### Lab 5 — Bedrock RAG evaluation job (Hard)

Run a Bedrock Knowledge Base "retrieve and generate" evaluation job on 20 questions.

**Acceptance criteria**
- Job completes; you can explain each metric in the report.
- Compare with your own harness results for the same questions; explain differences.

<details><summary>Solution</summary>

Upload JSONL in the documented format to S3, create an IAM role with S3 read/write and Bedrock
invoke + KB retrieve permissions, then in console: Evaluations → RAG → create, select KB,
generator model, judge model, metrics. Differences come from different judge prompts and metric
definitions — that's normal; track trends, not absolute equality across tools.
</details>

---

## Interview questions

<details><summary>1. Why is evaluation the most important skill for shipping GenAI to production?</summary>

Without evals you cannot prove quality, compare models, change prompts safely, or get risk sign-off.
Evals convert subjective opinions into measured numbers, catch regressions, and make iteration fast.
They are also the basis for cost optimisation (choosing a cheaper model with evidence).
</details>

<details><summary>2. Explain faithfulness vs answer correctness vs context recall.</summary>

Faithfulness: are the answer's claims supported by retrieved context (hallucination check).
Correctness: does the answer match the ground-truth reference. Context recall: did retrieval fetch
all information needed for the reference answer. An answer can be faithful but incorrect (retrieval
missed the right chunk) or correct but unfaithful (model used its own knowledge).
</details>

<details><summary>3. How do you build a golden dataset for a new customer?</summary>

Workshops with SMEs to write real questions and answers; sample production/historical queries;
generate synthetic Q&A from documents and have SMEs review; add out-of-scope and adversarial cases;
tag by category/difficulty; version it; keep growing with production failures.
</details>

<details><summary>4. What are the risks of LLM-as-judge and how do you mitigate them?</summary>

Position, verbosity, self-preference and leniency bias; inconsistency. Mitigate with anchored
rubrics, structured output, reasoning before score, temperature 0, different/stronger judge,
swapping order in pairwise comparisons, and calibration against human labels.
</details>

<details><summary>5. How would you add prompt regression testing to CI?</summary>

Prompts in Git; a smoke eval set runs on each PR with temperature 0; compute metrics; fail the build
if absolute thresholds are not met or metrics drop beyond a tolerance from the baseline; run a full
suite nightly; store results for trends. Use OIDC for AWS credentials.
</details>

<details><summary>6. What does Amazon Bedrock offer for evaluation?</summary>

Model evaluation jobs (automatic metrics, LLM-as-a-judge, human evaluation with work teams) and RAG
evaluation for Knowledge Bases (retrieval-only or retrieve-and-generate) with LLM-judge metrics such
as correctness, completeness, faithfulness, context relevance/coverage and responsible-AI metrics.
You can also bring your own responses to evaluate non-Bedrock systems.
</details>

<details><summary>7. How do you evaluate an agent rather than a RAG app?</summary>

Evaluate task success, tool selection and argument accuracy, trajectory efficiency (steps, tokens,
latency), and safety constraints (forbidden actions). Use mock tools for repeatability and score
the final answer with a judge too.
</details>

<details><summary>8. Your new prompt improves the average score from 0.86 to 0.88 on 50 cases. Ship it?</summary>

Not on that alone — likely within noise. Check per-case wins/losses, run multiple times, compute a
confidence interval, check slices (e.g. out-of-scope), cost and latency. If neutral-or-better
everywhere and no critical regressions, ship behind an A/B test and monitor.
</details>

---

## Self-check

1. Which metric tells you the retriever missed needed information?
2. Name three properties of a good LLM-judge rubric.
3. Why should 10–15% of your dataset be out-of-scope questions?
4. What is shadow mode and when would you use it?
5. What should happen in CI when faithfulness drops from 0.95 to 0.90 after a prompt change?

<details><summary>Answers</summary>

1. Context recall.
2. Anchored score definitions, structured output, reasoning before score (also: examples, temperature 0).
3. To test that the app refuses or says "I don't know" instead of hallucinating.
4. Running a new version on real traffic in the background without showing results to users; for safe comparison of a risky change.
5. The build fails (regression beyond tolerance); the developer reads failing cases and fixes before merge.
</details>

---

## Further reading

- Amazon Bedrock Evaluations overview: https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation.html
- Bedrock model evaluation with LLM-as-a-judge: https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation-judge.html
- Bedrock RAG (Knowledge Base) evaluation: https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation-kb.html
- Bedrock `CreateEvaluationJob` API: https://docs.aws.amazon.com/bedrock/latest/APIReference/API_CreateEvaluationJob.html
- RAGAS documentation: https://docs.ragas.io/
- GitHub Actions — configuring OpenID Connect in AWS: https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services
- AWS Prescriptive Guidance — Generative AI lifecycle / evaluation: https://docs.aws.amazon.com/prescriptive-guidance/
