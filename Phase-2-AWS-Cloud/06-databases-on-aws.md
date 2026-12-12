# Module 2.6 — Databases on AWS

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 12 hours

## Why this matters for an FDE

Every GenAI application needs state: chat history, user sessions, document metadata, vector embeddings, feature flags, audit logs. Customers will ask "Should we use OpenSearch or pgvector for RAG?", "Can DynamoDB handle 50,000 requests per second at month-end?", "How do we fail over the database in under a minute?". Choosing the wrong database is one of the most expensive mistakes in a project, because data is hard to move later. An FDE must pick the right engine, model the data correctly, and run it with backups, encryption and monitoring.

## Learning objectives

- [ ] Compare relational, key-value, document, in-memory, search and vector databases on AWS
- [ ] Create and operate RDS and Aurora (Multi-AZ, read replicas, backups, IAM auth, RDS Proxy)
- [ ] Use Aurora PostgreSQL with pgvector for semantic search
- [ ] Design DynamoDB tables with partition/sort keys, GSIs and single-table patterns
- [ ] Choose DynamoDB capacity modes and use Streams, TTL, transactions and conditional writes
- [ ] Use ElastiCache (Valkey/Redis OSS) for caching, sessions and rate limiting
- [ ] Use OpenSearch Service/Serverless for full-text, hybrid and vector search
- [ ] Choose the right database with a structured decision process

---

## Part 1 — Basics

### 1.1 Database families

Analogy: different storage furniture for different things. A filing cabinet with strict folders (relational), a giant key cabinet where every key opens exactly one locker (key-value), a whiteboard for things you need instantly (in-memory), a library catalog (search), and a "find similar" librarian (vector).

| Family | AWS service | Strength | Weakness |
|---|---|---|---|
| Relational (SQL) | RDS (PostgreSQL, MySQL, MariaDB, Oracle, SQL Server, Db2), Aurora, Aurora DSQL | Joins, transactions, flexible queries | Harder to scale writes horizontally |
| Key-value / document | DynamoDB, DocumentDB (MongoDB compatible) | Massive scale, predictable ms latency, serverless | Must design for access patterns up front |
| In-memory | ElastiCache (Valkey, Redis OSS, Memcached), MemoryDB | Microsecond latency | Memory cost; durability (except MemoryDB) |
| Search | OpenSearch Service / Serverless | Full-text, logs, aggregations, vectors | Operational complexity, cost |
| Vector | Aurora/RDS PostgreSQL pgvector, OpenSearch, S3 Vectors, MemoryDB, Neptune Analytics, DocumentDB | Semantic similarity | Each has different scale/cost trade-offs |
| Graph | Neptune | Relationships, GraphRAG | Niche |
| Time series | Timestream (for InfluxDB) | IoT/metrics | Niche |
| Data warehouse | Redshift | Analytics over TBs-PBs | Not for OLTP |

### 1.2 RDS — managed relational databases

RDS runs the database engine for you: provisioning, patching, backups, failover. You choose engine, instance class, storage and network.

```bash
aws rds create-db-instance \
  --db-instance-identifier lab-pg \
  --engine postgres --engine-version 16.4 \
  --db-instance-class db.t4g.micro \
  --allocated-storage 20 --storage-type gp3 \
  --master-username dbadmin --manage-master-user-password \
  --no-publicly-accessible \
  --vpc-security-group-ids sg-0db \
  --db-subnet-group-name lab-db-subnets \
  --backup-retention-period 7 \
  --storage-encrypted \
  --deletion-protection
```

Key points:
- `--manage-master-user-password` stores the password in **Secrets Manager** with rotation. Never put passwords in code.
- Free tier (legacy accounts): `db.t3.micro`/`db.t4g.micro` Single-AZ, 20 GB. With the new credit-based free tier, usage consumes credits. **Multi-AZ doubles cost.** Stop the instance when not used (it auto-starts after 7 days!).
- Check supported engine versions: `aws rds describe-db-engine-versions --engine postgres --query "DBEngineVersions[].EngineVersion"`.

### 1.3 High availability vs read scaling

```
 Multi-AZ (HA)                              Read replicas (scale reads)
 ┌──────────┐ sync replication ┌──────────┐   ┌────────┐ async ┌─────────┐
 │ Primary  │ ───────────────► │ Standby  │   │Primary │ ────► │Replica 1│ (readable)
 │  AZ a    │  (not readable)  │  AZ b    │   └────────┘ ────► │Replica 2│ (other Region ok)
 └──────────┘                  └──────────┘
 Failover 60-120 s, same DNS endpoint     Your app must send reads to replica endpoints
```

- **Multi-AZ DB instance**: one standby, not readable, automatic failover.
- **Multi-AZ DB cluster** (PostgreSQL/MySQL): one writer + two readable standbys, faster failover (~35 s).
- **Read replicas**: asynchronous, readable, can be cross-Region; can be promoted for DR.

### 1.4 Backups

- **Automated backups**: daily snapshot + transaction logs → **point-in-time restore (PITR)** to any second within retention (1-35 days).
- **Manual snapshots**: kept until you delete them; can copy cross-Region/cross-account.
- Restore always creates a **new** instance (new endpoint) — plan DNS/config change.
- Use **AWS Backup** for central policies across RDS, Aurora, DynamoDB, EFS, etc.

### 1.5 DynamoDB in one minute

Fully managed, serverless key-value and document database. Single-digit millisecond latency at any scale. No servers, no patching, pay per request or per provisioned capacity.

```bash
aws dynamodb create-table --table-name Sessions \
  --attribute-definitions AttributeName=pk,AttributeType=S AttributeName=sk,AttributeType=S \
  --key-schema AttributeName=pk,KeyType=HASH AttributeName=sk,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST

aws dynamodb put-item --table-name Sessions --item \
  '{"pk":{"S":"USER#42"},"sk":{"S":"SESSION#2026-01-15T10:00"},"model":{"S":"claude"},"turns":{"N":"3"}}'
aws dynamodb query --table-name Sessions --key-condition-expression "pk = :p" \
  --expression-attribute-values '{":p":{"S":"USER#42"}}'
```

Free tier: DynamoDB has an **always-free** 25 GB storage + 25 provisioned RCU/WCU (provisioned mode). On-demand is billed per request (prices cut by 50% in Nov 2024).

---

## Part 2 — Intermediate

### 2.1 Amazon Aurora

Aurora is AWS's cloud-native engine compatible with **MySQL** and **PostgreSQL**.

```
         Writer instance        Reader 1        Reader 2  (up to 15 readers)
               │                   │               │
 ┌─────────────┴───────────────────┴───────────────┴──────────────┐
 │  Shared distributed storage volume: 6 copies across 3 AZs        │
 │  auto-grows up to 128 TiB (256 TiB on newer versions)             │
 └──────────────────────────────────────────────────────────────────┘
 Endpoints: cluster (writer), reader (load-balanced), custom, instance
```

| Feature | Benefit |
|---|---|
| Storage 6 copies / 3 AZs | Survives AZ loss, fast crash recovery |
| Fast failover (~30 s or less) | Reader promoted |
| Aurora Serverless v2 | Scales in fine increments (ACUs), can scale to **0 ACU** with auto-pause (since late 2024) — great for dev |
| Global Database | Cross-Region replication < 1 s lag, managed failover |
| Fast cloning | Copy-on-write clone of a TB database in minutes (test environments) |
| Backtrack (MySQL) | Rewind the DB in time without restore |
| I/O-Optimized | Predictable price for I/O-heavy workloads (no per-I/O charge) |
| Zero-ETL to Redshift | Analytics without pipelines |
| Aurora DSQL (GA 2025) | Separate distributed, serverless, active-active multi-Region PostgreSQL-compatible service |

RDS vs Aurora quick guide:

| Choose RDS when | Choose Aurora when |
|---|---|
| Small/cheap workload, need Oracle/SQL Server/Db2 | Production PostgreSQL/MySQL needing HA, read scaling, fast failover |
| Exact community engine behaviour/extensions needed | Variable load (Serverless v2), global DR, fast clones |

**RDS Proxy**: connection pooling in front of RDS/Aurora. Important for **Lambda** (many short-lived connections), and it cuts failover time for apps. Supports IAM auth and Secrets Manager.

**IAM database authentication** (no static passwords):
```python
import boto3, psycopg   # pip install "psycopg[binary]"

host, port, user, region = "mycluster.cluster-abc.ap-south-1.rds.amazonaws.com", 5432, "app_user", "ap-south-1"
token = boto3.client("rds", region_name=region).generate_db_auth_token(
    DBHostname=host, Port=port, DBUsername=user, Region=region)
conn = psycopg.connect(host=host, port=port, user=user, password=token,
                       dbname="appdb", sslmode="require")
# DB side: CREATE USER app_user; GRANT rds_iam TO app_user;
# IAM: rds-db:connect on arn:aws:rds-db:ap-south-1:111122223333:dbuser:<cluster-resource-id>/app_user
```

**RDS Data API** (Aurora): run SQL over HTTPS with IAM — no drivers, no connection management. Great for Lambda and for Bedrock Knowledge Bases (which uses it with Aurora).

```python
rds_data = boto3.client("rds-data")
resp = rds_data.execute_statement(
    resourceArn="arn:aws:rds:ap-south-1:111122223333:cluster:kb-cluster",
    secretArn="arn:aws:secretsmanager:ap-south-1:111122223333:secret:kb-admin-AbCdEf",
    database="postgres",
    sql="SELECT id, title FROM docs WHERE tenant = :t LIMIT 5",
    parameters=[{"name": "t", "value": {"stringValue": "acme"}}])
print(resp["records"])
```

### 2.2 Aurora PostgreSQL + pgvector for RAG

pgvector adds a `vector` type and similarity search to PostgreSQL. Benefits: keep vectors **next to relational data** (tenants, permissions, metadata) with SQL filters and transactions. Supported in Aurora PostgreSQL and RDS for PostgreSQL; Bedrock Knowledge Bases can use Aurora PostgreSQL as its vector store.

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE doc_chunks (
  id          bigserial PRIMARY KEY,
  tenant_id   text      NOT NULL,
  doc_id      text      NOT NULL,
  chunk       text      NOT NULL,
  metadata    jsonb,
  embedding   vector(1024)          -- e.g. Amazon Titan Text Embeddings V2 (1024 dims)
);

-- HNSW index for approximate nearest neighbour with cosine distance
CREATE INDEX ON doc_chunks USING hnsw (embedding vector_cosine_ops)
  WITH (m = 16, ef_construction = 64);
CREATE INDEX ON doc_chunks (tenant_id);

-- Query: top 5 most similar chunks for one tenant
SET hnsw.ef_search = 40;
SELECT doc_id, chunk, 1 - (embedding <=> $1) AS cosine_similarity
FROM doc_chunks
WHERE tenant_id = 'acme'
ORDER BY embedding <=> $1
LIMIT 5;
```

Operators: `<->` L2 distance, `<=>` cosine distance, `<#>` negative inner product.

Python end-to-end (Bedrock embeddings → pgvector):
```python
import json, boto3, psycopg
from pgvector.psycopg import register_vector     # pip install pgvector "psycopg[binary]"
import numpy as np

br = boto3.client("bedrock-runtime", region_name="ap-south-1")

def embed(text: str) -> np.ndarray:
    body = json.dumps({"inputText": text, "dimensions": 1024, "normalize": True})
    resp = br.invoke_model(modelId="amazon.titan-embed-text-v2:0", body=body)
    return np.array(json.loads(resp["body"].read())["embedding"], dtype=np.float32)

with psycopg.connect("host=... dbname=rag user=app password=... sslmode=require") as conn:
    register_vector(conn)
    with conn.cursor() as cur:
        chunk = "Claims above INR 5 lakh need two approvals."
        cur.execute("INSERT INTO doc_chunks (tenant_id, doc_id, chunk, embedding) VALUES (%s,%s,%s,%s)",
                    ("acme", "policy-7", chunk, embed(chunk)))
        q = embed("How many approvals for a big claim?")
        cur.execute("""SELECT doc_id, chunk FROM doc_chunks WHERE tenant_id=%s
                       ORDER BY embedding <=> %s LIMIT 3""", ("acme", q))
        for row in cur.fetchall():
            print(row)
```

Tuning tips:
- HNSW: better recall/latency than IVFFlat, slower to build, more memory. Keep index in RAM (size instance accordingly). Use `maintenance_work_mem` higher during index build.
- With filters (`WHERE tenant_id`), pgvector 0.8+ supports **iterative index scans** (`SET hnsw.iterative_scan = relaxed_order`) to avoid returning too few results.
- Use `halfvec` (16-bit) to halve memory for large collections; consider binary quantization for very large sets.
- Optimized Reads (NVMe cache) on Aurora instances like `r6gd`/`r8gd` help when the index doesn't fit in memory.

### 2.3 DynamoDB data modeling

Core concepts:

| Concept | Meaning |
|---|---|
| Item | A row (max 400 KB) |
| Partition key (PK) | Hashed to decide physical partition; must be in every query |
| Sort key (SK) | Orders items within a partition; enables range queries (`begins_with`, `between`) |
| Item collection | All items with the same PK |
| GSI (global secondary index) | Different PK/SK, eventually consistent, own capacity, up to 20 per table |
| LSI (local secondary index) | Same PK, different SK; must be defined at creation; 10 GB per partition key limit |

**Golden rule: design from access patterns, not entities.** List the queries first.

Example: GenAI chat app access patterns:
1. Get a user's profile
2. List a user's conversations, newest first
3. Get all messages in a conversation in order
4. Find conversations by status ("flagged") for moderators

Single-table design:

| pk | sk | GSI1PK | GSI1SK | attributes |
|---|---|---|---|---|
| `USER#42` | `PROFILE` | | | name, plan |
| `USER#42` | `CONV#2026-01-15T10:00#c9` | `STATUS#flagged` | `2026-01-15T10:00` | title, status |
| `CONV#c9` | `MSG#000001` | | | role=user, text |
| `CONV#c9` | `MSG#000002` | | | role=assistant, text, tokens |

- Pattern 1: `GetItem(pk=USER#42, sk=PROFILE)`
- Pattern 2: `Query(pk=USER#42, sk begins_with CONV#, ScanIndexForward=False)`
- Pattern 3: `Query(pk=CONV#c9, sk begins_with MSG#)`
- Pattern 4: `Query GSI1 (GSI1PK=STATUS#flagged)` — **sparse index**: only flagged items have GSI1PK

```python
import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table("ChatApp")
resp = table.query(
    KeyConditionExpression=Key("pk").eq("USER#42") & Key("sk").begins_with("CONV#"),
    ScanIndexForward=False, Limit=20)
for item in resp["Items"]:
    print(item["sk"], item.get("title"))
# Pagination: pass resp["LastEvaluatedKey"] as ExclusiveStartKey for the next page
```

Avoid **hot partitions**: one PK getting most traffic (e.g. `STATUS#open` with all items). Spread with write sharding (`STATUS#open#<0-9>`) or better key choice. Each partition supports up to ~3,000 RCU / 1,000 WCU; adaptive capacity helps but cannot fix a single super-hot key.

Never use `Scan` in request paths — it reads the whole table.

### 2.4 Capacity modes

| Mode | Pricing | Best for |
|---|---|---|
| On-demand | Per request (read/write request units) | Unknown or spiky traffic, new apps, dev — **default choice now** |
| Provisioned (+ auto scaling) | Per RCU/WCU-hour; reserved capacity discounts | Steady, predictable high traffic |

Units: 1 RCU = 1 strongly consistent read/s of up to 4 KB (or 2 eventually consistent); 1 WCU = 1 write/s of up to 1 KB. Transactions cost 2×. You can set **maximum throughput** on on-demand tables to cap cost.

### 2.5 Conditional writes, transactions, TTL, Streams

```python
import boto3, time
from botocore.exceptions import ClientError
ddb = boto3.client("dynamodb")

# Idempotent create: fail if already exists
try:
    ddb.put_item(TableName="Orders",
        Item={"pk": {"S": "ORDER#1001"}, "sk": {"S": "META"}, "status": {"S": "NEW"}},
        ConditionExpression="attribute_not_exists(pk)")
except ClientError as e:
    if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
        raise

# Optimistic locking with a version attribute
ddb.update_item(TableName="Orders", Key={"pk": {"S": "ORDER#1001"}, "sk": {"S": "META"}},
    UpdateExpression="SET #s = :new, version = version + :one",
    ConditionExpression="version = :v",
    ExpressionAttributeNames={"#s": "status"},
    ExpressionAttributeValues={":new": {"S": "PAID"}, ":one": {"N": "1"}, ":v": {"N": "3"}})

# Transaction: debit wallet and create order atomically (up to 100 items)
ddb.transact_write_items(TransactItems=[
    {"Update": {"TableName": "Wallets", "Key": {"pk": {"S": "USER#42"}},
                "UpdateExpression": "SET balance = balance - :amt",
                "ConditionExpression": "balance >= :amt",
                "ExpressionAttributeValues": {":amt": {"N": "500"}}}},
    {"Put": {"TableName": "Orders",
             "Item": {"pk": {"S": "ORDER#1002"}, "sk": {"S": "META"}, "amount": {"N": "500"}},
             "ConditionExpression": "attribute_not_exists(pk)"}},
], ClientRequestToken="order-1002-attempt")   # idempotency for 10 minutes

# TTL: item expires automatically (deleted typically within a few days after expiry, no cost)
ddb.update_time_to_live(TableName="Sessions",
    TimeToLiveSpecification={"Enabled": True, "AttributeName": "expires_at"})
ddb.put_item(TableName="Sessions", Item={"pk": {"S": "USER#42"}, "sk": {"S": "S#1"},
    "expires_at": {"N": str(int(time.time()) + 3600)}})
```

TTL deletion is not instant — filter expired items in queries (`expires_at > now`).

**DynamoDB Streams**: ordered (per item) change log for 24 hours → trigger Lambda for: updating search indexes/OpenSearch, sending notifications, aggregations, audit. Alternative: **Kinesis Data Streams for DynamoDB** (longer retention, more consumers). **Zero-ETL integration** to OpenSearch/Redshift for search/analytics without code.

```
 Orders table ──Streams──► Lambda ──► OpenSearch (search) / SNS (notify) / S3 (audit)
```

Other features: **PITR** (35 days, now configurable 1-35), on-demand backups, **global tables** (multi-Region active-active; now also with multi-Region strong consistency option), export to S3, import from S3, **resource-based policies**, deletion protection.

---

## Part 3 — Advanced / Production

### 3.1 ElastiCache (Valkey / Redis OSS / Memcached)

In-memory store for microsecond reads. **Valkey** is the open-source Redis fork that AWS now recommends (cheaper on ElastiCache — ~20-33% lower price than Redis OSS).

| Deployment | Notes |
|---|---|
| ElastiCache Serverless | No node sizing, scales automatically, minimum storage charge applies; quick start |
| Node-based (cluster mode enabled) | Shards + replicas, more control, reserved nodes |
| MemoryDB | Durable (multi-AZ transaction log), can be primary DB; vector search support |

Patterns:
- **Cache-aside** (lazy loading) for DB queries.
- **Session store** for web apps.
- **Rate limiting** per user/API key.
- **Semantic cache** for LLM responses (cache answers for similar questions using vector search in Valkey/MemoryDB) — big cost saver.

```python
import json, hashlib, redis    # pip install redis  (works with Valkey)

r = redis.Redis(host="my-cache.serverless.aps1.cache.amazonaws.com", port=6379, ssl=True,
                decode_responses=True)

def cached_answer(question: str, ttl: int = 3600) -> str:
    key = "llm:" + hashlib.sha256(question.strip().lower().encode()).hexdigest()
    if (hit := r.get(key)) is not None:
        return hit
    answer = call_bedrock(question)          # your function
    r.set(key, answer, ex=ttl)
    return answer

def allow_request(user_id: str, limit: int = 20, window: int = 60) -> bool:
    key = f"rl:{user_id}"
    count = r.incr(key)
    if count == 1:
        r.expire(key, window)
    return count <= limit
```

Always: in private subnets, TLS in transit, AUTH/IAM auth, encryption at rest, TTLs on keys, eviction policy set (e.g. `allkeys-lru` for pure caches).

### 3.2 Amazon OpenSearch Service / Serverless

OpenSearch (fork of Elasticsearch) supports: full-text search (BM25), log analytics with dashboards, and **vector search** (k-NN with HNSW/IVF, Faiss/Lucene engines), plus **hybrid search** (keyword + vector with score normalization) — often the best retrieval quality for RAG.

| | OpenSearch Service (managed clusters) | OpenSearch Serverless |
|---|---|---|
| Capacity | You choose nodes, shards, storage | OCUs scale automatically |
| Min cost | Smallest dev domain is cheap (`t3.small.search`) | Minimum OCUs billed even when idle (can be ~hundreds USD/month; dev mode with reduced redundancy lowers it) |
| Ops | Upgrades, shard sizing, blue/green | Minimal |
| Use | Large steady workloads, logs, fine control | Bedrock Knowledge Bases quick start, spiky workloads |

**Cost warning**: forgetting an OpenSearch Serverless vector collection created by the Bedrock Knowledge Base console wizard is one of the most common learner surprise bills. Delete it after labs.

Vector index (k-NN) mapping:
```json
PUT /kb-chunks
{
  "settings": {"index": {"knn": true}},
  "mappings": {
    "properties": {
      "text":      {"type": "text"},
      "tenant_id": {"type": "keyword"},
      "embedding": {"type": "knn_vector", "dimension": 1024,
                    "method": {"name": "hnsw", "engine": "faiss", "space_type": "innerproduct",
                               "parameters": {"m": 16, "ef_construction": 128}}}
    }
  }
}
```

Python query with SigV4 (opensearch-py):
```python
import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection, AWSV4SignerAuth  # pip install opensearch-py

creds = boto3.Session().get_credentials()
auth = AWSV4SignerAuth(creds, "ap-south-1", "aoss")   # "es" for managed domains
client = OpenSearch(hosts=[{"host": "abc123.ap-south-1.aoss.amazonaws.com", "port": 443}],
                    http_auth=auth, use_ssl=True, verify_certs=True,
                    connection_class=RequestsHttpConnection)

query_vector = embed("refund policy for damaged items").tolist()
res = client.search(index="kb-chunks", body={
    "size": 5,
    "query": {"knn": {"embedding": {"vector": query_vector, "k": 5,
                                     "filter": {"term": {"tenant_id": "acme"}}}}}
})
for hit in res["hits"]["hits"]:
    print(hit["_score"], hit["_source"]["text"][:80])
```

### 3.3 Choosing the right database — decision process

Ask these questions in order:

1. **Access patterns**: key lookups? complex ad-hoc queries/joins? full-text? similarity? analytics?
2. **Scale**: requests/sec, data size, growth.
3. **Consistency & transactions**: multi-row ACID required?
4. **Latency target**: microseconds (cache), ms (DynamoDB/Aurora), seconds OK (analytics)?
5. **Team skills & existing stack**: Postgres expertise? Oracle licenses?
6. **Ops appetite**: serverless vs managed clusters.
7. **Cost model**: steady vs spiky; minimum monthly costs.
8. **Compliance/DR**: RPO/RTO, multi-Region.

Decision cheat sheet:

| Need | Default choice |
|---|---|
| Typical business app with relational data | Aurora PostgreSQL (Serverless v2 for variable load) |
| Lift-and-shift Oracle/SQL Server | RDS for Oracle/SQL Server (or migrate to Aurora with DMS + Schema Conversion) |
| Huge scale key lookups, sessions, chat history, IoT | DynamoDB |
| Sub-ms caching, rate limiting, semantic cache | ElastiCache (Valkey) |
| Full-text + hybrid search, log analytics | OpenSearch |
| RAG vectors < ~10-50M with relational filters, team knows Postgres | Aurora PostgreSQL pgvector |
| RAG with hybrid keyword+vector at large scale | OpenSearch (Service or Serverless) |
| Very large, cost-sensitive vector store, latency ~100s ms ok | S3 Vectors |
| Analytics / BI | Redshift (Serverless), Athena on S3 |
| Multi-Region active-active SQL | Aurora DSQL or Aurora Global Database (single writer) |

GenAI reference: chat history in **DynamoDB** (TTL for retention), document metadata and permissions in **Aurora**, vectors in **pgvector** or **OpenSearch**, cache in **Valkey**.

### 3.4 Migrations

- **AWS DMS**: full load + CDC (change data capture) from on-prem Oracle/SQL Server/MySQL/PostgreSQL/MongoDB to RDS/Aurora/DynamoDB/S3. Minimal downtime cutover.
- **DMS Schema Conversion** (and the older SCT): convert Oracle/SQL Server schemas to PostgreSQL; increasingly GenAI-assisted.
- Native tools: `pg_dump`/`pg_restore`, logical replication, MySQL binlog replication.
- Always: test with production-size data, measure cutover window, plan rollback.

### 3.5 Production checklist for databases

| Area | Checklist |
|---|---|
| Network | Private/isolated subnets, SG from app SG only, no public access |
| Security | Encryption at rest (KMS) + TLS; IAM auth or Secrets Manager rotation; least-privilege DB users |
| HA | Multi-AZ / Aurora replicas in different AZs; DynamoDB is multi-AZ by default |
| Backup | PITR on; retention per policy; cross-Region/cross-account copies; **tested restore** |
| Monitoring | CloudWatch metrics + alarms (CPU, connections, replica lag, freeable memory, throttles); Performance Insights / CloudWatch Database Insights; slow query logs |
| Scaling | Read replicas, Serverless v2 limits, DynamoDB on-demand / auto scaling, RDS Proxy |
| Cost | Right-size; Graviton (`r7g/r8g`); Reserved Instances for steady RDS; stop dev DBs; Aurora I/O-Optimized decision; delete old snapshots |
| Ops | Maintenance windows; blue/green deployments for major upgrades; deletion protection |

### 3.6 CDK: Aurora Serverless v2 + DynamoDB + RDS Proxy

```python
from aws_cdk import Stack, Duration, RemovalPolicy, aws_ec2 as ec2, aws_rds as rds, aws_dynamodb as ddb
from constructs import Construct

class DataStack(Stack):
    def __init__(self, scope: Construct, cid: str, vpc: ec2.IVpc, **kw):
        super().__init__(scope, cid, **kw)

        self.cluster = rds.DatabaseCluster(self, "Aurora",
            engine=rds.DatabaseClusterEngine.aurora_postgres(version=rds.AuroraPostgresEngineVersion.VER_16_4),
            writer=rds.ClusterInstance.serverless_v2("writer"),
            readers=[rds.ClusterInstance.serverless_v2("reader", scale_with_writer=True)],
            serverless_v2_min_capacity=0.5, serverless_v2_max_capacity=8,
            vpc=vpc, vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_ISOLATED),
            credentials=rds.Credentials.from_generated_secret("dbadmin"),
            storage_encrypted=True, enable_data_api=True, iam_authentication=True,
            backup=rds.BackupProps(retention=Duration.days(7)),
            deletion_protection=False,               # True in production
            removal_policy=RemovalPolicy.SNAPSHOT)

        self.proxy = self.cluster.add_proxy("Proxy", secrets=[self.cluster.secret], vpc=vpc,
                                            iam_auth=True, require_tls=True)

        self.chat = ddb.TableV2(self, "ChatTable",
            partition_key=ddb.Attribute(name="pk", type=ddb.AttributeType.STRING),
            sort_key=ddb.Attribute(name="sk", type=ddb.AttributeType.STRING),
            billing=ddb.Billing.on_demand(),
            time_to_live_attribute="expires_at",
            point_in_time_recovery_specification=ddb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=True),
            dynamo_stream=ddb.StreamViewType.NEW_AND_OLD_IMAGES,
            global_secondary_indexes=[ddb.GlobalSecondaryIndexPropsV2(
                index_name="GSI1",
                partition_key=ddb.Attribute(name="GSI1PK", type=ddb.AttributeType.STRING),
                sort_key=ddb.Attribute(name="GSI1SK", type=ddb.AttributeType.STRING))],
            deletion_protection=False,
            removal_policy=RemovalPolicy.DESTROY)
```

Check the engine versions available in your CDK version (`AuroraPostgresEngineVersion.VER_16_x`), and set `serverless_v2_min_capacity=0` only if your engine version supports auto-pause.

---

## Real-world FDE scenario

**Customer:** A large telecom operator building a GenAI customer-support assistant for 40 million subscribers (prepaid recharges, plan questions, complaint status).

**Requirements:** Peak 8,000 chat turns/sec during outages; answers grounded in 200,000 policy/knowledge articles in English, Hindi and Tamil; complaint data in an on-prem Oracle; 90-day chat retention for regulators; p95 response under 3 s.

**Decisions:**
1. **Chat history → DynamoDB on-demand**, PK `SUB#<hashed MSISDN>`, SK `TURN#<timestamp>`, TTL 90 days. Rejected Aurora because of write spikes and connection limits. Global tables not needed (single country, data residency), PITR on.
2. **Knowledge retrieval → OpenSearch Service** (managed, 3 AZs) with hybrid search. Trade-off: pgvector was attractive (team knew Postgres), but evaluation showed **hybrid keyword + vector** gave +12% answer accuracy on product codes and plan names like "R-399" that embeddings handle poorly. Serverless was considered; managed domain chosen because steady high load made reserved instances cheaper.
3. **Complaint status → read-only Aurora PostgreSQL replica** fed by **DMS CDC** from on-prem Oracle — the LLM tool calls this via RDS Proxy, instead of querying the fragile on-prem DB directly.
4. **Semantic cache → ElastiCache Valkey**: 35% of questions during an outage are near-identical ("Why no network in Chennai?"). Cache hit rate 30-40% saved ~USD 18,000/month in model costs and cut p95 latency.
5. **Hot key problem**: an outage status item `STATUS#chennai` was read by everyone → moved to the cache with 30-second TTL.

**Lesson:** No single database; each component chosen by access pattern, with clear owners and costs documented.

## Common mistakes & how to avoid them

| Mistake | Impact | How to avoid |
|---|---|---|
| Publicly accessible RDS | Breach, brute force | `--no-publicly-accessible`, private subnets, SG chaining |
| Passwords in code/env vars | Leaks | Secrets Manager with rotation, IAM auth |
| Lambda → RDS without RDS Proxy | Connection exhaustion | RDS Proxy or Data API |
| Single-AZ prod DB | Downtime | Multi-AZ / Aurora replicas |
| Never testing restore | Backups that don't work | Quarterly restore drills |
| DynamoDB modelled like SQL (many tables, Scans) | Slow, expensive | Access-pattern-first design, Query not Scan |
| Low-cardinality partition key | Hot partitions, throttling | High-cardinality keys, write sharding |
| Relying on TTL to hide expired data immediately | Stale data shown | Filter on expiry attribute |
| Forgotten OpenSearch Serverless collection | Hundreds of USD/month | Delete after labs; budgets |
| pgvector index larger than memory | Slow queries | Size instance RAM, halfvec, Optimized Reads |
| Cache without TTL/eviction policy | Stale data, OOM | TTLs, `allkeys-lru` |

## Best practices / strategies

- **Start from access patterns and SLOs**, then choose the engine; write them in the design doc.
- **Purpose-built, but not too many**: each extra database adds ops and cost; pgvector inside an existing Aurora may beat adding OpenSearch for small corpora.
- **Security**: KMS encryption, TLS, IAM auth/Secrets Manager rotation, private subnets, DB activity streams for regulated customers.
- **Reliability**: Multi-AZ, PITR, cross-Region backup copies, Global Database / global tables for DR, documented RTO/RPO.
- **Performance**: RDS Proxy; read replicas; caching; Performance Insights; right indexes (and `EXPLAIN ANALYZE`).
- **Cost**: Aurora Serverless v2 (scale to 0 for dev), DynamoDB on-demand for spiky / provisioned + reserved for steady, Graviton, Valkey over Redis OSS, delete idle domains and old snapshots.
- **DynamoDB**: use condition expressions for integrity; idempotency tokens; Streams for side effects; avoid large items (store blobs in S3 with pointer).

## Hands-on labs

### Lab 1 (Easy) — DynamoDB chat history with TTL

**Tasks**: Create table `ChatLab` (pk/sk, on-demand). Write a Python script that stores 10 turns for 2 users with `expires_at` 1 hour ahead and queries the latest 5 turns for one user.

**Acceptance criteria**: Query returns 5 items, newest first, only for that user.

**Cleanup**: `aws dynamodb delete-table --table-name ChatLab`.

<details><summary>Solution</summary>

```python
import boto3, time
from boto3.dynamodb.conditions import Key
ddb = boto3.resource("dynamodb")
t = ddb.create_table(TableName="ChatLab", BillingMode="PAY_PER_REQUEST",
    KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
    AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}])
t.wait_until_exists()
boto3.client("dynamodb").update_time_to_live(TableName="ChatLab",
    TimeToLiveSpecification={"Enabled": True, "AttributeName": "expires_at"})
now = int(time.time())
with t.batch_writer() as bw:
    for u in ("USER#1", "USER#2"):
        for i in range(10):
            bw.put_item(Item={"pk": u, "sk": f"TURN#{now + i:012d}", "text": f"msg {i}", "expires_at": now + 3600})
resp = t.query(KeyConditionExpression=Key("pk").eq("USER#1") & Key("sk").begins_with("TURN#"),
               ScanIndexForward=False, Limit=5)
print([i["text"] for i in resp["Items"]])   # msg 9 .. msg 5
```
</details>

### Lab 2 (Medium) — Transactions and conditional writes

**Tasks**: Create `Wallets` and `Orders` tables. Implement `place_order(user, order_id, amount)` using `transact_write_items` so that it fails if balance is insufficient or the order already exists. Test 3 cases.

**Acceptance criteria**: Success case updates both; insufficient balance → `TransactionCanceledException` with `ConditionalCheckFailed` reason; duplicate order → same exception; balances never negative.

**Cleanup**: Delete both tables.

<details><summary>Solution</summary>

Use the transaction from section 2.5 wrapped in a function:
```python
from botocore.exceptions import ClientError
def place_order(user, order_id, amount):
    try:
        ddb.transact_write_items(TransactItems=[
          {"Update": {"TableName": "Wallets", "Key": {"pk": {"S": user}},
            "UpdateExpression": "SET balance = balance - :a", "ConditionExpression": "balance >= :a",
            "ExpressionAttributeValues": {":a": {"N": str(amount)}}}},
          {"Put": {"TableName": "Orders", "Item": {"pk": {"S": order_id}, "sk": {"S": "META"}, "amount": {"N": str(amount)}},
            "ConditionExpression": "attribute_not_exists(pk)"}}])
        return "OK"
    except ClientError as e:
        if e.response["Error"]["Code"] == "TransactionCanceledException":
            return [r.get("Code") for r in e.response.get("CancellationReasons", [])]
        raise
```
Orders table needs `pk`+`sk`; Wallets only `pk`. Seed wallet `USER#42` with balance 1000.
</details>

### Lab 3 (Medium) — pgvector semantic search

**Tasks**: Create an Aurora PostgreSQL Serverless v2 cluster (min 0.5 ACU) with Data API enabled, or a local `pgvector/pgvector:pg16` Docker container for zero cost. Create `doc_chunks` with HNSW index; insert 20 sentences with Titan V2 embeddings; run 3 queries.

**Acceptance criteria**: The top result for each query is semantically related; `EXPLAIN` shows the HNSW index used.

**Cleanup**: Delete cluster (skip final snapshot for labs) or stop the container.

<details><summary>Solution</summary>

Use the SQL and Python in section 2.2. Local option:
```bash
docker run -d --name pgv -e POSTGRES_PASSWORD=pass -p 5432:5432 pgvector/pgvector:pg16
```
Check index usage:
```sql
SET enable_seqscan = off;
EXPLAIN SELECT id FROM doc_chunks ORDER BY embedding <=> '[...]'::vector LIMIT 5;
-- "Index Scan using doc_chunks_embedding_idx"
```
(With only 20 rows, the planner prefers a sequential scan unless you disable it — this is normal.)
</details>

### Lab 4 (Hard) — Single-table design + Streams to a projection

**Tasks**: Implement the chat app single-table design (section 2.3) with GSI1 sparse index in CDK. Add a Lambda on the table's stream that, for every new `MSG#` item, increments a `messageCount` on the conversation item (`USER#..`/`CONV#..`). Make the Lambda idempotent.

**Acceptance criteria**: After writing 10 messages, conversation item shows `messageCount=10`; replaying the same stream records (simulate by invoking with a saved event twice) doesn't double count.

**Cleanup**: `cdk destroy`.

<details><summary>Solution</summary>

Idempotency: store the processed event ID in the counter update using a set, or use a separate `PROCESSED#<eventID>` item with `attribute_not_exists` in a transaction:
```python
import boto3, os
ddb = boto3.client("dynamodb"); T = os.environ["TABLE"]
def handler(event, context):
    for rec in event["Records"]:
        if rec["eventName"] != "INSERT": continue
        img = rec["dynamodb"]["NewImage"]
        if not img["sk"]["S"].startswith("MSG#"): continue
        conv_key = {"pk": img["convOwnerPk"], "sk": img["convSk"]}   # store pointers on message items
        try:
            ddb.transact_write_items(TransactItems=[
              {"Put": {"TableName": T, "Item": {"pk": {"S": f"PROCESSED#{rec['eventID']}"}, "sk": {"S": "X"},
                       "expires_at": {"N": "9999999999"}}, "ConditionExpression": "attribute_not_exists(pk)"}},
              {"Update": {"TableName": T, "Key": conv_key,
                          "UpdateExpression": "ADD messageCount :one",
                          "ExpressionAttributeValues": {":one": {"N": "1"}}}}])
        except ddb.exceptions.TransactionCanceledException:
            pass   # already processed
```
CDK: `fn.add_event_source(les.DynamoEventSource(table, starting_position=_lambda.StartingPosition.LATEST, batch_size=50, retry_attempts=3))`. Use a realistic TTL in production instead of `9999999999`.
</details>

## Interview questions

<details><summary>1. RDS Multi-AZ vs read replicas?</summary>

Multi-AZ = high availability with synchronous standby (not readable for instance deployments), automatic failover, same endpoint. Read replicas = asynchronous copies for read scaling and DR (can be cross-Region, promotable), separate endpoints, possible lag. Many prod systems use both.
</details>

<details><summary>2. When would you choose DynamoDB over Aurora?</summary>

Known access patterns based on keys, very high or spiky scale, need for single-digit ms latency without managing connections, serverless operations, global tables. Choose Aurora when you need flexible ad-hoc queries, joins, complex transactions across many entities, or SQL reporting.
</details>

<details><summary>3. How do you avoid hot partitions in DynamoDB?</summary>

High-cardinality partition keys; avoid using dates or status as PK alone; write sharding with random/calculated suffixes; cache hot reads (DAX/ElastiCache); sparse GSIs; check CloudWatch Contributor Insights for top keys.
</details>

<details><summary>4. pgvector vs OpenSearch for RAG?</summary>

pgvector: vectors with relational data, SQL filters, transactions, one less system, great for small-medium corpora and Postgres teams; scaling limited by instance memory. OpenSearch: native hybrid (BM25 + vector), large scale, rich filtering/aggregations, analyzers for many languages; more ops/cost (Serverless minimum OCUs). Decide by corpus size, need for keyword search, team skills and cost; evaluate retrieval quality on real queries.
</details>

<details><summary>5. Why use RDS Proxy with Lambda?</summary>

Lambda can scale to thousands of concurrent executions, each opening DB connections → exhausts `max_connections` and memory. RDS Proxy pools and reuses connections, reduces failover time, integrates IAM auth and Secrets Manager. Alternative: Aurora Data API.
</details>

<details><summary>6. Explain DynamoDB Streams use cases.</summary>

Change data capture for each item modification (24 h retention, ordered per item). Trigger Lambda to update search indexes, materialized views/aggregates, send notifications, replicate to other systems, audit. Processing must be idempotent; use bisect on error, DLQ/on-failure destination.
</details>

<details><summary>7. How does an LLM semantic cache work and what are the risks?</summary>

Embed incoming question; search a vector cache (Valkey/MemoryDB/OpenSearch) for similar previous questions above a similarity threshold; return cached answer. Saves cost and latency. Risks: wrong answer for subtly different questions (threshold tuning), personalized/permissioned data leaking between users (scope cache by tenant/user/permissions), stale answers (TTL, invalidation on document update).
</details>

<details><summary>8. What's your backup/DR strategy for Aurora in a regulated bank?</summary>

Multi-AZ replicas; automated backups with PITR (retention per policy); AWS Backup with cross-Region and cross-account (vault lock) copies; Aurora Global Database for low RPO/RTO DR in the second Indian Region; regular restore and failover drills; encryption with CMKs available in both Regions; documented runbooks.
</details>

## Self-check

1. How many copies of data does Aurora storage keep and across how many AZs?
2. What is the maximum DynamoDB item size?
3. Which pgvector operator is cosine distance?
4. What does a sparse GSI mean?
5. Why is a DynamoDB `Scan` a problem in a request path?

<details><summary>Answers</summary>

1. 6 copies across 3 AZs.
2. 400 KB.
3. `<=>`.
4. Only items that have the GSI key attributes appear in the index — cheap way to index a subset.
5. It reads the whole table: slow, consumes lots of capacity, cost grows with table size.
</details>

## Further reading

- Amazon RDS User Guide — https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Welcome.html
- Amazon Aurora User Guide — https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/CHAP_AuroraOverview.html
- Aurora Serverless v2 — https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-serverless-v2.html
- Aurora PostgreSQL as a vector store for Bedrock Knowledge Bases — https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/AuroraPostgreSQL.VectorDB.html
- RDS Proxy — https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy.html
- Amazon DynamoDB Developer Guide — https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Introduction.html
- DynamoDB best practices — https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html
- DynamoDB transactions — https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transactions.html
- Amazon ElastiCache User Guide — https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/WhatIs.html
- Amazon OpenSearch Service vector search — https://docs.aws.amazon.com/opensearch-service/latest/developerguide/vector-search.html
- OpenSearch Serverless — https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless.html
- Choosing an AWS vector database — https://docs.aws.amazon.com/prescriptive-guidance/latest/choosing-an-aws-vector-database-for-rag-use-cases/introduction.html
- AWS Database Migration Service — https://docs.aws.amazon.com/dms/latest/userguide/Welcome.html
