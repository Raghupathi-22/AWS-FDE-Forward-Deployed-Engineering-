# Module 2.3 — VPC Networking

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 12 hours

## Why this matters for an FDE

Enterprise customers almost never let a GenAI app talk to the public internet freely. Banks, hospitals and telecoms want private subnets, VPC endpoints for Bedrock and S3, no public IPs, and a private connection back to their data center where the real data lives. When a Lambda "just hangs" for 15 minutes, or SageMaker cannot download a model, the cause is usually networking: a missing route, a NAT Gateway, a security group, or DNS. An FDE must design a VPC in a whiteboard session and debug connectivity in production.

## Learning objectives

- [ ] Explain CIDR notation and plan non-overlapping IP ranges
- [ ] Build public and private subnets across AZs with route tables, IGW and NAT Gateway
- [ ] Compare security groups and network ACLs and use each correctly
- [ ] Use gateway endpoints, interface endpoints and PrivateLink to keep traffic private
- [ ] Choose between VPC peering, Transit Gateway and PrivateLink for multi-VPC designs
- [ ] Use Route 53 public/private hosted zones and the Route 53 Resolver for hybrid DNS
- [ ] Design a standard 3-tier VPC in CDK
- [ ] Connect AWS to on-prem with Site-to-Site VPN and Direct Connect
- [ ] Debug connectivity with Reachability Analyzer and VPC Flow Logs

---

## Part 1 — Basics

### 1.1 What is a VPC?

A **Virtual Private Cloud** is your own private, isolated network inside an AWS Region. Analogy: AWS is a big city; a VPC is your gated housing society. You decide the address range (IP block), the internal roads (route tables), which houses face the main road (public subnets) and the security guards at each gate (security groups and NACLs).

- A VPC lives in **one Region** and spans **all AZs** in that Region.
- A **subnet** lives in **exactly one AZ**.
- Every account has a **default VPC** per Region (public subnets in each AZ). Good for quick labs; avoid for production.

### 1.2 CIDR in 5 minutes

An IPv4 address has 32 bits. CIDR `/n` means the first `n` bits are fixed (network part); the rest are for hosts.

| CIDR | Number of addresses | Typical use |
|---|---|---|
| `/16` | 65,536 | Whole VPC (max VPC size) |
| `/20` | 4,096 | Large subnet (EKS, Lambda-heavy) |
| `/24` | 256 | Normal subnet |
| `/28` | 16 | Smallest allowed subnet |

AWS reserves **5 addresses** in every subnet (first 4 and last 1). A `/24` therefore gives 251 usable IPs.

Use private ranges (RFC 1918): `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`. **Never overlap** with the customer's on-prem ranges or other VPCs you may connect later — overlapping CIDRs cannot be peered or routed simply. In enterprises, ask the network team for an allocated range (they often use **Amazon VPC IPAM**).

```python
import ipaddress
vpc = ipaddress.ip_network("10.20.0.0/16")
subnets = list(vpc.subnets(new_prefix=20))[:6]
for s in subnets:
    print(s, s.num_addresses - 5, "usable")
```

### 1.3 Public vs private subnet

There is no "public" checkbox. A subnet is **public** if its route table has a route `0.0.0.0/0 → Internet Gateway`. Resources also need a public IP to be reachable.

```
                       Internet
                          │
                 ┌────────┴────────┐
                 │ Internet Gateway│
                 └────────┬────────┘
 VPC 10.0.0.0/16          │
 ┌────────────────────────┼─────────────────────────────┐
 │ Public subnet 10.0.0.0/24 (AZ a)                     │
 │   route: 0.0.0.0/0 → IGW                             │
 │   [ALB]   [NAT Gateway (with Elastic IP)]            │
 │                 ▲                                    │
 │ Private subnet 10.0.10.0/24 (AZ a)                   │
 │   route: 0.0.0.0/0 → NAT GW                          │
 │   [EC2 app] [Lambda ENI]  -- outbound only ---┘      │
 │                                                      │
 │ Isolated subnet 10.0.20.0/24 (AZ a)                  │
 │   route: local only                                  │
 │   [RDS]                                              │
 └──────────────────────────────────────────────────────┘
```

| Subnet type | Route to internet | Use for |
|---|---|---|
| Public | `0.0.0.0/0 → IGW` | Load balancers, NAT Gateways, bastions (avoid) |
| Private (with egress) | `0.0.0.0/0 → NAT` | App servers, Lambdas that call external APIs |
| Isolated | none (only `local`, endpoints) | Databases, very sensitive workloads |

### 1.4 Route tables

Every subnet is associated with one route table. The **most specific route wins** (longest prefix match). Every route table has a `local` route for the VPC CIDR that cannot be deleted.

| Destination | Target | Meaning |
|---|---|---|
| `10.0.0.0/16` | local | Talk to anything inside the VPC |
| `0.0.0.0/0` | `nat-0abc` | Everything else → NAT |
| `pl-xxxx (S3)` | `vpce-0123` | S3 traffic → gateway endpoint |
| `192.168.0.0/16` | `tgw-0456` | On-prem via Transit Gateway |

### 1.5 Internet Gateway and NAT Gateway

- **Internet Gateway (IGW)**: horizontally scaled, free, one per VPC. Allows two-way internet for resources with public IPs.
- **NAT Gateway**: lets private resources make **outbound** connections (e.g. `pip install`, call an external API) without being reachable from the internet. Lives in a public subnet.

Cost warning: NAT Gateway costs ~USD 0.045/hour **per AZ** (~USD 32/month each, varies by Region) **plus** ~USD 0.045 per GB processed. Three NAT Gateways ≈ USD 100/month before traffic. For labs, use one NAT Gateway or none (use VPC endpoints). In late 2025 AWS also introduced a **regional NAT Gateway** mode that spans AZs automatically — check current docs for availability and pricing.

Production: one NAT Gateway **per AZ** so an AZ failure does not break the other AZs' egress (and to avoid cross-AZ data charges).

### 1.6 Security Groups vs Network ACLs

Analogy: a **security group** is a bodyguard for each instance (remembers who it let out, lets the reply back in). A **NACL** is the checkpoint at the subnet gate that checks every packet in both directions, without memory.

| Feature | Security Group | Network ACL |
|---|---|---|
| Level | ENI (instance, Lambda, RDS...) | Subnet |
| State | **Stateful** (return traffic automatic) | **Stateless** (must allow return, ephemeral ports 1024-65535) |
| Rules | Allow only | Allow and Deny |
| Evaluation | All rules together | In number order, first match wins |
| Default | Deny all inbound, allow all outbound | Default NACL allows all |
| Can reference | Other SGs, prefix lists | Only CIDRs |
| Typical use | Main access control | Block a bad IP range, coarse subnet guardrail |

Best pattern — **SG chaining**: the DB SG allows port 5432 *from the app SG*, not from a CIDR.

```bash
VPC=vpc-0123456789abcdef0
ALB_SG=$(aws ec2 create-security-group --group-name alb-sg --description "ALB" --vpc-id $VPC --query GroupId --output text)
APP_SG=$(aws ec2 create-security-group --group-name app-sg --description "App" --vpc-id $VPC --query GroupId --output text)
DB_SG=$(aws ec2 create-security-group --group-name db-sg --description "DB" --vpc-id $VPC --query GroupId --output text)

aws ec2 authorize-security-group-ingress --group-id $ALB_SG --protocol tcp --port 443 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-id $APP_SG --protocol tcp --port 8080 --source-group $ALB_SG
aws ec2 authorize-security-group-ingress --group-id $DB_SG  --protocol tcp --port 5432 --source-group $APP_SG
```

---

## Part 2 — Intermediate

### 2.1 Build a VPC with the CLI (to understand every piece)

```bash
REGION=ap-south-1
VPC=$(aws ec2 create-vpc --cidr-block 10.0.0.0/16 \
  --tag-specifications 'ResourceType=vpc,Tags=[{Key=Name,Value=lab-vpc}]' \
  --query Vpc.VpcId --output text)
aws ec2 modify-vpc-attribute --vpc-id $VPC --enable-dns-hostnames '{"Value":true}'

PUB_A=$(aws ec2 create-subnet --vpc-id $VPC --cidr-block 10.0.0.0/24 --availability-zone ${REGION}a --query Subnet.SubnetId --output text)
PRIV_A=$(aws ec2 create-subnet --vpc-id $VPC --cidr-block 10.0.10.0/24 --availability-zone ${REGION}a --query Subnet.SubnetId --output text)

IGW=$(aws ec2 create-internet-gateway --query InternetGateway.InternetGatewayId --output text)
aws ec2 attach-internet-gateway --internet-gateway-id $IGW --vpc-id $VPC

PUB_RT=$(aws ec2 create-route-table --vpc-id $VPC --query RouteTable.RouteTableId --output text)
aws ec2 create-route --route-table-id $PUB_RT --destination-cidr-block 0.0.0.0/0 --gateway-id $IGW
aws ec2 associate-route-table --route-table-id $PUB_RT --subnet-id $PUB_A

# NAT Gateway (costs money!)
EIP=$(aws ec2 allocate-address --domain vpc --query AllocationId --output text)
NAT=$(aws ec2 create-nat-gateway --subnet-id $PUB_A --allocation-id $EIP --query NatGateway.NatGatewayId --output text)
aws ec2 wait nat-gateway-available --nat-gateway-ids $NAT

PRIV_RT=$(aws ec2 create-route-table --vpc-id $VPC --query RouteTable.RouteTableId --output text)
aws ec2 create-route --route-table-id $PRIV_RT --destination-cidr-block 0.0.0.0/0 --nat-gateway-id $NAT
aws ec2 associate-route-table --route-table-id $PRIV_RT --subnet-id $PRIV_A
```

### 2.2 VPC endpoints — private access to AWS services

Without endpoints, a private instance reaches `s3.ap-south-1.amazonaws.com` or `bedrock-runtime...` through the NAT Gateway (costs per GB, and traffic path goes to public service endpoints). VPC endpoints keep traffic on the AWS network.

| Type | Services | How it works | Cost |
|---|---|---|---|
| **Gateway endpoint** | **S3, DynamoDB only** | Route table entry to a prefix list | **Free** |
| **Interface endpoint** (PrivateLink) | 100+ services: Bedrock, STS, KMS, Secrets Manager, ECR, CloudWatch Logs, SSM, SQS... | ENI with private IP in your subnet + private DNS | ~USD 0.01/hour per AZ + per GB |
| Gateway Load Balancer endpoint | Third-party firewalls | Traffic inspection | Per hour + GB |

```bash
# Free S3 gateway endpoint
aws ec2 create-vpc-endpoint --vpc-id $VPC --vpc-endpoint-type Gateway \
  --service-name com.amazonaws.ap-south-1.s3 --route-table-ids $PRIV_RT

# Bedrock runtime interface endpoint with private DNS
aws ec2 create-vpc-endpoint --vpc-id $VPC --vpc-endpoint-type Interface \
  --service-name com.amazonaws.ap-south-1.bedrock-runtime \
  --subnet-ids $PRIV_A --security-group-ids $ENDPOINT_SG --private-dns-enabled
```

With **private DNS enabled**, your code does not change: `bedrock-runtime.ap-south-1.amazonaws.com` resolves to the endpoint's private IP inside the VPC. The endpoint SG must allow **inbound 443** from your app SG.

Typical endpoints for a private GenAI app: `s3` (gateway), `dynamodb` (gateway), `bedrock-runtime`, `bedrock-agent-runtime`, `sts`, `kms`, `secretsmanager`, `logs`, `ecr.api`, `ecr.dkr`, `ssm`, `ssmmessages`, `ec2messages` (older SSM agents), `aoss` (OpenSearch Serverless uses its own VPC endpoint type).

**Endpoint policies** restrict what can be done through the endpoint:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": "*",
    "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
    "Resource": ["arn:aws:s3:::acme-docs-prod", "arn:aws:s3:::acme-docs-prod/*"]
  }]
}
```

This prevents data exfiltration to a random bucket via the S3 endpoint.

### 2.3 PrivateLink for your own services

You can expose **your** service (behind a Network Load Balancer) to other VPCs/accounts as an **endpoint service**. Consumers create an interface endpoint. One-directional, no CIDR overlap problems, consumers only see one service, not your whole network. Common for SaaS vendors and for central "AI gateway" platforms inside enterprises. Since late 2024, PrivateLink also supports cross-Region connectivity for some services, and VPC Lattice / resource endpoints can share resources such as databases.

### 2.4 Connecting VPCs

| Option | Model | Transitive? | Overlapping CIDR | Scale | Cost |
|---|---|---|---|---|---|
| VPC Peering | 1:1 connection | **No** | Not allowed | Mesh gets complex > ~10 VPCs | No hourly fee; data transfer cross-AZ/Region |
| Transit Gateway | Hub-and-spoke router | Yes (via TGW route tables) | Not allowed (without NAT) | Thousands of VPCs + VPN + DX | Per attachment hour + per GB |
| PrivateLink | Service-level, one direction | n/a | **Allowed** | Many consumers | Per endpoint hour + GB |
| VPC Lattice | App-level service network (HTTP/gRPC/TCP) | n/a | Allowed | Many services | Per service hour + requests |
| Cloud WAN | Global managed WAN with policies | Yes | — | Global enterprise | Higher |

```
       Transit Gateway (hub)
     ┌──────────┼──────────┬───────────┐
  VPC prod   VPC dev   VPC shared-svcs  VPN/DX to on-prem
```

Peering example:
```bash
PCX=$(aws ec2 create-vpc-peering-connection --vpc-id vpc-aaa --peer-vpc-id vpc-bbb \
  --query VpcPeeringConnection.VpcPeeringConnectionId --output text)
aws ec2 accept-vpc-peering-connection --vpc-peering-connection-id $PCX
aws ec2 create-route --route-table-id rtb-aaa --destination-cidr-block 10.1.0.0/16 --vpc-peering-connection-id $PCX
aws ec2 create-route --route-table-id rtb-bbb --destination-cidr-block 10.0.0.0/16 --vpc-peering-connection-id $PCX
# + security group rules on both sides
```

### 2.5 DNS and Route 53

- **Amazon-provided DNS** (Route 53 Resolver) at VPC base +2 (e.g. `10.0.0.2`) or `169.254.169.253`. Needs `enableDnsSupport=true`; `enableDnsHostnames=true` for public DNS names and private hosted zones / interface endpoint private DNS.
- **Public hosted zone**: DNS for `example.com` on the internet.
- **Private hosted zone**: DNS names like `db.internal.acme` visible only in associated VPCs.
- **Routing policies**: simple, weighted (canary), latency-based, failover (DR), geolocation, geoproximity, multivalue, IP-based.
- **Alias records**: point a domain apex (`acme.com`) to ALB/CloudFront/S3 website for free queries.
- **Health checks**: used with failover routing.

```bash
aws route53 create-hosted-zone --name internal.acme --caller-reference $(date +%s) \
  --vpc VPCRegion=ap-south-1,VPCId=$VPC --hosted-zone-config PrivateZone=true

cat > rr.json <<'EOF'
{"Changes":[{"Action":"UPSERT","ResourceRecordSet":{
  "Name":"db.internal.acme","Type":"CNAME","TTL":60,
  "ResourceRecords":[{"Value":"mydb.abc123.ap-south-1.rds.amazonaws.com"}]}}]}
EOF
aws route53 change-resource-record-sets --hosted-zone-id Z0123456789 --change-batch file://rr.json
```

### 2.6 VPC Flow Logs

Capture IP traffic metadata (not packet contents) at VPC, subnet or ENI level → CloudWatch Logs or S3.

```bash
aws ec2 create-flow-logs --resource-type VPC --resource-ids $VPC \
  --traffic-type REJECT --log-destination-type s3 \
  --log-destination arn:aws:s3:::acme-flowlogs-bucket
```

A record like `... 10.0.10.15 10.0.20.8 49152 5432 6 ... REJECT OK` means a TCP connection to Postgres was rejected → check SG/NACL.

---

## Part 3 — Advanced / Production

### 3.1 Typical production 3-tier VPC

```
 Region ap-south-1, VPC 10.20.0.0/16
 ┌────────────────────────────────────────────────────────────────────────┐
 │            AZ a                   AZ b                   AZ c            │
 │ Public   10.20.0.0/24      10.20.1.0/24          10.20.2.0/24            │
 │          [ALB node][NAT]   [ALB node][NAT]       [ALB node][NAT]         │
 │ Private  10.20.16.0/20     10.20.32.0/20         10.20.48.0/20           │
 │ (app)    [ECS/EC2/Lambda]  [ECS/EC2/Lambda]      [ECS/EC2/Lambda]        │
 │ Isolated 10.20.64.0/24     10.20.65.0/24         10.20.66.0/24           │
 │ (data)   [Aurora writer]   [Aurora reader]       [ElastiCache]           │
 │                                                                          │
 │ Endpoints: S3/DynamoDB (gateway); bedrock-runtime, sts, kms, logs,       │
 │            secretsmanager, ecr.api, ecr.dkr (interface, in private)      │
 │ Flow logs → S3 (Log Archive account)                                     │
 └────────────────────────────────────────────────────────────────────────┘
        ▲ CloudFront + WAF in front of ALB       ▼ TGW attachment → on-prem
```

Sizing tip: make app subnets large (`/20`) — Lambda in VPC, EKS pods and interface endpoints consume IPs.

### 3.2 The same VPC in CDK (Python)

```python
from aws_cdk import Stack, aws_ec2 as ec2
from constructs import Construct

class NetworkStack(Stack):
    def __init__(self, scope: Construct, cid: str, **kw):
        super().__init__(scope, cid, **kw)

        self.vpc = ec2.Vpc(
            self, "AppVpc",
            ip_addresses=ec2.IpAddresses.cidr("10.20.0.0/16"),
            max_azs=3,
            nat_gateways=1,  # use 3 (one per AZ) in production
            subnet_configuration=[
                ec2.SubnetConfiguration(name="public", subnet_type=ec2.SubnetType.PUBLIC, cidr_mask=24),
                ec2.SubnetConfiguration(name="app", subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS, cidr_mask=20),
                ec2.SubnetConfiguration(name="data", subnet_type=ec2.SubnetType.PRIVATE_ISOLATED, cidr_mask=24),
            ],
            gateway_endpoints={
                "S3": ec2.GatewayVpcEndpointOptions(service=ec2.GatewayVpcEndpointAwsService.S3),
                "DynamoDB": ec2.GatewayVpcEndpointOptions(service=ec2.GatewayVpcEndpointAwsService.DYNAMODB),
            },
        )
        self.vpc.add_flow_log("FlowLogs", traffic_type=ec2.FlowLogTrafficType.REJECT)

        for name, svc in {
            "BedrockRuntime": ec2.InterfaceVpcEndpointAwsService.BEDROCK_RUNTIME,
            "Sts": ec2.InterfaceVpcEndpointAwsService.STS,
            "SecretsManager": ec2.InterfaceVpcEndpointAwsService.SECRETS_MANAGER,
            "Logs": ec2.InterfaceVpcEndpointAwsService.CLOUDWATCH_LOGS,
        }.items():
            self.vpc.add_interface_endpoint(
                name, service=svc, private_dns_enabled=True,
                subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
            )
```

CDK interface endpoints automatically create a security group allowing 443 from the VPC CIDR (`open=True` default). Tighten in strict environments.

### 3.3 Fully private ("no internet") designs

Regulated customers often require **no NAT and no IGW** at all:
- All AWS access via gateway + interface endpoints.
- Python packages from **CodeArtifact** (has a VPC endpoint) or baked into container images in **ECR**.
- Third-party APIs via a central egress VPC with a proxy/AWS Network Firewall and domain allow-list.
- Test everything: SDK calls to a service without an endpoint will **time out** (not fail fast). Set SDK `connect_timeout` low so failures are visible.

### 3.4 Hybrid connectivity: VPN and Direct Connect

```
 Customer data center                         AWS
 ┌───────────────────┐   IPsec over internet  ┌─────────────────────────┐
 │ Customer Gateway  │═══════ 2 tunnels ═════►│ Virtual Private Gateway │
 │ (router/firewall) │                        │  or Transit Gateway     │
 └───────────────────┘                        └─────────────────────────┘
 ┌───────────────────┐   Private fibre (DX)   ┌─────────────────────────┐
 │ Customer router   │──── DX location ──────►│ DX Gateway → TGW/VGW    │
 └───────────────────┘                        └─────────────────────────┘
```

| | Site-to-Site VPN | Direct Connect (DX) |
|---|---|---|
| Medium | Encrypted IPsec over internet | Dedicated private circuit via DX location/partner |
| Setup time | Minutes-hours | Weeks-months |
| Bandwidth | ~1.25 Gbps per tunnel (more with ECMP on TGW; large-bandwidth tunnels up to 5 Gbps announced 2025) | 50 Mbps – 100 Gbps |
| Latency | Variable | Consistent |
| Encryption | Yes (IPsec) | Not by default — use MACsec (dedicated 10/100G) or VPN over DX |
| Cost | ~USD 0.05/hour per connection + data out | Port hours + lower data-out rates |
| Typical use | Quick start, backup for DX | Production, large data, regulated |

Resilience: DX for primary + VPN as backup, or two DX connections at two different DX locations (AWS "maximum resiliency" model for critical workloads).

Routing uses **BGP**. Make sure on-prem advertises only needed prefixes, and AWS VPC CIDRs do not overlap with on-prem.

```bash
CGW=$(aws ec2 create-customer-gateway --type ipsec.1 --public-ip 203.0.113.10 --bgp-asn 65000 \
  --query CustomerGateway.CustomerGatewayId --output text)
aws ec2 create-vpn-connection --type ipsec.1 --customer-gateway-id $CGW --transit-gateway-id tgw-0abc \
  --options '{"StaticRoutesOnly":false}'
# Download the device config from the console for the customer's firewall vendor
```

### 3.5 Hybrid DNS with Route 53 Resolver

Problem: on-prem apps need to resolve `bedrock-runtime.ap-south-1.amazonaws.com` to the interface endpoint's private IP, and AWS apps need to resolve `corp.bank.local`.

- **Inbound Resolver endpoint**: on-prem DNS forwards AWS zones (e.g. private hosted zones, endpoint DNS) to IPs in your VPC.
- **Outbound Resolver endpoint + forwarding rules**: VPC queries for `corp.bank.local` are forwarded to on-prem DNS servers.
- Share rules across accounts with **AWS RAM**.

### 3.6 Network security layers

| Layer | Tool |
|---|---|
| Edge | CloudFront + AWS WAF + Shield |
| VPC perimeter | AWS Network Firewall (stateful, domain filtering), NACLs |
| Instance | Security groups |
| Service | VPC endpoint policies, resource policies with `aws:SourceVpce` |
| Monitoring | Flow Logs, GuardDuty, Route 53 Resolver DNS Firewall/query logs |

### 3.7 Debugging connectivity — a method

1. **DNS**: does the name resolve to the expected IP? (`nslookup`/`dig` from the source). Private IP for an endpoint?
2. **Route**: does the source subnet's route table have a route to the destination?
3. **Security group**: destination SG allows the port from source SG/CIDR? (Outbound SG of source too, if restricted.)
4. **NACL**: both directions, including ephemeral ports.
5. **Endpoint / resource policies**: allow the call?
6. **Target**: service listening on the right port/interface?

Tools:
```bash
# Reachability Analyzer: config-level path analysis, no packets sent
PATH_ID=$(aws ec2 create-network-insights-path --source i-0aaa --destination i-0bbb \
  --protocol tcp --destination-port 5432 --query NetworkInsightsPath.NetworkInsightsPathId --output text)
AN=$(aws ec2 start-network-insights-analysis --network-insights-path-id $PATH_ID \
  --query NetworkInsightsAnalysis.NetworkInsightsAnalysisId --output text)
aws ec2 describe-network-insights-analyses --network-insights-analysis-ids $AN \
  --query "NetworkInsightsAnalyses[0].{Reachable:NetworkPathFound,Explanations:Explanations}"
```

Classic symptom table:

| Symptom | Likely cause |
|---|---|
| Timeout (hangs) | SG/NACL/route missing, or no NAT/endpoint for AWS API call |
| Connection refused (fast) | Reached the host, but nothing listening on the port |
| `Could not resolve host` | DNS: missing endpoint private DNS, DNS hostnames disabled, resolver rules |
| Works in AZ a, not AZ b | Subnet route table in AZ b differs; NAT in AZ b missing |
| AccessDenied via endpoint | Endpoint policy or `aws:SourceVpce` bucket policy |

---

## Real-world FDE scenario

**Customer:** A telecom operator wants a GenAI agent that answers network-operations questions using data from an on-prem Oracle DB and runbooks in S3.

**Constraints:** No internet egress from workload VPCs (security policy). On-prem uses `10.0.0.0/8` broadly. Existing 2 × 10 Gbps Direct Connect to Mumbai with a Transit Gateway in a Network account.

**Decisions:**
1. **CIDR**: The default `10.0.0.0/16` from tutorials overlapped with on-prem. The FDE asked the network team for a range from their IPAM: `100.64.x.x` was rejected; they got `10.180.0.0/20`. Small, so subnets were planned carefully: 3 × `/23` app, 3 × `/26` data, 3 × `/27` for endpoints, TGW attachments in dedicated `/28` subnets.
2. **No NAT**: Interface endpoints for `bedrock-runtime`, `bedrock-agent-runtime`, `sts`, `kms`, `logs`, `secretsmanager`, `ecr.api`, `ecr.dkr`; gateway endpoint for S3. Cost: ~9 interface endpoints × 3 AZs ≈ 27 ENIs × ~USD 7.3/month ≈ USD 200/month. Trade-off: to save cost, the team later centralized endpoints in a shared-services VPC with Route 53 private hosted zones shared to spoke VPCs — saves money at scale but adds DNS complexity, so they did it only after go-live.
3. **On-prem data**: Lambda in the app subnets connects to Oracle over TGW → DX. Security: on-prem firewall allows only the app subnet CIDRs on port 1521.
4. **DNS**: Outbound Resolver rule for `noc.telco.local`; inbound Resolver endpoint so on-prem operators' tools can call a private API Gateway endpoint.
5. **Debugging story**: First deploy, Lambda timed out calling Bedrock. Reachability Analyzer showed the path OK; Flow Logs showed ACCEPT. Root cause: the Lambda SG had outbound restricted to the Oracle port only — 443 to the endpoint SG was missing. Lesson: when security teams require restricted egress, list every endpoint in the SG design document.

## Common mistakes & how to avoid them

| Mistake | Impact | How to avoid |
|---|---|---|
| Using `10.0.0.0/16` everywhere | Cannot peer/route to on-prem or other VPCs | Get ranges from IPAM / network team |
| Subnets too small | Lambda/EKS run out of IPs | `/20` app subnets when possible |
| One NAT for all AZs in prod | AZ failure breaks egress; cross-AZ charges | NAT per AZ (or regional NAT) in prod |
| Forgetting NAT Gateway after lab | ~USD 32+/month | Delete NAT and release EIP |
| Lambda in VPC without NAT/endpoints | AWS SDK calls time out | Add endpoints or NAT; set SDK timeouts |
| NACL without ephemeral port rules | Return traffic dropped | Prefer SGs; if using NACLs allow 1024-65535 |
| Opening SG to `0.0.0.0/0` on 22/3389 | Brute-force attacks | Use SSM Session Manager; no SSH ports |
| Interface endpoint without private DNS | Code still uses public endpoint (via NAT) | `--private-dns-enabled`, VPC DNS hostnames on |
| Expecting peering to be transitive | A↔B↔C doesn't give A↔C | Use Transit Gateway |
| Ignoring data transfer costs | Big bills (cross-AZ, NAT, inter-Region) | Gateway endpoints, same-AZ chatty paths, review CUR |

## Best practices / strategies

- **Plan IPs first**: ask for non-overlapping CIDRs; leave room for growth; use IPAM.
- **3 AZs, 3 tiers** (public/app/isolated) as default template; put only load balancers and NAT in public subnets.
- **No SSH**: SSM Session Manager with endpoints.
- **Endpoints by default** for S3/DynamoDB (free) and any heavily used AWS API.
- **Endpoint policies + `aws:SourceVpce`** on buckets for data perimeter.
- **Flow Logs** on every VPC to central S3 (cheaper than CloudWatch Logs).
- **Cost**: NAT data processing is a top hidden cost — move S3/DynamoDB/ECR traffic to endpoints; consider centralized egress for many VPCs.
- **Hybrid**: DX + VPN backup; test failover; document BGP prefixes; monitor tunnel state with CloudWatch alarms.
- **IPv6**: dual-stack subnets avoid IPv4 exhaustion and public IPv4 charges; use egress-only IGW for outbound IPv6.
- Use **Reachability Analyzer** before asking the customer's network team — bring evidence.

## Hands-on labs

### Lab 1 (Easy) — Explore your default VPC

**Tasks**: List the default VPC, its subnets (with AZ IDs and CIDRs), route tables and the default security group rules using CLI `--query`.

**Acceptance criteria**: A table showing subnet ID, AZ ID, CIDR, `MapPublicIpOnLaunch`.

**Cleanup**: None.

<details><summary>Solution</summary>

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query "Vpcs[0].VpcId" --output text)
aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC \
  --query "Subnets[].{Id:SubnetId,AZ:AvailabilityZoneId,CIDR:CidrBlock,Public:MapPublicIpOnLaunch}" --output table
aws ec2 describe-route-tables --filters Name=vpc-id,Values=$VPC --query "RouteTables[].Routes[]" --output table
aws ec2 describe-security-groups --filters Name=vpc-id,Values=$VPC Name=group-name,Values=default \
  --query "SecurityGroups[0].{In:IpPermissions,Out:IpPermissionsEgress}"
```
</details>

### Lab 2 (Medium) — Public + private subnet, private instance via SSM without NAT

**Tasks**: Create VPC `10.50.0.0/16` with one public and one private subnet. Launch a `t3.micro` Amazon Linux 2023 instance in the **private** subnet with an SSM instance profile. Without a NAT Gateway, make Session Manager work using interface endpoints (`ssm`, `ssmmessages`, `ec2messages`) and an S3 gateway endpoint.

**Acceptance criteria**: `aws ssm start-session --target i-...` opens a shell; `curl https://example.com` from the instance times out (no internet).

**Cleanup**: Terminate instance, delete endpoints (they cost ~USD 0.01/h each per AZ), subnets, route tables, IGW, VPC.

<details><summary>Solution</summary>

Easiest with CDK:
```python
vpc = ec2.Vpc(self, "LabVpc", ip_addresses=ec2.IpAddresses.cidr("10.50.0.0/16"), max_azs=1, nat_gateways=0,
    subnet_configuration=[
        ec2.SubnetConfiguration(name="public", subnet_type=ec2.SubnetType.PUBLIC, cidr_mask=24),
        ec2.SubnetConfiguration(name="private", subnet_type=ec2.SubnetType.PRIVATE_ISOLATED, cidr_mask=24)],
    gateway_endpoints={"S3": ec2.GatewayVpcEndpointOptions(service=ec2.GatewayVpcEndpointAwsService.S3)})
for n, s in {"Ssm": ec2.InterfaceVpcEndpointAwsService.SSM,
             "SsmMsg": ec2.InterfaceVpcEndpointAwsService.SSM_MESSAGES,
             "Ec2Msg": ec2.InterfaceVpcEndpointAwsService.EC2_MESSAGES}.items():
    vpc.add_interface_endpoint(n, service=s, subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_ISOLATED))
ec2.Instance(self, "Box", vpc=vpc,
    vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_ISOLATED),
    instance_type=ec2.InstanceType("t3.micro"),
    machine_image=ec2.MachineImage.latest_amazon_linux2023(),
    ssm_session_permissions=True)
```
`cdk deploy`, then `aws ssm start-session --target <id>`; `curl -m 5 https://example.com` fails. `cdk destroy` to clean up.
</details>

### Lab 3 (Medium) — SG chaining and Reachability Analyzer

**Tasks**: In the Lab 2 VPC, launch two instances (app, db). Create SGs so db allows 5432 only from the app SG. Run Reachability Analyzer app→db:5432 (reachable) and db→app:22 (not reachable), and read the explanation.

**Acceptance criteria**: First analysis `NetworkPathFound=true`, second `false` with an explanation naming the security group.

**Cleanup**: Delete analyses/paths (charged per analysis, ~USD 0.10 each), terminate instances.

<details><summary>Solution</summary>

Use the SG commands from section 1.6 and the Reachability Analyzer commands from section 3.7. For the second path, swap source/destination and use port 22. Delete with `aws ec2 delete-network-insights-analysis` and `delete-network-insights-path`.
</details>

### Lab 4 (Hard) — Private Bedrock call from a VPC Lambda with no internet

**Tasks**: Deploy (CDK) a Python Lambda in isolated subnets that calls `bedrock-runtime` `converse` with a small model. Add only the needed interface endpoint. Prove it fails (timeout) without the endpoint and works with it. Add an endpoint policy allowing only `bedrock:InvokeModel` on the chosen model ARN.

**Acceptance criteria**: Lambda returns model text; CloudTrail shows `vpcEndpointId` in the Bedrock event.

**Cleanup**: `cdk destroy`.

<details><summary>Solution</summary>

```python
# lambda/app.py
import boto3, os
from botocore.config import Config
br = boto3.client("bedrock-runtime", config=Config(connect_timeout=3, read_timeout=30, retries={"max_attempts": 2}))
def handler(event, context):
    r = br.converse(modelId=os.environ["MODEL_ID"],
                    messages=[{"role": "user", "content": [{"text": "Say hello in Hindi"}]}],
                    inferenceConfig={"maxTokens": 50})
    return r["output"]["message"]["content"][0]["text"]
```
```python
# stack (inside __init__)
model_id = "amazon.nova-micro-v1:0"   # check availability in your Region; may need an inference profile ID
ep = vpc.add_interface_endpoint("Bedrock", service=ec2.InterfaceVpcEndpointAwsService.BEDROCK_RUNTIME,
        subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_ISOLATED))
ep.add_to_policy(iam.PolicyStatement(principals=[iam.AnyPrincipal()],
        actions=["bedrock:InvokeModel"],
        resources=[f"arn:aws:bedrock:{self.region}::foundation-model/{model_id}"]))
fn = _lambda.Function(self, "Fn", runtime=_lambda.Runtime.PYTHON_3_12, handler="app.handler",
        code=_lambda.Code.from_asset("lambda"), vpc=vpc,
        vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_ISOLATED),
        timeout=Duration.seconds(40), environment={"MODEL_ID": model_id})
fn.add_to_role_policy(iam.PolicyStatement(actions=["bedrock:InvokeModel"],
        resources=[f"arn:aws:bedrock:{self.region}::foundation-model/{model_id}"]))
```
Note: Lambda logs go to CloudWatch through the Lambda service, so no `logs` endpoint is needed for basic logging. Comment out the endpoint, redeploy, invoke → connect timeout error.
</details>

## Interview questions

<details><summary>1. What makes a subnet public?</summary>

Its route table has a default route to an Internet Gateway. Instances also need a public IPv4 (or IPv6) address and SG/NACL rules allowing the traffic.
</details>

<details><summary>2. Security group vs NACL?</summary>

SG: stateful, ENI-level, allow-only, all rules evaluated, can reference other SGs. NACL: stateless, subnet-level, allow and deny, numbered rules first-match, must allow return ephemeral ports. Use SGs as the main control; NACLs for coarse deny rules.
</details>

<details><summary>3. How do you let private instances reach S3 without a NAT Gateway?</summary>

Create a free S3 gateway endpoint and add it to the private route tables. Optionally add an endpoint policy restricting buckets, and a bucket policy requiring `aws:SourceVpce`. (Interface endpoint for S3 is also possible, e.g. for on-prem access over DX.)
</details>

<details><summary>4. VPC peering vs Transit Gateway vs PrivateLink?</summary>

Peering: simple 1:1, non-transitive, no overlapping CIDRs, no hourly cost — good for a few VPCs. TGW: hub-and-spoke router, transitive, connects VPCs + VPN + DX at scale, costs per attachment and GB. PrivateLink: exposes one service one-way via NLB, supports overlapping CIDRs, best for SaaS/service sharing.
</details>

<details><summary>5. A Lambda in a VPC times out when calling Secrets Manager. Why?</summary>

Lambda in a VPC has no internet/public IP. Without a NAT Gateway route or a `secretsmanager` interface endpoint (with private DNS), the call cannot reach the service and hangs until timeout. Also check SG egress 443 and endpoint SG ingress 443.
</details>

<details><summary>6. VPN vs Direct Connect for a bank?</summary>

DX: private dedicated connection, consistent latency, high bandwidth, lower data-out cost, weeks to provision; not encrypted by default (add MACsec or IPsec over DX). VPN: quick, encrypted, internet-dependent, limited per-tunnel bandwidth. Bank production: redundant DX at two locations + VPN backup, with BGP.
</details>

<details><summary>7. How does hybrid DNS work on AWS?</summary>

Route 53 Resolver inbound endpoints let on-prem DNS forward queries for AWS private zones/endpoint names into the VPC. Outbound endpoints with forwarding rules send queries for on-prem domains to on-prem DNS. Share rules with RAM across accounts.
</details>

<details><summary>8. How would you reduce a high NAT Gateway bill?</summary>

Look at Flow Logs / CUR to find top talkers. Move S3 and DynamoDB traffic to gateway endpoints (free), ECR/other heavy AWS APIs to interface endpoints, keep traffic in the same AZ, cache dependencies in ECR/CodeArtifact, centralize egress if many VPCs, and remove unused NAT Gateways in non-prod.
</details>

## Self-check

1. How many usable IPs are in a `/26` subnet on AWS?
2. Which two services have gateway endpoints?
3. Is VPC peering transitive?
4. Which VPC attributes must be enabled for interface endpoint private DNS?
5. A connection is "refused" immediately. Is it more likely an SG problem or an application problem?

<details><summary>Answers</summary>

1. 64 − 5 = 59.
2. S3 and DynamoDB.
3. No.
4. `enableDnsSupport` and `enableDnsHostnames`.
5. Application (or OS firewall) — SG drops silently, causing a timeout.
</details>

## Further reading

- Amazon VPC User Guide — https://docs.aws.amazon.com/vpc/latest/userguide/what-is-amazon-vpc.html
- Security groups vs NACLs — https://docs.aws.amazon.com/vpc/latest/userguide/infrastructure-security.html
- NAT gateways — https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-gateway.html
- AWS PrivateLink and VPC endpoints — https://docs.aws.amazon.com/vpc/latest/privatelink/what-is-privatelink.html
- Use Amazon Bedrock with interface endpoints — https://docs.aws.amazon.com/bedrock/latest/userguide/vpc-interface-endpoints.html
- Transit Gateway — https://docs.aws.amazon.com/vpc/latest/tgw/what-is-transit-gateway.html
- Route 53 Resolver — https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resolver.html
- Site-to-Site VPN — https://docs.aws.amazon.com/vpn/latest/s2svpn/VPC_VPN.html
- Direct Connect resiliency recommendations — https://aws.amazon.com/directconnect/resiliency-recommendation/
- Reachability Analyzer — https://docs.aws.amazon.com/vpc/latest/reachability/what-is-reachability-analyzer.html
- Building a Scalable and Secure Multi-VPC Network Infrastructure — https://docs.aws.amazon.com/whitepapers/latest/building-scalable-secure-multi-vpc-network-infrastructure/welcome.html
- Amazon VPC pricing — https://aws.amazon.com/vpc/pricing/
