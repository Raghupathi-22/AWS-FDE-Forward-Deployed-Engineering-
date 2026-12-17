# SEI Interview: Linux and IBM MQ Questions (Sanction Optum Phase 1)

These questions are based on two resume bullets:

1. **Linux:** "Deployed and supported services on Linux, using shell commands, tar/rsync backups, log analysis (grep, tail, journalctl) and systemctl for troubleshooting and release support."
2. **IBM MQ:** "Integrated Spring Boot microservices with IBM MQ (JMS) for reliable asynchronous messaging, using persistent queues, transactional listeners, idempotent consumers and backout/dead-letter handling for failed messages."

Answer only from what you really did on the project. Use the STAR style: situation, task, action, result. Related guides in this repo: `Linux\Linux_Commands_Guide.md` and `IBM_MQ_Basic_to_Advanced.md`.

---

## Part A: Opening Questions (Explain Your Bullets)

**A1. Walk me through your Linux experience on the project.**
"Our Spring Boot services ran on Linux servers. I deployed builds (copy the jar, restart with `systemctl`), checked logs with `tail -f`, `grep` and `journalctl -u`, took backups with `tar` and `rsync`, and checked CPU, memory and disk with `top`, `free -h` and `df -h` during incidents and releases."

**A2. How did you use IBM MQ in your project?**
"Services sent messages (for example sanction-screening requests) to a queue instead of calling each other directly. A Spring Boot `@JmsListener` consumer processed them. We used persistent messages so they survive a restart, transacted sessions so a failure puts the message back, idempotency so a redelivered message is not processed twice, and a backout queue so poison messages don't block the queue."

**A3. Why IBM MQ and not direct REST calls?**
- Decouples sender and receiver: the receiver can be down and messages wait in the queue.
- Reliable delivery with persistence and transactions.
- Smooths load spikes (the queue acts as a buffer).
- Fits enterprise and compliance systems (healthcare, payments, sanctions) that need reliability and audit.

**A4. Why IBM MQ and not Kafka?** See D1.

---

## Part B: IBM MQ Questions

### B1. Fundamentals

| # | Question | Answer |
|---|---|---|
| 1 | What is IBM MQ? | Enterprise message-oriented middleware. Apps exchange messages through queues asynchronously and reliably |
| 2 | What is a queue manager? | The MQ server process that owns queues, channels and security. Apps connect to a queue manager (e.g. `QM1`) |
| 3 | Queue types? | Local (stores messages), Remote (definition pointing to a queue on another QM), Alias (another name for a queue/topic), Model (template for dynamic queues), Transmission (holds messages heading to a remote QM) |
| 4 | What is a channel? | A communication link. Sender/receiver channels connect queue managers; server-connection (SVRCONN) channels let client apps connect |
| 5 | What is a listener? | A process on a queue manager that accepts connections on a port (default 1414) |
| 6 | Queue vs topic? | Queue = point-to-point, each message consumed by one consumer. Topic = publish/subscribe, every subscriber gets a copy |
| 7 | What is JMS? | Java Message Service, the standard Java API. IBM MQ provides a JMS provider (`ConnectionFactory`, `Queue`, `Session`, `MessageProducer/Consumer`) |
| 8 | Persistent vs non-persistent messages? | Persistent are written to the log on disk and survive a queue manager restart. Non-persistent are faster but can be lost on restart |
| 9 | What is a message made of? | Headers/descriptor (ID, correlation ID, priority, persistence, expiry, reply-to), properties, and the body (payload) |
| 10 | What are MsgId and CorrelationId? | MsgId identifies a message. CorrelationId links a reply to its request (request/reply pattern) |
| 11 | What is a dead letter queue (DLQ)? | Queue where the queue manager puts messages it cannot deliver (full queue, unknown destination). Default `SYSTEM.DEAD.LETTER.QUEUE`, set on the queue manager |
| 12 | What is message expiry (TTL)? | Time after which an unconsumed message is discarded, so stale requests do not pile up |
| 13 | What is message priority? | 0 to 9. Higher priority can be delivered first when the queue is ordered by priority |
| 14 | MQ client vs bindings mode? | Bindings: the app runs on the same host as the QM (fast). Client: connects over TCP using host, port, channel |
| 15 | Which details does a client need to connect? | Queue manager name, host, port, channel name, user and password |

### B2. Reliability, Transactions and Failure Handling (your bullet's key words)

| # | Question | Answer |
|---|---|---|
| 16 | What does "reliable messaging" mean here? | Message is not lost (persistent + acknowledged), and failures are handled by retry, backout and dead-lettering |
| 17 | What is a transactional listener? | A JMS listener using a transacted session. The message is removed only when the listener commits. If processing throws an exception, the session rolls back and the message returns to the queue |
| 18 | How did you enable it in Spring Boot? | `DefaultJmsListenerContainerFactory` with `setSessionTransacted(true)`, and `@JmsListener(destination="...")` on the consumer method. A thrown exception triggers rollback and redelivery |
| 19 | What are the JMS acknowledge modes? | `AUTO_ACKNOWLEDGE`, `CLIENT_ACKNOWLEDGE`, `DUPS_OK_ACKNOWLEDGE`, and `SESSION_TRANSACTED` |
| 20 | What happens when processing fails repeatedly? | The message is redelivered and the delivery count (`JMSXDeliveryCount`) rises. After the threshold (`BOTHRESH`) the message is moved to the backout queue (`BOQNAME`) |
| 21 | What is a poison message? | A message that always fails (bad format, bug). Without a backout threshold it loops forever and blocks the queue |
| 22 | Backout queue vs dead letter queue? | Backout queue is application-level: the app/JMS moves a message there after the threshold. DLQ is queue-manager-level for undeliverable messages |
| 23 | Which MQSC setting enables backout? | `ALTER QLOCAL('APP.REQUEST') BOTHRESH(5) BOQNAME('APP.BOQ')` |
| 24 | What do you do with messages in the backout queue? | Inspect (browse) the payload and error, fix the cause (data or code), then replay to the main queue or discard, and raise an alert |
| 25 | What is an idempotent consumer? | A consumer that gives the same result if the same message is processed more than once. Needed because delivery can be repeated |
| 26 | How did you implement idempotency? | Used a unique business key (orderId or message ID) stored in a table with a unique constraint. If the key exists, skip the message. The insert and the business update are in the same DB transaction |
| 27 | Why is idempotency needed if MQ is reliable? | MQ prevents loss (at-least-once with redelivery). A crash after processing but before the commit causes redelivery, so duplicates can occur |
| 28 | Exactly-once, at-least-once, at-most-once? | At-most-once: may lose. At-least-once: may duplicate. Exactly-once effect = at-least-once + idempotent processing (or an XA transaction) |
| 29 | What is an XA / global transaction? | Two-phase commit that makes MQ and DB commit together or not at all. Costly, so many designs use idempotency or the outbox pattern instead |
| 30 | What is the outbox pattern? | Write business data and the outgoing message to a DB table in one local transaction. A separate publisher sends the rows to MQ, so DB and message never disagree |
| 31 | How do you keep message order? | Use a single consumer per queue or partition by key. Concurrent consumers and redelivery can break order |
| 32 | What if the consumer is slow? | Queue depth grows. Scale consumers (`concurrency="3-10"`), tune processing, alert on `CURDEPTH`, and set a max depth |
| 33 | What happens when a queue is full? | The putter gets reason code 2053 (`MQRC_Q_FULL`). Handle with retry, back-pressure or alerting |
| 34 | How do you handle a downstream (DB, API) outage? | Let the transaction roll back so the message stays queued, retry with a delay, and move to the backout queue after the threshold |
| 35 | How do you retry with a delay? | Use a retry queue or a back-off in the listener. Avoid a tight retry loop that hammers a failing system |
| 36 | How did you make sure a message is not lost on the sender side? | Persistent delivery mode, send in a transacted session (commit after the DB write), and handle exceptions on send |
| 37 | Sync vs async messaging? | Sync: caller waits for the response. Async: the caller sends and continues; any reply arrives later via a reply-to queue |
| 38 | Request/reply pattern in MQ? | Requester sets `JMSReplyTo` and `JMSCorrelationID`. Responder puts the reply on the reply-to queue with the same correlation ID |

### B3. Spring Boot with IBM MQ

| # | Question | Answer |
|---|---|---|
| 39 | Which dependencies? | `spring-boot-starter-jms` and the IBM MQ client (`com.ibm.mq:mq-jms-spring-boot-starter`, or `com.ibm.mq.jakarta.client` for Spring Boot 3) |
| 40 | Key properties? | `ibm.mq.queueManager`, `ibm.mq.channel`, `ibm.mq.connName=host(1414)`, `ibm.mq.user`, `ibm.mq.password` |
| 41 | How do you send a message? | Inject `JmsTemplate` and call `jmsTemplate.convertAndSend("APP.REQUEST", payload)` |
| 42 | How do you receive? | `@JmsListener(destination = "APP.REQUEST")` on a method taking a `String` or an object |
| 43 | How do you send JSON? | Configure a `MappingJackson2MessageConverter` and register it in `JmsTemplate` and the listener factory. Restrict the allowed types for safety |
| 44 | Drawback of `JmsTemplate`? | It can create a connection per call unless the connection factory is cached or pooled |
| 45 | How do you pool connections? | Wrap with `CachingConnectionFactory` (Spring) or use MQ's own pooling |
| 46 | How do you control concurrency? | `factory.setConcurrency("3-10")` on the listener container factory |
| 47 | How do you handle exceptions in a listener? | Throw to trigger rollback and redelivery for transient errors, but catch known business errors that should not retry and log or route them |
| 48 | How do you secure the connection? | User and password (or client certificate), TLS on the channel (`SSLCIPH`), and least-privilege authority (`setmqaut`) for the app user |
| 49 | Where do you store the MQ password? | Environment variables or a secret store (AWS Secrets Manager, Kubernetes secrets). Never hard-code or commit it |
| 50 | How do you unit test the listener? | Test the processing service with Mockito (no MQ). Use a Docker MQ container only for integration tests |
| 51 | How do you run MQ locally? | `icr.io/ibm-messaging/mq` Docker image with `LICENSE=accept` and `MQ_QMGR_NAME=QM1`, ports 1414 and 9443 (web console) |

### B4. Administration and Troubleshooting

| Command | Meaning |
|---|---|
| `dspmq` | List queue managers and their status |
| `strmqm QM1` / `endmqm QM1` | Start / stop a queue manager |
| `runmqsc QM1` | Open the MQSC admin shell |
| `DEFINE QLOCAL('APP.REQUEST') MAXDEPTH(5000) DEFPSIST(YES)` | Create a persistent local queue |
| `DISPLAY QLOCAL('APP.REQUEST') CURDEPTH` | Show how many messages are queued |
| `DISPLAY QSTATUS('APP.REQUEST')` | Show open handles and uncommitted messages |
| `DISPLAY CHSTATUS(*)` | Channel status |
| `DISPLAY LSSTATUS(*)` | Listener status |
| `CLEAR QLOCAL('APP.REQUEST')` | Delete all messages (careful) |
| `DEFINE CHANNEL('APP.SVRCONN') CHLTYPE(SVRCONN)` | Create a client channel |
| `setmqaut -m QM1 -n APP.REQUEST -t queue -g appgrp +put +get +browse` | Grant access |
| `amqsput` / `amqsget` | Sample programs to put and get test messages |

Common reason codes:

| Code | Name | Typical cause and fix |
|---|---|---|
| 2035 | `MQRC_NOT_AUTHORIZED` | App user lacks authority. Use `setmqaut` and check channel authentication (`CHLAUTH`) |
| 2053 | `MQRC_Q_FULL` | Queue reached `MAXDEPTH`. Drain it, add consumers, or raise the limit |
| 2059 | `MQRC_Q_MGR_NOT_AVAILABLE` | Queue manager down or wrong name. Check `dspmq` and the connection name |
| 2085 | `MQRC_UNKNOWN_OBJECT_NAME` | Queue name wrong or not defined |
| 2538 | `MQRC_HOST_NOT_AVAILABLE` | Wrong host or port, firewall, or listener down |
| 2540 | `MQRC_UNKNOWN_CHANNEL_NAME` | Channel does not exist |

**Troubleshooting questions**

| # | Question | Answer |
|---|---|---|
| 52 | Messages are piling up in the queue. What do you do? | Check `CURDEPTH`, `IPPROCS` (are consumers connected?), consumer logs and errors, DB or downstream health; restart or scale consumers |
| 53 | The consumer cannot connect (2059 or 2538). What do you check? | `dspmq` status, listener on port 1414 (`ss -tulnp`), firewall or security group, channel name, host and port in config |
| 54 | Error 2035 not authorized. | Check the user the app connects with, `CHLAUTH` rules, `setmqaut` on the queue, and `DISPLAY AUTHREC` |
| 55 | The same message keeps coming back. | The listener is throwing and rolling back. Look at `JMSXDeliveryCount`, find the exception in logs, fix it, and confirm the backout threshold moves it to the backout queue |
| 56 | Messages are missing after a restart. | They were non-persistent, or the queue's default persistence was off. Use persistent delivery mode |
| 57 | Where are MQ logs? | `/var/mqm/qmgrs/QM1/errors/AMQERR01.LOG` and `/var/mqm/errors` on Linux, plus application logs |
| 58 | How do you see a message without consuming it? | Browse the queue (MQ Explorer, web console, `amqsbcg`, or a JMS `QueueBrowser`) |

---

## Part C: Linux Questions

### C1. Deployment and Release Support

| # | Question | Answer |
|---|---|---|
| 1 | How did you deploy a Spring Boot service on Linux? | Copy the jar (`scp`/`rsync`), keep the previous version for rollback, update the symlink, `systemctl restart app`, then check `systemctl status app`, the logs and the health endpoint |
| 2 | What is a systemd unit file? | Config in `/etc/systemd/system/app.service` that defines how to start a service (`ExecStart=/usr/bin/java -jar app.jar`, `User`, `Restart=on-failure`, `Environment`) |
| 3 | After editing a unit file what do you run? | `systemctl daemon-reload`, then `systemctl restart app` |
| 4 | Start a service now and at boot? | `systemctl enable --now app` |
| 5 | How do you run a jar without systemd? | `nohup java -jar app.jar > app.log 2>&1 &` |
| 6 | How do you roll back a bad release? | Point the symlink back to the previous jar, restart, confirm health. Keep at least the last 2 versions |
| 7 | How do you set environment-specific settings? | Environment variables, `application-prod.yml`, or a file via `EnvironmentFile=` in the unit |
| 8 | How do you find which port the app listens on? | `ss -tulnp \| grep java` or `lsof -i :8080` |
| 9 | How do you check the app is healthy? | `curl -s localhost:8080/actuator/health` |
| 10 | Which user should the app run as? | A dedicated non-root service user with least privilege |

### C2. Backups with tar and rsync

| # | Question | Answer |
|---|---|---|
| 11 | Create a dated compressed backup | `tar -czvf backup_$(date +%F).tar.gz /opt/app` |
| 12 | Exclude log files | `tar -czvf b.tar.gz --exclude='*.log' /opt/app` |
| 13 | List an archive without extracting | `tar -tzvf backup.tar.gz` |
| 14 | Extract to a specific folder | `tar -xzvf backup.tar.gz -C /tmp/restore` |
| 15 | Extract a single file | `tar -xzvf backup.tar.gz opt/app/config.yml` |
| 16 | `tar` vs `gzip`? | tar bundles files into one archive; gzip compresses. `-z` does both |
| 17 | Why rsync over scp? | rsync copies only changed data, can resume, and supports `--delete` and `--exclude`. Example: `rsync -avz /opt/app/ user@host:/backup/app/` |
| 18 | Meaning of `-avz`? | `a` archive (recursive, keeps permissions, times, links), `v` verbose, `z` compress in transit |
| 19 | How do you automate backups? | `crontab -e` with `0 2 * * * /opt/scripts/backup.sh`, and delete old ones with `find /backup -mtime +7 -delete` |
| 20 | How do you verify a backup? | List it with `tar -tzf`, test a restore into a temp folder, compare checksums (`sha256sum`) |

### C3. Log Analysis and Troubleshooting

| # | Question | Answer |
|---|---|---|
| 21 | Watch a log live | `tail -f app.log` (use `-F` to survive rotation) |
| 22 | Find errors in a log | `grep -i error app.log`; with context `grep -n -B2 -A5 "Exception" app.log` |
| 23 | Count errors | `grep -c ERROR app.log` |
| 24 | Find an order ID across rotated logs | `grep -r "ORD-123" /var/log/app/` or `zgrep "ORD-123" app.log*.gz` |
| 25 | Top 10 repeated errors | `grep ERROR app.log \| sort \| uniq -c \| sort -nr \| head` |
| 26 | View logs of a systemd service | `journalctl -u app`; live `-f`; time filter `--since "1 hour ago"`; errors only `-p err` |
| 27 | Show the last 100 lines and filter | `tail -n 100 app.log \| grep WARN` |
| 28 | What does `journalctl` read? | The systemd journal, which collects stdout/stderr of services and system logs |
| 29 | Where are system logs? | `/var/log` (`syslog` or `messages`, `auth.log` or `secure`, app folders) |
| 30 | Log file huge and disk full? | `df -h`, `du -sh /var/log/*`, rotate with `logrotate`, and truncate (`> app.log`) rather than delete a file a process still holds open |
| 31 | Delete logs older than 30 days | `find /var/log/app -name "*.log" -mtime +30 -delete` |
| 32 | `grep` vs `find`? | grep searches content inside files; find locates files by name, size, time and so on |

### C4. Performance and Incident Questions

| # | Question | Answer |
|---|---|---|
| 33 | The server is slow. What do you check? | `uptime` (load), `top` (CPU/memory), `free -h`, `df -h`, `iostat`, `ss -s`, app logs, `dmesg` |
| 34 | The Java process uses 100% CPU. | `top -H -p PID` to find the hot thread, convert its ID to hex, then `jstack PID` and match `nid` |
| 35 | Out of memory? | `free -h`, `dmesg \| grep -i oom`, check JVM heap (`-Xmx`), take a heap dump with `jmap` |
| 36 | Disk is full but `df -h` shows free space | Inodes exhausted (`df -i`) or deleted files still held open (`lsof \| grep deleted`) |
| 37 | Port already in use | `lsof -i :8080` or `ss -tulnp \| grep 8080`, then `kill PID` |
| 38 | `kill` vs `kill -9`? | `kill` sends SIGTERM (graceful). `kill -9` sends SIGKILL, which cannot be caught, so no cleanup |
| 39 | Find the largest files | `du -sh * \| sort -h` or `find . -type f -size +500M` |
| 40 | Permission denied on a script | `ls -l`, then `chmod +x script.sh`, and check the owner (`chown`) |
| 41 | SSH key gives "UNPROTECTED PRIVATE KEY" | `chmod 400 key.pem` |
| 42 | How do you check a remote port is reachable? | `nc -zv host 1414` or `telnet host 1414` (useful for MQ) |
| 43 | Which Linux version? | `cat /etc/os-release`, `uname -a` |
| 44 | Load average meaning? | Average runnable and waiting processes over 1, 5, 15 minutes. Compare with the CPU count (`nproc`) |
| 45 | Zombie process? | Finished child that the parent has not reaped (state `Z`). Fix or restart the parent |

---

## Part D: Scenario and Design Questions

**D1. IBM MQ vs Kafka?**

| Point | IBM MQ | Kafka |
|---|---|---|
| Model | Message queue, message removed after consumption | Distributed log, messages retained and replayable |
| Best for | Reliable transactional delivery, enterprise integration | High-throughput streaming and event sourcing |
| Ordering | Per queue | Per partition |
| Delivery guarantees | Transactions, persistence, XA | At-least-once; exactly-once with idempotent producer and transactions |
| Consumers | Competing consumers on a queue | Consumer groups reading offsets |

"I would pick MQ for sanction screening requests where each request must be processed reliably once, and Kafka for high-volume event streams or analytics."

**D2. A sanction-screening request message is lost. How do you investigate?**
Check the sender logs for the send and commit, queue statistics (enqueue and dequeue counts), whether the message was persistent, the DLQ and the backout queue, consumer logs by message ID or business key, and whether another consumer took it.

**D3. The same order was processed twice.**
Cause: redelivery after a failure post-processing, or a sender retry. Fix: idempotent consumer with a unique key in the DB and a unique constraint, plus a check before processing.

**D4. Design reliable processing from the API to the downstream system.**
API receives a request and writes to the DB and an outbox in one transaction. A publisher puts persistent messages on MQ. The transactional listener processes them idempotently. Failed messages go to the backout queue after N tries, an alert is raised on backout depth, and ops replays them after the fix.

**D5. How do you monitor MQ?**
Queue depth, oldest message age, backout queue depth, channel status, queue manager up/down, consumer count (`IPPROCS`), with alerts through Prometheus/Grafana, CloudWatch or the MQ web console. Alert on depth thresholds and on any message in the backout or dead letter queue.

**D6. How would you improve throughput?**
More concurrent consumers, a pooled connection factory, batch commits, smaller messages, non-persistent for non-critical data, and multiple queues or queue managers if needed.

**D7. Tell me about a production incident with MQ on Linux (STAR template).**
- **Situation:** queue depth was rising and consumers were not processing.
- **Task:** restore processing without losing messages.
- **Action:** checked `systemctl status` and `journalctl -u` and the app logs for the exception; checked `ss -tulnp` and MQ status (`dspmq`, `DISPLAY QSTATUS`); fixed the cause (for example a DB connection or a bad message); restarted the service; replayed messages from the backout queue.
- **Result:** the queue drained with nothing lost, and an alert plus a runbook were added.

Replace this template with a real incident from your project before the interview.

---

## Part E: Rapid-Fire Answers

- Queue manager default port: **1414**. MQ web console: **9443**.
- Admin language: **MQSC**, shell: `runmqsc`.
- Backout threshold attribute: **BOTHRESH**. Backout queue: **BOQNAME**.
- JMS redelivery count header: **JMSXDeliveryCount**.
- Queue default persistence: **DEFPSIST**. Max priority: **9**. Max depth attribute: **MAXDEPTH**.
- tar create / extract / list with gzip: **`czvf` / `xzvf` / `tzvf`**.
- Service control: **`systemctl status|start|stop|restart|enable`**.
- Live logs: **`tail -f`** or **`journalctl -u svc -f`**.
- Backup and schedule: **tar/rsync + cron**.
- Reliable consumer formula: **persistent + transacted + idempotent + backout queue**.

## Questions to Ask the Interviewer

These show you think about production. Each one lists why you ask, what a good answer sounds like, and what you can say back.

**1. How does your team monitor queue depth and failed messages in production?**
- **Why ask:** shows you care about problems being found before users report them.
- **Good answer sounds like:** alerts on queue depth (`CURDEPTH`), age of the oldest message, and any message in the backout or dead letter queue; dashboards in Grafana, CloudWatch, Splunk or the MQ web console; an on-call rota and a runbook for replaying messages.
- **Red flag:** "we check manually when someone complains" or no alert on the backout queue.
- **You can add:** "In my project I would alert when depth stays above a threshold and whenever the backout queue is not empty, then browse the message, fix the cause and replay it."

**2. Do you run MQ in containers, on VMs or as a managed service?**
- **Why ask:** tells you the skills you will use (Docker/Kubernetes, Linux admin, or cloud service operation) and who owns upgrades and patching.
- **Good answer sounds like:**
  - VMs or bare metal: your team patches, backs up and manages the queue manager on Linux.
  - Containers: the IBM MQ image on Kubernetes or OpenShift, with persistent volumes and a native HA setup.
  - Managed (Amazon MQ for ActiveMQ/RabbitMQ, or IBM MQ on Cloud/AWS): the provider handles patching, HA and backups.
- **Red flag:** a single queue manager with no HA or backup plan.
- **You can add:** "I have run MQ locally in Docker and worked with it on Linux, so I am comfortable with either."

**3. What does the release and rollback process look like on your Linux servers?**
- **Why ask:** shows you value safe, repeatable deployments.
- **Good answer sounds like:** CI/CD pipeline (Jenkins or GitHub Actions) builds and tests, deploys to dev, then test, then prod; blue-green or rolling deployment; health check after deploy; the previous version kept so rollback is quick (switch the symlink and `systemctl restart`); change approval and release notes.
- **Red flag:** manual copy of files with no rollback plan or health check.
- **You can add:** "I keep the last two versions, deploy with a symlink switch, restart with `systemctl`, check `/actuator/health` and the logs, and roll back if errors appear."

**Extra questions you can ask**
- How are failed messages handled and who is responsible for replaying them?
- What is the team's on-call and incident process?
- Which part of the stack would I work on in my first three months?

## Preparation Checklist

- [ ] Explain both bullets in 60 seconds each without reading.
- [ ] Draw the flow: API, outbox, MQ queue, listener, DB, backout queue.
- [ ] Type the `tar`, `grep`, `journalctl` and `systemctl` commands on a real Linux shell.
- [ ] Be ready to say exactly what you personally did versus what the team did.
- [ ] Practise one real incident story using STAR.
