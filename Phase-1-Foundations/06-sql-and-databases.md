# Module 1.6 — SQL & Relational Databases

> Phase 1 · Foundations | Level: Beginner → Advanced | Est. time: 16 hours

## Why this matters for an FDE

Enterprise customers keep their most valuable data in relational databases: orders, claims, accounts, tickets. A GenAI assistant is only useful if it can read the right rows fast and safely — "show the last 5 orders for this customer", "summarise tickets opened this week by product". You will write SQL to explore customer data on day one, design tables for chat history and feedback, debug a slow query that makes the assistant time out, use PostgreSQL with pgvector for RAG, and review LLM-generated SQL in text-to-SQL projects. Strong SQL makes you independent; weak SQL makes you wait for the customer's DBA.

## Learning objectives

- [ ] Write `SELECT` queries with filtering, sorting, `GROUP BY`, `HAVING` and all join types
- [ ] Use subqueries, CTEs (including recursive) and window functions
- [ ] Design normalized schemas with keys and constraints, and know when to denormalize
- [ ] Create the right indexes (B-tree, composite, partial, covering, GIN) for a query
- [ ] Read `EXPLAIN ANALYZE` plans and fix slow queries
- [ ] Use transactions, isolation levels and row locks correctly
- [ ] Use PostgreSQL features: `JSONB`, `UPSERT`, `RETURNING`, full-text search, pgvector
- [ ] Use SQLAlchemy 2.0 (Core and ORM) safely, avoiding N+1 queries and SQL injection
- [ ] Explain connection pooling, migrations and backups in production

---

## Part 1 — Basics

### 1.1 Relational model in simple words

A relational database is a set of **tables** (like Excel sheets with strict rules).

- A **row** is one record (one ticket).
- A **column** has a name and a **type** (`text`, `integer`, `timestamptz`).
- A **primary key** (PK) uniquely identifies a row (like an Aadhaar number for the row).
- A **foreign key** (FK) points to a row in another table (a ticket points to its customer).
- **Constraints** (`NOT NULL`, `UNIQUE`, `CHECK`) are rules the database enforces for you — even if the application has a bug.

SQL is **declarative**: you say *what* you want; the database's **query planner** decides *how* to get it.

### 1.2 Setup: PostgreSQL in Docker

```bash
docker run --name pg -e POSTGRES_PASSWORD=secret -e POSTGRES_DB=support -p 5432:5432 -d postgres:16
docker exec -it pg psql -U postgres -d support
```

Useful `psql` commands: `\dt` (list tables), `\d tickets` (describe), `\x` (expanded display), `\timing` (show query time), `\q` (quit).

### 1.3 Sample schema

We use this schema for the whole module: customers raise tickets; agents reply with messages; each LLM call is logged.

```sql
CREATE TABLE customers (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        text        NOT NULL,
    email       text        NOT NULL UNIQUE,
    tier        text        NOT NULL DEFAULT 'free' CHECK (tier IN ('free','pro','enterprise')),
    city        text,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE tickets (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  bigint      NOT NULL REFERENCES customers(id),
    subject      text        NOT NULL,
    body         text        NOT NULL,
    status       text        NOT NULL DEFAULT 'open' CHECK (status IN ('open','pending','closed')),
    priority     smallint    NOT NULL DEFAULT 3 CHECK (priority BETWEEN 1 AND 4),
    category     text,
    created_at   timestamptz NOT NULL DEFAULT now(),
    closed_at    timestamptz
);

CREATE TABLE messages (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id   bigint      NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    author      text        NOT NULL CHECK (author IN ('customer','agent','ai')),
    content     text        NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE llm_calls (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id      bigint REFERENCES tickets(id),
    model_id       text        NOT NULL,
    input_tokens   integer     NOT NULL,
    output_tokens  integer     NOT NULL,
    latency_ms     integer     NOT NULL,
    cost_usd       numeric(12,6) NOT NULL,
    created_at     timestamptz NOT NULL DEFAULT now()
);

INSERT INTO customers (name, email, tier, city) VALUES
 ('Asha Rao',    'asha@example.com',   'enterprise', 'Bengaluru'),
 ('Vikram Shah', 'vikram@example.com', 'pro',        'Mumbai'),
 ('Meera Iyer',  'meera@example.com',  'free',       'Chennai'),
 ('John Dsouza', 'john@example.com',   'pro',        NULL);

INSERT INTO tickets (customer_id, subject, body, status, priority, category, created_at, closed_at) VALUES
 (1, 'Card charged twice', 'I see two debits of 499', 'closed', 1, 'billing',   now() - interval '10 days', now() - interval '9 days'),
 (1, 'API latency high',   'p95 is 3 seconds',        'open',   2, 'technical', now() - interval '2 days',  NULL),
 (2, 'Refund pending',     'Refund not received',     'pending',2, 'billing',   now() - interval '5 days',  NULL),
 (2, 'Login fails',        'OTP never arrives',       'closed', 3, 'account',   now() - interval '20 days', now() - interval '18 days'),
 (3, 'How to export data', 'Need CSV export',         'open',   4, NULL,        now() - interval '1 day',   NULL);

INSERT INTO llm_calls (ticket_id, model_id, input_tokens, output_tokens, latency_ms, cost_usd) VALUES
 (1, 'claude-3-haiku',  820, 120, 640,  0.000355),
 (2, 'claude-3-sonnet', 1500, 400, 2900, 0.010500),
 (2, 'claude-3-haiku',  900, 150, 700,  0.000413),
 (3, 'claude-3-haiku',  700, 100, 590,  0.000300);
```

`timestamptz` stores an absolute moment (UTC internally). Always use it instead of `timestamp` for events. `numeric` is exact — use it for money.

### 1.4 SELECT, WHERE, ORDER BY, LIMIT

```sql
SELECT id, subject, priority
FROM tickets
WHERE status <> 'closed'
  AND priority <= 2
ORDER BY priority, created_at DESC
LIMIT 10;
```

Output:

```
 id |     subject      | priority
----+------------------+----------
  2 | API latency high |        2
  3 | Refund pending   |        2
```

Useful operators:

```sql
SELECT * FROM customers WHERE city IN ('Mumbai', 'Chennai');
SELECT * FROM customers WHERE city IS NULL;              -- NOT "= NULL"
SELECT * FROM tickets   WHERE subject ILIKE '%refund%';  -- case-insensitive (PostgreSQL)
SELECT * FROM tickets   WHERE created_at >= now() - interval '7 days';
SELECT * FROM llm_calls WHERE latency_ms BETWEEN 500 AND 1000;
SELECT DISTINCT category FROM tickets;
SELECT id, COALESCE(category, 'uncategorised') AS category FROM tickets;
SELECT id, CASE WHEN priority = 1 THEN 'P1' WHEN priority = 2 THEN 'P2' ELSE 'low' END AS p FROM tickets;
```

**NULL means "unknown".** `NULL = NULL` is not true, it is `NULL`. Use `IS NULL` / `IS DISTINCT FROM`. `COUNT(col)` skips NULLs; `COUNT(*)` counts rows.

### 1.5 Aggregation: GROUP BY and HAVING

```sql
SELECT category, count(*) AS n, round(avg(priority), 2) AS avg_priority
FROM tickets
GROUP BY category
HAVING count(*) >= 1
ORDER BY n DESC;
```

- `WHERE` filters **rows before** grouping.
- `HAVING` filters **groups after** grouping.

Order SQL is *evaluated* in (helps you reason about errors):

`FROM/JOIN → WHERE → GROUP BY → HAVING → SELECT → DISTINCT → ORDER BY → LIMIT`

That is why you cannot use a `SELECT` alias inside `WHERE`.

PostgreSQL extras: `count(*) FILTER (WHERE status = 'open')`, `string_agg(subject, ', ')`, `array_agg(id)`, `percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms)`.

```sql
SELECT model_id,
       count(*)                                                  AS calls,
       sum(cost_usd)                                             AS cost,
       percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms)  AS p95_ms
FROM llm_calls
GROUP BY model_id;
```

### 1.6 Joins

**Analogy:** two lists — customers and tickets. A join puts matching rows side by side using a key.

| Join | Returns |
|------|---------|
| `INNER JOIN` | Only rows with a match in both tables |
| `LEFT JOIN` | All rows from the left table, matched rows from the right (else NULLs) |
| `RIGHT JOIN` | Mirror of LEFT (rarely used; rewrite as LEFT) |
| `FULL OUTER JOIN` | All rows from both sides |
| `CROSS JOIN` | Every combination (careful!) |

```sql
-- Every customer with their number of open tickets (including customers with zero)
SELECT c.name, count(t.id) AS open_tickets
FROM customers c
LEFT JOIN tickets t
       ON t.customer_id = c.id
      AND t.status = 'open'          -- condition in ON keeps customers with no open tickets
GROUP BY c.id, c.name
ORDER BY open_tickets DESC, c.name;
```

Output:

```
    name     | open_tickets
-------------+--------------
 Asha Rao    |            1
 Meera Iyer  |            1
 John Dsouza |            0
 Vikram Shah |            0
```

Classic trap: putting `t.status = 'open'` in `WHERE` instead of `ON` turns the LEFT JOIN into an INNER JOIN (customers with no open tickets disappear).

**Anti-join** (rows with no match): customers who never raised a ticket:

```sql
SELECT c.* FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM tickets t WHERE t.customer_id = c.id);
```

Prefer `NOT EXISTS` over `NOT IN (subquery)`; `NOT IN` returns nothing if the subquery contains a NULL.

### 1.7 INSERT, UPDATE, DELETE

```sql
INSERT INTO messages (ticket_id, author, content)
VALUES (2, 'ai', 'Suggested reply: please share request IDs.')
RETURNING id, created_at;                       -- PostgreSQL: get generated values back

UPDATE tickets SET status = 'closed', closed_at = now()
WHERE id = 3
RETURNING id, status;

DELETE FROM messages WHERE created_at < now() - interval '2 years';
```

Always run a `SELECT` with the same `WHERE` first, and do risky changes inside a transaction (`BEGIN; ... ; ROLLBACK;` or `COMMIT;`).

---

## Part 2 — Intermediate

### 2.1 Subqueries and CTEs

A **CTE** (`WITH` clause) is a named temporary result — like writing intermediate steps on a whiteboard. It makes long queries readable.

```sql
-- Customers whose LLM spend is above the average customer spend
WITH spend AS (
    SELECT t.customer_id, sum(l.cost_usd) AS total_cost
    FROM llm_calls l
    JOIN tickets t ON t.id = l.ticket_id
    GROUP BY t.customer_id
),
avg_spend AS (
    SELECT avg(total_cost) AS avg_cost FROM spend
)
SELECT c.name, s.total_cost
FROM spend s
JOIN customers c ON c.id = s.customer_id
CROSS JOIN avg_spend a
WHERE s.total_cost > a.avg_cost;
```

**Recursive CTE** — for hierarchies (org charts, category trees, threaded replies):

```sql
CREATE TABLE categories (id int PRIMARY KEY, parent_id int REFERENCES categories(id), name text);
INSERT INTO categories VALUES (1, NULL, 'Support'), (2, 1, 'Billing'), (3, 2, 'Refunds'), (4, 1, 'Technical');

WITH RECURSIVE tree AS (
    SELECT id, name, parent_id, 1 AS depth, name::text AS path
    FROM categories WHERE parent_id IS NULL
    UNION ALL
    SELECT c.id, c.name, c.parent_id, t.depth + 1, t.path || ' > ' || c.name
    FROM categories c JOIN tree t ON c.parent_id = t.id
)
SELECT path, depth FROM tree ORDER BY path;
```

Output:

```
            path             | depth
-----------------------------+-------
 Support                     |     1
 Support > Billing           |     2
 Support > Billing > Refunds |     3
 Support > Technical         |     2
```

### 2.2 Window functions

A window function computes a value **across related rows without collapsing them** (unlike `GROUP BY`). Analogy: in a class photo, each student keeps their spot, but you can write "rank in class" under each face.

Syntax: `function() OVER (PARTITION BY ... ORDER BY ... [frame])`

```sql
-- Rank each customer's tickets by recency; get the latest ticket per customer
SELECT *
FROM (
    SELECT t.id, t.customer_id, t.subject, t.created_at,
           row_number() OVER (PARTITION BY t.customer_id ORDER BY t.created_at DESC) AS rn
    FROM tickets t
) x
WHERE rn = 1;
```

```sql
-- Running cost and 3-call moving average latency per model
SELECT id, model_id, cost_usd,
       sum(cost_usd)  OVER (PARTITION BY model_id ORDER BY id)                           AS running_cost,
       avg(latency_ms) OVER (PARTITION BY model_id ORDER BY id
                             ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)                     AS moving_avg_ms,
       latency_ms - lag(latency_ms) OVER (PARTITION BY model_id ORDER BY id)              AS delta_ms
FROM llm_calls
ORDER BY model_id, id;
```

| Function | Purpose |
|----------|---------|
| `row_number()` | 1, 2, 3 ... (unique) — "top N per group", de-duplication |
| `rank()` / `dense_rank()` | Ties share a rank (rank skips numbers, dense_rank does not) |
| `lag()` / `lead()` | Previous / next row's value — deltas, time between events |
| `sum()/avg() OVER` | Running totals, moving averages |
| `ntile(4)` | Quartiles |
| `first_value()` / `last_value()` | First/last in window (watch the frame for `last_value`) |
| `percent_rank()` | Relative position 0–1 |

**De-duplicate** keeping the newest row per email:

```sql
DELETE FROM customers c
USING (
    SELECT id, row_number() OVER (PARTITION BY lower(email) ORDER BY created_at DESC) AS rn
    FROM customers
) d
WHERE c.id = d.id AND d.rn > 1;
```

**Time between messages** in a ticket (response time analytics):

```sql
SELECT ticket_id, author, created_at,
       created_at - lag(created_at) OVER (PARTITION BY ticket_id ORDER BY created_at) AS gap
FROM messages;
```

### 2.3 Normalization

Normalization = **store each fact once**, so updates cannot create contradictions.

| Normal form | Rule (simple) | Violation example | Fix |
|-------------|---------------|-------------------|-----|
| 1NF | Each cell holds one value; no repeating groups | `tags = 'billing,refund'` | Separate `ticket_tags` table (or a proper array/JSONB when justified) |
| 2NF | Non-key columns depend on the **whole** key | In `(ticket_id, tag)` table, storing `ticket_subject` | Move subject to `tickets` |
| 3NF | Non-key columns depend **only** on the key | `tickets.customer_email` | Keep email only in `customers` |

**Denormalization** (copying data on purpose) is OK when you need read speed and accept the update cost — e.g. storing `customer_tier` on each `llm_calls` row for a cost dashboard, or a summary table refreshed hourly. Do it deliberately and document how it stays in sync.

**Many-to-many** needs a join table:

```sql
CREATE TABLE tags (id serial PRIMARY KEY, name text UNIQUE NOT NULL);
CREATE TABLE ticket_tags (
    ticket_id bigint REFERENCES tickets(id) ON DELETE CASCADE,
    tag_id    int    REFERENCES tags(id),
    PRIMARY KEY (ticket_id, tag_id)
);
```

### 2.4 Indexes

An index is like the **index at the back of a book**: instead of reading every page (a sequential scan), you jump to the right page. The cost: extra storage and slower writes (each insert updates every index).

| Index type | Good for | Example |
|------------|----------|---------|
| B-tree (default) | `=`, `<`, `>`, `BETWEEN`, `ORDER BY`, prefix `LIKE 'abc%'` | `CREATE INDEX ON tickets (customer_id)` |
| Composite B-tree | Multiple columns; **left-most prefix rule** | `(customer_id, created_at DESC)` |
| Partial | Only some rows | `WHERE status = 'open'` |
| Covering (`INCLUDE`) | Index-only scans | `INCLUDE (subject)` |
| Expression | Function results | `ON customers (lower(email))` |
| GIN | JSONB, arrays, full-text | `USING gin (metadata jsonb_path_ops)` |
| BRIN | Huge, naturally ordered tables (logs by time) | `USING brin (created_at)` |
| HNSW / IVFFlat (pgvector) | Vector similarity search | `USING hnsw (embedding vector_cosine_ops)` |

```sql
-- Query: latest open tickets for a customer
-- SELECT id, subject FROM tickets WHERE customer_id = $1 AND status = 'open' ORDER BY created_at DESC LIMIT 20;

CREATE INDEX idx_tickets_open_by_customer
    ON tickets (customer_id, created_at DESC)
    INCLUDE (subject)
    WHERE status = 'open';
```

This index matches the filter (`customer_id`, partial on `status`), the sort (`created_at DESC`), and contains the selected columns (`subject`) → fast index-only scan.

**Composite index column order:** put equality-filtered columns first, then range/sort columns. An index on `(customer_id, created_at)` helps `WHERE customer_id = ?` and `WHERE customer_id = ? AND created_at > ?`, but **not** `WHERE created_at > ?` alone.

Things that stop an index being used:
- A function on the column: `WHERE lower(email) = ...` (needs an expression index).
- Leading wildcard: `LIKE '%abc'` (use trigram GIN index `pg_trgm`).
- Type mismatch / implicit casts.
- Low selectivity: if 60% of rows match, a sequential scan is actually faster.

In production, create indexes without locking writes: `CREATE INDEX CONCURRENTLY ...`.

### 2.5 Reading query plans

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, subject FROM tickets
WHERE customer_id = 1 AND status = 'open'
ORDER BY created_at DESC LIMIT 20;
```

Example plan on a 5-million-row table **without** the index:

```
Limit  (cost=... rows=20) (actual time=1840.2..1840.3 rows=20 loops=1)
  ->  Sort  (actual time=1840.2..1840.2 rows=20 loops=1)
        Sort Key: created_at DESC
        ->  Seq Scan on tickets  (actual time=0.03..1838.9 rows=612 loops=1)
              Filter: ((customer_id = 1) AND (status = 'open'))
              Rows Removed by Filter: 4999388
Execution Time: 1840.5 ms
```

**With** the partial covering index:

```
Limit  (actual time=0.04..0.09 rows=20 loops=1)
  ->  Index Only Scan using idx_tickets_open_by_customer on tickets (actual time=0.04..0.08 rows=20 loops=1)
        Index Cond: (customer_id = 1)
        Heap Fetches: 0
Execution Time: 0.12 ms
```

How to read a plan:

1. Read **inside-out** (deepest node runs first).
2. Compare **estimated rows** vs **actual rows**. Big differences mean stale statistics → run `ANALYZE tickets;`.
3. Look for `Seq Scan` on big tables with a selective filter, `Rows Removed by Filter` in the millions, `Sort` spilling to disk (`external merge`), and `Nested Loop` with many loops.
4. `BUFFERS` shows pages read: `shared hit` (memory) vs `read` (disk).

| Node | Meaning |
|------|---------|
| Seq Scan | Read the whole table |
| Index Scan | Walk index, then fetch rows from table |
| Index Only Scan | Answer from index alone (best) |
| Bitmap Heap Scan | Collect matches from index(es), then read table pages in order |
| Nested Loop | For each outer row, look up inner (good when outer is small) |
| Hash Join | Build hash of one side (good for large unsorted joins) |
| Merge Join | Both sides sorted, then merged |

Use `pg_stat_statements` to find the queries that consume the most total time — optimise those first.

---

## Part 3 — Advanced / Production

### 3.1 Transactions and ACID

A **transaction** groups statements into one all-or-nothing unit. Analogy: a bank transfer — debit and credit both happen, or neither.

| Letter | Meaning |
|--------|---------|
| Atomicity | All or nothing |
| Consistency | Constraints always hold |
| Isolation | Concurrent transactions do not see each other's half-done work (to a chosen degree) |
| Durability | Once committed, it survives a crash (write-ahead log) |

```sql
BEGIN;
UPDATE tickets SET status = 'closed', closed_at = now() WHERE id = 2;
INSERT INTO messages (ticket_id, author, content) VALUES (2, 'agent', 'Closing: fixed in v2.3');
COMMIT;      -- or ROLLBACK; to undo both
```

### 3.2 Isolation levels and anomalies

| Anomaly | What happens |
|---------|--------------|
| Dirty read | You read another transaction's uncommitted data |
| Non-repeatable read | You read a row twice and get different values |
| Phantom read | You run the same `WHERE` twice and get new rows |
| Lost update | Two transactions read-modify-write; one overwrites the other |
| Write skew | Two transactions read overlapping data, write different rows, and together break a rule |

| Level (PostgreSQL) | Dirty | Non-repeatable | Phantom | Notes |
|--------------------|-------|----------------|---------|-------|
| Read Committed (**default**) | No | Possible | Possible | Each statement sees data committed before it started |
| Repeatable Read | No | No | No (in PG) | Snapshot for the whole transaction; may fail with serialization error on conflict |
| Serializable | No | No | No | As if transactions ran one at a time; app must **retry** on `40001` errors |

**Lost update example and fixes** — two agents increment a counter at the same time:

```sql
-- BAD (read-modify-write in the app):  SELECT reply_count ...; then UPDATE ... SET reply_count = <value from app> + 1
-- GOOD 1: atomic update in SQL
UPDATE tickets SET priority = priority - 1 WHERE id = 2 AND priority > 1;

-- GOOD 2: pessimistic lock
BEGIN;
SELECT * FROM tickets WHERE id = 2 FOR UPDATE;   -- other writers wait
-- ... business logic ...
UPDATE tickets SET status = 'pending' WHERE id = 2;
COMMIT;

-- GOOD 3: optimistic concurrency with a version column
-- ALTER TABLE tickets ADD COLUMN version int NOT NULL DEFAULT 1;
UPDATE tickets SET status = 'pending', version = version + 1
WHERE id = 2 AND version = 7;          -- 0 rows updated => someone else changed it; reload and retry
```

**Job queue with `SKIP LOCKED`** — many workers pull pending LLM jobs without double-processing:

```sql
CREATE TABLE llm_jobs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id bigint NOT NULL,
    state text NOT NULL DEFAULT 'pending',
    attempts int NOT NULL DEFAULT 0,
    locked_at timestamptz
);
CREATE INDEX ON llm_jobs (id) WHERE state = 'pending';

-- each worker:
WITH next AS (
    SELECT id FROM llm_jobs
    WHERE state = 'pending'
    ORDER BY id
    FOR UPDATE SKIP LOCKED
    LIMIT 10
)
UPDATE llm_jobs j
SET state = 'running', locked_at = now(), attempts = attempts + 1
FROM next WHERE j.id = next.id
RETURNING j.id, j.ticket_id;
```

**Deadlocks** happen when two transactions lock the same rows in opposite order. PostgreSQL detects it and kills one (`40P01`). Prevent by locking rows in a consistent order (e.g. by id) and keeping transactions short. **Never call an LLM inside an open transaction** — you hold locks for seconds.

### 3.3 PostgreSQL features you will use

**UPSERT:**

```sql
CREATE TABLE ticket_summaries (
    ticket_id   bigint PRIMARY KEY REFERENCES tickets(id),
    summary     text NOT NULL,
    model_id    text NOT NULL,
    updated_at  timestamptz NOT NULL DEFAULT now()
);

INSERT INTO ticket_summaries (ticket_id, summary, model_id)
VALUES (2, 'Customer reports 3s p95 latency on API.', 'claude-3-haiku')
ON CONFLICT (ticket_id) DO UPDATE
SET summary = EXCLUDED.summary, model_id = EXCLUDED.model_id, updated_at = now();
```

Upserts make re-runs of LLM batch jobs **idempotent**.

**JSONB** — semi-structured data (LLM metadata, tool call arguments):

```sql
ALTER TABLE llm_calls ADD COLUMN metadata jsonb NOT NULL DEFAULT '{}';
UPDATE llm_calls SET metadata = '{"prompt_version": "v3", "guardrail": {"blocked": false}, "tags": ["rag"]}' WHERE id = 2;

SELECT id, metadata->>'prompt_version' AS pv,                -- ->> returns text
       (metadata->'guardrail'->>'blocked')::boolean AS blocked
FROM llm_calls
WHERE metadata @> '{"tags": ["rag"]}';                         -- containment, can use GIN index

CREATE INDEX idx_llm_calls_metadata ON llm_calls USING gin (metadata jsonb_path_ops);
```

Rule: use JSONB for **flexible, rarely-filtered** attributes. If you filter/join on a field all the time, make it a real column.

**Full-text search:**

```sql
ALTER TABLE tickets ADD COLUMN search tsvector
    GENERATED ALWAYS AS (to_tsvector('english', subject || ' ' || body)) STORED;
CREATE INDEX idx_tickets_search ON tickets USING gin (search);

SELECT id, subject, ts_rank(search, q) AS rank
FROM tickets, websearch_to_tsquery('english', 'refund OR debit') q
WHERE search @@ q
ORDER BY rank DESC;
```

**pgvector** — embeddings for RAG inside PostgreSQL (supported on Amazon RDS and Aurora PostgreSQL):

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE doc_chunks (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id  text NOT NULL,
    doc_id     text NOT NULL,
    content    text NOT NULL,
    embedding  vector(1024) NOT NULL          -- e.g. Amazon Titan Text Embeddings v2
);
CREATE INDEX ON doc_chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON doc_chunks (tenant_id);

-- top 5 most similar chunks for a tenant (<=> is cosine distance)
SELECT id, doc_id, content, 1 - (embedding <=> $1) AS similarity
FROM doc_chunks
WHERE tenant_id = $2
ORDER BY embedding <=> $1
LIMIT 5;
```

Combining full-text rank and vector similarity = **hybrid search**, often better than either alone.

### 3.4 Python access with SQLAlchemy 2.0

**Never build SQL with f-strings.** That is how SQL injection happens:

```python
# DANGEROUS: name = "x'; DROP TABLE tickets; --"
query = f"SELECT * FROM customers WHERE name = '{name}'"
```

Always use **bound parameters**. The driver sends values separately from the SQL text.

```python
# pip install "sqlalchemy>=2" psycopg[binary]
from sqlalchemy import create_engine, text

engine = create_engine(
    "postgresql+psycopg://postgres:secret@localhost:5432/support",
    pool_size=5, max_overflow=5, pool_pre_ping=True, pool_recycle=1800,
)

with engine.connect() as conn:
    rows = conn.execute(
        text("SELECT id, subject FROM tickets WHERE customer_id = :cid AND status = :st"),
        {"cid": 1, "st": "open"},
    ).all()
    for r in rows:
        print(r.id, r.subject)

with engine.begin() as conn:          # begin() = transaction, commits on success, rolls back on error
    conn.execute(text("UPDATE tickets SET status='pending' WHERE id = :id"), {"id": 2})
```

**ORM with relationships:**

```python
from datetime import datetime
from sqlalchemy import ForeignKey, String, Text, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, selectinload

class Base(DeclarativeBase):
    pass

class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    tier: Mapped[str] = mapped_column(String(20), default="free")
    tickets: Mapped[list["Ticket"]] = relationship(back_populates="customer")

class Ticket(Base):
    __tablename__ = "tickets"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    subject: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="open")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    customer: Mapped[Customer] = relationship(back_populates="tickets")

engine = create_engine("sqlite:///:memory:", echo=False)   # swap for PostgreSQL URL
Base.metadata.create_all(engine)

with Session(engine) as s:
    asha = Customer(name="Asha", email="asha@example.com", tier="enterprise")
    asha.tickets = [Ticket(subject="Charged twice", body="..."), Ticket(subject="Slow API", body="...")]
    s.add(asha)
    s.commit()

    # N+1 problem: 1 query for customers + 1 query PER customer for tickets
    # for c in s.scalars(select(Customer)): print(len(c.tickets))

    # Fix: eager-load in one extra query
    stmt = select(Customer).options(selectinload(Customer.tickets)).where(Customer.tier == "enterprise")
    for c in s.scalars(stmt):
        print(c.name, [t.subject for t in c.tickets])

    # Aggregation through the ORM
    counts = s.execute(
        select(Customer.name, func.count(Ticket.id))
        .join(Ticket, isouter=True)
        .group_by(Customer.id)
    ).all()
    print(counts)
```

Output:

```
Asha ['Charged twice', 'Slow API']
[('Asha', 2)]
```

**The N+1 problem** is the #1 ORM performance bug: a loop that lazily loads a relationship fires one query per row. Turn on `echo=True` in development to see every SQL statement, and use `selectinload` / `joinedload`.

### 3.5 Connections, pooling and operations

- Opening a PostgreSQL connection is expensive (a new server process, ~5–10 MB RAM). Use a **pool**.
- `max_connections` on the server is limited (e.g. a few hundred). **Total connections = pool_size × processes × containers/Lambdas.** 50 ECS tasks × 4 workers × 10 = 2,000 → database falls over.
- Use **RDS Proxy** (or PgBouncer) in front of PostgreSQL for Lambda and large fleets.
- Set `statement_timeout` (e.g. 5 s for API queries) so one bad query cannot hold resources forever; `idle_in_transaction_session_timeout` to kill forgotten transactions.
- **Migrations** (Alembic, Flyway): every schema change is a versioned script in git. Use the **expand → migrate → contract** pattern for zero-downtime: add new nullable column → backfill → switch code → drop old column later.
- **Backups:** automated snapshots + point-in-time recovery (Aurora/RDS). Test restores.
- **Read replicas** for analytics/reporting; remember replica lag.
- **Least privilege:** the app user should not own tables or be able to `DROP`. Text-to-SQL agents must use a **read-only** role with `statement_timeout` and row limits.

---

## Real-world FDE scenario

**Customer:** A telecom operator wants a "customer 360" GenAI assistant for its call centre: when a caller is identified, the assistant summarises their last 90 days — plans, bills, tickets, outages in their area — in under 2 seconds.

**Problems found in week 1:**

1. The summary query joined 6 tables and took **9 seconds**. `EXPLAIN ANALYZE` showed a sequential scan on `tickets` (80 M rows) and a hash join on `bills` with `Rows Removed by Filter: 41,000,000`.
2. The prototype ORM code had an **N+1**: 1 query for the customer, then 1 per bill, 1 per ticket — 340 queries per caller.
3. During load testing, the database hit `too many connections`: 40 Lambda concurrency × pool of 10.

**Decisions:**

- Added composite indexes matching access patterns: `tickets (customer_id, created_at DESC) INCLUDE (status, category)` and `bills (account_id, bill_date DESC)`. Both built with `CREATE INDEX CONCURRENTLY` during business hours with no downtime. Query time: 9 s → 35 ms.
- Rewrote the data fetch as one SQL statement with CTEs and `json_agg`, returning a single JSON document ready for the prompt.
- Put **RDS Proxy** in front of Aurora PostgreSQL and limited Lambda pool size to 1–2.
- Used a **read replica** for the assistant (read-only), protecting the billing workload on the writer.
- For the optional "ask anything" feature (text-to-SQL), the LLM-generated SQL ran under a read-only role, on curated **views** only, with `statement_timeout = 3s` and `LIMIT 200` enforced by a wrapper. Customer PII columns were excluded from those views.

Outcome: p95 end-to-end 1.6 s including the LLM call; the DBA team approved production rollout because every query had a plan review.

---

## Common mistakes & how to avoid them

| Mistake | Effect | Fix |
|---------|--------|-----|
| f-string SQL with user input | SQL injection | Bound parameters only |
| `= NULL` | Never matches | `IS NULL` |
| `NOT IN (subquery)` with NULLs | Returns no rows | `NOT EXISTS` |
| Filter on right table in `WHERE` after LEFT JOIN | Silently becomes INNER JOIN | Put condition in `ON` |
| Missing index on foreign keys | Slow joins and slow deletes on parent | Index FK columns used in joins |
| Too many indexes | Slow writes, bloat | Index for real queries; drop unused (`pg_stat_user_indexes`) |
| `OFFSET 100000` pagination | Slow deep pages | Keyset pagination |
| Long transactions (LLM call inside) | Locks held, bloat, blocked writers | Keep transactions short; do I/O outside |
| `timestamp` without time zone | Wrong times across regions | `timestamptz`, store UTC |
| `float` for money | Rounding errors | `numeric(…)` |
| N+1 queries in ORM | Hundreds of queries per request | `selectinload`/`joinedload`, check with `echo=True` |
| Running `CREATE INDEX` (non-concurrent) on a big prod table | Writes blocked for minutes | `CREATE INDEX CONCURRENTLY` |
| App connects as superuser | Disaster on bug or injection | Least-privilege roles |

## Best practices / strategies

- Design from **queries backwards**: list the top 10 queries, then choose keys and indexes.
- Let the database enforce rules (`NOT NULL`, `CHECK`, `UNIQUE`, FKs) — application bugs happen.
- Use `bigint` identity keys; consider UUIDv7/ULID when IDs must be generated client-side or across systems.
- Always `EXPLAIN (ANALYZE, BUFFERS)` a new important query on production-sized data.
- Keep transactions short and never wait on network calls inside them.
- Make batch writes idempotent with `ON CONFLICT` upserts.
- Use `pg_stat_statements` and Performance Insights to find the top time consumers.
- Set `statement_timeout` per role/application; give text-to-SQL a read-only, view-only role.
- Use migrations for every schema change; never edit production schemas by hand.
- Size connection pools from the database side (max connections) down, not from the app side up.

---

## Hands-on labs

Use the schema and data from Part 1.3 (PostgreSQL in Docker).

### Lab 1 (Easy) — Basic analytics

Write queries for:
1. Number of tickets per status.
2. Customers (name, tier) with at least one ticket in `billing`.
3. Average and max `latency_ms` per model, rounded to integer.
4. Tickets with no category, oldest first.

**Acceptance criteria:** each query returns correct results on the sample data; query 2 uses `EXISTS` or a join with `DISTINCT`.

<details><summary>Solution</summary>

```sql
SELECT status, count(*) FROM tickets GROUP BY status;

SELECT c.name, c.tier FROM customers c
WHERE EXISTS (SELECT 1 FROM tickets t WHERE t.customer_id = c.id AND t.category = 'billing');

SELECT model_id, round(avg(latency_ms)) AS avg_ms, max(latency_ms) AS max_ms
FROM llm_calls GROUP BY model_id;

SELECT id, subject, created_at FROM tickets WHERE category IS NULL ORDER BY created_at;
```
</details>

### Lab 2 (Medium) — Window functions

1. For each customer, show each ticket with its sequence number (1 = first ticket ever).
2. For each model, show each call's cost and the percentage of that model's total cost.
3. Find the time-to-close for closed tickets and rank customers by average time-to-close.

**Acceptance criteria:** uses `row_number`, `sum() OVER (PARTITION BY ...)` and a CTE.

<details><summary>Solution</summary>

```sql
SELECT customer_id, id, subject,
       row_number() OVER (PARTITION BY customer_id ORDER BY created_at) AS seq
FROM tickets;

SELECT id, model_id, cost_usd,
       round(100 * cost_usd / sum(cost_usd) OVER (PARTITION BY model_id), 1) AS pct_of_model
FROM llm_calls;

WITH ttc AS (
    SELECT customer_id, closed_at - created_at AS time_to_close
    FROM tickets WHERE status = 'closed'
)
SELECT c.name, avg(t.time_to_close) AS avg_ttc,
       rank() OVER (ORDER BY avg(t.time_to_close)) AS fastest_rank
FROM ttc t JOIN customers c ON c.id = t.customer_id
GROUP BY c.name;
```
</details>

### Lab 3 (Medium) — Index tuning

Generate 2 million tickets:

```sql
INSERT INTO customers (name, email, tier)
SELECT 'cust' || g, 'cust' || g || '@ex.com', (ARRAY['free','pro','enterprise'])[1 + g % 3]
FROM generate_series(5, 50000) g;

INSERT INTO tickets (customer_id, subject, body, status, priority, created_at)
SELECT 1 + (random() * 49999)::int, 'subject ' || g, 'body ' || g,
       (ARRAY['open','pending','closed','closed','closed'])[1 + (random()*4)::int],
       1 + (random()*3)::int, now() - (random() * interval '365 days')
FROM generate_series(1, 2000000) g;
ANALYZE tickets;
```

Optimise: `SELECT id, subject, created_at FROM tickets WHERE customer_id = 4242 AND status = 'open' ORDER BY created_at DESC LIMIT 20;`

**Acceptance criteria:** record `EXPLAIN (ANALYZE, BUFFERS)` before and after; achieve an Index Only Scan (or Index Scan) with < 1 ms execution; explain why your column order is correct.

<details><summary>Solution</summary>

```sql
CREATE INDEX CONCURRENTLY idx_open_by_cust
ON tickets (customer_id, created_at DESC) INCLUDE (subject)
WHERE status = 'open';
VACUUM ANALYZE tickets;   -- updates visibility map, enabling index-only scans
```
Equality column (`customer_id`) first, then the sort column (`created_at DESC`), so rows come out of the index already sorted and `LIMIT 20` stops early. Partial predicate removes closed tickets from the index (smaller, faster). `INCLUDE (subject)` avoids table lookups.
</details>

### Lab 4 (Hard) — Concurrency: job queue

Create the `llm_jobs` table from Part 3.2 with 1,000 pending jobs. Write a Python worker (SQLAlchemy Core + psycopg) that claims 10 jobs at a time with `FOR UPDATE SKIP LOCKED`, "processes" them (sleep 50 ms), and marks them `done`. Run 5 workers in parallel (processes).

**Acceptance criteria:** every job processed exactly once (`SELECT count(*), count(DISTINCT id) ... WHERE state='done'` = 1000/1000); no deadlocks; a crashed worker's jobs (state `running`, `locked_at` older than 5 min) are re-queued by a recovery query.

<details><summary>Solution hints</summary>

```python
CLAIM = text("""
WITH next AS (SELECT id FROM llm_jobs WHERE state='pending' ORDER BY id
              FOR UPDATE SKIP LOCKED LIMIT 10)
UPDATE llm_jobs j SET state='running', locked_at=now(), attempts=attempts+1
FROM next WHERE j.id = next.id RETURNING j.id""")
with engine.begin() as conn:
    ids = [r.id for r in conn.execute(CLAIM)]
# process outside the transaction, then:
with engine.begin() as conn:
    conn.execute(text("UPDATE llm_jobs SET state='done' WHERE id = ANY(:ids)"), {"ids": ids})
```
Recovery: `UPDATE llm_jobs SET state='pending' WHERE state='running' AND locked_at < now() - interval '5 minutes' AND attempts < 3;` — jobs over the attempt limit go to `state='dead'`.
</details>

### Lab 5 (Hard) — Customer 360 JSON in one query

Write one SQL statement that, for a given customer id, returns a single JSON document: customer fields, last 5 tickets (each with its last 3 messages), and LLM cost in the last 30 days. Then call it from Python with a bound parameter and pass the JSON to a (fake) LLM prompt.

**Acceptance criteria:** one round-trip; uses CTEs plus `json_build_object` / `json_agg`; returns `[]` (not `null`) when there are no tickets; parameterised.

<details><summary>Solution hints</summary>

```sql
WITH c AS (SELECT id, name, tier FROM customers WHERE id = :cid),
t AS (
  SELECT t.id, t.subject, t.status, t.created_at,
         (SELECT coalesce(json_agg(m ORDER BY m.created_at DESC), '[]')
          FROM (SELECT author, content, created_at FROM messages
                WHERE ticket_id = t.id ORDER BY created_at DESC LIMIT 3) m) AS messages
  FROM tickets t WHERE t.customer_id = :cid ORDER BY t.created_at DESC LIMIT 5),
cost AS (
  SELECT coalesce(sum(l.cost_usd), 0) AS cost_30d FROM llm_calls l
  JOIN tickets t ON t.id = l.ticket_id
  WHERE t.customer_id = :cid AND l.created_at > now() - interval '30 days')
SELECT json_build_object(
  'customer', (SELECT row_to_json(c) FROM c),
  'tickets',  (SELECT coalesce(json_agg(t), '[]') FROM t),
  'llm_cost_30d', (SELECT cost_30d FROM cost)) AS doc;
```
</details>

---

## Interview questions

1. **What is the difference between `WHERE` and `HAVING`?**
<details><summary>Answer</summary>
`WHERE` filters rows before grouping and cannot use aggregates. `HAVING` filters groups after `GROUP BY` and can use aggregates like `count(*) > 5`.
</details>

2. **Explain window functions vs GROUP BY.**
<details><summary>Answer</summary>
`GROUP BY` collapses rows into one per group. Window functions compute aggregates or rankings over a set of related rows (the window) while keeping every row, e.g. running totals, top-N per group, previous-row comparisons.
</details>

3. **How do you decide which index to create?**
<details><summary>Answer</summary>
Start from the query: equality columns first, then range/sort columns in a composite B-tree; add a partial predicate for common filters on a subset; use INCLUDE for covering; choose GIN for JSONB/full-text/arrays. Verify with EXPLAIN ANALYZE on realistic data and weigh write overhead.
</details>

4. **What are isolation levels and which is PostgreSQL's default?**
<details><summary>Answer</summary>
They define which concurrency anomalies are possible: Read Uncommitted, Read Committed, Repeatable Read, Serializable. PostgreSQL defaults to Read Committed (treats Read Uncommitted as Read Committed). Higher levels prevent more anomalies but require retrying serialization failures.
</details>

5. **How do you prevent lost updates?**
<details><summary>Answer</summary>
Atomic SQL updates (`SET x = x + 1`), pessimistic locks (`SELECT ... FOR UPDATE`), optimistic concurrency with a version column checked in the `WHERE`, or Serializable isolation with retries.
</details>

6. **What is the N+1 query problem?**
<details><summary>Answer</summary>
Loading a list (1 query) and then lazily loading a relationship for each item (N queries). It causes high latency under load. Fix with eager loading (`selectinload`/`joinedload`), joins, or batching.
</details>

7. **How would you make a slow query fast?**
<details><summary>Answer</summary>
Reproduce with realistic data, run `EXPLAIN (ANALYZE, BUFFERS)`, check estimate vs actual rows (update stats), look for seq scans with selective filters, sorts, bad join strategies; add/adjust indexes, rewrite the query (avoid functions on indexed columns, use keyset pagination, pre-aggregate), and re-measure. Check `pg_stat_statements` to confirm overall impact.
</details>

8. **When would you denormalize?**
<details><summary>Answer</summary>
When read performance or simplicity matters more than write cost and the copy can be kept consistent — e.g. reporting tables, materialized views, counters, or copying a stable attribute onto a high-volume event table. Document the sync mechanism.
</details>

9. **How do you safely let an LLM run SQL on customer data?**
<details><summary>Answer</summary>
Read-only role, access only to curated views without sensitive columns, statement timeout, row limits, query validation/allow-listing (e.g. only SELECT, parse with a SQL parser), run on a read replica, log every query, and show the SQL to the user for transparency.
</details>

10. **Why do Lambdas often exhaust database connections, and how do you fix it?**
<details><summary>Answer</summary>
Each concurrent Lambda environment opens its own connection(s); bursts create hundreds. Fix with RDS Proxy (connection pooling/multiplexing), small per-function pool sizes, reserved concurrency limits, or the RDS Data API.
</details>

---

## Self-check

1. What does `LEFT JOIN` return for customers with no tickets?
2. Which window function gets the previous row's value?
3. What does `FOR UPDATE SKIP LOCKED` do?
4. Why use `timestamptz` instead of `timestamp`?
5. Which index type would you use for `metadata @> '{"tags": ["rag"]}'`?

<details><summary>Answers</summary>

1. The customer row with NULLs in ticket columns. 2. `lag()`. 3. Locks the selected rows and skips rows already locked by other transactions — ideal for work queues. 4. It stores an absolute point in time and converts correctly across time zones. 5. GIN (e.g. `jsonb_path_ops`).
</details>

## Further reading

- PostgreSQL Tutorial — https://www.postgresql.org/docs/current/tutorial.html
- SELECT — https://www.postgresql.org/docs/current/sql-select.html
- Window Functions — https://www.postgresql.org/docs/current/tutorial-window.html
- WITH Queries (CTEs) — https://www.postgresql.org/docs/current/queries-with.html
- Indexes — https://www.postgresql.org/docs/current/indexes.html
- Using EXPLAIN — https://www.postgresql.org/docs/current/using-explain.html
- Transaction Isolation — https://www.postgresql.org/docs/current/transaction-iso.html
- Explicit Locking — https://www.postgresql.org/docs/current/explicit-locking.html
- JSON Types — https://www.postgresql.org/docs/current/datatype-json.html
- Full Text Search — https://www.postgresql.org/docs/current/textsearch.html
- pgvector — https://github.com/pgvector/pgvector
- SQLAlchemy 2.0 Unified Tutorial — https://docs.sqlalchemy.org/en/20/tutorial/
- Amazon RDS Proxy — https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy.html
