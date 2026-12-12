# 10 — Evals (Evaluating LLM and RAG Apps)

Measure the quality of an LLM app with a golden dataset, deterministic metrics, LLM-as-a-judge, RAG metrics, regression gates and Amazon Bedrock Evaluations.

## What is it?

An **eval** is an automated test for an AI app. You keep a fixed list of questions with known good answers (the **golden dataset**), run your app on it, and score the answers with **metrics**.

Analogy: a teacher keeps the same exam paper with an answer key. Every time a student (your prompt, model, or retriever) changes, the student takes the same exam, so you can compare scores fairly.

## Why use it? / What problem does it solve?

- LLM output changes when you edit a prompt, switch models or re-chunk documents. Without evals you only *feel* it is better.
- Evals catch **hallucinations**, **regressions**, and **retrieval misses** before customers do.
- Numbers let you make trade-offs, for example "the cheaper prompt saves 51% tokens but loses 35 points of key facts".
- Customers ask an FDE "how do we know it is good enough for production?" Evals give the answer.

## When to use / when NOT to use

| Use evals when... | Do NOT rely only on evals when... |
|---|---|
| You change a prompt, model, temperature, chunking or retriever | The golden set is tiny or not like real traffic (it will mislead you) |
| You compare two models (cost and quality) before a migration | The judge model is not calibrated against human labels |
| You need a CI gate before releasing | You need to measure business value (use A/B tests and user feedback too) |
| You debug a RAG system (retrieval vs generation) | Safety and red-teaming are needed (add adversarial test sets and guardrails) |

## Key concepts

| Concept | Meaning | AWS mapping |
|---|---|---|
| Golden dataset | Questions + expected answers + labels (category, relevant doc ids, answerable) | JSONL in S3 for Bedrock Evaluations |
| Exact Match / Token F1 | Strict string equality / word-overlap score (SQuAD) | Builtin.Accuracy (automatic model eval) |
| Keyword recall | Did the answer include the must-have facts? | Custom metric |
| Refusal correctness | Says "I don't know" only for out-of-scope questions | Builtin.Refusal (LLM-as-judge) |
| LLM-as-a-judge | A strong LLM grades with a rubric and returns JSON | Bedrock model evaluation with `evaluatorModelConfig` |
| Faithfulness | Answer claims are supported by the context (no hallucination) | Builtin.Faithfulness, Guardrails contextual grounding |
| Hit rate@k, MRR | Did retrieval find a relevant doc, and how high was it ranked? | Bedrock KB RAG evaluation (retrieve only) |
| Context precision / recall | Relevant share of retrieved chunks / share of needed chunks found | Builtin.ContextRelevance, Builtin.ContextCoverage |
| Regression gate | Thresholds + max allowed drop vs baseline | CodePipeline / GitHub Actions step |

## How it works

```
 golden_dataset.jsonl ──► System under test (retriever + prompt vX + LLM) ──► answers
         │                                                                     │
         │ expected answers, keywords, relevant_doc_ids                        ▼
         └──────────────────────────────────────────────►  METRICS
                                                    ├─ deterministic: EM, F1, keyword recall, refusal
                                                    ├─ LLM judge: faithfulness, relevance, correctness (JSON)
                                                    └─ retrieval: hit@k, MRR, context precision/recall
                                                                     │
                                                                     ▼
                                    per-category report ──► quality gate (PASS/FAIL) ──► CI / release
```

## Files in this lab

| Script | What it teaches |
|---|---|
| `data\golden_dataset.jsonl` | 20 test items (16 answerable, 4 unanswerable) with category, keywords, relevant doc ids |
| `data\knowledge_base.jsonl` | 10 small policy documents for the RAG system under test |
| `eval_lib.py` | Shared helpers: tiny RAG QA system, versioned prompts, metric functions |
| `01_golden_dataset_and_basic_metrics.py` | EM, token F1, keyword recall, refusal correctness, per-category table |
| `02_llm_as_judge.py` | Rubric prompts with tags, robust JSON parsing, aggregation, human-review flags |
| `03_rag_metrics.py` | Hit rate@k, MRR, context precision/recall, effect of k, retrieval vs generation root cause, RAGAS mapping |
| `04_regression_testing_prompts.py` | Baseline vs candidate prompts, diff table, PASS/FAIL quality gate |
| `test_prompt_quality.py` | The same checks as pytest tests for CI (also runs without pytest) |
| `05_bedrock_model_evaluation.py` | Bedrock dataset formats + `create_evaluation_job` for model eval and RAG eval (dry-run) |

## How to run

```powershell
# from the repo root
python 10-evals\01_golden_dataset_and_basic_metrics.py
python 10-evals\02_llm_as_judge.py
python 10-evals\03_rag_metrics.py
python 10-evals\04_regression_testing_prompts.py
python 10-evals\05_bedrock_model_evaluation.py

# evals as tests (pytest is NOT installed by default: pip install pytest)
python -m pytest 10-evals -q
python 10-evals\test_prompt_quality.py      # built-in runner, no pytest needed

# switch to real Bedrock models
aws sso login --profile <profile>
$env:GENAI_BACKEND="bedrock"; $env:AWS_PROFILE="<profile>"
# for a real evaluation job also set:
$env:EVAL_ROLE_ARN="arn:aws:iam::<acct>:role/<role>"; $env:EVAL_S3_BUCKET="<bucket>"; $env:BEDROCK_KB_ID="<kb-id>"
```

## Sample output

Real output in mock mode (trimmed):

```
[Step 4] Per-category summary            (01_golden_dataset_and_basic_metrics.py)
category     | n  | EM   | F1   | KwRecall | RefusalAcc
-------------+----+------+------+----------+-----------
account      | 4  | 0.00 | 0.54 | 1.00     | 1.00
payments     | 3  | 0.00 | 0.43 | 0.67     | 1.00
refunds      | 4  | 0.00 | 0.48 | 0.75     | 1.00
shipping     | 4  | 0.00 | 0.43 | 0.75     | 1.00
support      | 1  | 0.00 | 0.81 | 1.00     | 1.00
unanswerable | 4  | 0.75 | 0.75 | 1.00     | 0.75
OVERALL      | 20 | 0.15 | 0.54 | 0.85     | 0.95
q18  | unanswerable | 0  | 0.00 | 1.00  | WRONG   | Orders below Rs 499 pay a standard shipping fee of Rs 40.

[Step 3] Aggregate judge scores (1-5)    (02_llm_as_judge.py)
metric       | mean | % scored >=4
faithfulness | 5.00 | 100%
relevance    | 3.00 | 0%
correctness  | 2.70 | 30%
  Items flagged for human review (any score <= 2): ['q01', 'q03', 'q05', 'q09']

[Step 2] Effect of k (top-k documents sent to the LLM)    (03_rag_metrics.py)
k | HitRate | MRR  | CtxPrecision | CtxRecall | Precision@k
1 | 0.94    | 0.94 | 0.94         | 0.91      | 0.94
3 | 1.00    | 0.96 | 0.96         | 1.00      | 0.35
  Summary: {'OK': 13, 'RETRIEVAL miss': 1, 'GENERATION issue': 2}

version | TokenF1 | KwRecall | RefusalAcc | avg tokens    (04_regression_testing_prompts.py)
v1      | 0.54    | 0.85     | 0.95       | 204
v2      | 0.51    | 0.50     | 0.90       | 100
v3      | 0.54    | 0.85     | 0.95       | 208
  QUALITY GATE for v2: FAIL   (token change: -51%)
    - kw=0.50 is below minimum 0.75
    - kw dropped by 0.350 (allowed 0.03)
  QUALITY GATE for v3: PASS   (token change: +2%)

PASS  test_golden_dataset_is_valid       (test_prompt_quality.py)
PASS  test_metric_functions
PASS  test_production_prompt_meets_quality_bar
PASS  test_refuses_unanswerable_questions

[Step 2: Model evaluation (LLM-as-judge)]  bedrock.create_evaluation_job(**request)   (05)
  DRY-RUN (set AWS credentials + EVAL_ROLE_ARN + EVAL_S3_BUCKET [+ BEDROCK_KB_ID] to run for real)
  { "jobName": "shopeasy-model-eval-...", "applicationType": "ModelEvaluation", ... }
```

Notice: the mock answers are always "faithful" (it copies sentences from the context) but not always *correct* — q09 failed because retrieval ranked the refund doc above the payments doc. That is exactly the kind of insight evals give you.

## Real-world use cases

- **Model migration**: a bank moves from Claude 3 Haiku to Amazon Nova Lite to cut cost. The FDE runs the same golden set on both and shows per-category scores before the switch.
- **RAG go-live**: an insurance knowledge assistant must not invent policy terms. Faithfulness + refusal metrics are the release criteria.
- **Prompt CI**: a retail chatbot team adds `pytest` eval tests to GitHub Actions/CodeBuild; prompt PRs are blocked if keyword recall drops.
- **Retrieval tuning**: hit rate@k and MRR show whether to add hybrid search or a reranker (Bedrock KB reranking) instead of changing the prompt.
- **Managed evals**: a customer without ML engineers uses Bedrock Evaluations (LLM-as-judge) and compares jobs in the console.

## Best practices & common mistakes

- ✅ Build the golden set from **real user questions**; include edge cases and unanswerable questions.
- ✅ Report **per category** — an average can hide a broken category.
- ✅ Separate **retrieval** metrics from **generation** metrics to find the root cause.
- ✅ Use temperature 0, version your prompts and datasets, and store every run's results.
- ✅ Calibrate the LLM judge against human labels; use a stronger or different model as judge.
- ❌ Using only exact match for free text (almost always 0).
- ❌ Trusting the judge's raw text — always parse JSON robustly and count parse failures.
- ❌ Tuning on the test set until it is perfect (overfitting); keep a hidden hold-out set.
- ❌ Gates on single items — LLMs are noisy; gate on averages with a small tolerance.

## Exercises

1. Add 5 new golden items for a new category `warranty` (D9). Hint: fill `relevant_doc_ids` and `keywords`; rerun 01 and 03.
2. Make retrieval fix q09. Hint: add a keyword (BM25-style) score to `RagQA.retrieve` and combine it with cosine (hybrid search).
3. Add a `conciseness` judge rubric to 02 that penalises answers longer than 2 sentences. Hint: add an entry to `RUBRICS`.
4. Create prompt `v4` that adds "Answer in one sentence" and run 04. Does the gate pass? Why?
5. Add a test to `test_prompt_quality.py` that fails if any answer contains a phone number not present in the context. Hint: regex `\d{4}-\d{3}-\d{4}`.

## Interview questions

1. **Why is exact match a poor metric for LLM answers?** Correct answers can use different words; EM gives 0. Use token F1, keyword/fact recall or an LLM judge.
2. **How do you know if a bad RAG answer is a retrieval or a generation problem?** Label relevant docs; check context recall/hit rate. If the right doc was retrieved but the answer is wrong, it is generation.
3. **What are the risks of LLM-as-a-judge?** Bias (length, position, self-preference), inconsistency, cost. Mitigate with clear rubrics, JSON output, temperature 0, a stronger judge, and human calibration.
4. **What is the difference between context precision and context recall?** Precision: how much of what you retrieved is relevant (and ranked high). Recall: how much of what is needed you actually retrieved.
5. **How would you put evals into CI/CD?** A small golden set runs as tests on every PR with thresholds and a max-drop rule vs baseline; a bigger set runs nightly; results are stored for trend dashboards.
6. **What does Amazon Bedrock Evaluations offer?** Managed model evaluation (automatic, LLM-as-judge, human) and Knowledge Base RAG evaluation, with JSONL datasets in S3, built-in metrics and console comparisons; BYOI lets you evaluate responses from any app.
