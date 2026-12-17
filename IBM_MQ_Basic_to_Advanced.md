# IBM MQ – Beginner to Advanced: Complete Developer and Interview Guide

**For Java and Spring Boot developers | IBM MQ 9.4 LTS | Java 21 | Jakarta Messaging**

> Learning guide, lab workbook, production reference, and interview preparation. Technical versions and vendor-specific behavior were checked against the official documentation listed at the end. Always verify the latest fix pack, platform support, license terms, and security settings before deploying.

---

## Contents

1. [Learning path and version baseline](#1-learning-path-and-version-baseline)
2. [IBM MQ fundamentals and architecture](#2-ibm-mq-fundamentals-and-architecture)
3. [Queues, topics, and message travel](#3-queues-topics-and-message-travel)
4. [Install and run IBM MQ](#4-install-and-run-ibm-mq)
5. [Administration and MQSC command reference](#5-administration-and-mqsc-command-reference)
6. [Spring Boot 3 and Java 21 project](#6-spring-boot-3-and-java-21-project)
7. [Delivery, transactions, reliability, and security](#7-delivery-transactions-reliability-and-security)
8. [Performance, availability, and operations](#8-performance-availability-and-operations)
9. [Production troubleshooting](#9-production-troubleshooting)
10. [IBM MQ and Apache Kafka](#10-ibm-mq-and-apache-kafka)
11. [Enterprise project scenarios](#11-enterprise-project-scenarios)
12. [System design interview walkthroughs](#12-system-design-interview-walkthroughs)
13. [Hands-on exercises with expected results](#13-hands-on-exercises-with-expected-results)
14. [15-day learning plan and revision sheets](#14-15-day-learning-plan-and-revision-sheets)
15. [Interview bank: beginner (30)](#15-interview-bank-beginner-30)
16. [Interview bank: intermediate (40)](#16-interview-bank-intermediate-40)
17. [Interview bank: advanced (40)](#17-interview-bank-advanced-40)
18. [Interview bank: production scenarios (20)](#18-interview-bank-production-scenarios-20)
19. [Interview bank: IBM MQ vs Kafka (20)](#19-interview-bank-ibm-mq-vs-kafka-20)
20. [Top 50 quick questions and last-minute revision](#20-top-50-quick-questions-and-last-minute-revision)
21. [Professional resume guidance](#21-professional-resume-guidance)
22. [Official references](#22-official-references)

---

## 1. Learning path and version baseline

This guide assumes Java, REST, SQL, and basic distributed-systems familiarity. Learn in order: messaging basics; queue-manager and queue administration; a local lab; Spring/Jakarta integration; then transactions, security, availability, and operational scenarios. Do the exercises rather than treating command output as production configuration.

### Version choices used by the examples

| Component | Guide baseline | Compatibility note |
|---|---|---|
| IBM MQ server | 9.4 LTS family; the official readme listed 9.4.0.30 maintenance in October 2026 | Select the latest supported 9.4 LTS fix pack/CSU for the target platform. |
| IBM MQ Jakarta client | `com.ibm.mq:com.ibm.mq.jakarta.client:9.4.4.0` | IBM distributes Jakarta Messaging and legacy JMS clients separately. |
| Java | 21 | Set Maven compiler release to 21. |
| Spring Boot | 3.5.16 baseline | Boot 3 uses Jakarta namespaces; use a currently maintained 3.x patch in real builds. |
| Database | PostgreSQL 16 | Local example only; choose a supported managed DB for production. |
| Docker MQ image | `icr.io/ibm-messaging/mq:9.4.0.30-r1` | Check the IBM registry/release page for a current tag and image-specific variables. |

**Licensing:** IBM MQ Advanced for Developers is intended for development on a developer machine. Its license restricts usage and redistribution; it is not a production entitlement. Accepting a container license is not a substitute for purchasing the correct production license. Read and accept the license directly from IBM before use. A time-limited trial may be available. Do not copy the development image into a production environment.

**Namespace distinction:** older applications commonly use `javax.jms` (JMS 2.0). Jakarta Messaging uses `jakarta.jms` (Jakarta Messaging 3.x). Spring Boot 3 and the sample below use `jakarta.jms`; do not mix both API families on one application classpath.

---

## 2. IBM MQ fundamentals and architecture

### What IBM MQ is

IBM MQ is a message-oriented middleware (MOM) product. It lets independently deployed programs exchange messages through queue managers instead of requiring a direct, simultaneously available connection between every producer and consumer. A producer puts a message; MQ stores/routs it; a consumer gets and processes it.

**Analogy:** a producer puts a sealed work envelope into a named, managed mailbox. The mailbox can retain the envelope while the recipient is offline. The sender and receiver still need agreed message formats, security, and operational ownership.

**Why use it:** decouple availability and release schedules, buffer bursts, reliably route business messages, integrate platforms (including mainframe), and support controlled delivery and recovery. **Trade-offs:** operational expertise, license/hosting cost, queue-depth capacity planning, and the need to design duplicate-safe business processing. It is not automatically a database transaction spanning arbitrary services.

### A short product history

The product family began under the **MQSeries** name, was later branded **WebSphere MQ** as IBM organized middleware under WebSphere, and is now **IBM MQ**. The brand changed over time; the core ideas—queue managers, MQI operations, queues, and channels—remain recognizable. Old documentation and application logs may still say MQSeries, WebSphere MQ, or WMQ; interpret those labels in the context of the installed release rather than assuming they are different messaging products.

### Synchronous versus asynchronous

| Pattern | Caller waits for | Coupling and failure behavior | Typical use |
|---|---|---|---|
| Synchronous REST | A response during the request | Caller and callee must both be reachable; timeout and retry behavior affect the request | Read/query or immediate validation |
| Asynchronous MQ | Usually a put acknowledgment, not completion of downstream work | Producer can proceed while consumer is offline; completion may be later or reported separately | Orders, claims, payment workflow, legacy integration |

Do not tell a user “payment completed” just because a message was accepted by MQ. Distinguish **accepted**, **processed**, and **business outcome confirmed**.

### Core components

* **Queue manager (QM):** independent runtime and administrative boundary that owns queues, channels, listeners, logs, security rules, and message state. Applications connect locally (bindings) or remotely (client connection).
* **Queue:** named store for messages. A queue manager controls its local queues.
* **Topic:** publication address. A publisher publishes; each matching subscription receives its own copy/stream according to subscription and durability configuration.
* **Producer / consumer:** program that puts / gets messages. A service may do both.
* **Channel:** communication definition. A `SVRCONN` channel is used by a client application; `SDR`/`RCVR` channels carry messages between queue managers.
* **Listener:** accepts inbound network connections for a queue manager, commonly TCP port 1414 in a lab.
* **MQI:** native MQ API. **JMS/Jakarta Messaging:** Java messaging APIs implemented by MQ provider classes. JMS is not the MQ server itself.
* **Message:** body plus headers/properties. MQMD (MQ Message Descriptor) contains fields such as message ID, correlation ID, persistence, priority, and expiry.

### Architecture and point-to-point flow

```mermaid
flowchart LR
  P[Producer application] -->|MQPUT / JMS send| Q[Queue manager QM1]
  Q --> L[Local queue ORDERS.IN]
  L -->|MQGET / JMS receive| C[Consumer application]
  C --> D[(Business database)]
```

```text
Producer -- put --> QM1 / ORDERS.IN -- get --> Consumer
    |                   |                            |
 business event     persistent log               process + commit
```

For a remote destination, the sending application puts to a remote-queue definition. The source QM resolves a route, stages the message on a transmission queue (XMITQ), and a sender channel moves it to a receiver channel on the destination QM. The destination QM then places it on the target local queue.

```mermaid
flowchart LR
  A[App] --> QA[QM A: remote queue alias]
  QA --> X[XMITQ]
  X -->|SDR channel / TCP| R[QM B: RCVR channel]
  R --> QB[Target local queue]
  QB --> B[Consumer]
```

### Message lifecycle

1. Producer serializes a body and sets metadata (including a stable business event ID).
2. MQ validates access, destination, and size; a put may be syncpoint-controlled.
3. A persistent message is protected by queue-manager recovery logging; a nonpersistent message has weaker restart survival guarantees.
4. A consumer browses or gets. A destructive get is typically held under syncpoint until commit; rollback makes it eligible for redelivery.
5. Expiry can make a message unavailable after its lifetime. A poison message can repeatedly fail and should be routed for investigation rather than retried forever.
6. After successful processing, commit the relevant transaction; acknowledge what can be acknowledged. Record business idempotency independently.

**Persistence is not “never lost”:** recovery depends on queue type, syncpoint, log/storage health, queue-manager recovery, replication/HA design, and administrative operations. **Exactly-once business effect is not implied by reliable delivery.**

### Message attributes that matter

* **Persistence:** `PERSISTENT` requests recovery across QM restart, with extra logging/storage cost; `NOT_PERSISTENT` is suitable only when the business accepts possible loss.
* **Expiry:** a lifetime in tenths of a second in MQMD/JMS mapping; `UNLIMITED` is not a substitute for operational cleanup. Expired messages may be removed or handled according to the product/configuration path.
* **Priority:** influences selection/order only within documented rules. Queue delivery-sequence configuration can be FIFO or FIFO-within-priority; messages at equal priority retain arrival order. Priority is not a strict preemption or business-order guarantee.
* **MsgId:** MQ-generated identity for a particular message instance. Do not use it as the sole business idempotency key.
* **CorrelId:** application-set or copied identifier to match a reply to a request. It does not itself implement request/reply.
* **Format / content type / properties:** describe payload and routing metadata. Version message schemas and validate untrusted input.

---

## 3. Queues, topics, and message travel

| Queue type | What it means | Example / use |
|---|---|---|
| Local (`QLOCAL`) | Queue hosted by this QM; messages reside here | `ORDERS.IN` |
| Remote (`QREMOTE`) | Routing definition naming target QM and target queue; payload is not stored here | `PAYMENTS.OUT` directs to `QM.PAY` / `PAYMENTS.IN` |
| Alias (`QALIAS`) | Alternate name that resolves to another queue or topic | `ORDERS.CURRENT` redirects callers without changing their config |
| Model (`QMODEL`) | Template used to create a dynamic queue when opened | Per-request reply queue |
| Dynamic | Local queue created from a model (temporary or permanent dynamic) | Private request/reply response queue |
| Transmission (`QLOCAL` with `USAGE(XMITQ)`) | Holds outbound messages pending a channel | `QM.PAY.XMITQ` |
| Dead-letter (DLQ) | Holds messages that cannot be delivered to a destination | `SYSTEM.DEAD.LETTER.QUEUE` (if defined/configured) |
| Backout | Application convention for messages repeatedly rolled back | `ORDERS.BOQ`; app routes poison message after threshold |
| Cluster queue | Local queue advertised in an MQ cluster for workload routing | `CLAIMS.IN` hosted on one or more cluster QMs |

**Important:** an MQ cluster is not one shared FIFO queue and does not mean every message is broadcast to every queue manager. It provides distributed queue definitions and workload routing. A cluster queue is a queue definition advertised in the cluster; actual messages are stored on the destination QM selected by routing.

```mermaid
flowchart LR
  APP[Application] -->|logical name| ALIAS[Alias queue]
  ALIAS --> LOCAL[Local queue]
  APP --> REMOTE[Remote queue definition]
  REMOTE --> XMITQ[Transmission queue]
  XMITQ -->|sender and receiver channel| DEST[Destination QM local queue]
  MODEL[Model queue] --> DYNAMIC[Dynamic reply queue]
```

### Point-to-point and publish/subscribe

In point-to-point, a queue usually gives a message to one competing consumer. Competing consumers can improve throughput but may affect ordering. In publish/subscribe, publications are routed to subscriptions; multiple subscribers can each receive a copy. Subscription durability determines whether subscription messages survive subscriber disconnection. Model subscriber scope and retention explicitly.

### Queues/channels/listeners: relationship

Applications connect via a queue manager. A remote Java app uses a client connection to a `SVRCONN` channel served by a listener. Inter-QM delivery uses paired `SDR` and `RCVR` channels (or other supported channel patterns), plus a route and XMITQ. Channel names and transport definitions must match; a listener only opens a port—it does not grant authorization.

---

## 4. Install and run IBM MQ

### Option A — Docker developer lab

Use only after reading IBM's developer image license. The image tag below is a documented release example; confirm it still exists and is appropriate before pulling.

```powershell
# After creating the secret files required by the Compose example below:
docker compose pull mq
docker compose up -d
docker compose logs -f mq
```

Wait for the logs to report the queue manager is ready. The 9.4 developer image requires admin/app password secrets; the Compose example below mounts them. Image versions may require additional configuration; use the matching IBM image documentation and never assume default credentials are safe. Admin web console, when enabled, is for local lab use; restrict published ports and credentials.

Example `compose.yaml` for a local development environment (the two MQ secret files must be created locally and excluded from source control):

```yaml
services:
  mq:
    image: icr.io/ibm-messaging/mq:9.4.0.30-r1
    container_name: mqdev
    environment:
      LICENSE: accept
      MQ_QMGR_NAME: QM1
    ports:
      - "1414:1414"
      - "9443:9443"
    volumes:
      - mqdata:/mnt/mqm
    secrets:
      - source: mqAdminPassword
        target: mqAdminPassword
      - source: mqAppPassword
        target: mqAppPassword
    healthcheck:
      test: ["CMD", "bash", "-lc", "dspmq -m QM1 | grep -q Running"]
      interval: 15s
      timeout: 5s
      retries: 12
  db:
    image: postgres:16
    environment:
      POSTGRES_DB: orders
      POSTGRES_USER: orders
      POSTGRES_PASSWORD: ${DB_PASSWORD:?Set a local DB_PASSWORD}
    ports:
      - "5432:5432"
    volumes:
      - dbdata:/var/lib/postgresql/data
secrets:
  mqAdminPassword:
    file: ./secrets/mqAdminPassword
  mqAppPassword:
    file: ./secrets/mqAppPassword
volumes:
  mqdata:
  dbdata:
```

For IBM MQ 9.4, the developer image uses mounted password secrets; the older admin/app password environment variables are not provided. Create the two local secret files at the paths shown, keep them out of source control, and use the exact secret names/mount locations documented for the image tag. Container defaults/required variables are image-version-specific; validate them against IBM's container README. A health check reporting `Running` does not prove that the application user is authorized to put/get. The PostgreSQL service is for local development only.

After startup, create the application queues and give the configured application principal only the required object rights. In the example image, verify the principal name and default channel against the image documentation before using these lab commands:

```powershell
docker exec -it mqdev bash
runmqsc QM1
```

```mqsc
DEFINE QLOCAL('APP.REQUEST') DEFPSIST(YES) MAXDEPTH(5000) BOTHRESH(5) BOQNAME('APP.BOQ')
DEFINE QLOCAL('APP.REPLY') DEFPSIST(YES) MAXDEPTH(5000)
DEFINE QLOCAL('APP.BOQ') DEFPSIST(YES)
SET AUTHREC OBJTYPE(QUEUE) PROFILE('APP.REQUEST') PRINCIPAL('app') AUTHADD(put,get,browse,inq)
SET AUTHREC OBJTYPE(QUEUE) PROFILE('APP.REPLY') PRINCIPAL('app') AUTHADD(put,get,browse,inq)
END
```

Set `MQ_PASSWORD` in the Java application's secret environment to the same app-user password supplied to the container. `BOQNAME` handling for Jakarta/JMS clients should be verified with a rollback test and adequate rights on both queues.

### Option B — Linux installation

1. Choose a supported Linux distribution and IBM MQ 9.4 LTS fix pack for its architecture. Obtain the installation image through IBM's official download channel; verify checksums/signatures where supplied.
2. Read and accept the IBM license (`mqlicense.sh`); installation rights and runtime rights are different questions.
3. For RPM-based systems, install required packages from the extracted media using IBM's documented `dnf`/RPM workflow. A typical server needs runtime and server components; exact package names depend on the media.
4. Set the MQ installation as primary when appropriate: `setmqinst -i -p /opt/mqm`.
5. Create a QM as a dedicated service identity, configure filesystem ownership, logs, data path, limits, monitoring, and recovery backups.
6. Configure MQSC objects, authentication, authorization, TLS, firewall policy, and operational alerts before exposing a listener.

Illustrative RPM-media workflow (review exact package and license instructions supplied with the chosen fix pack):

```bash
tar -xvf IBM_MQ_9.4.0_LINUX_X86-64.tar.gz
cd MQServer
./mqlicense.sh -text_only
# After accepting the license in the interactive prompt:
dnf install ./MQSeriesRuntime-*.rpm ./MQSeriesServer-*.rpm ./MQSeriesSDK-*.rpm
```

Do not copy install commands from one distro/architecture to another without checking IBM's support matrix.

### Option C — Windows desktop lab

1. Download the Windows MQ 9.4 LTS media from IBM's official channel and verify it is supported for your Windows version.
2. Read and accept the license. Run the installer elevated only when required; select server, client, samples, and Explorer as needed.
3. Use IBM MQ Explorer's Create Queue Manager wizard or an elevated MQ command prompt to create a lab QM and start it.
4. Create queues/channels using Explorer or `runmqsc`; configure local test identity and firewall rules, then connect a sample client.
5. Apply current fix packs and secure the service account/data paths. Windows install layout, service account, firewall, and feature availability differ by package. Do not expose port 1414 publicly for a learning lab.

### Create a local QM and objects

On a Linux host with MQ environment initialized (`. /opt/mqm/bin/setmqenv -s`), run:

```bash
crtmqm QM1
strmqm QM1
runmqsc QM1
```

At the `runmqsc` prompt:

```mqsc
DEFINE QLOCAL('APP.REQUEST') DEFPSIST(YES) MAXDEPTH(5000)
DEFINE QLOCAL('APP.REPLY') DEFPSIST(YES) MAXDEPTH(5000)
DEFINE QLOCAL('APP.BOQ') DEFPSIST(YES)
ALTER QLOCAL('APP.REQUEST') BOTHRESH(5) BOQNAME('APP.BOQ')
DEFINE TOPIC('APP.EVENTS') TOPICSTR('app/events')
DEFINE LISTENER('APP.LSTR') TRPTYPE(TCP) PORT(1414) CONTROL(QMGR)
START LISTENER('APP.LSTR')
END
```

Inspect the default dead-letter queue and queue-manager setting (`DISPLAY QLOCAL('SYSTEM.DEAD.LETTER.QUEUE')`; `DISPLAY QMGR DEADQ`). If the system queue exists and is not already assigned, set the QM dead-letter queue using `ALTER QMGR DEADQ('SYSTEM.DEAD.LETTER.QUEUE')`. Do not redefine or overwrite IBM-supplied objects blindly. A listener can be started by the QM if configured with `CONTROL(QMGR)`.

To define a client channel, first decide the identity and TLS/authentication policy. A deliberately incomplete authorization-free channel is **not** a production example. The IBM developer image typically provisions its own development channel; use that for its local lab. For a separately configured deployment, define a `SVRCONN` only as part of a reviewed security setup: configure `CONNAUTH`, a narrowly scoped `CHLAUTH` rule, OAM rights for the application principal, TLS certificates and a supported cipher suite, then test both authorized and denied connections. Exact `IDPWOS`/LDAP and TLS commands depend on platform and identity infrastructure; never copy a permissive `MCAUSER('mqm')` recipe.

### Explorer and Console

IBM MQ Explorer is a desktop administration UI (platform/support depends on current MQ package); IBM MQ Console is a browser-based administration interface available in supported server/container configurations. Use them to inspect QMs, queues, channel status, and depth; they do not replace change control, least-privilege access, audit, or repeatable configuration.

### Send, receive, and monitor

After connecting to the local QM, IBM sample tools can help:

```bash
amqsput APP.REQUEST QM1
# type a line, then Ctrl-D (Linux/macOS) or platform-appropriate EOF
amqsget APP.REQUEST QM1
```

The sample programs may not be installed in every package. For remote use, provide client connection details using supported sample options/configuration rather than hardcoding host settings. Check depth with `DISPLAY QLOCAL('APP.REQUEST') CURDEPTH MAXDEPTH`; see [command reference](#5-administration-and-mqsc-command-reference).

### Connection troubleshooting checklist

Confirm, in order: QM is running; DNS/host and port reachable; listener running on correct interface; firewall allows path; channel name matches; client library is compatible; TLS trust/key settings match; `CHLAUTH` and `CONNAUTH` permit the identity; OAM permits the queue operation; queue name and case are correct. Preserve MQ error logs and client exception details.

---

## 5. Administration and MQSC command reference

MQSC (MQ Script Commands) is the administrative command language. Issue commands to a named QM with `runmqsc QM1`, or run scripts noninteractively: `runmqsc QM1 < setup.mqsc`. Review the output and return code; successful command submission does not prove application connectivity.

| Command | Purpose / safe example |
|---|---|
| `dspmq` | List local QMs and status |
| `dspmq -m QM1 -o status` | Show QM1 status |
| `dspmqver` | Show installed MQ version and build |
| `crtmqm QM1` | Create QM. Changes filesystem/log setup; follow platform and capacity design. |
| `strmqm QM1` | Start QM |
| `endmqm QM1` | Request normal stop; check application impact and use an approved change window. |
| `endmqm -i QM1` | Immediate stop; disruptive, may force recovery. **Do not run in production without authorization.** |
| `runmqsc QM1` | Enter MQSC shell |
| `amqsput APP.REQUEST QM1` | IBM sample producer |
| `amqsget APP.REQUEST QM1` | IBM sample destructive consumer |
| `amqsbcg APP.REQUEST QM1` | Browse messages; availability/package may vary |

Useful read commands:

```mqsc
DISPLAY QMGR ALL
DISPLAY QLOCAL('APP.REQUEST') ALL
DISPLAY QSTATUS('APP.REQUEST') TYPE(QUEUE) ALL
DISPLAY CHSTATUS(*) ALL
DISPLAY LSSTATUS(*) ALL
```

`DISPLAY QSTATUS` reports runtime status; `DISPLAY QLOCAL` reports definition. Use exact syntax supported by the target platform/version.

Define/update examples:

```mqsc
DEFINE QLOCAL('APP.REQUEST') DEFPSIST(YES) MAXDEPTH(5000)
ALTER QLOCAL('APP.REQUEST') MAXDEPTH(8000)
DEFINE QREMOTE('PAYMENTS.OUT') RNAME('PAYMENTS.IN') RQMNAME('QMPAY') XMITQ('QMPAY.XMITQ')
DEFINE QLOCAL('QMPAY.XMITQ') USAGE(XMITQ) DEFPSIST(YES)
DEFINE CHANNEL('TO.QMPAY') CHLTYPE(SDR) TRPTYPE(TCP) CONNAME('mq-pay.example.net(1414)') XMITQ('QMPAY.XMITQ')
DEFINE CHANNEL('FROM.QMAPP') CHLTYPE(RCVR) TRPTYPE(TCP)
DEFINE LISTENER('APP.LSTR') TRPTYPE(TCP) PORT(1414) CONTROL(QMGR)
```

Inter-QM channel definitions are paired: sender-side and receiver-side names/attributes must align; channel authentication, TLS, certificates, and network policy also must be configured. A `QREMOTE` does not create the destination objects on the remote QM.

**Destructive/operational cautions:** queue deletion/purge, `CLEAR QLOCAL`, immediate QM stop, log/file removal, and permissive security changes can lose messages, disrupt business, or expose systems. They are intentionally not given as “quick fix” commands. Confirm authorization, impact, backups, message disposition, and a rollback plan first. `ALTER QLOCAL` can change limits with availability/capacity consequences; increasing a limit is not a root-cause fix.

### Useful Linux support commands

```bash
ps -ef | grep '[d]spmq'
ss -lntp | grep 1414
df -h
free -h
ulimit -a
tail -n 100 /var/mqm/qmgrs/QM1/errors/AMQERR01.LOG
```

Common log locations vary by installation/platform; check the configured MQ data path. Collect timestamp with timezone, QM name, app/client version, reason code, channel, queue, sanitized identity, and recent change history. Avoid posting secrets, private certificates, or production payloads in tickets.

Representative output (wording and columns vary by platform/release):

```text
$ dspmq
QMNAME(QM1)                                      STATUS(Running)

AMQ8409I: Display Queue Status details.
  QUEUE(APP.REQUEST) TYPE(QUEUE)
  CURDEPTH(0) IPPROCS(1) OPPROCS(0)
```

For channel/listener checks, `DISPLAY CHSTATUS(*) ALL` and `DISPLAY LSSTATUS(*) ALL` return runtime status records; an absent record can mean the channel/listener is not currently active, not that its definition is missing. Confirm definitions separately with `DISPLAY CHANNEL(*)` and `DISPLAY LISTENER(*)`.

---

## 6. Spring Boot 3 and Java 21 project

This compact reference application accepts a REST order, publishes a persistent JSON message to MQ, and consumes it. PostgreSQL stores processed event IDs with a unique key so a redelivery cannot repeat the sample business action. JMS and database commits are **not atomic together** in this setup; a production-grade producer that must atomically save state and publish should use a transactional outbox or a correctly engineered XA/JTA design.

### Project layout

```text
mq-order-service/
  pom.xml
  compose.yaml
  src/main/resources/application.yml
  src/main/resources/schema.sql
  src/main/java/com/example/mqorder/MqOrderApplication.java
  src/main/java/com/example/mqorder/config/MqProperties.java
  src/main/java/com/example/mqorder/config/MqConfiguration.java
  src/main/java/com/example/mqorder/api/OrderRequest.java
  src/main/java/com/example/mqorder/api/OrderController.java
  src/main/java/com/example/mqorder/api/ApiExceptionHandler.java
  src/main/java/com/example/mqorder/messaging/OrderEvent.java
  src/main/java/com/example/mqorder/messaging/OrderPublisher.java
  src/main/java/com/example/mqorder/messaging/OrderListener.java
  src/main/java/com/example/mqorder/persistence/OrderEntity.java
  src/main/java/com/example/mqorder/persistence/OrderRepository.java
  src/main/java/com/example/mqorder/service/OrderProcessingService.java
  src/test/java/com/example/mqorder/messaging/OrderEventTest.java
  src/test/java/com/example/mqorder/service/OrderProcessingServiceTest.java
  src/test/java/com/example/mqorder/MqOrderIntegrationTest.java
```

### `pom.xml`

```xml
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.example</groupId>
  <artifactId>mq-order-service</artifactId>
  <version>1.0.0</version>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>3.5.16</version>
    <relativePath/>
  </parent>
  <properties>
    <java.version>21</java.version>
    <maven.compiler.release>21</maven.compiler.release>
    <ibm.mq.version>9.4.4.0</ibm.mq.version>
  </properties>
  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework</groupId>
      <artifactId>spring-jms</artifactId>
    </dependency>
    <dependency>
      <groupId>jakarta.jms</groupId>
      <artifactId>jakarta.jms-api</artifactId>
    </dependency>
    <dependency>
      <groupId>com.ibm.mq</groupId>
      <artifactId>com.ibm.mq.jakarta.client</artifactId>
      <version>${ibm.mq.version}</version>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-jdbc</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-data-jpa</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-validation</artifactId>
    </dependency>
    <dependency>
      <groupId>org.postgresql</groupId>
      <artifactId>postgresql</artifactId>
      <scope>runtime</scope>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-test</artifactId>
      <scope>test</scope>
    </dependency>
  </dependencies>
  <build>
    <plugins>
      <plugin>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-maven-plugin</artifactId>
      </plugin>
    </plugins>
  </build>
</project>
```

### `application.yml`

```yaml
server:
  port: 8080
spring:
  datasource:
    url: ${DB_URL:jdbc:postgresql://localhost:5432/orders}
    username: ${DB_USER:orders}
    password: ${DB_PASSWORD}
  sql:
    init:
      mode: always
  jpa:
    hibernate:
      ddl-auto: validate
app:
  mq:
    host: ${MQ_HOST:localhost}
    port: ${MQ_PORT:1414}
    queue-manager: ${MQ_QMGR:QM1}
    channel: ${MQ_CHANNEL:DEV.APP.SVRCONN}
    username: ${MQ_USER:app}
    password: ${MQ_PASSWORD}
    request-queue: ${MQ_REQUEST_QUEUE:APP.REQUEST}
    reply-queue: ${MQ_REPLY_QUEUE:APP.REPLY}
logging:
  level:
    com.example.mqorder: INFO
```

`DB_PASSWORD` and `MQ_PASSWORD` must be supplied through a local secret manager/environment, never committed. For TLS, configure MQ client TLS using IBM client-supported truststore/keystore and cipher settings; do not turn off certificate validation to “make it work.”

### `schema.sql`

```sql
CREATE TABLE IF NOT EXISTS processed_order_event (
    event_id VARCHAR(100) PRIMARY KEY,
    order_id VARCHAR(100) NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS accepted_order (
    order_id VARCHAR(100) PRIMARY KEY,
    customer_id VARCHAR(100) NOT NULL,
    accepted_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### Application and MQ configuration

```java
package com.example.mqorder;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import com.example.mqorder.config.MqProperties;

@SpringBootApplication
@EnableConfigurationProperties(MqProperties.class)
public class MqOrderApplication {
    public static void main(String[] args) {
        SpringApplication.run(MqOrderApplication.class, args);
    }
}
```

```java
package com.example.mqorder.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "app.mq")
public record MqProperties(
        String host, int port, String queueManager, String channel,
        String username, String password, String requestQueue, String replyQueue) {
}
```

```java
package com.example.mqorder.config;

import com.ibm.mq.jakarta.jms.MQConnectionFactory;
import com.ibm.msg.client.jakarta.wmq.WMQConstants;
import jakarta.jms.ConnectionFactory;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.jms.annotation.EnableJms;
import org.springframework.jms.config.DefaultJmsListenerContainerFactory;
import org.springframework.jms.core.JmsTemplate;

@Configuration
@EnableJms
public class MqConfiguration {
    @Bean
    ConnectionFactory connectionFactory(MqProperties p) throws Exception {
        MQConnectionFactory factory = new MQConnectionFactory();
        factory.setHostName(p.host());
        factory.setPort(p.port());
        factory.setQueueManager(p.queueManager());
        factory.setChannel(p.channel());
        factory.setTransportType(WMQConstants.WMQ_CM_CLIENT);
        var credentials = new org.springframework.jms.connection.UserCredentialsConnectionFactoryAdapter();
        credentials.setTargetConnectionFactory(factory);
        credentials.setUsername(p.username());
        credentials.setPassword(p.password());
        return credentials;
    }

    @Bean
    JmsTemplate jmsTemplate(ConnectionFactory connectionFactory,
                            org.springframework.jms.support.converter.MessageConverter converter) {
        JmsTemplate template = new JmsTemplate(connectionFactory);
        template.setExplicitQosEnabled(true);
        template.setDeliveryPersistent(true);
        template.setSessionTransacted(true);
        template.setMessageConverter(converter);
        return template;
    }

    @Bean
    DefaultJmsListenerContainerFactory jmsListenerContainerFactory(
            ConnectionFactory connectionFactory,
            org.springframework.jms.support.converter.MessageConverter converter) {
        DefaultJmsListenerContainerFactory factory = new DefaultJmsListenerContainerFactory();
        factory.setConnectionFactory(connectionFactory);
        factory.setSessionTransacted(true);
        factory.setConcurrency("1-4");
        factory.setMessageConverter(converter);
        return factory;
    }

    @Bean
    org.springframework.jms.support.converter.MessageConverter messageConverter(
            com.fasterxml.jackson.databind.ObjectMapper objectMapper) {
        var converter = new org.springframework.jms.support.converter.MappingJackson2MessageConverter();
        converter.setObjectMapper(objectMapper);
        converter.setTargetType(org.springframework.jms.support.converter.MessageType.TEXT);
        converter.setTypeIdPropertyName("_type");
        converter.setTypeIdMappings(java.util.Map.of(
                "OrderEvent", com.example.mqorder.messaging.OrderEvent.class));
        return converter;
    }
}
```

### DTO, REST API, and publisher

```java
package com.example.mqorder.api;

import jakarta.validation.constraints.NotBlank;

public record OrderRequest(@NotBlank String orderId, @NotBlank String customerId) {
}
```

```java
package com.example.mqorder.messaging;

import java.time.Instant;

public record OrderEvent(String eventId, String orderId, String customerId, Instant createdAt) {
}
```

```java
package com.example.mqorder.messaging;

import com.example.mqorder.config.MqProperties;
import com.example.mqorder.api.OrderRequest;
import java.time.Instant;
import org.springframework.jms.core.JmsTemplate;
import org.springframework.stereotype.Service;

@Service
public class OrderPublisher {
    private final JmsTemplate jmsTemplate;
    private final MqProperties properties;

    public OrderPublisher(JmsTemplate jmsTemplate, MqProperties properties) {
        this.jmsTemplate = jmsTemplate;
        this.properties = properties;
    }

    public OrderEvent publish(OrderRequest request) {
        OrderEvent event = new OrderEvent(
                request.orderId(), request.orderId(), request.customerId(), Instant.now());
        jmsTemplate.convertAndSend(properties.requestQueue(), event, message -> {
            message.setJMSCorrelationID(event.eventId());
            message.setStringProperty("eventType", "OrderCreated");
            message.setStringProperty("schemaVersion", "1");
            return message;
        });
        return event;
    }
}
```

The configured Jackson converter serializes the record as JSON text and maps the allowlisted `_type` header back to `OrderEvent`; do not use Java native object serialization for an inter-service contract.

```java
package com.example.mqorder.api;

import com.example.mqorder.messaging.OrderEvent;
import com.example.mqorder.messaging.OrderPublisher;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/orders")
public class OrderController {
    private final OrderPublisher publisher;

    public OrderController(OrderPublisher publisher) {
        this.publisher = publisher;
    }

    @PostMapping
    @ResponseStatus(HttpStatus.ACCEPTED)
    public OrderEvent create(@jakarta.validation.Valid @RequestBody OrderRequest request) {
        return publisher.publish(request);
    }
}
```

Spring Boot web provides Jackson's `ObjectMapper`. The converter is installed on both `JmsTemplate` and the listener factory, so the wire body is JSON text and `_type` is mapped only to the explicitly allowed `OrderEvent` class.

### Consumer and idempotent database action

```java
package com.example.mqorder.service;

import com.example.mqorder.messaging.OrderEvent;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class OrderProcessingService {
    private final JdbcTemplate jdbc;
    private final com.example.mqorder.persistence.OrderRepository orderRepository;

    public OrderProcessingService(
            JdbcTemplate jdbc,
            com.example.mqorder.persistence.OrderRepository orderRepository) {
        this.jdbc = jdbc;
        this.orderRepository = orderRepository;
    }

    @Transactional
    public boolean processOnce(OrderEvent event) {
        int inserted = jdbc.update("""
                INSERT INTO processed_order_event(event_id, order_id)
                VALUES (?, ?)
                ON CONFLICT (event_id) DO NOTHING
                """, event.eventId(), event.orderId());
        if (inserted == 0) {
            return false;
        }
        orderRepository.saveAndFlush(new com.example.mqorder.persistence.OrderEntity(
                event.orderId(), event.customerId()));
        return true;
    }
}
```

```java
package com.example.mqorder.persistence;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "accepted_order")
public class OrderEntity {
    @Id
    @Column(name = "order_id", nullable = false, length = 100)
    private String orderId;

    @Column(name = "customer_id", nullable = false, length = 100)
    private String customerId;

    protected OrderEntity() {
    }

    public OrderEntity(String orderId, String customerId) {
        this.orderId = orderId;
        this.customerId = customerId;
    }

    public String getOrderId() {
        return orderId;
    }

    public String getCustomerId() {
        return customerId;
    }
}
```

```java
package com.example.mqorder.persistence;

import org.springframework.data.jpa.repository.JpaRepository;

public interface OrderRepository extends JpaRepository<OrderEntity, String> {
}
```

```java
package com.example.mqorder.messaging;

import com.example.mqorder.service.OrderProcessingService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jms.annotation.JmsListener;
import org.springframework.stereotype.Component;

@Component
public class OrderListener {
    private static final Logger log = LoggerFactory.getLogger(OrderListener.class);
    private final OrderProcessingService service;

    public OrderListener(OrderProcessingService service) {
        this.service = service;
    }

    @JmsListener(destination = "${app.mq.request-queue}")
    public void receive(OrderEvent event) {
        boolean firstDelivery = service.processOnce(event);
        if (firstDelivery) {
            log.info("Processed order eventId={} orderId={}", event.eventId(), event.orderId());
        } else {
            log.info("Ignored duplicate eventId={}", event.eventId());
        }
    }
}
```

The local JMS listener session rolls back when processing throws; configure a bounded backout threshold and a reviewed poison-message route on the QM, then monitor the BOQ/DLQ. This sample derives its event ID from the unique order ID; a real API should accept and persist an explicit idempotency key or create an outbox event. Validate identity, schema, body size, and allowed event types before processing.

### API errors and validation

```java
package com.example.mqorder.api;

import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

@RestControllerAdvice
public class ApiExceptionHandler {
    @ExceptionHandler(IllegalArgumentException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    public Map<String, String> badRequest(IllegalArgumentException ex) {
        return Map.of("error", ex.getMessage());
    }
}
```

For production, return a stable error contract, validate requests with Bean Validation (`@Valid`) and `spring-boot-starter-validation`, avoid returning internal exceptions, and distinguish “accepted into MQ” from “business processing completed.” Add authentication/authorization at the REST boundary and redact personal/payment data from logs.

### Tests, run, and verify

```java
package com.example.mqorder.messaging;

import static org.junit.jupiter.api.Assertions.*;
import java.time.Instant;
import org.junit.jupiter.api.Test;

class OrderEventTest {
    @Test
    void eventCarriesStableBusinessFields() {
        OrderEvent event = new OrderEvent("evt-1", "order-7", "customer-2", Instant.EPOCH);
        assertEquals("evt-1", event.eventId());
        assertEquals("order-7", event.orderId());
    }
}
```

Mockito unit test for deduplication (add `OrderProcessingServiceTest.java`):

```java
package com.example.mqorder.service;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

import com.example.mqorder.messaging.OrderEvent;
import com.example.mqorder.persistence.OrderEntity;
import com.example.mqorder.persistence.OrderRepository;
import java.time.Instant;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.jdbc.core.JdbcTemplate;

@ExtendWith(MockitoExtension.class)
class OrderProcessingServiceTest {
    @Mock JdbcTemplate jdbc;
    @Mock OrderRepository repository;
    @InjectMocks OrderProcessingService service;

    @Test
    void firstDeliveryPersistsOrder() {
        when(jdbc.update(anyString(), eq("evt-1"), eq("order-1"))).thenReturn(1);
        OrderEvent event = new OrderEvent("evt-1", "order-1", "customer-1", Instant.EPOCH);

        assertTrue(service.processOnce(event));
        verify(repository).saveAndFlush(any(OrderEntity.class));
    }

    @Test
    void duplicateDeliveryDoesNotPersistOrderAgain() {
        when(jdbc.update(anyString(), eq("evt-1"), eq("order-1"))).thenReturn(0);
        OrderEvent event = new OrderEvent("evt-1", "order-1", "customer-1", Instant.EPOCH);

        assertFalse(service.processOnce(event));
        verifyNoInteractions(repository);
    }
}
```

Conditional integration test for an already-running local MQ and PostgreSQL (add `MqOrderIntegrationTest.java`):

```java
package com.example.mqorder;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.example.mqorder.api.OrderRequest;
import com.example.mqorder.messaging.OrderPublisher;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;

@SpringBootTest
@EnabledIfSystemProperty(named = "runMqIntegration", matches = "true")
class MqOrderIntegrationTest {
    @Autowired OrderPublisher publisher;
    @Autowired JdbcTemplate jdbc;

    @Test
    void duplicatePublishCreatesOneAcceptedOrder() throws InterruptedException {
        String orderId = "it-" + UUID.randomUUID();
        OrderRequest request = new OrderRequest(orderId, "integration-customer");
        publisher.publish(request);
        publisher.publish(request);

        long deadline = System.nanoTime() + java.util.concurrent.TimeUnit.SECONDS.toNanos(20);
        Integer count = 0;
        while (System.nanoTime() < deadline && count == 0) {
            count = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM accepted_order WHERE order_id = ?", Integer.class, orderId);
            if (count == 0) {
                Thread.sleep(100);
            }
        }
        assertEquals(1, count);
        assertEquals(1, jdbc.queryForObject(
                "SELECT COUNT(*) FROM processed_order_event WHERE order_id = ?",
                Integer.class, orderId));
    }
}
```

The focused unit tests verify service-level deduplication; the opt-in integration test exercises JSON serialization, MQ connectivity, listener consumption, and PostgreSQL persistence. Integration tests require the authorized test QM, channel, queues, and DB described above; they do not prove HA or every rollback boundary.

```bash
export MQ_PASSWORD='<read from local secret manager>'
export DB_PASSWORD='<read from local secret manager>'
docker compose up -d
mvn test
mvn spring-boot:run
```

On Windows PowerShell, set the same values through your local secret manager/terminal session (not a committed file), then run `mvn test` and `mvn spring-boot:run`. Run the optional integration test with `mvn -DrunMqIntegration=true test`.

Send a request:

```bash
curl -i -X POST http://localhost:8080/orders \
  -H 'Content-Type: application/json' \
  -d '{"orderId":"ord-1001","customerId":"cust-8"}'
```

Expect HTTP `202 Accepted` and a JSON event ID. Check application logs, queue depth, and the PostgreSQL `processed_order_event` row. A `202` means the request was accepted by the producer path, not that every downstream business operation completed.

### Tests and production additions not to fake

`spring-boot-starter-test` provides JUnit 5 and Mockito. The example uses JDBC for the unique-key insert and Spring Data JPA for the business entity; the uniqueness constraint, not an in-memory check, enforces deduplication. Use integration tests for MQ client interoperability and actual transaction behavior. Add schema compatibility tests, idempotency-key retention policy, observability/health checks, TLS, secret injection, rate limits, and database migration management before production.

---

## 7. Delivery, transactions, reliability, and security

### Delivery modes and acknowledgment

Do not confuse MQ persistence, consumer acknowledgment, producer confirmation, and application transaction. They answer different questions.

| Mechanism | Meaning | Caveat |
|---|---|---|
| Persistent message | Requests recovery through QM restart under supported configuration | Requires appropriate syncpoint/storage/recovery; costs I/O |
| Nonpersistent message | Lower overhead option when loss is acceptable | Weaker restart survival |
| AUTO_ACKNOWLEDGE | JMS provider acknowledges after successful listener return under the session/container semantics | A failure/commit boundary still matters; inspect container transaction settings |
| CLIENT_ACKNOWLEDGE | Client explicitly acknowledges; JMS semantics acknowledge all messages consumed by that session | Can acknowledge more than one message; use carefully |
| DUPS_OK_ACKNOWLEDGE | Provider may lazily acknowledge; duplicates are allowed | Application must tolerate duplicates |
| Transacted JMS session | Commit/rollback applies to session's MQ work | Does not automatically include a separate DB transaction |

For a listener, a transacted session normally commits MQ consumption only after successful listener completion and rolls it back on exception. Verify exact Spring listener container settings and transaction manager configuration. Never claim that MQ can atomically commit arbitrary HTTP calls or unrelated databases.

### Local transactions, XA/JTA, and two-phase commit

* **Local JMS transaction:** atomically commits/rolls back MQ operations on a session.
* **Local database transaction:** atomically commits/rolls back DB operations on that database.
* **XA/JTA distributed transaction:** a transaction coordinator enlists XA-capable resources and coordinates prepare/commit (two-phase commit). This adds operational complexity, recovery logs, latency, and availability coupling; all participants must support and be correctly configured for XA.
* **Outbox pattern:** service commits business rows and an outbox event in one DB transaction; a relay publishes the event to MQ and marks it sent. Publishing may repeat, so consumer idempotency remains required. This is often simpler than XA for service databases.

### Redelivery, backout, poison messages

When a consumer rolls back a message repeatedly, the QM tracks a backout count. Set an appropriate `BOTHRESH` and `BOQNAME` on the local queue; application/container behavior and MQ versions affect when the message is moved. Configure the destination queue and verify the actual path using a test that deliberately rolls back. Backout queue is an application recovery convention for repeatedly failed business messages; DLQ is for messages the queue manager cannot deliver/routably place. They are related but not interchangeable.

Never infinitely retry malformed/permanently failing messages. Use bounded attempts, exponential delay where appropriate, an operationally visible quarantine/BOQ, safe replay tooling, and alerts. Preserve original message ID, correlation ID, reason, timestamp, and sanitized failure context.

### Duplicates and exactly-once business processing

Message delivery can repeat after consumer crash, rollback, network interruption, timeout, or uncertain commit outcome. Use a producer-stable event ID / client idempotency key and enforce uniqueness in durable storage in the same DB transaction as the business change. Define duplicate behavior and retention for idempotency records. This can provide an effectively-once business effect within that transaction boundary; it is not a magic transport guarantee spanning payment providers, MQ, and databases.

### Ordering and request/reply

Queue order is conditional on priority, multiple consumers, retries, message groups, and requeue/redelivery behavior. If strict per-entity ordering is needed, partition by business key or serialize handling for that key; avoid claiming global order under unconstrained concurrency.

For request/reply: include a correlation ID; specify a reply-to destination (often a temporary/dynamic queue); wait with a bounded timeout; match replies by correlation ID; clean up resources; make retries idempotent. Do not block a web request indefinitely waiting for a slow downstream service.

### Selectors, concurrency, and connection pooling

Selectors filter JMS properties, not arbitrary JSON fields in the body. Too many consumers may increase throughput but can reduce order, overload DB/downstream systems, and increase lock/contention. Tune concurrency using end-to-end capacity and queue age/depth, not CPU alone. Use supported connection pooling/resource adapters appropriate to workload; keep long-lived JMS resources stable and monitor reconnect behavior.

### TLS and MQ security

* Encrypt client and channel traffic using approved TLS versions/cipher suites and managed certificates; rotate certificates before expiry.
* **CHLAUTH** controls/blocks/maps inbound channel identities and addresses. **CONNAUTH** configures connection authentication. **OAM** grants authority to MQ objects. These layers work together; a valid password does not imply queue access.
* Use per-application identities, least privilege (`+connect`, `+put`, `+get` only where needed), secret management, network segmentation, audit, and separation of admin/client channels.
* Do not use `MCAUSER('mqm')`, disable CHLAUTH, use wildcard `*` grants, turn off TLS validation, or publish a listener to the internet as a troubleshooting shortcut.
* Treat messages and headers as untrusted inputs; validate schemas, size, encoding, and authorization context.

---

## 8. Performance, availability, and operations

### Queue-manager clustering and scaling

MQ clustering distributes queue definitions and workload routing between queue managers; it is not replication of one shared queue's contents. Use cluster channels, cluster queues, and workload attributes intentionally. Avoid assuming that a cluster gives consumer group semantics or a Kafka-style retained log.

Scale consumers horizontally only while downstream capacity and required ordering allow. Track queue depth, oldest-message age, put/get rates, channel status, backout counts, persistent/nonpersistent ratio, log utilization, CPU, storage latency, network, and consumer failures.

### High availability and disaster recovery

Choose an availability pattern supported by the MQ version/platform and organizational license/architecture: platform clustering/failover, multi-instance queue manager where supported, Native HA on supported container/Kubernetes platforms, or another documented topology. Validate failover, fencing, quorum, recovery time/objectives, replicated-log behavior, and application reconnects with failure tests.

**Native HA** uses three queue-manager instances (one active and replicas) with replicated recovery logs and consensus-based leadership; feature support and prerequisites are version/platform-specific. It is not equivalent to a backup or geographically separated disaster-recovery strategy.

DR requires independently tested backups/replication, configuration and certificate recovery, documented RPO/RTO, DNS/network failover, and business reconciliation. A cluster alone is not DR. Keep separate recovery procedures for queue-manager logs and application/database state.

### Performance and large messages

Benchmark with representative persistent/nonpersistent mix, payload size, syncpoint, transaction batch size, consumer count, network latency, and storage. Persistent messages incur log work; batching can improve throughput but increases in-flight/recovery scope. Tune queue max depth, max message length, log filesystem, storage IOPS, TCP/channel settings, and application serialization from measured evidence.

Large payloads increase memory, disk, network, and replay costs. Prefer a reference-to-object pattern for very large documents/blobs where suitable: put the immutable payload in secured object storage, send a small event with object key, checksum, version, expiry, and authorization context. Ensure the referenced object lifetime exceeds message retry/retention needs.

### Guaranteed delivery limits

“Guaranteed delivery” is only meaningful with stated assumptions: durable queue/message, correct syncpoint, healthy storage and logs, supported recovery/HA, authorization, no administrative deletion/purge, and consumer behavior. It does not guarantee one-and-only-one real-world action, valid processing, downstream availability, or no duplicate notification. Observe and reconcile outcomes.

---

## 9. Production troubleshooting

### MQ reason-code quick table

| Code | Common meaning | First checks |
|---|---|---|
| 2035 | `MQRC_NOT_AUTHORIZED` | Effective identity, CHLAUTH/CONNAUTH, OAM authority, object and operation |
| 2059 | `MQRC_Q_MGR_NOT_AVAILABLE` | QM status, host/port, listener, channel, TLS, network |
| 2085 | `MQRC_UNKNOWN_OBJECT_NAME` | Exact object name/case, local definition, remote route/cluster propagation |
| 2053 | `MQRC_Q_FULL` | CURDEPTH vs MAXDEPTH, consumers, downstream outage, disk/log health |
| 2009 | `MQRC_CONNECTION_BROKEN` | Connection existed then dropped; QM restart, network, firewall idle timeout, client reconnect |
| 2033 | `MQRC_NO_MSG_AVAILABLE` | Often normal for a timed/browse/get; check selector, queue, timing |
| 2538 | `MQRC_HOST_NOT_AVAILABLE` | DNS, route, host reachability, listener bind, firewall, configured endpoint |

Use the complete exception, completion/reason code, MQ error logs, client trace when justified, and current IBM reference. A reason code is evidence, not the whole root cause.

### Incident investigation flow

```mermaid
flowchart TD
  A[Alert or user report] --> B[Scope impact and preserve evidence]
  B --> C{QM running?}
  C -- No --> D[Follow approved QM recovery / HA runbook]
  C -- Yes --> E{Connection/channel healthy?}
  E -- No --> F[Check listener, route, TLS, CHLAUTH, CONNAUTH]
  E -- Yes --> G{Queue depth/age rising?}
  G -- Yes --> H[Check consumer, downstream, backout, capacity]
  G -- No --> I[Check selectors, names, message expiry, business state]
  D --> J[Validate recovery and reconcile business outcomes]
  F --> J
  H --> J
  I --> J
```

1. Establish impact/time window and whether messages are being lost, delayed, rejected, or duplicated. Do not purge or restart blindly.
2. Record QM status/version, queue depth/max depth, oldest age, channel/listener state, app logs, database status, and recent changes.
3. Identify if the failure is at connect, put, route, get, process, commit, or business response.
4. Compare reason code and effective identity to MQ logs/security rules; inspect DNS/network/TLS separately from object authority.
5. Restore the bottleneck safely; drain/replay only with a duplicate-safe, approved plan.
6. Reconcile business records against message/event IDs and downstream provider references. Communicate confirmed status, not assumptions.
7. Capture root cause, corrective action, and prevention/monitoring changes.

### Common symptoms

| Symptom | Likely investigation | Prevention |
|---|---|---|
| Messages stuck / depth rises | Consumer health, selector mismatch, poison/redelivery loop, downstream DB, locks | Queue-age alerts, DLQ/BOQ ownership, throughput capacity tests |
| Consumer down | App health, credentials, DNS/TLS, reconnect policy, deployment | Readiness/liveness distinction, alerts, graceful shutdown |
| Producer down | API errors, authorization, target queue full, route/channel | Backpressure, bounded retry, durable outbox |
| QM restarted | Error logs, recovery duration, log/storage capacity, HA events | Recovery drills, log/filesystem alarms, restart runbook |
| Network interrupted | Channel status, firewall/idle timeout, DNS/TLS | Network monitoring, reconnect with jitter, certificates |
| Database unavailable | Listener rollback behavior and accumulating depth | DB health/capacity, circuit breaker at service boundary, retry controls |
| Duplicate business action | Stable event ID, uncertain commit, idempotency transaction boundary | Unique key, outbox, reconciliation |
| Slow processing | Age/depth, latency tracing, DB locks, payload and serialization | Load test, bounded concurrency, batching, downstream SLO |
| Channel stopped | `DISPLAY CHSTATUS`, channel logs, sequence/security/network | Alert and controlled restart procedure |
| TLS certificate failure | Expiry, chain, truststore, cipher compatibility, endpoint identity | Rotation reminders, automated expiry checks |
| Disk/memory pressure | MQ data/log filesystem, message size, host resources | Capacity alarms, retention and payload policy |

**Don't:** delete logs or queue files manually, clear a queue to hide an alert, disable authentication/TLS, or restart a production QM without incident/change authority.

---

## 10. IBM MQ and Apache Kafka

### Mental model and architecture

```mermaid
flowchart LR
  subgraph MQ[IBM MQ]
    MP[Producer] --> MQM[Queue manager]
    MQM --> MQQ[Queue]
    MQQ --> MC[Competing consumer]
  end
  subgraph K[Apache Kafka]
    KP[Producer] --> KB[Kafka broker cluster]
    KB --> KT[Topic partitions / retained log]
    KT --> KG[Consumer group offsets]
  end
```

IBM MQ is commonly used for managed point-to-point delivery and enterprise transaction integration. Kafka is a distributed event log with topics/partitions, retention, offsets, and consumer groups. Both support durable messaging and scaling, but semantics and operating models differ. Neither is universally “faster” or “more reliable”; workload, topology, configuration, client behavior, and operational skill determine results.

### Detailed comparison (36 dimensions)

| Dimension | IBM MQ | Apache Kafka |
|---|---|---|
| Core abstraction | Queue manager and queue/topic | Broker cluster, topic, partition, log |
| Typical pattern | Work queue, request/reply, enterprise integration | Event stream, replay, fan-out |
| Storage | Queue holds messages for consumption | Partition log retains records by policy |
| Consumption | Get removes/locks message; commit/rollback | Consumer reads by offset; retention remains independent |
| Competing workers | Multiple consumers on a queue | Consumers in a group split partitions |
| Fan-out | Pub/sub subscriptions | Independent consumer groups |
| Replay | Requires retained/republished message design | Reset offsets while retained data exists |
| Ordering | Queue/priority/concurrency/message-group dependent | Per partition |
| Scale unit | QM, queue, channels, cluster routing | Partitions and broker capacity |
| Offset | Not Kafka-style consumer offset | Explicit consumer group offsets |
| Delivery | Persistent/syncpoint options | Producer acks, replication, consumer offsets |
| Duplicates | Possible on rollback/recovery/uncertain outcome | Possible depending on producer/consumer commit pattern |
| Exactly-once business effect | Application transaction/idempotency required | EOS APIs cover Kafka workflows; external DB/business effect still needs coordination/idempotency |
| Transaction | Local MQ, optionally XA/JTA | Kafka transactions among Kafka records/offsets |
| Routing | Remote queue definitions, channels, clusters | Topic/partition and producer key/partitioner |
| Retry | Redelivery/backout/DLQ patterns | Retry topics, pause/backoff, DLQ patterns |
| DLQ | Queue-manager or application routing | Usually application/connector-managed topic |
| Retention | Typically until consumed/removed/expired | Time/size retention independent of consumption |
| Consumer outage | Queue depth grows | Data remains until retention; lag grows |
| Throughput | Workload/config dependent; transaction and persistence matter | High-throughput log/partition design; workload dependent |
| Latency | Low latency possible; deployment/transactions matter | Low latency possible; batching/acks/replication matter |
| Availability | QM HA/cluster/DR design | Replication, controller/quorum, multi-broker design |
| Replication | MQ-specific HA/cluster mechanisms; cluster is not queue replication | Topic partition replicas |
| Security | OAM, CHLAUTH, CONNAUTH, TLS, platform controls | ACLs, TLS, SASL, platform controls |
| Protocol/client | MQI, JMS/Jakarta, connectors | Kafka protocol and clients |
| Java integration | IBM MQ client / Spring JMS | Kafka client / Spring for Apache Kafka |
| Legacy integration | Strong MQI/JMS and enterprise/mainframe history | Often via connector/bridge |
| Message headers | MQMD/JMS properties | Record key, headers, timestamp |
| Payload schema | App-level schema governance | App-level schema governance/registry options |
| Workload distribution | MQ cluster workload routing | Partition assignment / consumer groups |
| Backpressure | Queue max depth and producer/consumer flow | Producer quotas, broker capacity, consumer lag |
| Admin | MQSC, console, Explorer, platform tooling | CLI, APIs, controllers, ecosystem tooling |
| Cost/licensing | Commercial IBM entitlement/support | Apache 2.0 core; managed service/support costs vary |
| Operations | QM, log/storage, channels, authorization | Broker, partitions, replication, retention, offsets |
| Best-fit indicator | Transactional work delivery, MQ estate, proven enterprise integration | Replayable event streams, large fan-out, stream processing |
| Coexistence | Bridge/event integration; define ownership and loop prevention | Same; avoid dual-write without outbox/connector guarantee |

### Spring Boot producer/consumer shape

IBM MQ producer and consumer:

```java
jmsTemplate.convertAndSend("APP.REQUEST", event, message -> {
    message.setJMSCorrelationID(event.eventId());
    message.setStringProperty("eventType", "OrderCreated");
    return message;
});

@JmsListener(destination = "APP.REQUEST")
public void onOrder(OrderEvent event) {
    orderService.processOnce(event);
}
```

Kafka producer and consumer (Spring for Apache Kafka):

```java
kafkaTemplate.send("orders", event.orderId(), event);

@KafkaListener(topics = "orders", groupId = "order-processor")
public void onOrder(OrderEvent event) {
    orderService.processOnce(event);
}
```

Configure serializers/deserializers, trusted packages/schema, transactions/ack mode, retries, and security explicitly. Code similarity does not mean equivalent offset, redelivery, retention, or ordering semantics.

### Failure handling and choosing

* **MQ consumer failure:** a transacted listener rolls back; the message may redeliver. Enforce an idempotent DB effect and route poison messages to BOQ/DLQ after a bounded threshold.
* **Kafka consumer failure:** uncommitted offset means a record may be read again; committed offset before external DB commit risks loss of business work. Use idempotent processing, carefully ordered commits, or an outbox/inbox design.
* **Prefer MQ when:** established MQ estate; command/work-queue and request/reply semantics; platform integration; IBM-supported operational requirements; qualified XA need.
* **Prefer Kafka when:** retained event log/replay, many independent subscribers, partition-based stream processing, long-lived event history is central.
* **Use both when:** MQ fronts transactional enterprise systems and Kafka feeds analytics/event consumers. Use a supported bridge/connector or outbox; define source of truth, schema, retry, duplicate handling, ordering, and loop prevention.

### Integration architecture

```mermaid
flowchart LR
  S[Business service + DB outbox] --> M[IBM MQ]
  M --> B[Managed bridge / Kafka Connect / custom relay]
  B --> K[Kafka topic]
  K --> A[Analytics consumer group]
  K --> R[Replay / audit consumer]
```

Do not implement naive read-then-publish dual writes. If a bridge reads MQ and publishes Kafka, define exactly when it commits/acks MQ relative to Kafka acknowledgment and how it replays safely. Use durable event IDs, idempotent destination handling, monitoring, and reconciliation. Kafka-to-MQ direction needs the symmetric design. Validate product connector guarantees for the exact versions.

### Common misconceptions

1. “Kafka is always faster.” False; benchmark same persistence, payload, transaction, and acknowledgment workload.
2. “MQ guarantees no duplicates.” False; business idempotency is still required.
3. “Kafka deletes a record when consumed.” False; retention is independent of consumer progress.
4. “An MQ cluster is a shared queue.” False; queue manager owns actual queue storage.
5. “Kafka exactly-once means exactly-once payment.” False; external side effects need coordination/idempotency.
6. “DLQ means every failure automatically goes there.” False; routing and application policy must be configured.
7. “A `202` response means consumer completed.” False; it commonly means accepted for asynchronous work.

---

## 11. Enterprise project scenarios

### Healthcare prior authorization

API validates request and persists case plus outbox event. MQ routes to eligibility/clinical review services. Consumers validate patient/case identity, process idempotently, and emit decision/status events. Encrypt sensitive data, minimize PHI in messages/logs, enforce access audit/retention, and route non-retryable cases to a restricted quarantine workflow. Do not treat asynchronous queue acceptance as an approval.

### Healthcare claims processing

Claims intake writes immutable claim ID and status, emits a persistent event, and fans work to adjudication/enrichment. Use per-claim idempotency, bounded retries, a BOQ for poison claims, and explicit status transitions. Queue depth and oldest age are operational SLOs; batch replay must be duplicate-safe.

### Banking fund transfer and payment processing

API accepts a client idempotency key, records payment intent and outbox atomically, then publishes. Orchestrator calls payment rail/provider with provider idempotency key, records provider reference, and emits result. Reconcile uncertain timeouts through provider inquiry/webhooks rather than issuing a new transfer blindly. Use Saga/compensation where steps can be reversed; a completed external transfer cannot always be “rolled back.”

### Railway ticket booking / internet disconnect after payment

1. Persist booking intent with unique client request key and reserve seat with an expiry.
2. Charge using stable payment idempotency key; persist provider transaction reference/status.
3. Confirm booking exactly once with unique booking/payment constraints; send confirmation asynchronously.
4. If the user's network fails after charge, the client retries with the same idempotency key or queries booking status. Return the existing outcome; do not create a second charge/booking.
5. If payment succeeded but confirmation processing failed, webhook/reconciliation finds the provider success and completes booking or initiates a controlled refund/release-seat compensation. Do not assume a missing HTTP response means payment failed.

MQ moves durable workflow events; it does not make the payment rail, database, and booking seat lock one atomic transaction. Use timeouts, reservation expiry, idempotency, provider webhooks, reconciliation, and Saga state transitions.

### E-commerce order processing

Order service commits order + outbox. Inventory, payment, fulfillment, and notification consume events. Each service owns its state and dedupe key; Saga coordinates compensation (release inventory/refund) if later steps fail. Avoid one shared DB transaction across microservices.

### Insurance policy processing

Policy application event enters validated work queue; underwriting, document generation, and billing update independent statuses. Preserve versioned policy data and audit trail, use idempotent document jobs, separate transient dependency failures from business rejection.

### Notification systems

Use queues by priority/tenant/channel if needed; retain delivery status, provider response and deduplication key. Bound retries, apply provider rate limits, avoid duplicate alerts, and keep sensitive content out of MQ headers/logs.

### Legacy mainframe integration

MQ provides decoupled request/reply or event handoff to mainframe workloads. Agree on encoding, CCSID, fixed/variable record layouts, schema version, correlation, timeout, and error mapping. Test conversion and byte-level formats against actual target systems; do not assume JSON or UTF-8 end-to-end.

### Microservice architecture

Use an owned queue/topic per business boundary, contract/version policy, schema validation, correlation/trace IDs, idempotent consumers, queue-age/depth alerting, explicit retry/DLQ runbooks, and a clear event owner. Avoid cycles, uncontrolled fan-out, and messages that are just remote procedure calls disguised as events.

### Scenario design comparison

| Scenario | Architecture and message flow | Failure handling and interview framing |
|---|---|---|
| Prior authorization | API persists request + outbox; MQ routes to eligibility and clinical review workers; outcome event updates case status. | Retry transient payer lookups, quarantine malformed clinical payloads, protect PHI; explain why acceptance is not approval. |
| Claims | Intake creates claim ID; validation/adjudication workers emit status changes and route exceptions to restricted operations queue. | Idempotent claim ID, replay audit, claim age/depth alerts; explain ordering per claim and controlled batch replay. |
| Banking transfer | Transfer API stores intent/outbox; coordinator invokes debit/credit legs with stable references and emits final state. | Reconcile unknown outcomes; compensate only when business rules permit; explain why transport commit cannot reverse a settled rail transaction. |
| Payments | MQ dispatches payment intent to provider adapter; result/webhook is correlated back to durable payment state. | Provider idempotency key + inquiry/reconciliation; explain `UNKNOWN` state instead of blind retry. |
| Railway booking | Booking intent reserves expiring seat; payment result and booking confirmation are separate idempotent Saga steps. | Recover after client disconnect by looking up same request key; webhook/reconciliation resolves ambiguous charge; explain no duplicate charge/seat. |
| E-commerce | Order/outbox feeds inventory, payment, fulfillment, and notification services. | Each step has its own dedupe key; release stock/refund through Saga compensation; explain service-owned data and eventual consistency. |
| Insurance | Policy application is routed to underwriting, document, and billing workers; each updates application status. | Retry external risk sources, isolate invalid documents, preserve version/audit; explain business rejection versus technical retry. |
| Notifications | Domain event fans to channel-specific delivery workers and provider adapters. | Provider rate limit, bounded retries, delivery idempotency, opt-out and privacy controls; explain why notification failure must not undo order. |
| Mainframe | Adapter maps API/domain event to agreed MQ record format and routes to mainframe QM/program; reply correlates to request. | Handle encoding/schema mismatch, channel outage, and timeout without resubmitting unsafe transactions; explain contract and legacy boundary. |
| Microservices | Service-owned events flow through queues or topics to independent subscribers. | Outbox/inbox, schema evolution, DLQ/BOQ and observability; explain bounded coupling and why queue ownership follows business contract. |

---

## 12. System design interview walkthroughs

### Reliable payment processing

```mermaid
flowchart LR
  C[Client idempotency key] --> API[Payment API]
  API --> DB[(Payment + outbox)]
  DB --> RELAY[Outbox relay]
  RELAY --> MQ[IBM MQ]
  MQ --> W[Payment worker]
  W --> PSP[Payment provider]
  PSP --> WEBHOOK[Webhook / inquiry]
  WEBHOOK --> DB
  MQ --> REC[Reconciliation worker]
```

State machine: `RECEIVED -> PENDING -> SUCCEEDED | FAILED | UNKNOWN -> RECONCILED`. Unique constraints on client key and provider transaction ID. An `UNKNOWN` outcome triggers provider status inquiry/reconciliation, not a second charge. Outbox and inbox tables, bounded retry, DLQ, audit trail, secrets, TLS, tokenization, and operator repair controls are essential.

### High-volume healthcare claims

Partition by claim/customer key where ordering is required; persist claim intake and outbox; distribute validation and adjudication with independently scaled consumers. Protect PHI, enforce tenant and role boundaries, maintain immutable audit events, monitor lag/depth/age, and isolate poison claims. Design replay as a controlled new processing attempt with an audit reason.

### Distributed order management

Order API writes order + outbox; inventory reserves; payment authorizes; fulfillment accepts; orchestrator advances a Saga. Use state transitions and timeouts, idempotency at each service, compensation for reservation/refund, and reconciliation for ambiguous external outcomes. MQ is a durable transport, not the Saga state store.

### IBM MQ microservices

Define QMs by trust/availability boundary, queues by service contract, least-privilege identities, TLS, queue limits, BOQ/DLQ policy, persistent delivery for business-critical work, and database outbox/inbox. Capacity model = arrival rate, processing rate, outage duration, payload size, retention, and available disk/log. Decide synchronous REST versus async based on caller's need for immediate result.

### MQ + Kafka event architecture

MQ serves operational command/workflow with MQ-centric consumers; a managed connector or transactional relay publishes selected domain events to Kafka for analytical and independent consumers. Establish schemas, ownership, event ID, replay policy, duplicate semantics, data classification, lag SLO, and loop prevention. Compare end-to-end failure semantics, not just component availability.

---

## 13. Hands-on exercises with expected results

Use an isolated developer QM and test data only. Do not run destructive production exercises.

| # | Exercise | Expected result / solution direction |
|---:|---|---|
| 1 | Create QM1 and start it | Run `crtmqm QM1`, `strmqm QM1`; `dspmq` reports Running |
| 2 | Define `APP.REQUEST` | Run `DEFINE QLOCAL('APP.REQUEST') DEFPSIST(YES)`; display confirms local queue and persistence |
| 3 | Put/get a text message with samples | Run `amqsput` then `amqsget`; one message arrives and depth returns to zero |
| 4 | Inspect CURDEPTH and MAXDEPTH | Compare `DISPLAY QLOCAL(...) MAXDEPTH` and `DISPLAY QSTATUS(...) CURDEPTH`; depth is runtime state |
| 5 | Define an alias queue | Define a `QALIAS` with `TARGET`; put through alias and observe target queue depth |
| 6 | Create a topic and two subscriptions | Define topic, create two subscribers, publish once; both receive according to subscription setup |
| 7 | Define a remote queue and XMITQ | Define `QREMOTE`, XMITQ, and paired channels; stop remote route in lab and observe XMITQ backlog |
| 8 | Connect a Java client with correct channel | Configure MQ client factory and valid test identity; put succeeds only with required rights |
| 9 | Deny queue authority in a lab | Remove the test principal's `put` right; expect 2035; restore explicit grant |
| 10 | Send JSON through Spring producer | POST to API; browse test queue and verify JSON text, event ID, correlation ID, and custom properties |
| 11 | Consume with `@JmsListener` | Start listener; verify event row and accepted order row commit after listener returns |
| 12 | Throw once during consumer processing | Force first call to throw under transacted session; observe rollback and redelivery, then success |
| 13 | Configure BOQ and bounded backout | Set `BOTHRESH`/`BOQNAME`, fail repeatedly; verify a poison message is moved and alerted |
| 14 | Submit same idempotency key twice | Publish same event ID twice; DB unique key allows one business row and one duplicate no-op |
| 15 | Fail DB during consumer work | Stop test DB; confirm listener rollback and queue retention; restore DB and observe recovery |
| 16 | Run two consumers | Raise listener concurrency; compare rate/age and verify whether required per-key order remains |
| 17 | Implement request/reply | Put request with reply-to and correlation ID; get matching reply before timeout |
| 18 | Simulate queue depth growth | Pause test consumer; generate messages; alert on age/depth, resume and drain at safe rate |
| 19 | Rotate a test TLS certificate | Update trust/identity in a lab; valid peer connects and invalid chain is rejected |
| 20 | Bridge one MQ event to Kafka | Relay with stable event ID; restart around publish/ack boundaries and prove dedupe/reconciliation |

Keep a lab log: setup/version, exact commands, expected/observed output, reason code, fix, and cleanup. Avoid writing secrets or production-like personal information into examples.

---

## 14. 15-day learning plan and revision sheets

| Day | Learn and practice |
|---:|---|
| 1 | MOM, sync/async, producer/consumer | Draw a REST versus queued order flow and state what the caller knows at each point |
| 2 | QM, local queue, put/get, persistence, expiry | Create a queue; send persistent and expiring test messages; compare retrieval |
| 3 | Queue types, aliases, model/dynamic queues | Build alias-to-local route and a temporary reply-queue experiment |
| 4 | Topics, subscriptions, selectors, correlation | Publish once to two subscriptions; filter by a message property |
| 5 | MQSC, Explorer/Console, queue-depth monitoring | Capture definition, runtime depth, and a simple queue-age alert threshold |
| 6 | Channels/listeners and remote QM message travel | Diagram and configure two lab QMs; trace one message across XMITQ |
| 7 | Docker developer lab, security/license boundaries | Start licensed dev image with secrets; record default channel/user and restrict ports |
| 8 | Jakarta Messaging, Spring `JmsTemplate`, `@JmsListener` | Run the sample REST producer and verify JSON properties plus persisted result |
| 9 | Session transactions, acknowledgment, redelivery | Force a listener exception and observe rollback/redelivery |
| 10 | Backout, DLQ, idempotency, outbox | Route a poison test message; resubmit a duplicate event ID |
| 11 | TLS, CHLAUTH, CONNAUTH, OAM | Draw trust/auth/authorization path and explain a 2035 investigation |
| 12 | Performance, capacity, concurrency, ordering | Load test different consumer counts and calculate outage buffer capacity |
| 13 | HA/DR patterns and failure drills | Write RPO/RTO and run an approved test failover/reconnect drill |
| 14 | MQ vs Kafka design choices and integration | Build a decision matrix and test a duplicate-safe relay |
| 15 | Mock system design, interview review, explain a failure scenario | Present payment or claims design and answer 10 follow-ups without claiming exactly-once |

### IBM MQ cheat sheet

* QM owns queues, logs, channels, listeners, and access control.
* Queue stores work; topic distributes publications to subscriptions.
* Persistent + syncpoint + recoverable storage improves recovery; no magic exactly-once business effect.
* `QREMOTE` routes; XMITQ stages; sender/receiver channel transports.
* DLQ: unroutable/undeliverable; BOQ: repeated application backout policy.
* Consumers, retries, duplicates, idempotency, and reconciliation are application concerns.
* Queue depth is a symptom; queue age and rates help identify impact/bottleneck.

### Linux/MQ commands

```text
dspmq                         list queue managers
dspmqver                      show version/build
crtmqm QM1                    create a QM (authorized change)
strmqm QM1                    start it
endmqm QM1                    request normal stop (impact-aware)
runmqsc QM1                   administer with MQSC
DISPLAY QLOCAL('Q') ALL       inspect definition
DISPLAY QSTATUS('Q') ALL      inspect runtime status
DISPLAY CHSTATUS(*) ALL       channel status
DISPLAY LSSTATUS(*) ALL       listener status
amqsput Q QM1                 sample put
amqsget Q QM1                 sample destructive get
```

### Error code quick revision

| 2035 | Not authorized | Identity, CHLAUTH/CONNAUTH, OAM |
| 2059 | QM unavailable | QM/listener/endpoint/security |
| 2085 | Unknown object | Name/definition/routing |
| 2053 | Queue full | Depth, consumer, capacity, outage |
| 2009 | Connection broken | Existing connection dropped |
| 2033 | No message | Often normal empty get/selector mismatch |
| 2538 | Host unavailable | DNS/route/listener/firewall |

### MQ versus Kafka quick revision

| Ask | IBM MQ | Kafka |
|---|---|---|
| Work item typically removed on consume? | Yes, after successful get/commit | No; retained log and committed offset |
| Native replay of retained history? | Not a primary queue model | Yes, within retention |
| Ordering scale boundary? | Queue/message-group and concurrency config | Per partition |
| Competing workload? | Consumers on a queue | Members of one consumer group |
| Fan-out? | Pub/sub subscriptions | Separate consumer groups |
| Business exactly-once? | Must design idempotency/transaction boundary | External effects still require idempotency/coordination |

---

## 15. Interview bank: beginner (30)

Each answer starts with an interview-ready response, followed by technical depth and a useful follow-up prompt.

| # | Question | Short answer; technical depth and example | Follow-up |
|---:|---|---|---|
| 1 | What is IBM MQ? | Middleware that reliably moves messages between applications through queue managers. A claims producer can enqueue work while adjudication is offline. | Which guarantee matters most? |
| 2 | What is a queue manager? | MQ runtime that owns queues, channels, logs, and security. It is an administrative and recovery boundary. | How do applications connect? |
| 3 | What is a queue? | Named message container on a QM. A consumer gets messages from `CLAIMS.IN`. | What happens when no consumer runs? |
| 4 | What is a producer? | Application that puts messages to a destination. It should define a stable business event ID. | How do you handle uncertain put outcome? |
| 5 | What is a consumer? | Application that retrieves and processes messages. It should commit only after successful work and be duplicate-safe. | What if processing fails? |
| 6 | Define asynchronous communication. | Sender and receiver do not have to execute at the same time. MQ buffers work while consumer is unavailable. | How does caller learn final outcome? |
| 7 | What is messaging middleware? | Software between applications that routes, stores, and manages messages. It reduces direct service coupling. | What operational cost does it add? |
| 8 | What is point-to-point messaging? | Producer sends to a queue where typically one competing consumer processes each message. | How does concurrency affect order? |
| 9 | What is publish/subscribe? | Publisher sends to a topic; matching subscriptions receive publications. | Durable versus nondurable subscription? |
| 10 | What is a local queue? | Queue hosted and stored by a specific QM. | Is a local queue visible to every QM? |
| 11 | What is a remote queue? | Routing definition that names a destination queue and remote QM; the message is staged/routed, not stored as that remote object locally. | What is an XMITQ? |
| 12 | What is an alias queue? | Alternate name resolved to another queue or topic. | Why use an alias? |
| 13 | What is a model queue? | Template for creating dynamic queues when opened. | Give a reply-queue use case. |
| 14 | What is a transmission queue? | Local queue holding messages awaiting transmission to another QM. | Which channel uses it? |
| 15 | What is a dead-letter queue? | Queue for messages the QM cannot deliver to intended destination. | How is it different from BOQ? |
| 16 | What is a backout queue? | Application-configured destination for repeatedly rolled-back messages. | What threshold governs it? |
| 17 | What is a channel? | Definition for client/server or QM-to-QM communication. A `SVRCONN` serves MQ clients. | Is a channel an authorization grant? |
| 18 | What is a listener? | Process that accepts inbound connections on a network endpoint. | What else is needed for client access? |
| 19 | What is a persistent message? | Message requested to survive QM restart under recovery conditions. It adds log/storage work. | Is it impossible to lose? |
| 20 | What is message expiry? | Lifetime after which a message is no longer valid for delivery. | What should business do on expiry? |
| 21 | What is message priority? | Metadata that can influence selection/order. It is not universal preemption. | Can it guarantee strict order? |
| 22 | What is MsgId? | MQ-assigned identity for a message instance. | Why not use it as business idempotency key? |
| 23 | What is CorrelId? | Identifier used by applications to associate related messages, commonly request and reply. | Who sets it? |
| 24 | What is JMS? | Java messaging API; IBM MQ supplies a JMS provider implementation. | What changes in Jakarta? |
| 25 | What is Jakarta Messaging? | Successor namespace/specification family using `jakarta.jms` packages. | Can javax and jakarta classes be mixed? |
| 26 | What is a queue depth? | Current number of messages on a queue. | What other metric is useful? |
| 27 | What is a queue-full error? | Put failed because a queue reached its configured limit or resource constraints. | Should you simply raise MAXDEPTH? |
| 28 | What is MQSC? | MQ Script Commands used to configure and inspect MQ objects. | How do you run a batch script? |
| 29 | What is a `SVRCONN` channel? | Server-connection channel used by client applications connecting to a QM. | Which security controls apply? |
| 30 | Why use MQ? | To decouple applications while providing controlled, durable message movement. | When might REST be simpler? |

---

## 16. Interview bank: intermediate (40)

| # | Question | Short answer; technical depth and example | Follow-up |
|---:|---|---|---|
| 31 | How does a message reach another QM? | Remote definition routes to an XMITQ; sender channel transfers to receiver channel; destination QM puts on local target. | What if destination is down? |
| 32 | What does an XMITQ do? | Buffers outbound messages until the channel can deliver them. | How do you monitor backlog? |
| 33 | Explain MQ syncpoint. | It groups put/get operations for commit or rollback. A transacted consumer can roll back failed work. | Does it include a DB? |
| 34 | What is a destructive get? | Removes message from queue, subject to syncpoint/commit behavior. | When does it become permanent? |
| 35 | What is a browse? | Reads message without removing it. | Is it a processing lock? |
| 36 | How does `@JmsListener` work? | Spring creates a listener container that receives messages and invokes the method. | How configure concurrency/transaction? |
| 37 | What is `JmsTemplate`? | Spring helper for JMS operations such as send/convertAndSend. | How set persistent delivery? |
| 38 | Explain AUTO_ACKNOWLEDGE. | JMS provider acknowledges after listener success according to session semantics. | What does container transaction change? |
| 39 | Explain CLIENT_ACKNOWLEDGE. | Application acknowledges consumed messages; acknowledge semantics can cover messages on the session. | Why can it surprise developers? |
| 40 | Explain DUPS_OK_ACKNOWLEDGE. | Provider may acknowledge lazily; duplicates are permitted. | What does app need? |
| 41 | What is JMS local transaction? | Commit/rollback of JMS session work. | Does it atomically commit JPA? |
| 42 | How handle redelivery? | Roll back on transient failure, cap retries, then route poison message for inspection. | How avoid retry storm? |
| 43 | What is a poison message? | Message that repeatedly fails due to permanent payload or business error. | How preserve it for repair? |
| 44 | BOQ versus DLQ? | BOQ handles repeated consumer backout by application policy; DLQ handles undeliverable routing. | Who monitors each? |
| 45 | What is backout count? | Count of prior rollbacks/redeliveries maintained for poison-message handling. | How is threshold configured? |
| 46 | How prevent duplicate processing? | Stable event ID plus durable uniqueness check in same DB transaction as effect. | What if external API is called? |
| 47 | What is idempotency? | Repeating same request/event produces one intended business effect. | Where store the key? |
| 48 | Describe transactional outbox. | Commit business update and event row atomically; relay publishes later. | Can relay publish twice? |
| 49 | What is correlation ID used for? | Match a reply/event to a request or trace. | Is it equivalent to a trace ID? |
| 50 | How implement request/reply safely? | Use reply-to, correlation ID, bounded wait, cleanup, and idempotent request. | What if reply is late? |
| 51 | What is a message selector? | JMS filter over message properties/headers. | Can it inspect JSON body fields? |
| 52 | What do multiple consumers change? | Increase processing parallelism but may affect order and downstream load. | How set concurrency? |
| 53 | What is an MQ cluster? | Multiple QMs share queue definitions/routing for workload distribution. | Does it replicate one queue? |
| 54 | How does cluster workload balancing work? | Cluster routing selects eligible queue instances according to attributes and workload rules. | What happens to in-flight messages? |
| 55 | What is queue-manager HA? | Availability design that recovers or fails over a QM. | Which patterns are supported? |
| 56 | What is multi-instance QM? | Supported pattern with active/standby QM instances using shared recovery storage. | What is the storage dependency? |
| 57 | What is Native HA? | MQ HA capability using three instances and replicated logs on supported platforms. | Is it a backup? |
| 58 | What is TLS for MQ? | Encrypts/authenticates network connections through certificates and channel settings. | How rotate certificate? |
| 59 | CHLAUTH purpose? | Rules to block/map/control inbound channel connections. | Does it replace OAM? |
| 60 | CONNAUTH purpose? | Queue-manager authentication configuration for connecting identities. | What is effective MCAUSER? |
| 61 | OAM purpose? | Object authority controls who can connect and operate on MQ objects. | Minimum rights for consumer? |
| 62 | Diagnose 2035? | Check effective identity, CHLAUTH/CONNAUTH, and OAM rights for target operation. | How distinguish auth vs object? |
| 63 | Diagnose 2059? | Check QM availability, endpoint, listener, route, channel, and TLS. | 2059 versus 2009? |
| 64 | Diagnose 2085? | Confirm exact name and object exists on correct QM; check routing/cluster. | Could permissions cause it? |
| 65 | Diagnose 2033? | No message met the get request; inspect queue, selector, wait, and timing. | Is it always an error? |
| 66 | How monitor backlog? | Track current depth, oldest message age, put/get rates, and consumer failures. | Why age matters? |
| 67 | What is channel status? | Runtime view of channel state such as running/stopped. | Which command inspects it? |
| 68 | How do you secure credentials? | Secret manager/env injection, TLS, least privilege, rotation, no source-control secrets. | How avoid secret in logs? |
| 69 | What is an MQ listener? | Network endpoint accepting connections for QM channels. | Can it be started under QM control? |
| 70 | Persistent vs nonpersistent tradeoff? | Durability versus throughput/storage cost; choose from loss tolerance. | What else must be configured? |

---

## 17. Interview bank: advanced (40)

| # | Question | Short answer; technical depth and example | Follow-up |
|---:|---|---|---|
| 71 | Explain XA two-phase commit. | Coordinator prepares enlisted XA resources, then commits/rolls back; recovery resolves in-doubt work. | Why avoid it sometimes? |
| 72 | Is XA exactly-once? | It coordinates participating resources but does not cover arbitrary external side effects or eliminate all business duplicates. | How design provider calls? |
| 73 | JMS plus DB atomicity without XA? | Use outbox/inbox and idempotency; separate local commits with recovery-safe relay. | Where is event stored? |
| 74 | What if DB commits but MQ ack fails? | Message can redeliver; unique event ID makes DB effect a no-op on repeat. | What if MQ commits first? |
| 75 | What if payment provider times out? | Outcome is unknown; query by idempotency/provider key and reconcile before retrying charge. | How model state? |
| 76 | How ensure per-order order? | Serialize/partition by order key and limit concurrent processing for that key. | What about global ordering? |
| 77 | How tune persistent throughput? | Benchmark log/storage latency, syncpoint batch, payload, consumer concurrency, and recovery scope. | What metric first? |
| 78 | How avoid queue growth during outage? | Capacity model and backpressure; restore dependency, scale consumers safely, alert on age/depth. | Why not unlimited depth? |
| 79 | How size a queue? | Arrival rate × outage/recovery duration × average bytes plus metadata/safety/log capacity. | What assumptions validate it? |
| 80 | What is RPO? | Maximum acceptable data loss measured in time. | How validate RPO? |
| 81 | What is RTO? | Target time to restore service. | Which failover tests prove it? |
| 82 | Cluster versus HA? | Cluster routes workload among QMs; HA recovers a QM instance/state. | Can both coexist? |
| 83 | HA versus DR? | HA handles local failure; DR restores service across major site loss with separate RPO/RTO. | What is replicated? |
| 84 | Explain Native HA consensus. | Three instances replicate recovery logs; quorum/leader election provides active role on supported deployment. | What if quorum is lost? |
| 85 | How rotate TLS without outage? | Deploy trust chain overlap, install new cert, validate peers, switch identity, remove old cert after rollout. | How detect expiry? |
| 86 | CHLAUTH and CONNAUTH order? | Both participate in client connection checks alongside channel identity mapping and OAM. | How troubleshoot wrong user mapping? |
| 87 | Why not set MCAUSER to mqm? | Grants excessive admin authority to client connection; severe privilege escalation risk. | What least privilege? |
| 88 | How handle poison message securely? | Quarantine with restricted access, redact sensitive diagnostics, preserve IDs, controlled replay. | Who authorizes replay? |
| 89 | What does guaranteed delivery mean? | Delivery/recovery claim within explicit config/storage/transaction assumptions, not exactly-once business outcome. | State those assumptions. |
| 90 | How handle large payloads? | Prefer reference to secured object when size makes message overhead costly; verify retention/ACL/checksum. | What if object expires? |
| 91 | How tune consumers? | Increase within DB/downstream capacity, monitor age/latency/rollback, preserve ordering constraints. | How detect over-concurrency? |
| 92 | How make retry safe? | Classify transient/permanent failures, bounded backoff, idempotency, jitter, and quarantine. | How avoid duplicate external calls? |
| 93 | What is message grouping? | Related messages can be treated as a group for ordering/affinity under supported semantics. | What limits throughput? |
| 94 | How does priority affect order? | Priority can alter retrieval order; it should not be used as business ordering guarantee. | How preserve FIFO? |
| 95 | Explain reply-to dynamic queue risks. | Creates per-request destinations; requires lifecycle/expiry, authorization, and cleanup. | How handle app restart? |
| 96 | How design schema evolution? | Versioned contracts, additive-compatible changes, consumer tolerance, rollout compatibility tests. | What about old messages? |
| 97 | How avoid request/reply coupling? | Async status resource/callback and bounded correlation rather than long web thread wait. | What user sees? |
| 98 | What is queue manager recovery? | QM uses logs to restore consistent persistent object/message state after restart. | Why preserve log files? |
| 99 | Why use backout threshold? | Bounds repeat processing for a poison message. | Who moves message and when? |
| 100 | Why can DLQ itself fill? | Bad destinations or consumers create continued unroutable messages; monitor and manage DLQ. | What is safe drain procedure? |
| 101 | How implement MQ audit? | Capture authenticated identity, object operations, admin changes, and business event IDs per policy. | What data should be excluded? |
| 102 | How design least privilege? | Separate admin/app identities and grant only connect/put/get/inquire on needed objects. | How automate grants? |
| 103 | How handle message expiry? | Set business-appropriate TTL and define expired-message disposition/alert/reconciliation. | What is wrong with infinite TTL? |
| 104 | How measure end-to-end latency? | Timestamp/correlation/trace IDs across put, receive, processing, DB commit, and response. | Clock skew concern? |
| 105 | What is redelivery versus replay? | Redelivery is failed/incomplete delivery retry; replay is intentional reprocessing of retained/captured data. | How avoid redoing payments? |
| 106 | How run a safe replay? | Isolate batch, keep source IDs, audit operator/reason, idempotency, rate-limit, verify outcomes. | What if historical schema differs? |
| 107 | How troubleshoot storage full? | Check QM log/data filesystems, queue growth, host disk, I/O latency; follow expansion/recovery runbook. | Why not delete logs? |
| 108 | What is queue max depth? | Configured cap on queued messages; hitting it can fail puts. | How choose limit? |
| 109 | How handle connection recovery? | Reconnect with bounded exponential backoff+jitter, detect stale resources, re-establish sessions, make sends idempotent. | How handle in-flight send uncertainty? |
| 110 | How secure MQ in cloud? | Private networking, security groups, TLS, IAM/secret manager where applicable, OAM identity, patching and audit. | Is private subnet enough? |

---

## 18. Interview bank: production scenarios (20)

| # | Scenario question | Short answer; technical depth and example | Follow-up |
|---:|---|---|---|
| 111 | Depth rising quickly; what do you do? | Check rates/age, consumer health, dependencies, and errors; restore bottleneck without purging. | How estimate time to full? |
| 112 | Consumer reports 2035 after deployment. | Compare effective identity and queue authorities; inspect CHLAUTH/CONNAUTH and recent changes. | How restore least privilege? |
| 113 | MQ connection fails with 2059. | Validate QM, DNS/port, listener, channel and TLS before credentials/queue checks. | What differs from 2009? |
| 114 | App sees 2085 for an existing queue. | Confirm target QM, exact spelling, alias/remote route and cluster visibility. | What command? |
| 115 | Queue full, producers failing. | Identify consumer outage/rate mismatch and storage health; apply backpressure and restore capacity. | What is safe temporary change? |
| 116 | Messages repeatedly roll back. | Inspect exception, backout count, payload/schema, downstream status; quarantine after threshold. | How prevent loss on replay? |
| 117 | User reports duplicate payment. | Trace idempotency/provider IDs and event retries; stop blind retries, reconcile provider state. | Which data is source of truth? |
| 118 | Database outage causes MQ backlog. | Let transacted consumers roll back, protect queue capacity, recover DB, scale drain carefully. | Risk when draining? |
| 119 | MQ QM restarted unexpectedly. | Preserve logs, inspect error logs/host events/storage, identify recovery/HA status, reconcile in-flight work. | Who can authorize restart? |
| 120 | Channel stopped between QMs. | Inspect channel status/logs, network, TLS, sequence/security mismatch, XMITQ depth. | Why not repeatedly start? |
| 121 | Certificate expires tonight. | Confirm chain and peer configs, rotate through approved overlap, validate client/server handshake. | How prevent recurrence? |
| 122 | Messages appear absent after app timeout. | Determine put/commit outcome via event ID and queue/business state; avoid duplicate new request. | What is uncertain outcome? |
| 123 | User's connection lost after booking payment. | Return/query existing idempotent booking outcome; webhook/reconcile and compensate if needed. | Why not charge again? |
| 124 | Queue is empty but business work missing. | Check wrong QM/queue, selector, routing, consumer commit, persistence and business DB state. | What telemetry helps? |
| 125 | DLQ depth suddenly increases. | Inspect reason/destination metadata, recent deploy/config changes, destination availability, then correct and replay safely. | How classify messages? |
| 126 | Consumer concurrency increase caused disorder. | Restore per-key serialization or reduce concurrency; define required ordering boundary. | Is global order realistic? |
| 127 | CPU low but queue age rising. | Check blocked I/O, DB locks, network, worker pool, selector, dependency latency. | Which metric localizes? |
| 128 | MQ storage filesystem nearly full. | Check queue/log usage and growth, stop unsafe replay, follow capacity/runbook; never manually delete logs. | How calculate headroom? |
| 129 | Failover occurred but app remains disconnected. | Validate reconnect configuration, endpoint discovery/DNS, stale session handling and TLS identity. | How test recovery? |
| 130 | A replay batch created duplicate records. | Halt replay safely, compare IDs, add unique constraints/inbox dedupe, reconcile affected business state. | How make replay auditable? |

---

## 19. Interview bank: IBM MQ vs Kafka (20)

| # | Question | Short answer; technical depth and example | Follow-up |
|---:|---|---|---|
| 131 | Main architectural difference? | MQ centers on queue managers/queues; Kafka on broker-hosted partitioned retained logs. | What does consumption do? |
| 132 | Is Kafka a queue? | Not exactly; consumer groups track offsets over retained topic logs. | How emulate work queue? |
| 133 | Does MQ retain consumed messages for replay? | A normal destructive queue get removes a message after commit; separate capture/archive is needed. | Which fits audit replay? |
| 134 | How do consumers scale? | MQ consumers compete on a queue; Kafka group members own partitions. | What caps Kafka parallelism? |
| 135 | Where is ordering guaranteed? | MQ order depends on queue and concurrency/config; Kafka guarantees within a partition. | How choose key? |
| 136 | Which is faster? | No universal winner; benchmark equivalent durability, payload, transaction, and topology. | Which workload parameters? |
| 137 | Which is more reliable? | Both can be reliable when correctly configured; compare failure assumptions and operating maturity. | How define reliability? |
| 138 | How does retry differ? | MQ rollback/redelivery and BOQ patterns; Kafka retries/topics/offset handling are application or framework design. | What about poison records? |
| 139 | How does a DLQ differ? | MQ DLQ is a queue-manager convention; Kafka DLQ is usually a separate topic populated by app/connector. | Who replays? |
| 140 | Is exactly-once built in? | Kafka has transactional guarantees within Kafka flows; MQ has transactions; neither guarantees external business effect without coordination. | Payment example? |
| 141 | When choose MQ? | Enterprise work queues, MQ estate, integration and transactional messaging requirements. | Which operational expertise needed? |
| 142 | When choose Kafka? | Retained event streams, replay, many independent consumers and stream processing. | What are retention risks? |
| 143 | How does consumer outage behave? | MQ depth grows until consumers resume/capacity; Kafka consumer lag grows while retained records remain. | What if retention expires? |
| 144 | Is MQ cluster like Kafka replication? | No; MQ cluster routes to queue instances; Kafka replicates partitions among brokers. | What is MQ HA? |
| 145 | Can they be integrated? | Yes, via supported bridge/connector or relay with explicit commit and duplicate semantics. | How prevent data loss? |
| 146 | What is offset versus message get? | Kafka offset records consumer position; MQ get removes/locks a message transactionally. | How does rollback affect each? |
| 147 | What is the fan-out model? | MQ pub/sub subscriptions versus independent Kafka consumer groups. | How long is data available? |
| 148 | How handle schema? | Both need contract versioning; Kafka ecosystems often add schema registry; MQ payload contract is app-governed. | How roll out consumers first? |
| 149 | Which is cheaper? | Depends on IBM license/support, hosting, scale, operational staffing, and managed-service pricing. | How compare TCO? |
| 150 | Can both be used together? | Yes: MQ for operational delivery, Kafka for downstream event distribution/analytics. | What is the source of truth? |

---

## 20. Top 50 quick questions and last-minute revision

### Top 50 frequently asked prompts

1. What is IBM MQ? 2. What is a queue manager? 3. What is a local queue? 4. What is a remote queue? 5. What is an alias queue? 6. What is a model queue? 7. What is an XMITQ? 8. What is a DLQ? 9. What is a BOQ? 10. What is a `SVRCONN` channel?  
11. What is a listener? 12. How does remote delivery work? 13. What is syncpoint? 14. Persistent versus nonpersistent? 15. What is a message selector? 16. What is a correlation ID? 17. What does `@JmsListener` do? 18. What is Jakarta Messaging? 19. Explain AUTO_ACKNOWLEDGE. 20. Explain CLIENT_ACKNOWLEDGE.  
21. What is a local JMS transaction? 22. What is XA/JTA? 23. What is a poison message? 24. How does backout count help? 25. How prevent duplicate processing? 26. Explain outbox. 27. What is MQ clustering? 28. Cluster versus HA? 29. What is Native HA? 30. How secure MQ?  
31. CHLAUTH versus CONNAUTH? 32. What is OAM? 33. Diagnose 2035. 34. Diagnose 2059. 35. Diagnose 2085. 36. Diagnose 2053. 37. Diagnose 2009. 38. What does 2033 mean? 39. How monitor queue growth? 40. How handle DB outage?  
41. How preserve ordering? 42. How implement request/reply? 43. What is Kafka retention? 44. MQ queue versus Kafka topic? 45. Kafka offset versus MQ get? 46. How choose MQ or Kafka? 47. How bridge MQ to Kafka? 48. What happens after uncertain payment timeout? 49. What does guaranteed delivery not guarantee? 50. How replay safely?

### One-page interview revision

Explain the business flow first, then the delivery boundary, then failure/recovery. State the difference between **message accepted**, **message delivered**, and **business effect committed**. Name the stable event key and its database uniqueness rule. Describe persistence/syncpoint, retry threshold, BOQ/DLQ, queue-age monitoring, and reconciliation. Security answer: TLS + identity authentication + CHLAUTH + OAM least privilege + secret/certificate lifecycle. HA answer: pattern, failure domain, RPO/RTO, app reconnect, and tested recovery. Kafka comparison: retained partition log and offsets versus MQ queue get/commit; choose for semantics, not slogans.

---

## 21. Professional resume guidance

Only claim what you have actually built and tested. A defensible skill statement might be:

> “Implemented a Spring Boot 3/Jakarta Messaging producer and transacted IBM MQ consumer; configured persistent messages, TLS client connectivity, least-privilege queue access, bounded redelivery/backout handling, and PostgreSQL idempotency using a unique event key. Validated restart/reconnect and duplicate-delivery behavior in a local IBM MQ developer environment.”

Add specific versions, scale, and measured outcomes only when you can support them with evidence. Do not claim production HA, XA, Native HA, mainframe integration, or “exactly once” from a local tutorial.

---

## 22. Official references

Check these primary sources for current support, exact syntax, and license details:

* IBM MQ 9.4 readme and maintenance: <https://www.ibm.com/docs/en/ibm-mq/9.4.x?topic=mq-readme-94-its-maintenance>
* IBM MQ Advanced for Developers container and license: <https://www.ibm.com/docs/en/ibm-mq/9.4.x?topic=reference-mq-advanced-developers-container-image>
* IBM MQ container project/release tags: <https://github.com/ibm-messaging/mq-container>
* IBM MQ Java application development with Maven: <https://www.ibm.com/docs/en/ibm-mq/9.4.x?topic=applications-java-application-development-using-maven-repository>
* IBM MQ Jakarta Messaging overview: <https://www.ibm.com/docs/en/ibm-mq/9.3.x?topic=messaging-mq-classes-jakarta-overview>
* IBM MQ queue types and special queues: <https://www.ibm.com/docs/en/ibm-mq/10.0.x?topic=queues-used-specific-purposes-by-mq>
* IBM MQ `DEFINE QLOCAL`: <https://www.ibm.com/docs/en/ibm-mq/9.4.x?topic=queues-define-qlocal-define-new-local-queue>
* IBM MQ server-connection channel: <https://www.ibm.com/docs/en/ibm-mq/9.4.x?topic=platforms-defining-server-connection-channel-server>
* IBM MQ CHLAUTH and CONNAUTH interaction: <https://www.ibm.com/docs/en/ibm-mq/9.4.x?topic=records-interaction-chlauth-connauth>
* IBM MQ Native HA: <https://www.ibm.com/docs/en/ibm-mq/9.4.x?topic=availability-native-ha>
* IBM MQ Linux installation: <https://www.ibm.com/docs/en/ibm-mq/9.4.x?topic=linux-installing-mq-red-hat-using-dnf>
* Spring Boot JMS reference: <https://docs.spring.io/spring-boot/reference/messaging/jms.html>
* Spring Boot system requirements: <https://docs.spring.io/spring-boot/system-requirements.html>
* Apache Kafka documentation: <https://kafka.apache.org/documentation/>

Documentation URL families and available release pages change. Confirm the page matches your installed MQ, Spring Boot, client, operating system, and license before copying a command or configuration into a real environment.
