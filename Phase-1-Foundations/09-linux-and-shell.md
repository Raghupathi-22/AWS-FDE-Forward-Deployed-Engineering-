# Module 1.9 — Linux & the Shell

> Phase 1 · Foundations | Level: Beginner → Advanced | Est. time: 14 hours

## Why this matters for an FDE

Almost every AWS workload runs on Linux: EC2 instances, containers on ECS and EKS, Lambda's runtime, SageMaker notebooks, CodeBuild runners. When a customer says "the chatbot is slow" or "the service is down", you will often be on a shared screen with an SSH or SSM session, and you need to find the problem in minutes: is the disk full, is the process dead, is DNS broken, is the port closed, what do the logs say? Shell skill also makes you fast at everyday work: slicing log files, calling APIs with `curl`, parsing JSON with `jq`, and automating repetitive steps with a script. Customers judge an FDE's seniority by how calmly they move in a terminal.

## Learning objectives

- [ ] Navigate the Linux filesystem and know where important files live
- [ ] Read and change permissions and ownership safely
- [ ] Use pipes, redirection and text tools (`grep`, `sed`, `awk`, `sort`, `uniq`, `cut`, `xargs`)
- [ ] Inspect and control processes and resources (`ps`, `top`, `kill`, `free`, `df`, `du`)
- [ ] Debug networking with `curl`, `dig`, `ss`, `netstat`, `ping`, `traceroute`, `nc`, `openssl`
- [ ] Use SSH keys, config files, tunnels — and know AWS SSM Session Manager
- [ ] Write safe, robust bash scripts
- [ ] Parse and transform JSON with `jq`
- [ ] Manage services with `systemd` and read logs with `journalctl`
- [ ] Follow a systematic checklist to troubleshoot a server

---

## Part 1 — Basics

### 1.1 Shell, terminal, and getting a Linux environment

- The **terminal** is the window. The **shell** is the program inside that reads your commands (`bash`, `zsh`, `sh`).
- On Windows, use **WSL2** (`wsl --install`, then Ubuntu) — it is real Linux. Or launch a free-tier EC2 instance, or run `docker run -it --rm ubuntu:24.04 bash`.

Command shape: `command -options arguments`, e.g. `ls -la /var/log`.

Getting help:

```bash
man ls            # full manual (q to quit, /word to search)
ls --help         # short help
type cd           # is it a builtin, alias or file?
which python3     # where is this program?
```

### 1.2 The filesystem

Everything starts at `/` (root). There are no drive letters.

| Path | What lives there |
|------|------------------|
| `/home/<user>` (`~`) | Your files |
| `/root` | Home of the root user |
| `/etc` | System configuration (`/etc/hosts`, `/etc/ssh/sshd_config`, `/etc/systemd/`) |
| `/var/log` | Logs |
| `/var/lib` | Application state (Docker data, databases) |
| `/tmp` | Temporary files, cleared on reboot |
| `/opt` | Optional/third-party software |
| `/usr/bin`, `/usr/local/bin` | Programs |
| `/proc` | Virtual files describing running processes and kernel |
| `/dev` | Devices (disks, `/dev/null`) |
| `/mnt`, `/media` | Mount points |

```bash
pwd                         # where am I?
cd /var/log                 # absolute path
cd ..                       # parent
cd ~                        # home (or just: cd)
cd -                        # previous directory
ls -lah                     # long, all (hidden), human sizes
tree -L 2                   # tree view (may need: sudo apt install tree)
```

### 1.3 Working with files

```bash
mkdir -p projects/ticket-bot/logs      # -p creates parents, no error if exists
touch notes.txt                        # create empty file / update timestamp
cp notes.txt backup.txt                # copy
cp -r projects projects-bak            # copy directory
mv backup.txt old/notes.txt            # move / rename
rm notes.txt                           # delete (no recycle bin!)
rm -r projects-bak                     # delete directory (careful)
ln -s /opt/app/current app             # symbolic link (shortcut)

cat file.txt                           # print whole file
less /var/log/syslog                   # scroll (q quit, / search, G end, F follow)
head -n 20 app.log                     # first 20 lines
tail -n 50 app.log                     # last 50 lines
tail -f app.log                        # follow new lines live (Ctrl+C to stop)
wc -l app.log                          # count lines
file mystery.bin                       # detect file type
```

**Find files:**

```bash
find . -name "*.py" -mtime -1          # Python files changed in the last day
find /var/log -type f -size +100M      # big log files
find . -name "__pycache__" -type d -prune -exec rm -rf {} +
```

### 1.4 Pipes and redirection

Linux tools are small and do **one job well**. A **pipe** `|` connects the output of one to the input of the next — like a factory assembly line.

| Syntax | Meaning |
|--------|---------|
| `cmd > file` | Write stdout to file (overwrite) |
| `cmd >> file` | Append |
| `cmd 2> err.log` | Write stderr to file |
| `cmd > all.log 2>&1` | stdout and stderr to the same file |
| `cmd < input.txt` | Read stdin from file |
| `cmd1 \| cmd2` | Pipe stdout of cmd1 into cmd2 |
| `cmd \| tee out.log` | Show and save at the same time |
| `cmd > /dev/null` | Discard output |

Every process has three streams: **stdin (0)**, **stdout (1)**, **stderr (2)**.

### 1.5 Text processing toolkit

Sample log `app.log`:

```
2024-05-01T10:00:01Z INFO  req=a1 path=/v1/chat status=200 ms=812 model=haiku
2024-05-01T10:00:02Z ERROR req=a2 path=/v1/chat status=429 ms=95 model=sonnet
2024-05-01T10:00:03Z INFO  req=a3 path=/v1/tickets status=200 ms=40 model=-
2024-05-01T10:00:04Z ERROR req=a4 path=/v1/chat status=500 ms=3012 model=sonnet
2024-05-01T10:00:05Z INFO  req=a5 path=/v1/chat status=200 ms=950 model=haiku
```

```bash
grep ERROR app.log                         # lines containing ERROR
grep -c ERROR app.log                      # count: 2
grep -v INFO app.log                       # lines NOT containing INFO
grep -E "status=(429|5[0-9]{2})" app.log   # regex: throttles and 5xx
grep -rn "invoke_model" src/               # recursive search with line numbers
grep -i "timeout" app.log                  # case-insensitive

# Count requests per status code
grep -oE "status=[0-9]+" app.log | sort | uniq -c | sort -rn
#   3 status=200
#   1 status=500
#   1 status=429

# Average latency with awk (fields split on spaces; field 6 is "ms=812")
awk '{ split($6, a, "="); sum += a[2]; n++ } END { printf "avg_ms=%.1f\n", sum/n }' app.log
# avg_ms=981.8

# Slowest 2 requests
awk '{ split($6, a, "="); print a[2], $3 }' app.log | sort -rn | head -2
# 3012 req=a4
# 950 req=a5

cut -d' ' -f1,2 app.log                    # first two space-separated fields
sed 's/model=sonnet/model=claude-3-sonnet/' app.log    # replace (prints result)
sed -i.bak 's/ERROR/ERR/' app.log          # in-place edit with backup
tr '[:lower:]' '[:upper:]' < notes.txt     # translate characters
sort -u ids.txt                            # sort and de-duplicate
```

`xargs` turns lines into arguments:

```bash
# delete all .tmp files listed by find (safe with spaces using -print0/-0)
find . -name "*.tmp" -print0 | xargs -0 rm -f
# run 4 downloads in parallel
cat urls.txt | xargs -n 1 -P 4 curl -sO
```

---

## Part 2 — Intermediate

### 2.1 Users, groups and permissions

Each file has an **owner**, a **group**, and permission bits for **user (u)**, **group (g)**, **others (o)**.

```bash
ls -l deploy.sh
# -rwxr-x--- 1 ubuntu devops 1.2K May  1 10:00 deploy.sh
#  │└┬┘└┬┘└┬┘   owner  group
#  │ u  g  o
#  └ type: - file, d directory, l link
```

| Letter | On a file | On a directory | Number |
|--------|-----------|----------------|--------|
| `r` | Read content | List names | 4 |
| `w` | Modify | Create/delete files inside | 2 |
| `x` | Execute | Enter (`cd`) | 1 |

```bash
chmod 750 deploy.sh          # rwx for owner, r-x group, --- others
chmod u+x script.sh          # add execute for owner
chmod -R g+rw shared/        # recursive
chown appuser:appgroup app.log
sudo chown -R appuser: /opt/app

chmod 600 ~/.ssh/id_ed25519  # private keys MUST be owner-only or ssh refuses them
chmod 400 key.pem            # typical for EC2 .pem files
```

Common modes: `644` (normal file), `755` (scripts, directories), `600` (secrets), `700` (private directory).

**sudo** runs a command as root. Use it only when needed; never run your application as root.

```bash
whoami; id                   # who am I and my groups
sudo -i                      # root shell (use rarely)
sudo useradd -m -s /bin/bash appuser
sudo usermod -aG docker ubuntu   # add to group (re-login to apply)
```

**umask** sets default permissions for new files (e.g. `022` → files `644`, dirs `755`).

### 2.2 Processes and resources

A **process** is a running program with a **PID**. Every process has a parent; PID 1 is `systemd` (or your app, inside a container).

```bash
ps aux | head                        # all processes
ps aux --sort=-%mem | head -5        # top memory users
ps -ef --forest | less               # tree view
pgrep -af uvicorn                    # find by name, show command line
top                                  # live view (q quit, M sort by memory, P by CPU, 1 per-CPU)
htop                                 # nicer top (install it)

kill 1234                            # polite stop (SIGTERM, 15)
kill -9 1234                         # force kill (SIGKILL) — last resort, no cleanup
pkill -f "uvicorn app.main"          # by pattern

command &                            # run in background
jobs; fg %1; bg %1                   # job control
nohup python worker.py > worker.log 2>&1 &   # survive logout (prefer systemd for real services)
```

**Signals:** `SIGTERM` asks a process to stop cleanly (your app should finish in-flight requests). ECS and Kubernetes send SIGTERM, wait (e.g. 30 s), then SIGKILL. Handle SIGTERM in long-running Python workers.

**Resources:**

```bash
free -h                     # memory: look at "available", not "free"
df -h                       # disk space per filesystem
df -i                       # inodes (can be full even when space is free!)
du -sh /var/log/* | sort -h # what is using space
uptime                      # load average (1, 5, 15 min) — compare with CPU count (nproc)
nproc                       # CPU cores
vmstat 1 5                  # CPU, memory, swap, IO every second
iostat -xz 1                # disk IO (package: sysstat)
lsof -p 1234 | wc -l        # open files of a process
lsof +L1                    # deleted files still held open (disk space not freed!)
dmesg -T | tail             # kernel messages: OOM killer, disk errors
```

**Load average** of 8 on a 2-CPU machine means work is queuing — CPU or IO bound. On a 16-CPU machine it is fine.

### 2.3 Environment variables and shell config

```bash
echo "$HOME $USER $PATH"
export AWS_REGION=ap-south-1           # available to child processes
env | grep AWS                         # list
unset AWS_PROFILE
MODEL_ID=claude-3-haiku python app.py  # set only for one command
```

`~/.bashrc` runs for each interactive shell — put aliases and PATH changes there:

```bash
alias ll='ls -lah'
alias k='kubectl'
export PATH="$HOME/.local/bin:$PATH"
```

### 2.4 Networking commands

Mental model for "can my app reach X?": **DNS → route → port open → TLS → HTTP**. Test each layer.

```bash
# DNS
dig bedrock-runtime.us-east-1.amazonaws.com +short     # which IPs?
dig api.example.com A +trace                           # full resolution path
nslookup api.example.com                               # older alternative
cat /etc/resolv.conf                                   # which DNS server am I using?
getent hosts api.example.com                           # resolves like applications do (/etc/hosts + DNS)

# Reachability and route
ping -c 3 10.0.1.25                 # ICMP (often blocked in AWS security groups — no reply ≠ down)
traceroute api.example.com          # path; or: tracepath, mtr
ip addr                             # my IP addresses
ip route                            # routing table (default gateway)

# Ports
ss -tulpn                           # listening TCP/UDP sockets with process (modern netstat)
ss -tan state established | wc -l   # number of established connections
netstat -tulpn                      # older equivalent (package net-tools)
nc -zv db.internal 5432             # is the TCP port open?
timeout 3 bash -c '</dev/tcp/db.internal/5432' && echo open   # if nc is missing

# HTTP and TLS
curl -sv https://api.example.com/healthz -o /dev/null
curl -s -o /dev/null -w "dns=%{time_namelookup} connect=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total} code=%{http_code}\n" https://api.example.com/healthz
curl --resolve api.example.com:443:10.0.1.25 https://api.example.com/healthz   # bypass DNS to test one backend
openssl s_client -connect api.example.com:443 -servername api.example.com </dev/null 2>/dev/null | openssl x509 -noout -dates -subject -issuer
```

The `curl -w` timing line is one of the most useful debugging tools you have: it tells you **which phase** is slow.

| Slow phase | Likely cause |
|-----------|--------------|
| `time_namelookup` | DNS server slow or misconfigured |
| `time_connect` | Network path, security group/NACL dropping SYN (often looks like a hang) |
| `time_appconnect` | TLS handshake, certificate chain issues |
| `time_starttransfer` (TTFB) | Server/backend processing (DB, LLM) |
| total − TTFB | Large response or slow streaming |

**Connection refused** = host reachable, nothing listening on that port (or wrong port). **Timeout** = packets dropped (security group, NACL, route, firewall). **Name not resolved** = DNS.

### 2.5 SSH and SSM

```bash
ssh -i ~/.ssh/acme-dev.pem ec2-user@10.0.1.25

# ~/.ssh/config — save typing
Host bastion
    HostName 52.66.10.20
    User ec2-user
    IdentityFile ~/.ssh/acme-dev.pem
Host app-dev
    HostName 10.0.1.25
    User ec2-user
    IdentityFile ~/.ssh/acme-dev.pem
    ProxyJump bastion             # hop through the bastion automatically

ssh app-dev
scp report.csv app-dev:/tmp/      # copy files
rsync -avz ./dist/ app-dev:/opt/app/   # efficient sync

# Port forwarding: reach a private RDS from your laptop via the app host
ssh -L 5433:mydb.cluster-xyz.ap-south-1.rds.amazonaws.com:5432 app-dev
psql -h localhost -p 5433 -U app
```

**On AWS, prefer SSM Session Manager**: no open port 22, no SSH keys to manage, IAM-controlled, and sessions can be logged to S3/CloudWatch.

```bash
aws ssm start-session --target i-0abc123def4567890
# port forwarding to a private DB through an instance:
aws ssm start-session --target i-0abc123def4567890 \
  --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters '{"host":["mydb.cluster-xyz.ap-south-1.rds.amazonaws.com"],"portNumber":["5432"],"localPortNumber":["5433"]}'
```

### 2.6 jq — JSON on the command line

AWS CLI, APIs and structured logs all speak JSON. `jq` slices it.

```bash
echo '{"model":"haiku","usage":{"input":812,"output":120},"tags":["rag","prod"]}' | jq .
echo '{"model":"haiku","usage":{"input":812,"output":120}}' | jq -r '.model'          # haiku
echo '{"usage":{"input":812,"output":120}}' | jq '.usage.input + .usage.output'       # 932
```

JSON-lines log file `calls.jsonl`:

```json
{"ts":"2024-05-01T10:00:01Z","model":"haiku","status":200,"ms":812,"tenant":"acme"}
{"ts":"2024-05-01T10:00:02Z","model":"sonnet","status":429,"ms":95,"tenant":"globex"}
{"ts":"2024-05-01T10:00:04Z","model":"sonnet","status":500,"ms":3012,"tenant":"acme"}
{"ts":"2024-05-01T10:00:05Z","model":"haiku","status":200,"ms":950,"tenant":"acme"}
```

```bash
jq -c 'select(.status >= 400)' calls.jsonl                       # only errors
jq -r '[.ts, .model, .status] | @tsv' calls.jsonl                 # to TSV
jq -s 'group_by(.model) | map({model: .[0].model, n: length, avg_ms: (map(.ms) | add / length)})' calls.jsonl
# [{"model":"haiku","n":2,"avg_ms":881},{"model":"sonnet","n":2,"avg_ms":1553.5}]

# AWS CLI + jq: list running instances with Name tag
aws ec2 describe-instances --filters Name=instance-state-name,Values=running \
  | jq -r '.Reservations[].Instances[] | [.InstanceId, (.Tags // [] | map(select(.Key=="Name"))[0].Value // "-"), .PrivateIpAddress] | @tsv'

# Build JSON safely (no string concatenation)
jq -n --arg prompt "What's the refund policy?" --argjson max 256 \
  '{messages:[{role:"user",content:[{text:$prompt}]}], inferenceConfig:{maxTokens:$max}}'
```

(The AWS CLI also has `--query` with JMESPath, e.g. `--query 'Reservations[].Instances[].InstanceId' --output text`.)

---

## Part 3 — Advanced / Production

### 3.1 Bash scripting that does not hurt you

Start every script with **strict mode**:

```bash
#!/usr/bin/env bash
set -Eeuo pipefail
# -e  exit on error
# -u  error on unset variables
# -o pipefail  a pipeline fails if any command in it fails
# -E  ERR traps work inside functions
IFS=$'\n\t'
```

A real-world script: upload processed files to S3 with logging, arguments, retries, a dry-run mode and cleanup.

```bash
#!/usr/bin/env bash
# upload_results.sh — upload result files to S3 with retries
set -Eeuo pipefail

readonly SCRIPT_NAME=$(basename "$0")
LOG_LEVEL=${LOG_LEVEL:-INFO}
DRY_RUN=false
RETRIES=3

log()  { printf '%s %s %s\n' "$(date -u +%FT%TZ)" "$1" "${*:2}" >&2; }
die()  { log ERROR "$*"; exit 1; }
usage() {
  cat <<EOF
Usage: $SCRIPT_NAME -s <source_dir> -b <bucket> [-p prefix] [-n]
  -s  local directory with .json results
  -b  S3 bucket name
  -p  S3 key prefix (default: results/)
  -n  dry run (print actions only)
EOF
  exit 2
}

retry() {
  local n=1
  until "$@"; do
    if (( n >= RETRIES )); then return 1; fi
    local wait=$(( 2 ** n ))
    log WARN "attempt $n failed: $* — retrying in ${wait}s"
    sleep "$wait"
    (( n++ ))
  done
}

cleanup() { rm -f "${MANIFEST:-}"; }
trap cleanup EXIT
trap 'log ERROR "failed at line $LINENO: $BASH_COMMAND"' ERR

PREFIX="results/"
while getopts ":s:b:p:nh" opt; do
  case $opt in
    s) SRC=$OPTARG ;;
    b) BUCKET=$OPTARG ;;
    p) PREFIX=$OPTARG ;;
    n) DRY_RUN=true ;;
    h|*) usage ;;
  esac
done
[[ -n "${SRC:-}" && -n "${BUCKET:-}" ]] || usage
[[ -d "$SRC" ]] || die "source dir not found: $SRC"
command -v aws >/dev/null || die "aws CLI not installed"

MANIFEST=$(mktemp)
find "$SRC" -type f -name '*.json' -print0 > "$MANIFEST"
count=$(tr -cd '\0' < "$MANIFEST" | wc -c)
log INFO "found $count files in $SRC"

uploaded=0
while IFS= read -r -d '' file; do
  key="${PREFIX}$(basename "$file")"
  if $DRY_RUN; then
    log INFO "[dry-run] would upload $file -> s3://$BUCKET/$key"
  else
    retry aws s3 cp --only-show-errors "$file" "s3://$BUCKET/$key" || die "upload failed: $file"
  fi
  (( ++uploaded ))
done < "$MANIFEST"

log INFO "done uploaded=$uploaded dry_run=$DRY_RUN"
```

```bash
chmod +x upload_results.sh
./upload_results.sh -s ./out -b acme-genai-results -n
```

Bash rules that prevent 90% of bugs:

| Rule | Why |
|------|-----|
| Quote variables: `"$file"` | Unquoted values split on spaces and expand globs |
| `[[ ... ]]` instead of `[ ... ]` | Safer, supports `&&`, regex `=~` |
| `$(cmd)` instead of backticks | Nestable, readable |
| `(( ))` for arithmetic | Integer math without `expr` |
| `local` in functions | Avoid leaking variables |
| `read -r` and `-print0`/`-d ''` | Handle backslashes and odd filenames |
| `mktemp` + `trap ... EXIT` | Safe temp files and cleanup |
| `shellcheck script.sh` | Linter that catches most mistakes |
| If a script grows beyond ~100 lines with logic | Rewrite it in Python |

**Ignoring an expected failure under `set -e`:** `grep -q pattern file || true`.

### 3.2 systemd: running services properly

`systemd` starts services at boot, restarts them on failure, and collects their logs.

```ini
# /etc/systemd/system/ticket-api.service
[Unit]
Description=Ticket API (FastAPI)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=appuser
Group=appuser
WorkingDirectory=/opt/ticket-api
EnvironmentFile=/etc/ticket-api/env            # APP_* settings, chmod 600
ExecStart=/opt/ticket-api/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=on-failure
RestartSec=5
TimeoutStopSec=30                              # SIGTERM, then SIGKILL after 30 s
LimitNOFILE=65536                              # many concurrent connections
# Hardening
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/opt/ticket-api/data
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload                 # after editing unit files
sudo systemctl enable --now ticket-api       # start now and at boot
systemctl status ticket-api                  # state, PID, last log lines
sudo systemctl restart ticket-api
systemctl list-units --type=service --state=failed
systemctl cat ticket-api                     # show effective unit file
```

### 3.3 Reading logs

```bash
journalctl -u ticket-api -f                      # follow a service's logs
journalctl -u ticket-api --since "30 min ago"    # time window
journalctl -u ticket-api -p err -b               # only errors since this boot
journalctl -k -b | grep -i oom                   # kernel OOM kills
journalctl --disk-usage

# classic files
sudo tail -f /var/log/syslog          # Ubuntu/Debian (/var/log/messages on Amazon Linux/RHEL)
sudo tail -f /var/log/nginx/error.log
sudo less /var/log/cloud-init-output.log    # EC2 user-data script output — first place to look when bootstrap fails

# docker / containers
docker logs --since 10m -f <container>
```

Logs from ECS/Lambda go to **CloudWatch Logs**. From the CLI:

```bash
aws logs tail /ecs/ticket-api --since 15m --follow --filter-pattern '"ERROR"'
```

**Log rotation:** `logrotate` (`/etc/logrotate.d/`) keeps log files from filling the disk. A missing rotation config is a classic cause of "disk 100% full".

### 3.4 Troubleshooting a server: a systematic checklist

Do not guess. Walk the layers, top to bottom, writing down what you find.

**USE method** (for every resource: Utilization, Saturation, Errors) + a fixed command sequence. The "first 60 seconds" routine:

```bash
uptime                          # 1. load averages trend (rising? falling?)
dmesg -T | tail -20             # 2. kernel errors: OOM killer, disk, network
vmstat 1 5                      # 3. r (run queue), free mem, si/so (swap), wa (IO wait)
mpstat -P ALL 1 3               # 4. CPU per core (one core at 100% = single-threaded bottleneck)
pidstat 1 3                     # 5. CPU per process
iostat -xz 1 3                  # 6. disk util %, await (latency)
free -h                         # 7. memory available
df -h; df -i                    # 8. disk and inodes
ss -s; ss -tulpn                # 9. sockets summary, listening ports
top                             # 10. overview, then dig into the suspect
```

**Symptom → likely cause → commands**

| Symptom | Check | Common causes |
|---------|-------|---------------|
| Service not responding | `systemctl status`, `ss -tulpn`, `curl localhost:8000/healthz` | Crashed, wrong port, bound to 127.0.0.1 instead of 0.0.0.0 |
| Works locally, not from outside | security group, NACL, `ss` bind address, host firewall (`iptables -L`, `ufw status`) | Port closed, wrong listener |
| "No space left on device" | `df -h`, `df -i`, `du -sh /* 2>/dev/null \| sort -h`, `lsof +L1` | Logs, Docker images (`docker system df`), deleted-but-open files |
| Process killed randomly | `dmesg -T \| grep -i -E "killed process\|oom"` | Out of memory; container memory limit |
| Slow responses | `curl -w` timings, `top`, `iostat`, app logs with latency | Downstream (DB/LLM), CPU saturation, IO wait, connection pool exhaustion |
| DNS failures | `dig`, `/etc/resolv.conf`, `getent hosts` | VPC DNS settings, private hosted zone not associated |
| TLS errors | `openssl s_client`, `date` | Expired cert, missing intermediate, clock skew |
| "Too many open files" | `ulimit -n`, `cat /proc/<pid>/limits`, `lsof -p <pid> \| wc -l` | Low limit, connection leak |
| High CPU, no traffic | `top`, `py-spy top --pid <pid>` | Busy loop, runaway retries |
| Cannot reach AWS APIs from private subnet | `curl -v https://sts.<region>.amazonaws.com`, route table | No NAT gateway or VPC endpoint |

**Communicate during incidents:** state what you know, what you are checking, and when you will update. Change one thing at a time and note it.

### 3.5 Performance and one-liners worth memorising

```bash
# top 10 IPs hitting nginx
awk '{print $1}' /var/log/nginx/access.log | sort | uniq -c | sort -rn | head

# requests per minute
awk '{print substr($4, 2, 17)}' /var/log/nginx/access.log | uniq -c | tail

# 5xx in the last 10,000 lines
tail -n 10000 /var/log/nginx/access.log | awk '$9 ~ /^5/' | wc -l

# biggest directories on the root filesystem only
sudo du -xh / --max-depth=2 2>/dev/null | sort -h | tail -15

# watch a command every 2 seconds
watch -n 2 'ss -tan state established | wc -l'

# CPU and memory of a process over time
pidstat -r -u -p $(pgrep -f uvicorn | head -1) 5

# test an endpoint 100 times and get latency stats
for i in $(seq 100); do curl -s -o /dev/null -w "%{time_total}\n" http://localhost:8000/healthz; done \
  | sort -n | awk '{a[NR]=$1} END {print "p50="a[int(NR*0.5)], "p95="a[int(NR*0.95)], "max="a[NR]}'
```

### 3.6 Linux in containers and on AWS — what is different

- Containers share the host kernel; PID 1 is your app. It must handle SIGTERM (use `exec` form `CMD [...]`, or `tini`).
- Minimal images may lack `curl`, `ps`, `ss`. Use `docker exec` with what exists, or a debug sidecar / `nsenter` from the host.
- `free` inside a container shows **host** memory; the real limit is in cgroups (`cat /sys/fs/cgroup/memory.max`).
- EC2 instance metadata (IMDSv2) for identity/role info:

```bash
TOKEN=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 60")
curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/iam/security-credentials/
aws sts get-caller-identity          # "who am I" for AWS — first command when permissions fail
```

---

## Real-world FDE scenario

**Customer:** An Indian insurance company runs a document-processing service (FastAPI + Tesseract OCR + Bedrock) on two EC2 instances behind an ALB. On Monday morning, claims agents report "upload hangs, then error 502".

**The FDE's investigation (shared screen via SSM Session Manager):**

1. `curl -w` from the FDE's laptop to the ALB: `connect=0.03 ttfb=60.1 code=502`. The ALB connects fine; the backend is too slow or dies → look at the instances.
2. `uptime` → load average 14 on a 4-vCPU machine. `vmstat 1` → high `wa` (IO wait) and `si/so` swapping.
3. `dmesg -T | grep -i oom` → the OOM killer had killed `uvicorn` workers 9 times since 9 a.m.
4. `df -h` → `/` at **100%**. `du -xh / --max-depth=2 | sort -h` → `/tmp/ocr` had 38 GB of page images never deleted. `lsof +L1` showed 6 GB more in deleted-but-open files.
5. `journalctl -u doc-api --since today -p err` → `OSError: [Errno 28] No space left on device` while writing temp images; failed requests left their files behind, and retries made it worse.
6. `systemctl cat doc-api` → no `LimitNOFILE`, no `Restart=`, running as root.

**Fixes:**

- Immediate: cleaned `/tmp/ocr` with `find /tmp/ocr -mmin +30 -delete`, restarted the service → recovered in 6 minutes. Clear update to the customer every 10 minutes.
- Short term: code fix using `tempfile.TemporaryDirectory()` (cleanup even on errors); a systemd timer to sweep old temp files; logrotate for app logs; moved temp storage to a separate EBS volume so it can never fill `/`.
- Hardening: systemd unit with `User=appuser`, `Restart=on-failure`, `LimitNOFILE=65536`, `PrivateTmp=true`; CloudWatch agent alarms on disk > 80% and memory > 85%.
- Architecture follow-up: proposed moving OCR to Amazon Textract and the service to ECS Fargate with autoscaling — accepted for next quarter.

The customer's ops lead later said the most valuable thing was **the method**: measured steps, not guesses.

---

## Common mistakes & how to avoid them

| Mistake | Effect | Fix |
|---------|--------|-----|
| `rm -rf $DIR/` with `DIR` unset | Deletes `/` contents | `set -u`, `${DIR:?}` guard, double-check paths |
| `chmod -R 777` to "fix" permissions | Security hole | Find the right owner/group; least privilege |
| Running apps as root | Full system compromise on a bug | Dedicated user; systemd `User=` |
| Unquoted variables in scripts | Breaks on spaces, globbing surprises | Quote everything; `shellcheck` |
| No `set -euo pipefail` | Scripts continue after failures | Strict mode at the top |
| `kill -9` first | No cleanup, corrupted state | SIGTERM first, wait, then SIGKILL |
| Reading `free` "free" column | Panic about "no free memory" | Look at "available"; Linux uses free RAM for cache |
| Forgetting inodes | "Disk full" with free space | `df -i`; clean many small files |
| Opening port 22 to `0.0.0.0/0` | Constant brute-force attempts | SSM Session Manager; or restrict to known IPs + bastion |
| `ping` fails → "server is down" | Wrong conclusion (ICMP often blocked) | Test the actual port with `nc` / `curl` |
| Logs without rotation | Disk fills up | logrotate / journald limits / ship to CloudWatch |
| `nohup` for production services | No restart, no logs management | systemd units or containers |

## Best practices / strategies

- Learn one pager (`less`), one editor (`vim` basics or `nano`), and `tmux` for long sessions.
- Debug layer by layer: DNS → TCP → TLS → HTTP → app → dependencies.
- Use `curl -w` timing and `ss -tulpn` before touching application code.
- Write scripts with strict mode, functions, `usage()`, logging to stderr, dry-run flags and `trap` cleanup.
- Keep scripts idempotent: running twice must be safe.
- Prefer SSM Session Manager over SSH on AWS; log sessions.
- Use `jq` instead of `grep` for JSON; build JSON with `jq -n --arg` to avoid quoting bugs.
- Run services under systemd or in containers with restart policies, resource limits and non-root users.
- Set alarms on disk, memory, and error rates — find problems before customers do.
- During incidents, write a timeline as you go; it becomes the postmortem.

---

## Hands-on labs

Use WSL2, an EC2 instance, or `docker run -it --rm ubuntu:24.04 bash` (then `apt update && apt install -y curl jq dnsutils iproute2 procps less`).

### Lab 1 (Easy) — Log slicing

Create `app.log` from Part 1.5 (repeat lines to get ~1,000 lines with different values, e.g. with a loop). Using only shell tools, print:
1. Count of each status code.
2. Average and max latency for `path=/v1/chat`.
3. The 5 slowest request IDs.

**Acceptance criteria:** single pipelines (no temporary files); results verified by hand on a 5-line sample.

<details><summary>Solution</summary>

```bash
grep -oE "status=[0-9]+" app.log | sort | uniq -c | sort -rn
grep "path=/v1/chat" app.log | awk '{split($6,a,"="); s+=a[2]; if(a[2]>m)m=a[2]; n++} END{printf "avg=%.1f max=%d\n", s/n, m}'
awk '{split($6,a,"="); print a[2], $3}' app.log | sort -rn | head -5
```
</details>

### Lab 2 (Medium) — jq report from JSON logs

Using `calls.jsonl` (Part 2.6, extend to ≥ 50 lines), produce with `jq`:
1. Error rate per tenant (`status >= 400`), as a percentage.
2. p95 latency per model (sort and index).
3. A CSV file of only 5xx errors with columns `ts,tenant,model,ms`.

**Acceptance criteria:** uses `-s`, `group_by`, `map`, `select`, `@csv`; output CSV opens correctly in a spreadsheet.

<details><summary>Solution</summary>

```bash
jq -s 'group_by(.tenant) | map({tenant: .[0].tenant,
        error_pct: ((map(select(.status >= 400)) | length) * 100 / length)})' calls.jsonl

jq -s 'group_by(.model) | map({model: .[0].model,
        p95: (map(.ms) | sort | .[((length * 0.95) | ceil) - 1])})' calls.jsonl

(echo "ts,tenant,model,ms"; jq -r 'select(.status >= 500) | [.ts, .tenant, .model, .ms] | @csv' calls.jsonl) > errors.csv
```
</details>

### Lab 3 (Medium) — Robust bash script

Write `healthcheck.sh` that reads a list of URLs from a file, checks each with `curl` (timeout 5 s), and prints a table `URL STATUS TIME_MS OK/FAIL`. Exit code 0 if all OK, 1 otherwise. Support `-f file`, `-t timeout`, and `-j` for JSON output (built with `jq`).

**Acceptance criteria:** strict mode; passes `shellcheck` with no warnings; handles a non-existent host and a URL returning 500 without crashing.

<details><summary>Solution hints</summary>

```bash
#!/usr/bin/env bash
set -Eeuo pipefail
file=urls.txt; timeout=5; json=false; fail=0
while getopts ":f:t:j" o; do case $o in f) file=$OPTARG;; t) timeout=$OPTARG;; j) json=true;; *) exit 2;; esac; done
results=()
while IFS= read -r url; do
  [[ -z "$url" ]] && continue
  out=$(curl -s -o /dev/null -m "$timeout" -w "%{http_code} %{time_total}" "$url") || true
  code=${out%% *}; ms=$(awk -v t="${out##* }" 'BEGIN{printf "%d", t*1000}')
  ok=OK; [[ $code =~ ^2 ]] || { ok=FAIL; fail=1; }
  results+=("$(jq -nc --arg u "$url" --arg c "$code" --argjson ms "$ms" --arg ok "$ok" '{url:$u,status:$c,ms:$ms,ok:$ok}')")
done < "$file"
if $json; then printf '%s\n' "${results[@]}" | jq -s .; else printf '%s\n' "${results[@]}" | jq -r '[.url,.status,.ms,.ok] | @tsv' | column -t; fi
exit "$fail"
```
Note: `curl -w` still prints `000 <time>` for connection failures, so `out` is always filled; the `|| true` only stops `set -e` from exiting on curl's non-zero exit code.
</details>

### Lab 4 (Hard) — Run a service with systemd

On an EC2 instance or WSL2 with systemd enabled: deploy the FastAPI app from Module 1.5 in `/opt/ticket-api` with a venv, create the `appuser` user, and write the systemd unit from Part 3.2.

**Acceptance criteria:** service starts on boot; `kill -9 <pid>` → systemd restarts it within 5 s (`journalctl` shows it); service runs as `appuser` (`ps -o user= -p <pid>`); `systemd-analyze security ticket-api` exposure score below 5.

<details><summary>Solution hints</summary>

`sudo useradd --system --create-home --shell /usr/sbin/nologin appuser`; `sudo chown -R appuser: /opt/ticket-api`; env file `chmod 600`. For WSL2, enable systemd in `/etc/wsl.conf` (`[boot]\nsystemd=true`) and restart WSL. Add more hardening (`ProtectKernelTunables=true`, `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX`, `CapabilityBoundingSet=`) to lower the score.
</details>

### Lab 5 (Hard) — Break-and-fix troubleshooting

With a partner (or a script), break a test server in one of these ways and diagnose it using only the checklist in Part 3.4 — write a short incident note for each:
1. Fill the disk: `fallocate -l <size> /var/tmp/big`.
2. Stop the service and start a different process on its port.
3. Add a wrong entry to `/etc/hosts` for the database host.
4. Start a memory hog: `python3 -c "a=[]; [a.append(' ' * 10**7) for _ in range(10**4)]"`.
5. Set `ulimit -n 64` for the service and run a load test.

**Acceptance criteria:** for each case: symptom, commands used, evidence (output snippet), root cause, fix, and prevention — in under 15 minutes each.

<details><summary>Solution hints</summary>

1. `df -h` → `du -xh` → find the file. 2. `ss -tulpn | grep :8000` shows the wrong process. 3. `getent hosts db` vs `dig db` disagree → `/etc/hosts`. 4. `free -h`, `top` (sort by M), `dmesg | grep -i oom`. 5. "Too many open files" in logs; `cat /proc/<pid>/limits`; fix with `LimitNOFILE` in the unit.
</details>

---

## Interview questions

1. **A service is running but you cannot reach it from another machine. How do you debug?**
<details><summary>Answer</summary>
Check locally first (`curl localhost:port`). Check the bind address and port with `ss -tulpn` (127.0.0.1 vs 0.0.0.0). Then the network path: security groups, NACLs, route tables, host firewall; test from the other machine with `nc -zv host port` and `curl -v`. Check DNS resolution if using a name.
</details>

2. **What do `chmod 640 file` and `chmod 750 dir` mean?**
<details><summary>Answer</summary>
640: owner read/write, group read, others nothing. 750 on a directory: owner full access, group can list and enter, others nothing.
</details>

3. **Disk is full but `du` doesn't show large files. Why?**
<details><summary>Answer</summary>
Deleted files still held open by a process (find with `lsof +L1`, fix by restarting the process), inode exhaustion (`df -i`), files hidden under a mount point, or space in another filesystem. Also check Docker data in `/var/lib/docker`.
</details>

4. **Explain SIGTERM vs SIGKILL.**
<details><summary>Answer</summary>
SIGTERM (15) asks the process to terminate and can be handled for graceful shutdown. SIGKILL (9) cannot be caught; the kernel stops the process immediately without cleanup. Orchestrators send SIGTERM, wait a grace period, then SIGKILL.
</details>

5. **What does `set -euo pipefail` do?**
<details><summary>Answer</summary>
`-e` exits on any command failure, `-u` errors on unset variables, `-o pipefail` makes a pipeline fail if any command in it fails (not only the last). Together they stop scripts from silently continuing after errors.
</details>

6. **How do you find which process is listening on port 8000?**
<details><summary>Answer</summary>
`ss -tulpn | grep :8000` (or `sudo lsof -i :8000`, or `netstat -tulpn`).
</details>

7. **How does load average relate to CPU count?**
<details><summary>Answer</summary>
Load average counts runnable plus uninterruptible (often IO-waiting) tasks. Compare it to the number of cores: consistently above the core count means work is queuing — CPU or IO saturation.
</details>

8. **Why prefer SSM Session Manager over SSH on AWS?**
<details><summary>Answer</summary>
No inbound ports or bastion hosts, no SSH key distribution, access controlled and audited via IAM and CloudTrail, sessions can be logged to S3/CloudWatch, and it supports port forwarding to private resources.
</details>

9. **A curl to an API hangs for 2 minutes then fails. What does that suggest?**
<details><summary>Answer</summary>
Packets are being silently dropped (timeout), not rejected — typically a security group, NACL, firewall, or missing route/NAT. "Connection refused" would mean the host answered but nothing listens on the port. Use `curl -w` timings, `nc -zv`, and check network configuration.
</details>

10. **How do you investigate a process that keeps getting killed?**
<details><summary>Answer</summary>
Check `dmesg -T`/`journalctl -k` for OOM killer messages, check the service status and exit codes (`systemctl status`), container memory limits (cgroups), and memory trends (`pidstat -r`, CloudWatch). Fix leaks or raise limits; add alarms.
</details>

---

## Self-check

1. Which directory holds system configuration files?
2. What does `2>&1` mean?
3. Which command shows listening ports with process names?
4. How do you follow the logs of a systemd service?
5. What does `jq -r '.model'` do differently from `jq '.model'`?

<details><summary>Answers</summary>

1. `/etc`. 2. Redirect stderr (2) to wherever stdout (1) currently goes. 3. `ss -tulpn`. 4. `journalctl -u <service> -f`. 5. `-r` prints raw strings without JSON quotes.
</details>

## Further reading

- GNU Bash Reference Manual — https://www.gnu.org/software/bash/manual/bash.html
- GNU Coreutils manual — https://www.gnu.org/software/coreutils/manual/coreutils.html
- Linux man pages — https://man7.org/linux/man-pages/
- systemd.service — https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
- journalctl — https://www.freedesktop.org/software/systemd/man/latest/journalctl.html
- jq Manual — https://jqlang.github.io/jq/manual/
- curl documentation — https://curl.se/docs/
- OpenSSH manual pages — https://www.openssh.com/manual.html
- ShellCheck — https://www.shellcheck.net/
- AWS Systems Manager Session Manager — https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager.html
- Amazon EC2 instance metadata (IMDSv2) — https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html
