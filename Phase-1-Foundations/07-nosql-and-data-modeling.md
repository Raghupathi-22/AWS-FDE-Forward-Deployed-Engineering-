# Module 1.7 — NoSQL & Data Modeling

> Phase 1 · Foundations | Level: Beginner → Advanced | Est. time: 14 hours

## Why this matters for an FDE

GenAI applications create a lot of small, fast-changing data: chat sessions, messages, user feedback, agent state, idempotency keys, rate-limit counters, cached LLM answers. Amazon DynamoDB and Redis (Amazon ElastiCache / MemoryDB) are the default AWS choices for this data because they give single-digit-millisecond latency at any scale with almost no operations work. But NoSQL punishes bad design: a wrong partition key creates throttling on launch day, and a missing access pattern means a full-table scan that costs real money. FDEs are expected to sit with a customer, list their access patterns, and produce a correct key design on a whiteboard — then defend when SQL would be the better choice.

## Learning objectives

- [ ] Explain the main NoSQL families and their trade-offs
- [ ] Explain partition keys, sort keys, item collections and secondary indexes
- [ ] Use DynamoDB operations correctly: `GetItem`, `PutItem`, `UpdateItem`, `Query`, `Scan`, batch and transactions
- [ ] Model data **access-pattern first**, including single-table design
- [ ] Use GSIs, sparse indexes, composite sort keys and TTL
- [ ] Avoid hot partitions and design for idempotency and optimistic locking
- [ ] Decide between SQL and NoSQL with clear reasons
- [ ] Implement caching with Redis: cache-aside, TTLs, stampede protection, rate limiting

---

## Part 1 — Basics

### 1.1 What "NoSQL" means

NoSQL = "not only SQL". These databases give up some relational features (joins, flexible ad-hoc queries, sometimes strong consistency) to gain **predictable speed at very large scale** and **flexible schemas**.

| Family | Data shape | Analogy | AWS / common products | Good for |
|--------|-----------|---------|------------------------|----------|
| Key-value | `key → value` | A locker room: locker number → contents | DynamoDB, ElastiCache Redis/Valkey, MemoryDB | Sessions, caches, counters, feature flags |
| Document | JSON documents | A folder of forms | DynamoDB, DocumentDB (MongoDB-compatible) | Profiles, catalogs, content with varying fields |
| Wide-column | Rows with many dynamic columns grouped by partition | A filing cabinet: drawer (partition) with sorted files | Amazon Keyspaces (Cassandra), DynamoDB | Time series, IoT, high write throughput |
| Graph | Nodes and edges | A social network map | Neptune | Fraud rings, knowledge graphs, recommendations |
| Search | Inverted indexes | A book index | OpenSearch | Full-text, log analytics, hybrid/vector search |
| Vector | Embeddings + similarity | "Find things that mean the same" | OpenSearch, Aurora pgvector, S3 Vectors, MemoryDB | RAG retrieval, semantic cache |

DynamoDB is technically a **key-value and document** database whose data layout (partition + sorted items) behaves like wide-column.

### 1.2 Consistency and the CAP idea, simply

In a distributed database, data is copied to several machines. When the network between them breaks (a **P**artition), the system must choose between **C**onsistency (refuse or delay to stay correct) and **A**vailability (answer, maybe with slightly old data).

DynamoDB lets you choose per read:

| Read type | Behaviour | Cost |
|-----------|-----------|------|
| Eventually consistent (default) | May miss a write from the last ~second | 0.5 RCU per 4 KB |
| Strongly consistent (`ConsistentRead=True`) | Always returns the latest committed write | 1 RCU per 4 KB; not available on GSIs |

GSIs are **always eventually consistent**. Remember this when you "write then immediately query the index".

### 1.3 DynamoDB core concepts

| Concept | Meaning |
|---------|---------|
| Table | Collection of items |
| Item | One record (max **400 KB**) |
| Attribute | A field; types: String, Number, Binary, Boolean, Null, List, Map, Set |
| Partition key (PK) | Hashed to choose the physical partition. Required |
| Sort key (SK) | Optional. Items with the same PK are stored **sorted by SK** |
| Item collection | All items sharing one PK |
| GSI | Global secondary index — a different PK/SK over the same data, eventually consistent |
| LSI | Local secondary index — same PK, different SK; must be created with the table |

**Analogy:** the partition key is the **building address**, the sort key is the **flat number inside the building**. You can go directly to one flat (`GetItem`) or walk along all flats in one building in order (`Query`). You cannot efficiently ask "all flats with a red door in the whole city" — that is a `Scan`.

**The golden rule:** `Query` needs the exact partition key. Everything you want to read fast must be reachable by "PK = X and SK (begins with / between / > ...) Y".

### 1.4 First steps with boto3

```python
# ddb_basics.py — works against real AWS (with credentials) or DynamoDB Local
import boto3
from boto3.dynamodb.conditions import Key

ddb = boto3.resource("dynamodb", region_name="us-east-1")
# DynamoDB Local: boto3.resource("dynamodb", endpoint_url="http://localhost:8000", region_name="us-east-1")

table = ddb.create_table(
    TableName="tickets-basic",
    BillingMode="PAY_PER_REQUEST",                     # on-demand: no capacity planning
    AttributeDefinitions=[
        {"AttributeName": "customer_id", "AttributeType": "S"},
        {"AttributeName": "created_at", "AttributeType": "S"},
    ],
    KeySchema=[
        {"AttributeName": "customer_id", "KeyType": "HASH"},   # partition key
        {"AttributeName": "created_at", "KeyType": "RANGE"},   # sort key
    ],
)
table.wait_until_exists()

table.put_item(Item={"customer_id": "C-1", "created_at": "2024-05-01T10:00:00Z",
                     "ticket_id": "T-1", "subject": "Card charged twice", "priority": 1})
table.put_item(Item={"customer_id": "C-1", "created_at": "2024-05-03T09:00:00Z",
                     "ticket_id": "T-2", "subject": "Slow API"})

# Exact lookup (needs full primary key)
item = table.get_item(Key={"customer_id": "C-1", "created_at": "2024-05-01T10:00:00Z"})["Item"]
print(item["subject"], item["priority"])        # Card charged twice 1  (numbers come back as Decimal)

# All tickets for C-1 in May, newest first
resp = table.query(
    KeyConditionExpression=Key("customer_id").eq("C-1") & Key("created_at").begins_with("2024-05"),
    ScanIndexForward=False,
)
print([i["ticket_id"] for i in resp["Items"]])  # ['T-2', 'T-1']
```

Notes:

- Only key attributes are declared in `AttributeDefinitions`. Other attributes are schemaless.
- Numbers are returned as `decimal.Decimal`. Convert before `json.dumps` (see Module 1.2).
- ISO-8601 timestamps sort correctly as strings — perfect sort keys.

### 1.5 Operations and their cost

| Operation | What it does | Cost / notes |
|-----------|--------------|--------------|
| `GetItem` | Read one item by full key | Cheapest; O(1) |
| `PutItem` | Create/replace an item | Overwrites unless you add a condition |
| `UpdateItem` | Change some attributes; atomic counters | Use `UpdateExpression` |
| `DeleteItem` | Delete by key | Can be conditional |
| `Query` | Items in **one** partition, filtered by SK | Efficient; up to 1 MB per page |
| `Scan` | Reads **the whole table** | Expensive and slow; avoid in request paths |
| `BatchGetItem` / `BatchWriteItem` | Up to 100 reads / 25 writes per call | Handle `UnprocessedKeys/Items` |
| `TransactWriteItems` | Up to 100 actions, all-or-nothing | 2× the write cost |

**Capacity modes**

| Mode | You pay for | Use when |
|------|-------------|----------|
| On-demand | Each request | New/unpredictable/spiky workloads (most GenAI pilots) |
| Provisioned (+ auto scaling) | Reserved RCU/WCU per second | Steady, predictable traffic; cheaper at scale |

1 WCU = one write per second of up to 1 KB. 1 RCU = one strongly consistent read per second of up to 4 KB (or two eventually consistent).

**Filter expressions do not save cost.** A `FilterExpression` is applied **after** items are read, so you pay for everything read. Use keys to narrow, filters only to trim a little.

---

## Part 2 — Intermediate

### 2.1 Access-pattern-first modeling

In SQL, you design tables from **entities** (normalize), then write any query you like. In DynamoDB, you design from **questions** (access patterns), because only key-based queries are fast.

**The process (do this on a whiteboard with the customer):**

1. List entities and relationships (ER diagram, quick).
2. List **every access pattern** with: who calls it, inputs, sort order, frequency, latency need.
3. Design primary key + GSIs so each pattern is a `GetItem` or a single `Query`.
4. Write example items in a table (a spreadsheet works well).
5. Validate: item sizes, hot keys, write amplification on GSIs, consistency needs.
6. Only then write code.

### 2.2 Example: GenAI chat assistant (single-table design)

**Entities:** Tenant, User, Conversation, Message, Feedback.

**Access patterns:**

| # | Access pattern | Inputs | Frequency |
|---|----------------|--------|-----------|
| AP1 | Get conversation metadata | conv_id | Very high |
| AP2 | Get last N messages of a conversation (newest first), paginate back | conv_id | Very high |
| AP3 | List a user's conversations, most recently active first | tenant, user | High |
| AP4 | Write a message exactly once (client may retry) | conv_id, message_id | Very high |
| AP5 | Record thumbs up/down feedback on a message | conv_id, message_id | Medium |
| AP6 | List **negative** feedback for a tenant since a date (quality review) | tenant, date | Low (daily) |
| AP7 | Expire conversations after 90 days | — | Background |

**Key design:**

| Entity | PK | SK | GSI1PK / GSI1SK | GSI2PK / GSI2SK |
|--------|----|----|-----------------|-----------------|
| Conversation | `CONV#<conv_id>` | `META` | `TENANT#<t>#USER#<u>` / `<updated_at>` | — |
| Message | `CONV#<conv_id>` | `MSG#<message_id>` | — | — |
| Feedback | `CONV#<conv_id>` | `FEEDBACK#<message_id>` | — | only if negative: `TENANT#<t>#NEGFB` / `<created_at>` |

How each access pattern is served:

| AP | Operation |
|----|-----------|
| AP1 | `GetItem(PK=CONV#id, SK=META)` |
| AP2 | `Query(PK=CONV#id, SK begins_with "MSG#", ScanIndexForward=False, Limit=N)` |
| AP3 | `Query(GSI1, GSI1PK=TENANT#t#USER#u, ScanIndexForward=False)` |
| AP4 | `PutItem` with `ConditionExpression=attribute_not_exists(PK)` |
| AP5 | `PutItem` feedback item |
| AP6 | `Query(GSI2, GSI2PK=TENANT#t#NEGFB, GSI2SK >= date)` — a **sparse index**: only negative feedback items have GSI2 attributes, so the index is tiny |
| AP7 | TTL attribute `expires_at` (epoch seconds) on every item |

Why `message_id` is time-sortable: we generate IDs like `<nanosecond timestamp>-<random>` (or use a ULID), so sorting by SK = sorting by time, and the client can generate the ID **before** sending — which makes retries idempotent.

Example items (the "spreadsheet view"):

| PK | SK | type | other attributes |
|----|----|------|------------------|
| CONV#c1 | META | conversation | tenant=acme, user=u7, title="Refund policy", updated_at=2024-05-03T10:02Z, message_count=3, GSI1PK=TENANT#acme#USER#u7, GSI1SK=2024-05-03T10:02Z |
| CONV#c1 | MSG#01714730000000000000-a1 | message | role=user, content="What is the refund window?" |
| CONV#c1 | MSG#01714730005000000000-b2 | message | role=assistant, content="30 days ...", input_tokens=812 |
| CONV#c1 | FEEDBACK#01714730005000000000-b2 | feedback | rating=down, comment="wrong policy", GSI2PK=TENANT#acme#NEGFB, GSI2SK=2024-05-03T10:05Z |

All data for one conversation lives in **one item collection**, so "load the conversation" is one `Query`. That is the main point of single-table design: **pre-join related data by giving it the same partition key**.

### 2.3 Implementation

```python
# chat_repo.py
import base64
import json
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import boto3
from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError

TABLE_NAME = "genai-chat"
RETENTION = timedelta(days=90)

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

def new_message_id() -> str:
    return f"{time.time_ns():020d}-{uuid.uuid4().hex[:8]}"     # time-sortable, unique

def ttl_epoch() -> int:
    return int((datetime.now(timezone.utc) + RETENTION).timestamp())

def encode_cursor(key: dict[str, Any] | None) -> str | None:
    return base64.urlsafe_b64encode(json.dumps(key).encode()).decode() if key else None

def decode_cursor(cursor: str | None) -> dict[str, Any] | None:
    return json.loads(base64.urlsafe_b64decode(cursor)) if cursor else None

def create_table(ddb) -> None:
    attrs = ["PK", "SK", "GSI1PK", "GSI1SK", "GSI2PK", "GSI2SK"]
    ddb.create_table(
        TableName=TABLE_NAME,
        BillingMode="PAY_PER_REQUEST",
        AttributeDefinitions=[{"AttributeName": a, "AttributeType": "S"} for a in attrs],
        KeySchema=[{"AttributeName": "PK", "KeyType": "HASH"},
                   {"AttributeName": "SK", "KeyType": "RANGE"}],
        GlobalSecondaryIndexes=[
            {"IndexName": name,
             "KeySchema": [{"AttributeName": f"{name}PK", "KeyType": "HASH"},
                           {"AttributeName": f"{name}SK", "KeyType": "RANGE"}],
             "Projection": {"ProjectionType": "ALL"}}
            for name in ("GSI1", "GSI2")
        ],
    )
    ddb.meta.client.get_waiter("table_exists").wait(TableName=TABLE_NAME)
    ddb.meta.client.update_time_to_live(
        TableName=TABLE_NAME,
        TimeToLiveSpecification={"Enabled": True, "AttributeName": "expires_at"},
    )

class ChatRepo:
    def __init__(self, table) -> None:
        self.table = table
        self.client = table.meta.client      # resource-backed client accepts plain Python types

    # AP1 + creation
    def create_conversation(self, tenant: str, user: str, title: str) -> str:
        conv_id = uuid.uuid4().hex
        ts = now_iso()
        self.table.put_item(
            Item={"PK": f"CONV#{conv_id}", "SK": "META", "type": "conversation",
                  "tenant": tenant, "user": user, "title": title,
                  "created_at": ts, "updated_at": ts, "message_count": 0, "version": 1,
                  "GSI1PK": f"TENANT#{tenant}#USER#{user}", "GSI1SK": ts,
                  "expires_at": ttl_epoch()},
            ConditionExpression="attribute_not_exists(PK)",
        )
        return conv_id

    def get_conversation(self, conv_id: str) -> dict | None:
        return self.table.get_item(Key={"PK": f"CONV#{conv_id}", "SK": "META"}).get("Item")

    # AP4: idempotent write + metadata update in ONE transaction
    def add_message(self, conv_id: str, role: str, content: str,
                    message_id: str | None = None, **extra: Any) -> tuple[str, bool]:
        message_id = message_id or new_message_id()
        ts = now_iso()
        try:
            self.client.transact_write_items(TransactItems=[
                {"Put": {
                    "TableName": TABLE_NAME,
                    "Item": {"PK": f"CONV#{conv_id}", "SK": f"MSG#{message_id}", "type": "message",
                             "role": role, "content": content, "created_at": ts,
                             "expires_at": ttl_epoch(), **extra},
                    "ConditionExpression": "attribute_not_exists(PK)",
                }},
                {"Update": {
                    "TableName": TABLE_NAME,
                    "Key": {"PK": f"CONV#{conv_id}", "SK": "META"},
                    "UpdateExpression": "SET updated_at = :ts, GSI1SK = :ts ADD message_count :one",
                    "ConditionExpression": "attribute_exists(PK)",
                    "ExpressionAttributeValues": {":ts": ts, ":one": 1},
                }},
            ])
            return message_id, True
        except ClientError as e:
            if e.response["Error"]["Code"] == "TransactionCanceledException":
                reasons = [r.get("Code") for r in e.response.get("CancellationReasons", [])]
                if reasons and reasons[0] == "ConditionalCheckFailed":
                    return message_id, False          # duplicate retry: already stored
            raise

    # AP2: newest messages first, with opaque cursor pagination
    def list_messages(self, conv_id: str, limit: int = 20,
                      cursor: str | None = None) -> tuple[list[dict], str | None]:
        kwargs: dict[str, Any] = {
            "KeyConditionExpression": Key("PK").eq(f"CONV#{conv_id}") & Key("SK").begins_with("MSG#"),
            "ScanIndexForward": False,
            "Limit": limit,
        }
        if start := decode_cursor(cursor):
            kwargs["ExclusiveStartKey"] = start
        resp = self.table.query(**kwargs)
        return resp["Items"], encode_cursor(resp.get("LastEvaluatedKey"))

    # AP3
    def list_user_conversations(self, tenant: str, user: str, limit: int = 20) -> list[dict]:
        resp = self.table.query(
            IndexName="GSI1",
            KeyConditionExpression=Key("GSI1PK").eq(f"TENANT#{tenant}#USER#{user}"),
            ScanIndexForward=False,
            Limit=limit,
        )
        return resp["Items"]

    # AP5 (+ sparse GSI2 for AP6)
    def add_feedback(self, conv_id: str, tenant: str, message_id: str,
                     rating: str, comment: str = "") -> None:
        ts = now_iso()
        item = {"PK": f"CONV#{conv_id}", "SK": f"FEEDBACK#{message_id}", "type": "feedback",
                "rating": rating, "comment": comment, "created_at": ts, "expires_at": ttl_epoch()}
        if rating == "down":
            item |= {"GSI2PK": f"TENANT#{tenant}#NEGFB", "GSI2SK": ts}
        self.table.put_item(Item=item)

    # AP6
    def negative_feedback_since(self, tenant: str, since_iso: str) -> list[dict]:
        items: list[dict] = []
        kwargs: dict[str, Any] = {
            "IndexName": "GSI2",
            "KeyConditionExpression": Key("GSI2PK").eq(f"TENANT#{tenant}#NEGFB")
                                      & Key("GSI2SK").gte(since_iso),
        }
        while True:                                   # follow pagination to the end
            resp = self.table.query(**kwargs)
            items += resp["Items"]
            if "LastEvaluatedKey" not in resp:
                return items
            kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]

    # Optimistic locking: rename only if nobody changed the conversation meanwhile
    def rename(self, conv_id: str, new_title: str, expected_version: int) -> bool:
        try:
            self.table.update_item(
                Key={"PK": f"CONV#{conv_id}", "SK": "META"},
                UpdateExpression="SET title = :t, version = version + :one",
                ConditionExpression=Attr("version").eq(expected_version),
                ExpressionAttributeValues={":t": new_title, ":one": 1},
            )
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise
```

**Test it offline with moto** (Module 1.3):

```python
# test_chat_repo.py
import os
import boto3
import pytest
from moto import mock_aws

import chat_repo as cr

@pytest.fixture
def repo():
    os.environ.update(AWS_ACCESS_KEY_ID="testing", AWS_SECRET_ACCESS_KEY="testing",
                      AWS_DEFAULT_REGION="us-east-1")
    with mock_aws():
        ddb = boto3.resource("dynamodb", region_name="us-east-1")
        cr.create_table(ddb)
        yield cr.ChatRepo(ddb.Table(cr.TABLE_NAME))

def test_conversation_flow(repo):
    cid = repo.create_conversation("acme", "u7", "Refund policy")
    m1, _ = repo.add_message(cid, "user", "What is the refund window?")
    m2, _ = repo.add_message(cid, "assistant", "30 days.", input_tokens=812)

    msgs, cursor = repo.list_messages(cid, limit=1)
    assert [m["content"] for m in msgs] == ["30 days."]          # newest first
    older, cursor2 = repo.list_messages(cid, limit=1, cursor=cursor)
    assert older[0]["content"] == "What is the refund window?"

    assert repo.get_conversation(cid)["message_count"] == 2
    assert repo.list_user_conversations("acme", "u7")[0]["title"] == "Refund policy"

def test_idempotent_retry(repo):
    cid = repo.create_conversation("acme", "u7", "t")
    mid = cr.new_message_id()
    assert repo.add_message(cid, "user", "hi", message_id=mid) == (mid, True)
    assert repo.add_message(cid, "user", "hi", message_id=mid) == (mid, False)   # retry
    assert repo.get_conversation(cid)["message_count"] == 1                       # not double-counted

def test_sparse_negative_feedback(repo):
    cid = repo.create_conversation("acme", "u7", "t")
    mid, _ = repo.add_message(cid, "assistant", "answer")
    repo.add_feedback(cid, "acme", mid, "up")
    repo.add_feedback(cid, "acme", mid + "x", "down", "wrong policy")
    neg = repo.negative_feedback_since("acme", "2000-01-01")
    assert [f["comment"] for f in neg] == ["wrong policy"]

def test_optimistic_lock(repo):
    cid = repo.create_conversation("acme", "u7", "t")
    assert repo.rename(cid, "new", expected_version=1) is True
    assert repo.rename(cid, "stale", expected_version=1) is False
```

Run: `pytest -q test_chat_repo.py` → `4 passed`.

### 2.4 Modeling patterns cheat sheet

| Pattern | Problem | Technique |
|---------|---------|-----------|
| Composite sort key | Filter by several fields in order | `SK = STATUS#open#2024-05-01T10:00Z` → `begins_with("STATUS#open")` |
| Item collection (pre-join) | One-to-many read together | Same PK for parent and children |
| Inverted index | Many-to-many (users ↔ groups) | GSI with PK and SK swapped |
| Sparse index | Query only "special" items | Only set GSI keys on those items |
| Index overloading | Many patterns, few GSIs | Generic `GSI1PK/GSI1SK` names holding different meanings per entity type |
| Hierarchical keys | Country → state → city | `SK = IN#KA#Bengaluru`, query with `begins_with` |
| Version history | Keep old versions | `SK = v0` (latest) + `v1, v2...` copies |
| TTL | Auto-delete old data | `expires_at` epoch seconds; deletion is async (within days) — filter expired items if exactness matters |
| Large payloads | Item > 400 KB (long documents, full prompts) | Store in S3, keep a pointer + metadata in DynamoDB |

### 2.5 SQL vs NoSQL — how to choose

| Question | Lean SQL (PostgreSQL/Aurora) | Lean DynamoDB |
|----------|------------------------------|---------------|
| Are access patterns known and stable? | Unknown / evolving, lots of ad-hoc queries | Known, limited, stable |
| Need joins, aggregations, reporting? | Yes | No (export to S3/Athena for analytics) |
| Scale and latency | Up to large but with tuning | Any scale with flat single-digit-ms latency |
| Traffic shape | Steady | Spiky, unpredictable, or serverless |
| Operations team | Can manage DB (or use Aurora Serverless) | Wants zero patching/connections |
| Transactions | Complex multi-table transactions | Limited (100 items, same region) |
| Connection model | Connection pools (care with Lambda) | HTTP API, no connections — great with Lambda |
| Schema | Strict, enforced | Flexible, enforced by your code |

Many real systems use **both**: PostgreSQL for the core business data and reporting, DynamoDB for high-volume chat/session/state data, Redis for caching, OpenSearch or pgvector for retrieval. Pick per workload, not per company preference.

---

## Part 3 — Advanced / Production

### 3.1 Partitions and hot keys

DynamoDB splits data across partitions by hashing the PK. Each partition supports up to about **3,000 read units and 1,000 write units per second**. Adaptive capacity helps, but a single very hot key can still be throttled.

**Bad PK examples:**

- `PK = date` (all of today's writes hit one key)
- `PK = tenant_id` when one tenant is 80% of the traffic
- `PK = "STATUS#open"` for a status-based queue

**Fixes:**

| Technique | How |
|-----------|-----|
| High-cardinality key | Use IDs (conversation_id, user_id) instead of dates/status |
| Write sharding | `PK = DATE#2024-05-01#<random 0..9>`; read by querying all 10 shards in parallel and merging |
| Calculated suffix | Shard = `hash(user_id) % 10` so you can find one user's shard again |
| Caching | Put DAX or Redis in front of hot reads |
| Split hot items | Counters: N sub-counters, sum on read |

```python
import hashlib
from concurrent.futures import ThreadPoolExecutor
from boto3.dynamodb.conditions import Key

SHARDS = 10

def shard_for(user_id: str) -> int:
    return int(hashlib.md5(user_id.encode()).hexdigest(), 16) % SHARDS

def gsi_pk(tenant: str, user_id: str) -> str:
    return f"TENANT#{tenant}#NEGFB#{shard_for(user_id)}"

def query_all_shards(table, tenant: str, since: str) -> list[dict]:
    def one(s: int) -> list[dict]:
        return table.query(IndexName="GSI2",
                           KeyConditionExpression=Key("GSI2PK").eq(f"TENANT#{tenant}#NEGFB#{s}")
                           & Key("GSI2SK").gte(since))["Items"]
    with ThreadPoolExecutor(SHARDS) as pool:
        results = [i for part in pool.map(one, range(SHARDS)) for i in part]
    return sorted(results, key=lambda i: i["GSI2SK"])
```

(For brevity this skips pagination inside each shard; add a `LastEvaluatedKey` loop in real code.)

### 3.2 Transactions, conditions and idempotency

- **Condition expressions** are your concurrency tool: `attribute_not_exists(PK)` (create-only), `version = :v` (optimistic lock), `balance >= :amt` (guard).
- **TransactWriteItems** for all-or-nothing across items (up to 100). Supports a `ClientRequestToken` for idempotent transactions (10-minute window).
- **Atomic counters:** `ADD message_count :one` — no read-modify-write needed.
- **Idempotency table** (pattern used by Lambda Powertools): `PK = IDEMPOTENCY#<hash of request>`, status, response, TTL. Conditional put on first attempt.

### 3.3 DynamoDB Streams and event-driven designs

A **Stream** is an ordered log of item changes (per partition key) kept for 24 hours. Lambda can consume it.

Typical GenAI uses:

- New message stored → Lambda computes embeddings → writes to vector store (for "search my past chats").
- Negative feedback → Lambda posts to a Slack channel / creates a review ticket.
- Replicate to OpenSearch for full-text search, or to S3 for analytics (or use the built-in **export to S3** / zero-ETL integrations).

Stream consumers must be **idempotent** (at-least-once delivery) and handle retries/poison records (bisect batch, on-failure destination).

### 3.4 Operational checklist for DynamoDB

| Area | Practice |
|------|----------|
| Backups | Enable point-in-time recovery (PITR) |
| Security | IAM least privilege per table/index; `dynamodb:LeadingKeys` condition for per-tenant isolation; encryption with KMS |
| Monitoring | CloudWatch: `ThrottledRequests`, `ConsumedRead/WriteCapacityUnits`, `SuccessfulRequestLatency`; Contributor Insights for hot keys |
| Cost | Avoid scans; project only needed attributes into GSIs (`KEYS_ONLY`/`INCLUDE`); TTL old data; consider Standard-IA table class for rarely-read data |
| Client | Reuse the client; configure retries (`adaptive`); handle `UnprocessedItems` in batch writes |
| Testing | moto or DynamoDB Local in CI; load test the hottest access pattern |
| Analytics | Export to S3 + Athena; never run reports with `Scan` on the production table |

### 3.5 Caching with Redis

Redis is an **in-memory** key-value store with rich data types. Memory is ~100× faster than disk, so Redis answers in well under a millisecond. On AWS: **ElastiCache** (Redis OSS / Valkey) for caching, **MemoryDB** when you need durability.

| Redis type | Example use |
|------------|-------------|
| String | Cached JSON, counters (`INCR`) |
| Hash | User session fields |
| List | Simple queues, recent items |
| Set | Unique visitors, tags |
| Sorted set | Leaderboards, sliding-window rate limiting, priority queues |
| Stream | Event log with consumer groups |
| (Vector search) | Semantic cache, available in Redis Stack / Valkey modules / MemoryDB |

**Caching patterns**

| Pattern | How | Pros | Cons |
|---------|-----|------|------|
| Cache-aside (lazy) | Read cache → on miss, read DB/LLM → write cache with TTL | Simple, only caches what is used | First request slow; stale until TTL |
| Write-through | Write DB and cache together | Cache always fresh | Writes slower; caches unused data |
| Write-behind | Write cache, flush to DB async | Fast writes | Risk of data loss |
| Refresh-ahead | Refresh hot keys before expiry | No miss spikes | More complex |

**Cache-aside for LLM answers with stampede protection:**

```python
# llm_cache.py  (pip install redis; for tests: pip install fakeredis)
import hashlib
import json
import time
from typing import Callable

import redis

class LLMCache:
    def __init__(self, r: redis.Redis, ttl_s: int = 3600, lock_ttl_s: int = 30) -> None:
        self.r, self.ttl, self.lock_ttl = r, ttl_s, lock_ttl_s

    @staticmethod
    def key(model: str, prompt: str, params: dict) -> str:
        raw = json.dumps({"m": model, "p": prompt, "k": params}, sort_keys=True)
        return "llm:v1:" + hashlib.sha256(raw.encode()).hexdigest()   # version prefix allows mass invalidation

    def get_or_compute(self, model: str, prompt: str, params: dict,
                       compute: Callable[[], str]) -> tuple[str, bool]:
        k = self.key(model, prompt, params)
        if (hit := self.r.get(k)) is not None:
            return hit.decode(), True
        lock = f"{k}:lock"
        # Only one caller computes; others wait briefly (prevents a "cache stampede")
        if self.r.set(lock, "1", nx=True, ex=self.lock_ttl):
            try:
                value = compute()
                self.r.set(k, value, ex=self.ttl)
                return value, False
            finally:
                self.r.delete(lock)
        for _ in range(50):                      # wait up to ~5 s for the winner
            time.sleep(0.1)
            if (hit := self.r.get(k)) is not None:
                return hit.decode(), True
        return compute(), False                  # fallback: compute ourselves

if __name__ == "__main__":
    import fakeredis
    cache = LLMCache(fakeredis.FakeRedis())
    calls = {"n": 0}

    def expensive() -> str:
        calls["n"] += 1
        return "Refunds are processed within 5-7 business days."

    params = {"temperature": 0}
    print(cache.get_or_compute("haiku", "refund time?", params, expensive))
    print(cache.get_or_compute("haiku", "refund time?", params, expensive))
    print("LLM calls:", calls["n"])
```

Output:

```
('Refunds are processed within 5-7 business days.', False)
('Refunds are processed within 5-7 business days.', True)
LLM calls: 1
```

When is caching LLM output safe? Only when the answer does **not** depend on user-specific or fast-changing data, and `temperature` is 0 (deterministic intent). Include everything that changes the answer (model, prompt version, retrieved document versions, tenant) in the key. A **semantic cache** goes further: embed the question and return a cached answer for a *similar* question above a similarity threshold — powerful for FAQs, risky for anything personal.

**Sliding-window rate limiter** (per tenant, shared across all API instances):

```python
import time
import uuid
import redis

def allow(r: redis.Redis, tenant: str, limit: int, window_s: int = 60) -> bool:
    key = f"rl:{tenant}"
    now = time.time()
    member = f"{now}-{uuid.uuid4().hex[:6]}"
    pipe = r.pipeline(transaction=True)        # MULTI/EXEC: atomic
    pipe.zremrangebyscore(key, 0, now - window_s)
    pipe.zadd(key, {member: now})
    pipe.zcard(key)
    pipe.expire(key, window_s)
    _, _, count, _ = pipe.execute()
    if count > limit:
        r.zrem(key, member)                    # don't count rejected requests
        return False
    return True

if __name__ == "__main__":
    import fakeredis
    r = fakeredis.FakeRedis()
    print(sum(allow(r, "acme", limit=5) for _ in range(8)))   # 5
```

**Redis production notes**

- Always set a **TTL** on cache keys; set `maxmemory-policy` (e.g. `allkeys-lru`) for pure caches.
- Treat the cache as **disposable**: the app must work (slower) if Redis is down. Wrap calls with short timeouts.
- Avoid huge keys/values (> 1 MB) and `KEYS *` in production (use `SCAN`).
- Use cluster mode for scale; use TLS and AUTH/IAM auth; put it in private subnets.
- Cache invalidation: TTL + explicit delete on writes + versioned key prefixes.

---

## Real-world FDE scenario

**Customer:** A food-delivery platform launching a GenAI "order help" chatbot in the app for 20 million users. Expected peak: 8,000 messages per second during dinner time; big spikes during IPL match breaks.

**Initial design (customer's):** One PostgreSQL table `messages(id, conversation_id, ...)`, with every Lambda opening a connection. Load test at 1,500 msg/s: connection exhaustion and p99 latency of 4 s.

**FDE workshop (2 hours, whiteboard):**

1. Listed 9 access patterns. Only 2 needed ad-hoc analytics (handled by daily export to S3 + Athena).
2. Chose **DynamoDB on-demand** with the single-table design from Part 2: conversation item collection, GSI1 for "my recent chats", sparse GSI2 for negative feedback review.
3. Chose `conv_id` (UUID) as PK — high cardinality, evenly spread. Rejected `user_id` as PK because some power users (restaurant partners) have thousands of conversations, and rejected `date` because of hot partitions.
4. Client-generated, time-sortable `message_id` + conditional writes → mobile-app retries on flaky 4G no longer duplicated messages.
5. TTL of 30 days (privacy policy). Long tool-call payloads (> 50 KB) stored in S3 with a pointer.
6. **Redis (ElastiCache)** for: order-status lookups (TTL 15 s — fresh enough, cut calls to the order service by 85%), FAQ answer cache with prompt-version keys (22% hit rate, saving ~$9k/month in LLM cost), and per-user rate limiting (sorted-set sliding window).
7. Contributor Insights showed one hot GSI2 key on day 2 (a single big tenant's feedback). Added 10-way write sharding on GSI2PK.

Result: 12,000 msg/s in the load test, p99 DynamoDB latency 9 ms, no throttling. PostgreSQL remained the system of record for orders and payments — the right tool for transactions and reporting.

---

## Common mistakes & how to avoid them

| Mistake | Effect | Fix |
|---------|--------|-----|
| Designing DynamoDB tables like SQL tables (one per entity, then "joins" in code) | Many round trips, high latency | Model from access patterns; use item collections |
| Using `Scan` in request paths | Slow, expensive, throttling | `Query` on a key or GSI |
| Low-cardinality partition keys (status, date, tenant) | Hot partitions, throttling | High-cardinality keys, sharding |
| Relying on `FilterExpression` to reduce cost | You still pay for all items read | Narrow with key conditions |
| `PutItem` without a condition | Silent overwrite of existing data | `attribute_not_exists(PK)` or version checks |
| Read-modify-write counters | Lost updates | `ADD` / `SET x = x + :n` atomic updates |
| Strongly consistent read on a GSI | Not supported — error | Read from base table or design for eventual consistency |
| Storing big blobs in items | 400 KB limit, high cost | S3 + pointer |
| Ignoring `UnprocessedItems` in batch writes | Silent data loss | Retry unprocessed with backoff (or use `batch_writer()`) |
| Cache without TTL | Stale data forever, memory full | Always set TTL; LRU eviction |
| App fails when Redis is down | Cache outage = full outage | Timeouts + fallback to source |
| Caching personalised LLM answers with a generic key | Data leak between users | Include tenant/user/context versions in the key, or do not cache |

## Best practices / strategies

- Start every NoSQL design with an **access-pattern table**; get the customer to sign off on it.
- Write example items in a spreadsheet before writing code; walk each access pattern through it.
- Prefix keys with entity type (`CONV#`, `MSG#`) — readable, avoids collisions, enables `begins_with`.
- Generate IDs that sort by time (ULID/KSUID or timestamp-prefixed) and let clients create them for idempotency.
- Use on-demand capacity until traffic is understood, then evaluate provisioned + auto scaling.
- Enable PITR, TTL, and Contributor Insights from day one.
- Keep GSIs lean: project only what each access pattern needs.
- Put analytics on exports (S3 + Athena/Redshift), not on the operational table.
- For caches: version your keys, set TTLs, measure hit rate, and design for cache failure.
- Choose SQL when access patterns are unknown or relational reporting is central — that is a valid, senior answer.

---

## Hands-on labs

### Lab 1 (Easy) — DynamoDB basics with moto

Using `moto`, create a table `products` with PK `category` and SK `product_id`. Insert 10 products across 3 categories. Write functions: `get_product(category, id)`, `list_category(category)`, and `cheapest_in_category(category)`.

**Acceptance criteria:** `list_category` uses `Query`, not `Scan`; prices stored as `Decimal`; tests pass offline.

<details><summary>Solution hints</summary>

```python
from decimal import Decimal
from boto3.dynamodb.conditions import Key
table.put_item(Item={"category": "shoes", "product_id": "p1", "price": Decimal("1999.00")})
items = table.query(KeyConditionExpression=Key("category").eq("shoes"))["Items"]
cheapest = min(items, key=lambda i: i["price"])
```
If "cheapest" were a hot access pattern on large categories, you would add an LSI/GSI with `price` (zero-padded string or Number) as the sort key and query with `Limit=1`.
</details>

### Lab 2 (Medium) — Model an access-pattern table

A hospital wants a GenAI discharge-summary tool. Access patterns:
1. Get a patient's profile.
2. List a patient's admissions, newest first.
3. Get all documents (notes, lab reports, summaries) for one admission.
4. List all summaries awaiting doctor approval for a ward, oldest first.
5. Get a summary by ID (from a link in an email).

Produce the key design table (PK, SK, GSIs) and example items.

**Acceptance criteria:** each pattern is a single `GetItem` or `Query`; no `Scan`; at least one sparse GSI; explain your choice for pattern 4.

<details><summary>Solution</summary>

| Entity | PK | SK | GSI1 (PK / SK) | GSI2 (PK / SK) |
|--------|----|----|----------------|----------------|
| Patient | `PATIENT#p` | `PROFILE` | — | — |
| Admission | `PATIENT#p` | `ADM#<admit_date>#<adm_id>` | — | — |
| Document | `ADM#<adm_id>` | `DOC#<type>#<ts>#<doc_id>` | `DOC#<doc_id>` / `DOC` | only if summary status=pending: `WARD#<w>#PENDING` / `<created_at>` |

1: GetItem `PATIENT#p/PROFILE`. 2: Query `PATIENT#p`, `begins_with ADM#`, descending. 3: Query `ADM#a`. 4: Query sparse GSI2 ascending — when a doctor approves, **remove** GSI2 attributes so the item leaves the index automatically. 5: Query GSI1 `DOC#id` (or GetItem if you store a separate lookup item). PHI note: encrypt with a customer-managed KMS key and restrict access with IAM conditions.
</details>

### Lab 3 (Medium) — Chat repository extension

Extend `ChatRepo` from Part 2.3 with:
1. `delete_conversation(conv_id)` that deletes all items in the collection (query + `batch_writer`).
2. `pin_conversation(tenant, user, conv_id)` and listing pinned conversations first (hint: a new item type in the user's partition, or a GSI1SK prefix).

**Acceptance criteria:** moto tests for both; delete handles more than 25 items (batching) and pagination.

<details><summary>Solution hints</summary>

```python
def delete_conversation(self, conv_id: str) -> int:
    n, kwargs = 0, {"KeyConditionExpression": Key("PK").eq(f"CONV#{conv_id}"),
                    "ProjectionExpression": "PK, SK"}
    with self.table.batch_writer() as bw:          # handles 25-item batches and retries
        while True:
            resp = self.table.query(**kwargs)
            for it in resp["Items"]:
                bw.delete_item(Key={"PK": it["PK"], "SK": it["SK"]}); n += 1
            if "LastEvaluatedKey" not in resp:
                return n
            kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
```
Pinning: store `PK=TENANT#t#USER#u, SK=PIN#<conv_id>` items and read them with a separate `Query` (`begins_with "PIN#"`), then merge with GSI1 results.
</details>

### Lab 4 (Hard) — LLM cache with metrics

Build an `LLMCache` (Part 3.5) wrapper for a fake LLM and simulate 10,000 requests drawn from a Zipf-like distribution of 500 questions (some very popular). Measure hit rate, p50/p95 latency with and without cache, and the "LLM calls saved". Add a `prompt_version` to the key and show that bumping it invalidates everything.

**Acceptance criteria:** run with `fakeredis` offline; with 50 concurrent threads only **one** LLM call per unique question happens (stampede protection works); report printed as a table.

<details><summary>Solution hints</summary>

- Popularity: `random.choices(questions, weights=[1/(i+1) for i in range(500)], k=10_000)`.
- Fake LLM: `time.sleep(0.2)` and count calls with a `threading.Lock`.
- Concurrency: `ThreadPoolExecutor(50)`; assert `calls == len(set(asked))`.
- fakeredis supports `set(nx=True, ex=...)`; share one `FakeServer` across clients if you create several.
</details>

### Lab 5 (Hard) — SQL vs NoSQL design review

For a bank's "GenAI relationship manager assistant", write a 1-page design choosing storage for: customer master data, account transactions (5 years), chat history, RM notes, embeddings of product documents, rate limits, and cached FX rates. Justify each choice with access patterns, consistency, scale, cost, and compliance (data residency, encryption, retention).

**Acceptance criteria:** a table with store per data type and reasons; at least one place where you explicitly reject DynamoDB and one where you reject PostgreSQL; a failure-mode section ("what if Redis is down?").

<details><summary>Solution hints</summary>

Typical answer: customer master + transactions → Aurora PostgreSQL (relational, reporting, strict consistency, existing core-banking exports); chat history + RM notes → DynamoDB (high write volume, per-conversation access, TTL by retention policy); embeddings → OpenSearch Serverless or Aurora pgvector (if data already in Aurora and scale is modest); rate limits + FX cache → ElastiCache (TTL 60 s for FX, fail-open for cache, fail-closed for rate limits on sensitive actions). All encrypted with customer-managed KMS keys in the in-country region; PITR/backups per retention rules.
</details>

---

## Interview questions

1. **What is the difference between a partition key and a sort key?**
<details><summary>Answer</summary>
The partition key is hashed to decide which partition stores the item and must be provided exactly in a Query. The sort key orders items within the same partition and supports range conditions (`begins_with`, `between`, `>`, etc.). Together they form the primary key.
</details>

2. **Query vs Scan?**
<details><summary>Answer</summary>
Query reads items from one partition key using key conditions — efficient and proportional to results. Scan reads the entire table (or index) and then filters — cost and latency grow with table size. Use Scan only for small tables, one-off jobs or exports.
</details>

3. **What is single-table design and why use it?**
<details><summary>Answer</summary>
Storing multiple entity types in one table with generic key names (PK/SK) so related items share a partition and can be fetched together in one Query (pre-joined). It reduces round trips and can reduce the number of GSIs. Downsides: harder to understand, harder to evolve with new access patterns, needs good documentation.
</details>

4. **How do you avoid hot partitions?**
<details><summary>Answer</summary>
Choose high-cardinality, evenly accessed partition keys; avoid dates/status/tenant as sole PK; shard keys with a random or calculated suffix and scatter-gather reads; cache hot reads; monitor with Contributor Insights.
</details>

5. **What is a sparse index?**
<details><summary>Answer</summary>
A GSI where only some items have the index key attributes, so only those items appear in the index. It is a cheap way to query a small subset (e.g. pending approvals, negative feedback). Removing the attribute removes the item from the index.
</details>

6. **How do you implement optimistic locking in DynamoDB?**
<details><summary>Answer</summary>
Store a `version` attribute. Updates include `ConditionExpression: version = :expected` and increment the version. If another writer changed it, the condition fails (`ConditionalCheckFailedException`), and the client reloads and retries.
</details>

7. **When would you choose PostgreSQL over DynamoDB?**
<details><summary>Answer</summary>
When access patterns are unknown or evolving, when you need joins, ad-hoc queries, aggregations and reporting, complex multi-entity transactions, or strong relational constraints — and scale is within what a tuned relational DB handles.
</details>

8. **Explain cache-aside and its risks.**
<details><summary>Answer</summary>
The app reads the cache; on a miss it reads the source and writes the result to the cache with a TTL. Risks: stale data until TTL/invalidation, cache stampede on popular keys expiring (use locks/early refresh/jittered TTLs), and cold-start load after cache failure.
</details>

9. **When is it safe to cache LLM responses?**
<details><summary>Answer</summary>
When the answer is deterministic enough (temperature 0), not personalised, and all inputs that influence it (model, prompt version, retrieved context version, tenant) are part of the cache key; with a TTL matched to how fast the underlying knowledge changes. Never share cached personal answers across users.
</details>

10. **How do GSIs affect consistency and cost?**
<details><summary>Answer</summary>
GSIs are updated asynchronously, so reads are eventually consistent. Every write that touches indexed attributes also writes to each affected GSI, consuming extra write capacity; projected attributes add storage. Keep projections lean and GSIs few.
</details>

---

## Self-check

1. What is the maximum DynamoDB item size?
2. Do `FilterExpression`s reduce read cost?
3. Which DynamoDB feature deletes expired items automatically?
4. What Redis data type is best for a sliding-window rate limiter?
5. Name one reason to choose SQL over NoSQL.

<details><summary>Answers</summary>

1. 400 KB. 2. No — they run after items are read. 3. TTL (Time to Live). 4. Sorted set. 5. Unknown/ad-hoc queries, joins/reporting, complex transactions, strong relational constraints.
</details>

## Further reading

- Amazon DynamoDB Developer Guide — https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html
- Best practices for designing and architecting with DynamoDB — https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html
- Partition key design — https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html
- Using Global Secondary Indexes — https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GSI.html
- DynamoDB transactions — https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transactions.html
- DynamoDB TTL — https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html
- Boto3 DynamoDB guide — https://boto3.amazonaws.com/v1/documentation/api/latest/guide/dynamodb.html
- Redis documentation — https://redis.io/docs/latest/
- Amazon ElastiCache caching strategies — https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/Strategies.html
- Amazon MemoryDB — https://docs.aws.amazon.com/memorydb/latest/devguide/what-is-memorydb-for-redis.html
