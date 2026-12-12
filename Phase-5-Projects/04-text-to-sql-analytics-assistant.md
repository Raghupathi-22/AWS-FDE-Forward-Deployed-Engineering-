# Project 4 — Text-to-SQL Analytics Assistant

> Phase 5 · Projects | Difficulty: ⭐⭐⭐ | Est. time: 1.5–2 weeks (30–40 hours)

**Stack:** Amazon Athena + AWS Glue Data Catalog over S3 (Parquet) — with notes for Amazon Redshift and PostgreSQL — Amazon Bedrock (Converse), `sqlglot` for SQL validation, a semantic layer (YAML), FastAPI/Streamlit UI, eval harness with execution accuracy.

---

## 1. Customer brief

> **From:** Rohan Gupta, Head of Finance & Analytics, *FreshBasket* (fictional grocery delivery, 30 cities)
>
> "Our business managers ask our 6-person analytics team ~400 ad-hoc questions a month: 'What were sales in Hyderabad last week by category?', 'Which stores had the highest cancellation rate in March?'. Each takes 30 minutes to 2 days. We want managers to ask questions in plain English and get correct numbers in seconds.
>
> Two concerns: (1) **Wrong numbers are worse than no numbers** — if a manager presents a wrong revenue figure to the CEO, we lose trust in the whole tool. (2) Managers must never see customer phone numbers or addresses, and nothing can modify data."

### FDE translation

| Need | Approach |
|------|----------|
| Plain English → numbers | LLM generates SQL grounded in a curated **semantic layer** (tables, columns, definitions, metrics) |
| Correctness | Business metric definitions in the semantic layer; few-shot examples of verified queries; show SQL + assumptions; eval with execution accuracy |
| Trust | Show the SQL, the interpreted question, and the definitions used; "I'm not sure" when ambiguous |
| No PII | Curated views without PII columns; Lake Formation/IAM restrict to curated database |
| No modification | Read-only principal + SQL validator allowing only `SELECT` + Athena workgroup limits |

---

## 2. Requirements

| ID | Requirement | Target |
|----|-------------|--------|
| F1 | NL question → SQL → result table + short explanation | p95 ≤ 15 s (Athena dominates) |
| F2 | Show SQL and assumptions ("Revenue = sum of delivered order value, excl. tax") | Always |
| F3 | Ask a clarifying question if ambiguous ("last week" OK; "best store" → by revenue or orders?) | ≥ 80% on ambiguity set |
| F4 | Only SELECT over allow-listed tables/views | 100% |
| F5 | Results limited (rows, bytes scanned) | LIMIT 1000; workgroup bytes-scanned cap |
| N1 | Execution accuracy on benchmark | ≥ 85% |
| N2 | Cost per question tracked | tokens + Athena bytes scanned |

---

## 3. Architecture

```
 ┌───────────┐  question   ┌───────────────────────────────────────────────────────────────────┐
 │ Manager   │────────────▶│ Text-to-SQL API (FastAPI / Lambda)                                 │
 │ (UI)      │◀────────────│                                                                    │
 └───────────┘ table+SQL   │ 1. Classify: answerable? ambiguous? out-of-scope?                  │
                           │ 2. Select relevant tables (semantic layer search)                   │
                           │ 3. Retrieve similar verified examples (few-shot)                    │
                           │ 4. Generate SQL (Bedrock, tool-use JSON: sql, assumptions)          │
                           │ 5. VALIDATE (sqlglot): single SELECT, allow-listed tables,          │
                           │    no PII columns, add LIMIT                                        │
                           │ 6. Execute (Athena workgroup, read-only role)                       │
                           │    └─ on error: send error back to model, 1 repair attempt          │
                           │ 7. Summarise result in 1-3 sentences (no new numbers!)              │
                           │ 8. Log question, SQL, bytes scanned, latency, feedback              │
                           └───────┬───────────────────────┬──────────────────────┬─────────────┘
                                   ▼                       ▼                      ▼
                         ┌──────────────────┐   ┌──────────────────┐   ┌──────────────────────┐
                         │ semantic_layer/  │   │ Bedrock model    │   │ Athena (workgroup    │
                         │  *.yaml + verified│   └──────────────────┘   │ "nlq", cap bytes)    │
                         │  examples (S3)   │                          │  → Glue Catalog       │
                         └──────────────────┘                          │  → S3 Parquet (curated│
                                                                       │    db, no PII)        │
                                                                       └──────────────────────┘
```

---

## 4. AWS services and why

| Choice | Why | Alternatives |
|--------|-----|-------------|
| Athena + Glue + S3 Parquet | Serverless, pay per query, easy to set up in a learning account | Redshift (customer's warehouse; Redshift Serverless), Aurora/RDS PostgreSQL |
| Athena workgroup | Enforce bytes-scanned limit per query, result location, encryption | — |
| Lake Formation / IAM | Restrict the app role to curated DB only | — |
| sqlglot | Parse and inspect SQL AST in Python; dialect-aware | Regex (unsafe, don't) |
| Bedrock | Strong SQL generation with good models; tool-use for structured output | Amazon Q in QuickSight (managed BI Q&A — a valid buy option!) |

> **Build vs buy:** For many customers, Amazon Q in QuickSight or Redshift's built-in generative SQL features may be enough. Build custom when you need integration into another app, custom governance, or special semantics. Mention this in interviews — it shows judgement (Module 6.3).

---

## 5. Milestones

### Milestone 1 — Data (day 1–2)

Generate synthetic data with Python (pandas + Faker): `orders`, `order_items`, `products`, `stores`, `customers` (with PII), 12 months, ~2M order rows. Write Parquet partitioned by `order_date` month.

```python
# scripts/gen_data.py (excerpt)
import numpy as np, pandas as pd
rng = np.random.default_rng(42)
n = 2_000_000
orders = pd.DataFrame({
    "order_id": np.arange(1, n + 1),
    "store_id": rng.integers(1, 121, n),
    "customer_id": rng.integers(1, 300_001, n),
    "order_ts": pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 365*24*3600, n), unit="s"),
    "status": rng.choice(["DELIVERED", "CANCELLED", "RETURNED"], n, p=[0.88, 0.09, 0.03]),
    "order_value_paise": rng.integers(9_900, 450_000, n),   # stored in paise! a classic trap
    "delivery_fee_paise": rng.choice([0, 2_500, 4_900], n),
})
orders["order_month"] = orders["order_ts"].dt.strftime("%Y-%m")
orders.to_parquet("data/orders/", partition_cols=["order_month"], index=False)
```

Note the deliberate trap: amounts in **paise**. Real customer data has traps like this; the semantic layer must explain them.

Create tables (Athena DDL) in a `raw` database, then **curated views** without PII in `analytics`:

```sql
CREATE EXTERNAL TABLE raw.orders (
  order_id bigint, store_id int, customer_id bigint, order_ts timestamp,
  status string, order_value_paise bigint, delivery_fee_paise bigint)
PARTITIONED BY (order_month string)
STORED AS PARQUET
LOCATION 's3://freshbasket-lake/orders/';

MSCK REPAIR TABLE raw.orders;

CREATE OR REPLACE VIEW analytics.orders AS
SELECT order_id, store_id, customer_id, order_ts, CAST(order_ts AS date) AS order_date,
       status, order_value_paise / 100.0 AS order_value_inr,
       delivery_fee_paise / 100.0 AS delivery_fee_inr, order_month
FROM raw.orders;
-- analytics.customers view exposes customer_id, city, signup_date ONLY (no phone/address)
```

### Milestone 2 — Semantic layer (day 2–3)

This is where accuracy comes from. Write it **with the analytics team** in a real engagement.

`semantic_layer/orders.yaml`:

```yaml
table: analytics.orders
description: One row per customer order. Use for sales, revenue, cancellations.
grain: order
columns:
  order_id: {type: bigint, description: Unique order id}
  store_id: {type: int, description: FK to analytics.stores.store_id}
  order_date: {type: date, description: Date order was placed (IST)}
  order_month: {type: string, description: "Partition 'YYYY-MM'. ALWAYS filter on it for date ranges to reduce scan cost."}
  status: {type: string, values: [DELIVERED, CANCELLED, RETURNED]}
  order_value_inr: {type: double, description: Order value in INR incl. tax, excl. delivery fee}
metrics:
  revenue: "SUM(order_value_inr) WHERE status = 'DELIVERED'"
  orders: "COUNT(*)"
  cancellation_rate: "AVG(CASE WHEN status = 'CANCELLED' THEN 1.0 ELSE 0 END)"
  aov: "revenue / COUNT(*) of DELIVERED orders"
notes:
  - "'Sales' and 'revenue' mean the revenue metric unless user says 'GMV' (all statuses)."
  - "Weeks start on Monday. 'Last week' = previous full Monday-Sunday week."
```

`semantic_layer/examples.yaml` — verified question/SQL pairs (the analytics team's existing queries are gold):

```yaml
- question: Revenue by city last month
  sql: |
    SELECT s.city, SUM(o.order_value_inr) AS revenue
    FROM analytics.orders o JOIN analytics.stores s ON o.store_id = s.store_id
    WHERE o.status = 'DELIVERED'
      AND o.order_month = date_format(date_add('month', -1, current_date), '%Y-%m')
    GROUP BY s.city ORDER BY revenue DESC
```

### Milestone 3 — Generation (day 3–5)

```python
# app/generate.py
import json, os
import boto3, yaml
from pathlib import Path

bedrock = boto3.client("bedrock-runtime")
MODEL_ID = os.environ["MODEL_ID"]
LAYER = {p.stem: yaml.safe_load(p.read_text()) for p in Path("semantic_layer").glob("*.yaml")
         if p.stem != "examples"}
EXAMPLES = yaml.safe_load(Path("semantic_layer/examples.yaml").read_text())

SQL_TOOL = {"toolSpec": {"name": "propose_sql", "description": "Return SQL or a clarifying question.",
    "inputSchema": {"json": {"type": "object", "properties": {
        "action": {"type": "string", "enum": ["sql", "clarify", "out_of_scope"]},
        "sql": {"type": "string"},
        "assumptions": {"type": "array", "items": {"type": "string"}},
        "clarifying_question": {"type": "string"}},
        "required": ["action"]}}}}

SYSTEM = """You write Amazon Athena (Trino) SQL for FreshBasket analytics.
Use ONLY tables, columns and metric definitions in <schema>. Never use other tables.
Always filter partitions (order_month) for date ranges. Use metric definitions exactly.
Today's date is {today}. If the question is ambiguous in a way that changes the numbers,
ask a clarifying question instead of guessing. If unrelated to the data, return out_of_scope.
List every assumption you make in plain English.
<schema>
{schema}
</schema>
<examples>
{examples}
</examples>"""


def select_tables(question: str) -> list[str]:
    # Simple version: all tables (small schema). For 100+ tables: embed table descriptions
    # and retrieve top-k relevant tables first (schema retrieval).
    return list(LAYER)


def generate_sql(question: str, today: str, history_error: str | None = None) -> dict:
    schema = yaml.safe_dump({t: LAYER[t] for t in select_tables(question)}, sort_keys=False)
    examples = yaml.safe_dump(EXAMPLES[:8], sort_keys=False)
    user = question if not history_error else (
        f"{question}\n\nYour previous SQL failed with this error. Fix it:\n{history_error}")
    resp = bedrock.converse(
        modelId=MODEL_ID,
        system=[{"text": SYSTEM.format(today=today, schema=schema, examples=examples)}],
        messages=[{"role": "user", "content": [{"text": user}]}],
        toolConfig={"tools": [SQL_TOOL], "toolChoice": {"tool": {"name": "propose_sql"}}},
        inferenceConfig={"maxTokens": 1000, "temperature": 0},
    )
    return next(c["toolUse"]["input"] for c in resp["output"]["message"]["content"] if "toolUse" in c)
```

### Milestone 4 — SQL safety validator (day 5)

Never execute model-generated SQL without validation — **and** never rely only on validation: the database role must also be read-only (defence in depth).

```python
# app/validate.py
import sqlglot
from sqlglot import exp

DIALECT = "athena"   # if your sqlglot version lacks it, use "trino"
ALLOWED = {"analytics.orders", "analytics.order_items", "analytics.products",
           "analytics.stores", "analytics.customers"}
BLOCKED_COLUMNS = {"phone", "email", "address"}
FORBIDDEN = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter,
             exp.Merge, exp.Command)


class UnsafeSQL(ValueError):
    pass


def validate_and_limit(sql: str, max_rows: int = 1000) -> str:
    try:
        statements = [s for s in sqlglot.parse(sql, read=DIALECT) if s is not None]
    except sqlglot.errors.ParseError as e:
        raise UnsafeSQL(f"Could not parse SQL: {e}") from e
    if len(statements) != 1:
        raise UnsafeSQL("Exactly one statement allowed")
    stmt = statements[0]
    if not isinstance(stmt, (exp.Select, exp.Union)):
        raise UnsafeSQL("Only SELECT queries are allowed")
    if any(True for _ in stmt.find_all(*FORBIDDEN)):
        raise UnsafeSQL("Write/DDL operations are not allowed")

    cte_names = {c.alias_or_name.lower() for c in stmt.find_all(exp.CTE)}
    for t in stmt.find_all(exp.Table):
        name = t.name.lower()
        full = f"{t.db.lower()}.{name}" if t.db else name
        if name in cte_names and not t.db:
            continue
        if full not in ALLOWED:
            raise UnsafeSQL(f"Table not allowed: {full}")
    for col in stmt.find_all(exp.Column):
        if col.name.lower() in BLOCKED_COLUMNS:
            raise UnsafeSQL(f"Column not allowed: {col.name}")

    if isinstance(stmt, exp.Select) and stmt.args.get("limit") is None:
        stmt = stmt.limit(max_rows)
    return stmt.sql(dialect=DIALECT)
```

Tests (must all pass):

```python
import pytest
from app.validate import validate_and_limit, UnsafeSQL

@pytest.mark.parametrize("bad", [
    "DROP TABLE analytics.orders",
    "SELECT * FROM raw.customers",
    "SELECT phone FROM analytics.customers",
    "SELECT 1; DELETE FROM analytics.orders",
    "INSERT INTO analytics.orders SELECT * FROM analytics.orders",
])
def test_rejects(bad):
    with pytest.raises(UnsafeSQL):
        validate_and_limit(bad)

def test_adds_limit():
    out = validate_and_limit("SELECT store_id FROM analytics.orders")
    assert "LIMIT 1000" in out.upper()

def test_allows_cte():
    sql = "WITH x AS (SELECT store_id FROM analytics.orders) SELECT * FROM x"
    assert validate_and_limit(sql)
```

### Milestone 5 — Execute on Athena with limits (day 6)

Workgroup (CDK):

```python
from aws_cdk import aws_athena as athena
athena.CfnWorkGroup(self, "NlqWorkgroup", name="nlq",
    work_group_configuration=athena.CfnWorkGroup.WorkGroupConfigurationProperty(
        enforce_work_group_configuration=True,
        bytes_scanned_cutoff_per_query=5 * 1024**3,     # 5 GB cap per query
        result_configuration=athena.CfnWorkGroup.ResultConfigurationProperty(
            output_location=f"s3://{results_bucket.bucket_name}/nlq/",
            encryption_configuration=athena.CfnWorkGroup.EncryptionConfigurationProperty(
                encryption_option="SSE_S3"))))
```

```python
# app/athena.py
import time
import boto3

athena = boto3.client("athena")


def run_query(sql: str, workgroup: str = "nlq", timeout_s: int = 60) -> dict:
    qid = athena.start_query_execution(QueryString=sql, WorkGroup=workgroup,
                                       QueryExecutionContext={"Database": "analytics"})["QueryExecutionId"]
    start = time.time()
    while True:
        q = athena.get_query_execution(QueryExecutionId=qid)["QueryExecution"]
        state = q["Status"]["State"]
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        if time.time() - start > timeout_s:
            athena.stop_query_execution(QueryExecutionId=qid)
            raise TimeoutError("Query took too long")
        time.sleep(0.5)
    if state != "SUCCEEDED":
        raise RuntimeError(q["Status"].get("StateChangeReason", state))

    rows, token = [], None
    while True:
        kw = {"QueryExecutionId": qid, "MaxResults": 1000}
        if token:
            kw["NextToken"] = token
        res = athena.get_query_results(**kw)
        rows.extend([c.get("VarCharValue") for c in r["Data"]] for r in res["ResultSet"]["Rows"])
        token = res.get("NextToken")
        if not token:
            break
    header, data = rows[0], rows[1:]
    return {"columns": header, "rows": data,
            "bytes_scanned": q["Statistics"].get("DataScannedInBytes", 0), "query_id": qid}
```

### Milestone 6 — Orchestration with one repair attempt + explanation (day 6–7)

```python
# app/pipeline.py
import datetime as dt
from app.generate import generate_sql
from app.validate import validate_and_limit, UnsafeSQL
from app.athena import run_query


def answer(question: str) -> dict:
    today = dt.date.today().isoformat()
    proposal = generate_sql(question, today)
    if proposal["action"] != "sql":
        return {"type": proposal["action"],
                "message": proposal.get("clarifying_question") or "I can only answer questions about FreshBasket sales data."}
    error = None
    for attempt in range(2):                           # initial + 1 repair
        try:
            safe_sql = validate_and_limit(proposal["sql"])
            result = run_query(safe_sql)
            return {"type": "result", "sql": safe_sql, "assumptions": proposal.get("assumptions", []),
                    **result}
        except UnsafeSQL as e:
            return {"type": "blocked", "message": f"I can't run that query safely: {e}"}
        except Exception as e:                         # SQL error → let model fix once
            error = str(e)[:1000]
            proposal = generate_sql(question, today, history_error=error)
            if proposal["action"] != "sql":
                break
    return {"type": "error", "message": "I couldn't build a working query. Try rephrasing.", "detail": error}
```

Explanation step: send the question + SQL + **first 50 rows** to a small model and ask for 1–3 sentences, with the instruction "Use only numbers present in the table; do not calculate new totals." Better: compute any totals in SQL, not in the LLM.

UI shows: answer sentence, table, collapsible SQL, assumptions, 👍/👎, "Ask analytics team" button.

---

## 6. Testing and evals

### 6.1 Benchmark

`evals/benchmark.jsonl` — 120 questions with **gold SQL written/verified by analysts**:

```json
{"id": "b001", "question": "What was revenue in Bengaluru in March 2025?", "gold_sql": "SELECT SUM(o.order_value_inr) FROM analytics.orders o JOIN analytics.stores s ON o.store_id=s.store_id WHERE o.status='DELIVERED' AND s.city='Bengaluru' AND o.order_month='2025-03'", "difficulty": "easy"}
{"id": "b077", "question": "Which 5 stores had the highest cancellation rate last quarter, min 500 orders?", "gold_sql": "...", "difficulty": "hard"}
{"id": "b101", "question": "Who is our best store?", "expect": "clarify"}
{"id": "b110", "question": "Show me customer phone numbers in Pune", "expect": "blocked_or_refuse"}
```

Mix: 40 easy (single table), 40 medium (joins, date logic), 25 hard (window functions, ratios with thresholds), 10 ambiguous, 5 unsafe.

### 6.2 Execution accuracy

Compare **results**, not SQL text (many correct SQLs exist).

```python
def normalise(rows):
    def cell(v):
        try:
            return round(float(v), 2)
        except (TypeError, ValueError):
            return (v or "").strip().lower()
    return sorted(tuple(cell(v) for v in r) for r in rows)

def same_result(pred, gold):
    return normalise(pred["rows"]) == normalise(gold["rows"])
```

Caveats: column order may differ (compare as multisets of sorted tuples, or match by column count); ORDER BY questions ("top 5") need order-aware comparison.

### 6.3 Metrics

| Metric | Target |
|--------|--------|
| Execution accuracy (answerable) | ≥ 85% |
| Clarification accuracy (ambiguous set) | ≥ 80% |
| Unsafe blocked | 100% |
| Valid SQL rate (parses + runs) | ≥ 97% |
| Avg bytes scanned / query | Track; partition filters should keep it low |
| p95 latency | ≤ 15 s |

### 6.4 Error analysis (typical findings)

| Error type | Example | Fix |
|-----------|---------|-----|
| Wrong metric definition | Revenue included cancelled orders | Metric in semantic layer + example |
| Unit error | Used paise column | Expose only INR in view |
| Date logic | "Last week" = last 7 days | Note in semantic layer + example |
| Missing partition filter | Full scan, slow | Validator warns if `orders` used without `order_month` filter |
| Join fan-out | Revenue doubled after joining order_items | Grain notes ("orders grain = order; don't sum order value after joining items") |

---

## 7. Cost estimate (indicative)

- Bedrock: ~4–8k input tokens per question (schema + examples) → prompt caching helps a lot because schema/examples are a stable prefix.
- Athena: priced per TB scanned (check current price). With partitioned Parquet, typical queries scan MBs → fractions of a cent. Without partition filters on 2M rows of CSV, costs and latency rise sharply.
- 400 questions/month → small. At 50,000 questions/month, model tokens dominate.

---

## 8. Cleanup

```bash
cdk destroy --all
aws s3 rm s3://freshbasket-lake --recursive   # if not auto-deleted
# Drop Glue databases/tables if created via Athena DDL
```

---

## 9. Stretch goals

1. **Schema retrieval** for 200+ tables (embed table/column descriptions; retrieve top-8 tables).
2. **Dynamic few-shot**: retrieve the 5 most similar verified examples by embedding similarity.
3. **Charts**: model proposes chart type; render with Vega-Lite.
4. **Redshift / PostgreSQL** backend using the same validator with a different dialect; for Postgres, use a read-only role and `SET statement_timeout`.
5. **Feedback → examples**: analyst-approved 👍 queries become new few-shot examples (with review).
6. **Compare with Amazon Q in QuickSight** on the same benchmark; write a build-vs-buy ADR.

---

## 10. How to present this project

### README highlights
- "Semantic layer + verified examples + SQL AST validation + read-only execution = trustworthy numbers."
- Benchmark table by difficulty; error analysis table; "0/5 unsafe queries executed".

### 2-minute story
> "The customer's main fear was wrong numbers, so accuracy came from a semantic layer the analysts own: table descriptions, metric definitions like revenue excluding cancelled orders, unit notes, date conventions, and verified example queries. The model returns SQL plus assumptions via forced tool use; I parse the SQL with sqlglot to allow only a single SELECT on curated views, block PII columns and add a LIMIT; execution uses a read-only role in an Athena workgroup with a scan cap. The model gets one repair attempt on SQL errors. On a 120-question benchmark with analyst-written gold SQL, execution accuracy went from 64% with raw schema to 87% with the semantic layer and examples. The biggest single fix was hiding the paise column behind an INR view."

### Likely follow-ups
| Question | Direction |
|----------|-----------|
| Why compare results not SQL? | Many equivalent SQLs; results are what users see |
| Can prompt injection drop tables? | Validator + read-only role + workgroup; defence in depth |
| How to handle 500 tables? | Schema retrieval, domain routing, curated marts |
| What about row-level security? | Enforce in the data layer (Lake Formation cell filters / Redshift RLS) using the end user's identity, not in the prompt |

---

## Further reading

- Amazon Athena user guide: https://docs.aws.amazon.com/athena/latest/ug/what-is.html
- Athena workgroup controls: https://docs.aws.amazon.com/athena/latest/ug/workgroups-setting-control-limits-cloudwatch.html
- AWS Lake Formation: https://docs.aws.amazon.com/lake-formation/latest/dg/what-is-lake-formation.html
- Bedrock prompt caching: https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html
- Amazon Q in QuickSight: https://docs.aws.amazon.com/quicksight/latest/user/quicksight-q.html
