# Module 2.4 — Compute with Amazon EC2

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 10 hours

## Why this matters for an FDE

Even in a "serverless GenAI" world, EC2 is everywhere in customer projects: self-hosted open-source models on GPU instances, vector databases, legacy apps you must integrate with, batch document processing, and the load balancers in front of everything. Customers will ask: "Which instance type for Llama inference?", "Why is our GPU quota zero?", "Can we use Spot to cut cost?", "How do engineers log in without SSH keys?". You need to answer with numbers and trade-offs, and build an auto-scaled, patched, secure fleet with code.

## Learning objectives

- [ ] Read instance type names and choose families (general, compute, memory, GPU, Graviton)
- [ ] Choose and find AMIs safely (SSM public parameters)
- [ ] Understand EBS volume types, snapshots and encryption
- [ ] Bootstrap instances with user data and IMDSv2
- [ ] Access instances with SSM Session Manager (no SSH, no bastion)
- [ ] Build launch templates, Auto Scaling groups and target tracking policies
- [ ] Choose ALB vs NLB vs GWLB and configure health checks
- [ ] Use Spot Instances safely (mixed instances, capacity-optimized, interruption handling)
- [ ] Select GPU/accelerator instances for ML training and inference, and manage quotas and capacity

---

## Part 1 — Basics

### 1.1 What is EC2?

**Amazon Elastic Compute Cloud** gives you virtual machines ("instances") in minutes. Analogy: renting a car. You choose the model (instance type), the starting setup (AMI), the boot (user data), and you pay per second while it runs (Linux billed per second, 60-second minimum).

Key building blocks:

```
 Launch template ─► AMI (OS image) + instance type + key/IAM role + SG + user data
         │
         ▼
 Instance (in a subnet, in one AZ)
   ├─ ENI (private IP, optional public IP)
   ├─ EBS root volume (+ data volumes)  — network disk, persists
   ├─ Instance store (on some types)    — local NVMe, LOST on stop
   └─ Instance profile (IAM role)       — credentials via IMDSv2
```

### 1.2 Reading instance type names

`m7g.2xlarge` →
- `m` = family (general purpose)
- `7` = generation
- `g` = attribute (Graviton ARM processor). Others: `i` Intel, `a` AMD, `d` local NVMe, `n` high network, `e` extra memory, `z` high frequency, `flex` (e.g. `m7i-flex`) cheaper for non-peak loads
- `2xlarge` = size (8 vCPU, 32 GiB for m7g)

| Family | Optimized for | Examples | FDE use |
|---|---|---|---|
| T (burstable) | Low average CPU with bursts | `t3`, `t4g` | Dev boxes, small tools (watch CPU credits!) |
| M (general) | Balanced | `m7i`, `m7g`, `m8g` | App servers, APIs |
| C (compute) | CPU heavy | `c7i`, `c7g`, `c8g` | Embedding with CPU, batch parsing |
| R/X (memory) | RAM heavy | `r7i`, `r8g`, `x2idn` | In-memory caches, large vector indexes |
| I/D (storage) | Local NVMe / HDD | `i4i`, `im4gn` | Self-managed DBs, search |
| G (graphics/inference GPU) | NVIDIA GPUs | `g5`, `g6`, `g6e` | LLM inference, fine-tuning small models |
| P (high-end GPU) | Training/large inference | `p4d`, `p5`, `p5e`, `p6` | Large training / big models |
| Inf / Trn | AWS chips | `inf2`, `trn1`, `trn2` | Low-cost inference/training with Neuron SDK |

**Graviton** (ARM, `g` suffix) usually gives ~20-40% better price-performance. Most Python, Java, Node and container workloads run fine — check native dependencies.

### 1.3 AMIs (Amazon Machine Images)

An AMI = template with root volume snapshot + metadata. Sources: AWS (Amazon Linux 2023, Ubuntu, Windows), Marketplace, community (be careful), or your own "golden AMI".

Never hard-code AMI IDs (they differ per Region and change with patches). Use **SSM public parameters**:

```bash
aws ssm get-parameters-by-path --path /aws/service/ami-amazon-linux-latest \
  --query "Parameters[].Name" --output text | tr '\t' '\n' | grep al2023

AMI=$(aws ssm get-parameter \
  --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 \
  --query Parameter.Value --output text)
echo $AMI
```

Deep Learning AMIs (DLAMI) for GPU work also publish SSM parameters (e.g. under `/aws/service/deeplearning/ami/...`) with NVIDIA drivers, CUDA and PyTorch preinstalled.

### 1.4 Purchase options

| Option | Discount vs On-Demand | Commitment | Use for |
|---|---|---|---|
| On-Demand | 0% | None | Spiky, short, unknown workloads |
| Savings Plans (Compute / EC2 Instance) | up to ~66% / ~72% | 1 or 3 years, USD/hour | Steady baseline (also covers Fargate/Lambda for Compute SP) |
| Reserved Instances | up to ~72% | 1 or 3 years | Legacy; Savings Plans preferred (RIs still used for RDS etc.) |
| Spot | up to ~90% | None, can be interrupted with 2-min warning | Batch, stateless, CI, fault-tolerant |
| On-Demand Capacity Reservation | 0% (pay always) | Per hour, cancel any time | Guarantee capacity in an AZ (DR, events) |
| Capacity Blocks for ML | Varies | Reserve GPUs for 1-182 days in advance | Training runs on P5/P4d/Trn |
| Dedicated Hosts | — | — | BYOL licensing, compliance |

### 1.5 Launching your first instance (with SSM, no SSH)

Free tier warning: `t3.micro`/`t4g.micro` (Region-dependent) may be free-tier eligible; anything else costs money. Stop or terminate after labs. A public IPv4 address costs ~USD 0.005/hour.

```bash
# 1. Role for SSM
cat > ec2-trust.json <<'EOF'
{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}
EOF
aws iam create-role --role-name lab-ec2-ssm --assume-role-policy-document file://ec2-trust.json
aws iam attach-role-policy --role-name lab-ec2-ssm --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
aws iam create-instance-profile --instance-profile-name lab-ec2-ssm
aws iam add-role-to-instance-profile --instance-profile-name lab-ec2-ssm --role-name lab-ec2-ssm
sleep 10   # IAM propagation

# 2. Launch (default VPC, IMDSv2 required, encrypted gp3 root)
aws ec2 run-instances --image-id $AMI --instance-type t3.micro \
  --iam-instance-profile Name=lab-ec2-ssm \
  --metadata-options HttpTokens=required,HttpEndpoint=enabled,HttpPutResponseHopLimit=2 \
  --block-device-mappings '[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":10,"VolumeType":"gp3","Encrypted":true}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=lab-web}]' \
  --query "Instances[0].InstanceId" --output text
```

### 1.6 User data — bootstrap at first boot

User data runs as root on **first boot** (via cloud-init). Logs: `/var/log/cloud-init-output.log`.

```bash
#!/bin/bash
set -euo pipefail
dnf update -y
dnf install -y nginx
TOKEN=$(curl -sX PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 300")
IID=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id)
AZ=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/placement/availability-zone)
echo "<h1>Hello from $IID in $AZ</h1>" > /usr/share/nginx/html/index.html
systemctl enable --now nginx
```

Pass it with `--user-data file://userdata.sh`. User data is limited to 16 KB and is **not secret** (anyone with `ec2:DescribeInstanceAttribute` can read it) — never put passwords in it; fetch secrets from Secrets Manager at boot.

### 1.7 IMDSv2

The Instance Metadata Service (`169.254.169.254`) provides instance info and **temporary role credentials**. IMDSv1 was abused through SSRF attacks (e.g. the Capital One breach in 2019). IMDSv2 requires a session token via PUT, which blocks most SSRF. **Always require IMDSv2** (`HttpTokens=required`). Use hop limit 2 when containers on the instance need IMDS. Newer AMIs like AL2023 default to IMDSv2, and you can set an account-level default.

```bash
aws ec2 modify-instance-metadata-defaults --http-tokens required --http-put-response-hop-limit 2
```

---

## Part 2 — Intermediate

### 2.1 EBS (Elastic Block Store)

A network-attached disk in **one AZ**. Survives stop/start. Can be snapshotted to S3 (managed by AWS) and restored in any AZ/Region.

| Type | Kind | Performance | Use |
|---|---|---|---|
| `gp3` | SSD | 3,000 IOPS + 125 MB/s baseline included, provision up to 16,000 IOPS / 1,000 MB/s (higher limits announced late 2025) | **Default for almost everything** |
| `gp2` | SSD | IOPS scale with size (3/GB), burst | Legacy — migrate to gp3 (~20% cheaper) |
| `io2 Block Express` | SSD | Up to 256,000 IOPS, 99.999% durability | Big databases (Oracle, SAP HANA) |
| `st1` | HDD | Throughput optimized | Big sequential data, logs |
| `sc1` | HDD | Cheapest | Cold data |

Instance store (NVMe on `d`/`i` types and many GPU types): very fast, free with the instance, **data lost on stop/terminate/hardware failure**. Good for caches, scratch space, model weight caches.

```bash
# Modify gp2 → gp3 online, no downtime
aws ec2 modify-volume --volume-id vol-0123 --volume-type gp3 --iops 3000 --throughput 125

# Snapshot + copy to DR Region (encrypted)
SNAP=$(aws ec2 create-snapshot --volume-id vol-0123 --description "nightly" --query SnapshotId --output text)
aws ec2 wait snapshot-completed --snapshot-ids $SNAP
aws ec2 copy-snapshot --source-region ap-south-1 --source-snapshot-id $SNAP --region ap-south-2 --encrypted
```

Turn on **EBS encryption by default** per Region:
```bash
aws ec2 enable-ebs-encryption-by-default --region ap-south-1
```

Automate snapshots with **Amazon Data Lifecycle Manager** or **AWS Backup**.

### 2.2 SSM Session Manager — replace SSH and bastions

Benefits: no inbound port 22, no SSH keys to manage, IAM-controlled, every session logged to S3/CloudWatch, works in private subnets (via NAT or SSM endpoints).

Requirements: SSM Agent (preinstalled on Amazon Linux, Ubuntu, Windows AMIs), instance role with `AmazonSSMManagedInstanceCore`, network path to SSM (NAT or `ssm`, `ssmmessages`, `ec2messages` endpoints).

```bash
# Install the Session Manager plugin for the CLI first
aws ssm describe-instance-information --query "InstanceInformationList[].{Id:InstanceId,Ping:PingStatus}"
aws ssm start-session --target i-0123456789abcdef0

# Port forwarding: reach a private RDS from your laptop through an instance
aws ssm start-session --target i-0123456789abcdef0 \
  --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters '{"host":["mydb.abc.ap-south-1.rds.amazonaws.com"],"portNumber":["5432"],"localPortNumber":["15432"]}'

# Run a command on a fleet by tag
aws ssm send-command --document-name AWS-RunShellScript \
  --targets Key=tag:Role,Values=web --parameters 'commands=["uptime","df -h"]'
```

Other Systems Manager features: **Patch Manager** (patch baselines + maintenance windows), **Parameter Store** (config), **Inventory**, **Automation** runbooks, **Fleet Manager**.

### 2.3 Load balancers

| | ALB (Application) | NLB (Network) | GWLB (Gateway) |
|---|---|---|---|
| OSI layer | 7 (HTTP/HTTPS, gRPC, WebSocket) | 4 (TCP/UDP/TLS) | 3 (IP packets, GENEVE) |
| Routing | Path, host, header, query, method | Port | To appliance fleet |
| Static IP | No (use Global Accelerator) | **Yes** (one EIP per AZ) | — |
| Performance | Very high | Millions of req/s, ultra-low latency | — |
| Security groups | Yes | Yes (since 2023) | — |
| Auth | OIDC/Cognito built in | No | — |
| PrivateLink service | No | **Yes** | Yes |
| Typical use | Web apps, APIs, microservices, streaming LLM responses | Non-HTTP, static IPs for customer firewalls, PrivateLink | Firewalls, IDS/IPS |

Core concepts: **listener** (port + protocol + rules) → **target group** (instances, IPs, Lambda) → **health check**.

Health check tips:
- Use a dedicated `/health` path that checks the app (and optionally dependencies — but carefully, so one DB blip does not mark all targets unhealthy).
- For LLM apps with long requests: increase ALB **idle timeout** (default 60 s, up to 4000 s) for streaming responses; set target group **deregistration delay** to let in-flight requests finish.

### 2.4 Launch templates and Auto Scaling groups

```
           Route 53 → ALB (3 AZs)
                       │
           Target group (health checks)
                       │
   ┌──────── Auto Scaling group (min 2, desired 3, max 10) ───────┐
   │   AZ a: i-1          AZ b: i-2           AZ c: i-3           │
   │   Launch template v5: AMI, type, SG, role, user data         │
   └──────────────────────────────────────────────────────────────┘
        ▲ Target tracking: keep avg CPU at 50% / ALB req per target 1000
```

```bash
cat > lt.json <<EOF
{
  "ImageId": "$AMI",
  "InstanceType": "t3.micro",
  "IamInstanceProfile": {"Name": "lab-ec2-ssm"},
  "SecurityGroupIds": ["sg-0app"],
  "MetadataOptions": {"HttpTokens": "required", "HttpPutResponseHopLimit": 2},
  "UserData": "$(base64 -w0 userdata.sh)",
  "TagSpecifications": [{"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": "web-asg"}]}]
}
EOF
aws ec2 create-launch-template --launch-template-name web-lt --launch-template-data file://lt.json

aws autoscaling create-auto-scaling-group --auto-scaling-group-name web-asg \
  --launch-template LaunchTemplateName=web-lt,Version='$Latest' \
  --min-size 2 --max-size 6 --desired-capacity 2 \
  --vpc-zone-identifier "subnet-a,subnet-b,subnet-c" \
  --target-group-arns arn:aws:elasticloadbalancing:ap-south-1:111122223333:targetgroup/web-tg/abc \
  --health-check-type ELB --health-check-grace-period 120

aws autoscaling put-scaling-policy --auto-scaling-group-name web-asg \
  --policy-name cpu50 --policy-type TargetTrackingScaling \
  --target-tracking-configuration '{"PredefinedMetricSpecification":{"PredefinedMetricType":"ASGAverageCPUUtilization"},"TargetValue":50.0}'
```

Scaling policy types:

| Policy | When |
|---|---|
| Target tracking | Default choice (CPU, request count per target, custom metric like queue depth per instance) |
| Step scaling | Different actions at different alarm thresholds |
| Scheduled | Known patterns (business hours, month-end) |
| Predictive | ML forecast for cyclical traffic; pre-launches capacity |

Other key features: **instance refresh** (rolling AMI updates), **warm pools** (pre-initialized instances for slow-starting apps such as model loading), **lifecycle hooks** (run scripts on launch/terminate, e.g. drain jobs), `health-check-type ELB` (replace instances failing LB checks).

### 2.5 Spot Instances

Spot = spare capacity at up to 90% off; AWS can reclaim with a **2-minute warning** (plus an earlier "rebalance recommendation" signal).

Rules for using Spot well:
1. Workload must be **stateless or checkpointed**.
2. **Diversify**: many instance types and all AZs (`attribute-based instance type selection` helps).
3. Use the **`price-capacity-optimized`** allocation strategy.
4. Handle interruption: poll IMDS `spot/instance-action` or EventBridge "EC2 Spot Instance Interruption Warning".
5. Mix with On-Demand base capacity for production.

```json
{
  "AutoScalingGroupName": "batch-asg",
  "MinSize": 0, "MaxSize": 50, "DesiredCapacity": 10,
  "VPCZoneIdentifier": "subnet-a,subnet-b,subnet-c",
  "CapacityRebalance": true,
  "MixedInstancesPolicy": {
    "LaunchTemplate": {
      "LaunchTemplateSpecification": {"LaunchTemplateName": "batch-lt", "Version": "$Latest"},
      "Overrides": [
        {"InstanceRequirements": {"VCpuCount": {"Min": 4, "Max": 16}, "MemoryMiB": {"Min": 16384}, "CpuManufacturers": ["intel", "amd"]}}
      ]
    },
    "InstancesDistribution": {
      "OnDemandBaseCapacity": 2,
      "OnDemandPercentageAboveBaseCapacity": 20,
      "SpotAllocationStrategy": "price-capacity-optimized"
    }
  }
}
```
```bash
aws autoscaling create-auto-scaling-group --cli-input-json file://batch-asg.json
```

Interruption handler in Python (runs on the instance):
```python
import time, requests

IMDS = "http://169.254.169.254/latest"

def token() -> str:
    return requests.put(f"{IMDS}/api/token",
                        headers={"X-aws-ec2-metadata-token-ttl-seconds": "300"}, timeout=2).text

while True:
    r = requests.get(f"{IMDS}/meta-data/spot/instance-action",
                     headers={"X-aws-ec2-metadata-token": token()}, timeout=2)
    if r.status_code == 200:
        print("Interruption notice:", r.json())   # {"action": "terminate", "time": "..."}
        # checkpoint work to S3, stop pulling from queue, deregister...
        break
    time.sleep(5)
```

---

## Part 3 — Advanced / Production

### 3.1 GPU and accelerator instances for ML

| Instance | Accelerator | GPU memory | Good for |
|---|---|---|---|
| `g4dn` | NVIDIA T4 | 16 GB | Cheap small-model inference, embeddings |
| `g5` | NVIDIA A10G | 24 GB per GPU (1-8 GPUs) | 7B-13B LLM inference, small fine-tunes |
| `g6` | NVIDIA L4 | 24 GB per GPU | Cost-efficient inference |
| `g6e` | NVIDIA L40S | 48 GB per GPU | 13B-70B inference (quantized), fine-tuning |
| `p4d`/`p4de` | 8 × A100 | 40/80 GB each | Training, large inference |
| `p5`/`p5e`/`p5en` | 8 × H100/H200 | 80/141 GB each | Large-scale training, big models |
| `p6-b200` | 8 × B200 | 180 GB+ each | Frontier training/inference |
| `inf2` | AWS Inferentia2 | 32 GB per chip | Low-cost inference (Neuron SDK) |
| `trn1`/`trn2` | AWS Trainium | — | Cost-efficient training (Neuron SDK) |

**Rough sizing rule for LLM inference memory**: weights ≈ parameters × bytes per parameter. A 7B model in FP16 ≈ 14 GB; 70B FP16 ≈ 140 GB (needs multi-GPU, e.g. `g6e.12xlarge` 4×48 GB or `p4de`/`p5`), or ~40 GB with 4-bit quantization. Add 20-50% for KV cache depending on context length and batch size.

FDE decision: **first ask whether Amazon Bedrock (managed, serverless) or SageMaker AI endpoints solve the problem.** Self-managing GPUs on EC2 makes sense when you need a specific open model/runtime (vLLM, TGI, TensorRT-LLM), full control, or steady high utilization where it is cheaper.

Practical GPU tips:
- **Quotas**: GPU quotas are per family group, in vCPUs (e.g. "Running On-Demand G and VT instances"). New accounts often have **0**. Request early.
- **Capacity**: GPUs can be scarce in an AZ → `InsufficientInstanceCapacity`. Use multiple AZs, Capacity Reservations, or **Capacity Blocks for ML** for planned training.
- Use the **Deep Learning AMI** or Deep Learning Containers to avoid driver issues.
- Store model weights in S3; cache on instance store NVMe; use **EFA** + placement groups (`cluster`) for multi-node training.
- Monitor GPU utilization with the CloudWatch agent's NVIDIA metrics (`nvidia_smi`).

```bash
# Check the GPU quota (L-DB2E81BA = Running On-Demand G and VT instances)
aws service-quotas get-service-quota --service-code ec2 --quota-code L-DB2E81BA \
  --query "Quota.{Name:QuotaName,Value:Value}"

# Which AZs offer g6e.xlarge?
aws ec2 describe-instance-type-offerings --location-type availability-zone \
  --filters Name=instance-type,Values=g6e.xlarge --region us-east-1 \
  --query "InstanceTypeOfferings[].Location"
```

Quick self-hosted LLM on a GPU instance (vLLM, OpenAI-compatible API):
```bash
# On a g6e.xlarge with the Deep Learning AMI (GPU, PyTorch)
pip install vllm
python -m vllm.entrypoints.openai.api_server \
  --model mistralai/Mistral-7B-Instruct-v0.3 --max-model-len 8192 --port 8000
# Expose only via an internal ALB/NLB + SG; never 0.0.0.0/0
```

### 3.2 Placement groups

| Strategy | What | Use |
|---|---|---|
| Cluster | Same rack/close; lowest latency, high bandwidth | HPC, distributed training with EFA |
| Spread | Each instance on distinct hardware (max 7 per AZ) | Small critical sets (e.g. 3 ZooKeeper nodes) |
| Partition | Groups of instances on separate racks | Kafka, Cassandra, HDFS |

### 3.3 Golden AMIs and immutable infrastructure

Instead of patching running servers, bake a new AMI with **EC2 Image Builder** (pipeline: base AMI → install/harden components → test → distribute to Regions/accounts), then roll it out with ASG **instance refresh**:

```bash
aws autoscaling start-instance-refresh --auto-scaling-group-name web-asg \
  --preferences '{"MinHealthyPercentage":90,"InstanceWarmup":120,"AutoRollback":true}'
```

### 3.4 Full web tier in CDK (ALB + ASG)

```python
from aws_cdk import Stack, Duration, aws_ec2 as ec2, aws_autoscaling as asg, aws_elasticloadbalancingv2 as elbv2, aws_iam as iam
from constructs import Construct

USER_DATA = """#!/bin/bash
dnf install -y nginx
echo "ok" > /usr/share/nginx/html/health
systemctl enable --now nginx
"""

class WebStack(Stack):
    def __init__(self, scope: Construct, cid: str, vpc: ec2.IVpc, **kw):
        super().__init__(scope, cid, **kw)
        role = iam.Role(self, "Role", assumed_by=iam.ServicePrincipal("ec2.amazonaws.com"),
                        managed_policies=[iam.ManagedPolicy.from_aws_managed_policy_name("AmazonSSMManagedInstanceCore")])
        ud = ec2.UserData.for_linux()
        ud.add_commands(*USER_DATA.splitlines()[1:])

        lt = ec2.LaunchTemplate(self, "Lt",
            instance_type=ec2.InstanceType("t4g.small"),
            machine_image=ec2.MachineImage.latest_amazon_linux2023(cpu_type=ec2.AmazonLinuxCpuType.ARM_64),
            role=role, user_data=ud, require_imdsv2=True,
            block_devices=[ec2.BlockDevice(device_name="/dev/xvda",
                volume=ec2.BlockDeviceVolume.ebs(10, volume_type=ec2.EbsDeviceVolumeType.GP3, encrypted=True))])

        group = asg.AutoScalingGroup(self, "Asg", vpc=vpc, launch_template=lt,
            min_capacity=2, max_capacity=6,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
            health_checks=asg.HealthChecks.with_additional_checks(
                additional_types=[asg.AdditionalHealthCheckType.ELB], grace_period=Duration.minutes(2)))
        group.scale_on_cpu_utilization("Cpu50", target_utilization_percent=50)

        alb = elbv2.ApplicationLoadBalancer(self, "Alb", vpc=vpc, internet_facing=True)
        listener = alb.add_listener("Http", port=80)   # use 443 + ACM certificate in production
        listener.add_targets("Web", port=80, targets=[group],
            health_check=elbv2.HealthCheck(path="/health", healthy_threshold_count=2, interval=Duration.seconds(15)),
            deregistration_delay=Duration.seconds(30))
        group.scale_on_request_count("Req", target_requests_per_minute=1000)
```

### 3.5 Monitoring and operations

- **CloudWatch default metrics**: CPU, network, disk I/O for EBS, status checks. **Memory and disk usage need the CloudWatch agent.**
- **Status checks**: system (AWS hardware) and instance (your OS). Create an alarm with `recover` action for system check failures on single instances.
- **Compute Optimizer**: rightsizing recommendations (free basic level) — common savings of 20-30%.
- **AWS Backup** for EBS/AMI backups with retention policies.

### 3.6 Cost optimization checklist

1. Rightsize (Compute Optimizer), move to latest generation and Graviton.
2. gp2 → gp3.
3. Schedule dev instances off at night (Instance Scheduler on AWS or simple EventBridge Scheduler + `StopInstances`).
4. Spot for batch/CI/stateless.
5. Savings Plans for steady baseline after 1-2 months of data.
6. Delete unattached EBS volumes and old snapshots; release unused Elastic IPs.
7. GPU: turn off idle GPU instances — a `p5.48xlarge` costs tens of USD **per hour**.

---

## Real-world FDE scenario

**Customer:** An Indian e-commerce retailer wants to run an open-weights LLM fine-tuned on product data for catalog description generation — about 2 million descriptions per night, plus a small real-time API for sellers.

**Options considered:**

| Option | Pros | Cons |
|---|---|---|
| Bedrock (base model + prompt) | No infra, fast to start | Their fine-tuned open model was not importable at the time in their Region; per-token cost at 2M/night high |
| SageMaker AI endpoints | Managed hosting, autoscaling | Higher per-hour price than raw EC2 for a 24×7 fleet |
| EC2 GPU + vLLM | Full control, cheapest at high utilization | They operate it |

**Decision:** Batch on EC2 Spot `g6e.xlarge`/`g6e.2xlarge`/`g5.2xlarge` (diversified) in an ASG with `price-capacity-optimized`, pulling jobs from SQS, checkpointing progress to S3 every 100 items. Real-time API on 2 On-Demand `g6.xlarge` behind an internal ALB with target tracking on a custom metric (queue latency).

**Trade-offs and lessons:**
- GPU quota was 0 → requested on day 2; approved on day 6. Lesson: quota request is task #1.
- Spot interruptions ~5%/night; SQS visibility timeout + checkpoints meant no lost work.
- Model loading took 4 minutes → **warm pool** for the real-time ASG to scale faster.
- AMI with model weights baked in vs download from S3 at boot: they chose S3 download to the instance-store NVMe (faster to update models, AMI stays small).
- Result: nightly batch cost ~70% lower than the On-Demand estimate.

## Common mistakes & how to avoid them

| Mistake | Impact | How to avoid |
|---|---|---|
| Opening port 22 to `0.0.0.0/0` | Constant attacks, key sprawl | SSM Session Manager |
| IMDSv1 allowed | SSRF → credential theft | `HttpTokens=required`, account default |
| Hard-coded AMI IDs | Breaks in other Regions, unpatched | SSM public parameters, Image Builder |
| Secrets in user data | Readable by anyone with describe permissions | Secrets Manager / Parameter Store at boot |
| Storing important data on instance store | Lost on stop | EBS or S3 |
| Single instance in one AZ for prod | Outage on AZ/instance failure | ASG across ≥2 AZs behind LB |
| T-instance credit exhaustion | Sudden slowness | Monitor `CPUCreditBalance`; use M/C for steady load |
| Spot with one instance type | Frequent interruptions/no capacity | Diversify types + AZs, capacity-optimized |
| Forgetting GPU instances running | Hundreds of USD per day | Budgets, auto-stop scripts, tags |
| ALB idle timeout 60 s for LLM streaming | Responses cut | Increase idle timeout; stream tokens |

## Best practices / strategies

- **Immutable infra**: golden AMIs + launch templates + instance refresh; no manual SSH changes.
- **Security baseline**: IMDSv2, encrypted EBS by default, SSM-only access, least-privilege instance roles, Inspector for vulnerability scanning.
- **Reliability**: ASG `min ≥ 2` across AZs; ELB health checks; lifecycle hooks for draining; test AZ failure.
- **Cost**: Graviton, gp3, Spot for flexible work, Savings Plans for baseline, Compute Optimizer monthly, schedule non-prod.
- **GPU**: prefer managed (Bedrock/SageMaker) unless there is a clear reason; reserve capacity for training; measure tokens/sec per USD.
- **Observability**: CloudWatch agent for memory/disk/GPU; logs to CloudWatch; alarms on status checks.

## Hands-on labs

### Lab 1 (Easy) — Launch, connect via SSM, terminate

**Tasks**: Launch a `t3.micro` (or `t4g.micro`) Amazon Linux 2023 instance with IMDSv2 required and SSM role (section 1.5). Connect via Session Manager. Read the instance ID from IMDSv2.

**Acceptance criteria**: Session opens; `curl` with token prints instance ID; IMDSv1 call (`curl http://169.254.169.254/latest/meta-data/`) returns 401.

**Cleanup**: Terminate instance; delete role/instance profile.

<details><summary>Solution</summary>

Commands in section 1.5, then:
```bash
aws ssm start-session --target i-xxx
TOKEN=$(curl -sX PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 60")
curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id
curl -s -o /dev/null -w "%{http_code}\n" http://169.254.169.254/latest/meta-data/   # 401
exit
aws ec2 terminate-instances --instance-ids i-xxx
aws iam remove-role-from-instance-profile --instance-profile-name lab-ec2-ssm --role-name lab-ec2-ssm
aws iam delete-instance-profile --instance-profile-name lab-ec2-ssm
aws iam detach-role-policy --role-name lab-ec2-ssm --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
aws iam delete-role --role-name lab-ec2-ssm
```
</details>

### Lab 2 (Medium) — User data web server + EBS snapshot

**Tasks**: Launch with the nginx user data (section 1.6) in a public subnet with an SG allowing port 80 from your IP only. Create a snapshot of the root volume. Convert an extra 5 GB gp2 volume to gp3.

**Acceptance criteria**: Browser shows "Hello from i-... in ap-south-1x"; snapshot `completed`; volume type `gp3`.

**Cleanup**: Terminate, delete extra volume and snapshot, delete SG.

<details><summary>Solution</summary>

```bash
MYIP=$(curl -s https://checkip.amazonaws.com)
SG=$(aws ec2 create-security-group --group-name lab-web --description web --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id $SG --protocol tcp --port 80 --cidr $MYIP/32
IID=$(aws ec2 run-instances --image-id $AMI --instance-type t3.micro --security-group-ids $SG \
  --user-data file://userdata.sh --iam-instance-profile Name=lab-ec2-ssm \
  --metadata-options HttpTokens=required --query "Instances[0].InstanceId" --output text)
aws ec2 wait instance-running --instance-ids $IID
aws ec2 describe-instances --instance-ids $IID --query "Reservations[0].Instances[0].PublicIpAddress"
VOL=$(aws ec2 describe-instances --instance-ids $IID --query "Reservations[0].Instances[0].BlockDeviceMappings[0].Ebs.VolumeId" --output text)
aws ec2 create-snapshot --volume-id $VOL
AZ=$(aws ec2 describe-instances --instance-ids $IID --query "Reservations[0].Instances[0].Placement.AvailabilityZone" --output text)
V2=$(aws ec2 create-volume --size 5 --volume-type gp2 --availability-zone $AZ --query VolumeId --output text)
aws ec2 modify-volume --volume-id $V2 --volume-type gp3
```
</details>

### Lab 3 (Medium) — ALB + ASG with CDK, scale test

**Tasks**: Deploy the `WebStack` from section 3.4 (with a VPC from Module 2.3; `nat_gateways=1`). Generate load and watch scaling.

**Acceptance criteria**: ALB DNS returns nginx page; after load, desired capacity increases; terminating one instance manually → ASG replaces it.

**Cleanup**: `cdk destroy` (removes NAT Gateway too — verify in console).

<details><summary>Solution</summary>

```bash
cdk deploy
ALB=<AlbDnsName from outputs>
# Load: hey/ab from your laptop or CloudShell
for i in $(seq 1 20000); do curl -s -o /dev/null http://$ALB/ & done; wait
aws autoscaling describe-auto-scaling-groups --query "AutoScalingGroups[].{Desired:DesiredCapacity,Instances:length(Instances)}"
aws ec2 terminate-instances --instance-ids <one-id>
aws autoscaling describe-scaling-activities --auto-scaling-group-name <asg-name> --max-items 5
cdk destroy
```
Add `CfnOutput(self, "AlbDnsName", value=alb.load_balancer_dns_name)` to the stack.
</details>

### Lab 4 (Hard) — Spot batch workers with interruption handling

**Tasks**: Create an SQS queue and an ASG (`MinSize 0`, mixed instances, 100% Spot, `price-capacity-optimized`, `CapacityRebalance`). Worker user data runs a Python loop: receive message → "process" (sleep 20 s) → write result to S3 → delete message; on spot interruption notice, stop receiving and exit. Send 200 messages.

**Acceptance criteria**: 200 result objects in S3; no message processed twice (use message ID as key, idempotent); you can explain what happens on interruption (unacked message reappears after visibility timeout).

**Cleanup**: Set ASG desired 0, delete ASG, launch template, queue, bucket.

<details><summary>Solution</summary>

Worker:
```python
import boto3, time, threading, requests, os
sqs = boto3.client("sqs"); s3 = boto3.client("s3")
Q, B = os.environ["QUEUE_URL"], os.environ["BUCKET"]
stop = threading.Event()

def watch():
    while not stop.is_set():
        t = requests.put("http://169.254.169.254/latest/api/token",
                         headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"}, timeout=2).text
        r = requests.get("http://169.254.169.254/latest/meta-data/spot/instance-action",
                         headers={"X-aws-ec2-metadata-token": t}, timeout=2)
        if r.status_code == 200:
            stop.set()
        time.sleep(5)

threading.Thread(target=watch, daemon=True).start()
while not stop.is_set():
    msgs = sqs.receive_message(QueueUrl=Q, MaxNumberOfMessages=1, WaitTimeSeconds=20,
                               VisibilityTimeout=120).get("Messages", [])
    for m in msgs:
        time.sleep(20)
        s3.put_object(Bucket=B, Key=f"results/{m['MessageId']}.txt", Body=m["Body"].encode())
        sqs.delete_message(QueueUrl=Q, ReceiptHandle=m["ReceiptHandle"])
```
Use the mixed-instances JSON from section 2.5 with `OnDemandBaseCapacity 0` and `OnDemandPercentageAboveBaseCapacity 0`. Instance role needs SQS receive/delete on the queue and `s3:PutObject` on `results/*`. Send messages:
```bash
for i in $(seq 1 200); do aws sqs send-message --queue-url $Q --message-body "item-$i" >/dev/null; done
```
</details>

## Interview questions

<details><summary>1. How do you choose an EC2 instance type for a new workload?</summary>

Profile the workload (CPU, memory, network, storage, GPU). Start with the latest-generation general purpose (M, Graviton if compatible), load test, then move to C/R/G families based on bottleneck. Check Compute Optimizer after running. Consider pricing model (Spot/Savings Plans) and availability in the Region/AZs.
</details>

<details><summary>2. EBS vs instance store?</summary>

EBS: network block storage in one AZ, persists across stop/start, snapshots, encryption, resizable. Instance store: physically attached NVMe, very fast, free with instance, data lost on stop/terminate/failure — use for caches, scratch, replicated data.
</details>

<details><summary>3. Why IMDSv2?</summary>

IMDSv2 requires a PUT to get a session token and has a hop limit, blocking most SSRF and open-proxy attacks that could steal the instance role's temporary credentials through IMDSv1 GET requests.
</details>

<details><summary>4. ALB vs NLB?</summary>

ALB: Layer 7 HTTP(S)/gRPC with content-based routing, OIDC auth, WAF integration. NLB: Layer 4 TCP/UDP/TLS, static IPs, extreme performance, preserves source IP, required for PrivateLink endpoint services. Use ALB for web/APIs, NLB for non-HTTP, static IP needs, or PrivateLink.
</details>

<details><summary>5. How do you use Spot safely for production?</summary>

Only for stateless/fault-tolerant parts; diversify instance types and AZs; `price-capacity-optimized`; Capacity Rebalance; handle 2-minute notices (drain, checkpoint); keep On-Demand base capacity; use queues for work with visibility timeouts and idempotent processing.
</details>

<details><summary>6. A customer wants to self-host a 70B model. What do you consider?</summary>

First: could Bedrock (including Custom Model Import) or SageMaker AI meet needs? If self-hosting: memory (~140 GB FP16, so multi-GPU like `p4de`/`p5`/`g6e.12xlarge`+ or quantize), throughput/latency targets, serving stack (vLLM/TGI/TensorRT-LLM), GPU quotas and capacity (Capacity Reservations/Blocks), cost per million tokens vs Bedrock, autoscaling (slow model load → warm pools), security (private subnets, no public endpoint), and model licence.
</details>

<details><summary>7. How do you patch a fleet of 200 instances?</summary>

Preferred: immutable — new golden AMI via EC2 Image Builder, roll out with ASG instance refresh (min healthy %, auto-rollback). For long-lived instances: SSM Patch Manager with patch baselines, maintenance windows, rate controls and compliance reporting.
</details>

<details><summary>8. Explain Auto Scaling target tracking vs predictive scaling.</summary>

Target tracking keeps a metric at a target (like a thermostat), adding/removing capacity reactively. Predictive scaling forecasts load from history (daily/weekly patterns) and launches capacity ahead of time; often combined with target tracking.
</details>

## Self-check

1. What does the `g` in `c7g` mean?
2. How long is the Spot interruption warning?
3. Which managed policy lets SSM manage an instance?
4. What happens to instance store data when you stop an instance?
5. Which EBS type should be your default?

<details><summary>Answers</summary>

1. Graviton (AWS ARM processor).
2. 2 minutes.
3. `AmazonSSMManagedInstanceCore`.
4. It is lost.
5. gp3.
</details>

## Further reading

- Amazon EC2 User Guide — https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/concepts.html
- Instance types — https://aws.amazon.com/ec2/instance-types/
- Accelerated computing instances — https://docs.aws.amazon.com/ec2/latest/instancetypes/ac.html
- Use IMDSv2 — https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html
- Amazon EBS volume types — https://docs.aws.amazon.com/ebs/latest/userguide/ebs-volume-types.html
- AWS Systems Manager Session Manager — https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager.html
- EC2 Auto Scaling User Guide — https://docs.aws.amazon.com/autoscaling/ec2/userguide/what-is-amazon-ec2-auto-scaling.html
- Elastic Load Balancing — https://docs.aws.amazon.com/elasticloadbalancing/latest/userguide/what-is-load-balancing.html
- Spot Instance best practices — https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-best-practices.html
- Capacity Blocks for ML — https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-capacity-blocks.html
- AWS Deep Learning AMIs — https://docs.aws.amazon.com/dlami/latest/devguide/what-is-dlami.html
- EC2 Image Builder — https://docs.aws.amazon.com/imagebuilder/latest/userguide/what-is-image-builder.html
- Amazon EC2 pricing — https://aws.amazon.com/ec2/pricing/
