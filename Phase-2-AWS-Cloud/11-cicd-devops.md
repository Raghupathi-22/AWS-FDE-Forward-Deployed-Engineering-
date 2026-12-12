# Module 2.11 — CI/CD & DevOps on AWS

> Phase 2 · AWS Cloud | Level: Beginner → Advanced | Est. time: 14 hours

## Why this matters for an FDE

A demo that you deploy from your laptop is not a product. Customers judge you on whether their team can **safely ship changes every day** after you leave. In almost every engagement you will set up a pipeline: code pushed to GitHub → tests → build image → deploy to dev → approval → deploy to prod with canary and automatic rollback. You will also be asked hard questions by the customer's security team: "Where are the AWS keys stored?" (answer: nowhere — OIDC), "Who can deploy to prod?", "How fast can you roll back?". For GenAI apps there is an extra twist: a prompt change can break quality without breaking any unit test, so you add **evaluation gates** to the pipeline.

## Learning objectives

- [ ] Explain CI, CD (delivery vs deployment), and the stages of a typical pipeline
- [ ] Connect GitHub Actions to AWS using OIDC with zero long-lived keys
- [ ] Build pipelines with AWS CodePipeline (V2) and CodeBuild
- [ ] Design dev / stage / prod environments with approvals and separate accounts
- [ ] Implement rolling, blue/green, and canary deployments for Lambda and ECS
- [ ] Handle secrets safely in pipelines
- [ ] Add automated tests: unit, IaC, security scans, integration, smoke, and LLM evaluations
- [ ] Design and practise a rollback strategy

---

## Part 1 — Basics

### 1.1 CI/CD in simple words

Think of a car factory assembly line. Each station checks or adds something. If a station finds a defect, the car is stopped there — it never reaches the customer.

- **CI (Continuous Integration)**: every push is automatically built and tested. Catches bugs within minutes.
- **Continuous Delivery**: every change that passes is *ready* to release; a human clicks "approve" for prod.
- **Continuous Deployment**: every change that passes goes to prod automatically.

```
 git push ─► [Build] ─► [Unit tests + lint] ─► [Security scans] ─► [Package: image / zip]
                                                                          │
           ┌──────────────────────────────────────────────────────────────┘
           ▼
     [Deploy DEV] ─► [Integration + smoke tests] ─► [Deploy STAGE] ─► [E2E + LLM eval]
           ─► (manual approval) ─► [Deploy PROD canary 10%] ─► watch alarms ─► [100%]
                                                         └── alarm? ─► automatic ROLLBACK
```

### 1.2 Key principles

| Principle | Meaning |
|---|---|
| Build once, deploy many | The **same artifact** (image digest / zip) goes dev → stage → prod. Never rebuild for prod. |
| Everything in Git | App code, IaC, pipeline definitions, config (not secrets). |
| No long-lived credentials | Use OIDC / IAM roles. No `AWS_ACCESS_KEY_ID` in GitHub secrets. |
| Fast feedback | CI under ~10 minutes; run slow tests later in the pipeline. |
| Small changes | Small PRs are easy to review and easy to roll back. |
| Automate rollback | Humans are slow at 3 AM; alarms are not. |

### 1.3 GitHub Actions basics

A **workflow** is a YAML file in `.github/workflows/`. It has **triggers** (`on:`), **jobs** (run on runners, in parallel by default) and **steps**.

```yaml
# .github/workflows/ci.yml
name: ci
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
      - run: pip install -r requirements.txt -r requirements-dev.txt
      - run: ruff check .
      - run: pytest -q --maxfail=1 --cov=app --cov-report=term
```

### 1.4 Why OIDC instead of access keys

Old way: create an IAM user, copy access keys into GitHub secrets. Problems: keys never expire, they leak in logs/forks, rotation is manual, and you can't restrict them to one branch.

**OIDC (OpenID Connect)** way: GitHub issues a short-lived signed token for each workflow run. AWS STS verifies it and returns temporary credentials (valid ~1 hour) for a role — **only if** the token claims match your trust policy (e.g., this repo, this branch, this environment).

```
 GitHub Actions job                         AWS
 ─────────────────                         ─────
 1. request OIDC token  ──────────────►  (GitHub OIDC provider signs JWT:
                                            sub = repo:acme/docs-ai:environment:prod)
 2. AssumeRoleWithWebIdentity(token) ─►  STS checks: issuer trusted? aud = sts.amazonaws.com?
                                            sub matches role trust policy?
 3. ◄────────────── temporary credentials (1h)
 4. aws ecr push / cdk deploy ...
```

### 1.5 Set up OIDC (one-time, per AWS account)

CDK (Python):

```python
from aws_cdk import Stack, Duration, aws_iam as iam
from constructs import Construct

class GithubOidcStack(Stack):
    def __init__(self, scope: Construct, cid: str, *, repo: str, **kw):
        super().__init__(scope, cid, **kw)

        provider = iam.OpenIdConnectProvider(
            self, "GitHub",
            url="https://token.actions.githubusercontent.com",
            client_ids=["sts.amazonaws.com"],
        )

        # Role for PR / dev deployments: any branch can only deploy to dev
        dev_role = iam.Role(
            self, "GhDeployDev",
            role_name="gh-deploy-dev",
            max_session_duration=Duration.hours(1),
            assumed_by=iam.WebIdentityPrincipal(provider.open_id_connect_provider_arn, conditions={
                "StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com"},
                "StringLike": {"token.actions.githubusercontent.com:sub": f"repo:{repo}:environment:dev"},
            }),
        )
        # Allow assuming the CDK bootstrap roles (deploy via CloudFormation)
        dev_role.add_to_policy(iam.PolicyStatement(
            actions=["sts:AssumeRole"],
            resources=[f"arn:aws:iam::{self.account}:role/cdk-*"],
        ))
```

Equivalent trust policy JSON (what the role really contains):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "arn:aws:iam::111111111111:oidc-provider/token.actions.githubusercontent.com"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
        "token.actions.githubusercontent.com:sub": "repo:acme/docs-ai:environment:prod"
      }
    }
  }]
}
```

> ⚠️ **Security**: Never use `"sub": "repo:acme/*"` or `"*"`. A wildcard lets **any repo/branch** (or even a pull request from a fork, depending on settings) assume your role. Pin to repo **and** environment or branch (`repo:acme/docs-ai:ref:refs/heads/main`).

Using it in a workflow:

```yaml
permissions:
  id-token: write     # REQUIRED to request the OIDC token
  contents: read

jobs:
  deploy-dev:
    runs-on: ubuntu-latest
    environment: dev
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::111111111111:role/gh-deploy-dev
          aws-region: ap-south-1
      - run: aws sts get-caller-identity
```

---

## Part 2 — Intermediate

### 2.1 Environments and account strategy

```
 AWS Organization
 ├── Security / Log Archive accounts
 ├── Shared Services / Tooling (ECR, pipelines, artifact buckets)
 ├── Workloads-Dev    (111111111111)   ← auto-deploy on merge to main
 ├── Workloads-Stage  (222222222222)   ← auto-deploy after dev tests pass
 └── Workloads-Prod   (333333333333)   ← manual approval + canary
```

Why separate accounts? Strong blast-radius isolation (a bad IAM policy in dev cannot touch prod), separate quotas (dev load tests don't consume prod Bedrock quota), clear billing.

**GitHub Environments** give you per-environment secrets/variables, **required reviewers**, wait timers, and branch restrictions (only `main` can deploy to `prod`). The OIDC `sub` claim becomes `repo:ORG/REPO:environment:prod`, which your prod role trusts — so only jobs that passed the environment's protection rules can get prod credentials.

| Environment | Trigger | Approval | Data | Bedrock |
|---|---|---|---|---|
| dev | every merge to main | none | synthetic | on-demand, small quota |
| stage | after dev passes | none / QA sign-off | anonymised copy | same models as prod |
| prod | after stage passes | required reviewers (2) | real | on-demand or provisioned |

### 2.2 Full GitHub Actions pipeline: test → build image → deploy dev → stage → prod

```yaml
# .github/workflows/deploy.yml
name: deploy
on:
  push:
    branches: [main]

permissions:
  id-token: write
  contents: read

concurrency:
  group: deploy-${{ github.ref }}
  cancel-in-progress: false        # never cancel a deployment half-way

env:
  AWS_REGION: ap-south-1
  ECR_REPO: genai-api
  TOOLS_ACCOUNT: "444444444444"

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.12", cache: pip}
      - run: pip install -r requirements.txt -r requirements-dev.txt
      - run: ruff check . && mypy app
      - run: pytest -q tests/unit
      - name: CDK unit tests + synth + cdk-nag
        run: |
          npm install -g aws-cdk
          cd infra && pip install -r requirements.txt && pytest -q && cdk synth --quiet

  build:
    needs: test
    runs-on: ubuntu-latest
    outputs:
      image: ${{ steps.meta.outputs.image }}
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::${{ env.TOOLS_ACCOUNT }}:role/gh-ecr-push
          aws-region: ${{ env.AWS_REGION }}
      - id: ecr
        uses: aws-actions/amazon-ecr-login@v2
      - id: meta
        run: echo "image=${{ steps.ecr.outputs.registry }}/${ECR_REPO}:${GITHUB_SHA::12}" >> "$GITHUB_OUTPUT"
      - name: Build & push
        run: |
          docker build --platform linux/amd64 -t "${{ steps.meta.outputs.image }}" .
          docker push "${{ steps.meta.outputs.image }}"
      - name: Fail on critical vulnerabilities
        run: |
          TAG="${GITHUB_SHA::12}"
          aws ecr wait image-scan-complete --repository-name $ECR_REPO --image-id imageTag=$TAG
          CRIT=$(aws ecr describe-image-scan-findings --repository-name $ECR_REPO --image-id imageTag=$TAG \
                 --query 'imageScanFindings.findingSeverityCounts.CRITICAL' --output text)
          if [ "$CRIT" != "None" ] && [ "$CRIT" -gt 0 ]; then echo "Critical CVEs: $CRIT"; exit 1; fi

  deploy-dev:
    needs: build
    uses: ./.github/workflows/_deploy.yml
    with: {environment: dev, account: "111111111111", image_tag: "${{ github.sha }}"}

  deploy-stage:
    needs: deploy-dev
    uses: ./.github/workflows/_deploy.yml
    with: {environment: stage, account: "222222222222", image_tag: "${{ github.sha }}"}

  deploy-prod:
    needs: deploy-stage
    uses: ./.github/workflows/_deploy.yml
    with: {environment: prod, account: "333333333333", image_tag: "${{ github.sha }}"}
```

Reusable deploy workflow:

```yaml
# .github/workflows/_deploy.yml
name: _deploy
on:
  workflow_call:
    inputs:
      environment: {type: string, required: true}
      account:     {type: string, required: true}
      image_tag:   {type: string, required: true}

permissions:
  id-token: write
  contents: read

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: ${{ inputs.environment }}     # enforces reviewers for prod
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.12", cache: pip}
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::${{ inputs.account }}:role/gh-deploy-${{ inputs.environment }}
          aws-region: ap-south-1
      - name: CDK diff & deploy
        working-directory: infra
        run: |
          npm install -g aws-cdk
          pip install -r requirements.txt
          TAG=$(echo "${{ inputs.image_tag }}" | cut -c1-12)
          cdk diff "App-${{ inputs.environment }}" -c imageTag=$TAG || true
          cdk deploy "App-${{ inputs.environment }}" -c imageTag=$TAG --require-approval never
      - name: Smoke test
        run: |
          URL=$(aws cloudformation describe-stacks --stack-name App-${{ inputs.environment }} \
                --query "Stacks[0].Outputs[?OutputKey=='Url'].OutputValue" --output text)
          for i in $(seq 1 10); do
            code=$(curl -s -o /dev/null -w "%{http_code}" "$URL/health") && [ "$code" = "200" ] && exit 0
            sleep 6
          done
          echo "Smoke test failed"; exit 1
```

> Security tips for GitHub Actions: pin third-party actions to a **commit SHA** (not just `@v4`) in high-security customers; set minimal `permissions:`; never run `pull_request_target` with checkout of untrusted code; enable Dependabot for actions.

### 2.3 AWS CodePipeline + CodeBuild

Some customers can't use GitHub-hosted runners (policy says "build inside our AWS account") or they use CodeCommit/Bitbucket/GitLab. Use **CodePipeline V2** (pay per action-execution minute, supports triggers on branches/tags/file paths, pipeline variables) with **CodeBuild**.

`buildspec.yml`:

```yaml
version: 0.2
env:
  variables:
    ECR_REPO: genai-api
  exported-variables:
    - IMAGE_TAG
phases:
  install:
    runtime-versions:
      python: 3.12
    commands:
      - pip install -r requirements.txt -r requirements-dev.txt
  pre_build:
    commands:
      - pytest -q tests/unit --junitxml=reports/unit.xml
      - ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
      - REGISTRY=$ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
      - aws ecr get-login-password | docker login --username AWS --password-stdin $REGISTRY
      - IMAGE_TAG=$(echo $CODEBUILD_RESOLVED_SOURCE_VERSION | cut -c1-12)
  build:
    commands:
      - docker build -t $REGISTRY/$ECR_REPO:$IMAGE_TAG .
      - docker push $REGISTRY/$ECR_REPO:$IMAGE_TAG
      - printf '[{"name":"api","imageUri":"%s"}]' $REGISTRY/$ECR_REPO:$IMAGE_TAG > imagedefinitions.json
reports:
  unit:
    files: [reports/unit.xml]
    file-format: JUNITXML
artifacts:
  files: [imagedefinitions.json]
cache:
  paths: ['/root/.cache/pip/**/*']
```

CDK for a pipeline (GitHub via CodeConnections → CodeBuild → ECS deploy):

```python
from aws_cdk import (Stack, aws_codebuild as cb, aws_codepipeline as cp,
                     aws_codepipeline_actions as cpa, aws_ecs as ecs)

class PipelineStack(Stack):
    def __init__(self, scope, cid, *, service: ecs.IBaseService, connection_arn: str, **kw):
        super().__init__(scope, cid, **kw)
        src, build_out = cp.Artifact(), cp.Artifact()

        project = cb.PipelineProject(self, "Build",
            environment=cb.BuildEnvironment(build_image=cb.LinuxBuildImage.STANDARD_7_0,
                                            privileged=True),          # needed for docker build
            build_spec=cb.BuildSpec.from_source_filename("buildspec.yml"))
        # grant ECR push etc. to project.role here

        cp.Pipeline(self, "Pipeline", pipeline_type=cp.PipelineType.V2, stages=[
            cp.StageProps(stage_name="Source", actions=[cpa.CodeStarConnectionsSourceAction(
                action_name="GitHub", owner="acme", repo="docs-ai", branch="main",
                connection_arn=connection_arn, output=src)]),
            cp.StageProps(stage_name="Build", actions=[cpa.CodeBuildAction(
                action_name="Build", project=project, input=src, outputs=[build_out])]),
            cp.StageProps(stage_name="DeployDev", actions=[cpa.EcsDeployAction(
                action_name="Deploy", service=service, input=build_out)]),
            cp.StageProps(stage_name="Approve", actions=[cpa.ManualApprovalAction(
                action_name="ProdApproval")]),
            # cross-account prod deploy stage would follow
        ])
```

For multi-account CDK apps, **CDK Pipelines** (`aws_cdk.pipelines.CodePipeline`) is a higher-level option: it self-mutates when you change the pipeline code and deploys `Stage`s in "waves".

| | GitHub Actions | CodePipeline + CodeBuild |
|---|---|---|
| Where it runs | GitHub-hosted or self-hosted runners | Inside the AWS account (VPC possible) |
| Auth to AWS | OIDC | IAM service roles (native) |
| Developer experience | Excellent, huge marketplace | Good, more AWS-console oriented |
| Compliance "builds must stay in our account" | Needs self-hosted runners (e.g. CodeBuild-hosted GitHub runners) | Native |
| Cost | Free minutes then per-minute | V2: per action-execution minute + CodeBuild per minute |

Note: **CodeBuild can act as a self-hosted GitHub Actions runner** (`runs-on: codebuild-<project>-${{ github.run_id }}-${{ github.run_attempt }}`) — GitHub workflow UX with builds running in the customer's AWS account/VPC.

### 2.4 Secrets handling in pipelines

| Secret type | Where it lives | How the pipeline uses it |
|---|---|---|
| AWS credentials | Nowhere (OIDC / IAM roles) | `configure-aws-credentials` |
| App secrets (DB password, API keys) | Secrets Manager in each env account | App reads at runtime or ECS `secrets`; pipeline never sees value |
| Third-party tokens for the build (e.g. private PyPI, SonarQube) | GitHub Environment secrets or Secrets Manager (CodeBuild `env.secrets-manager`) | Injected as masked env vars |
| Signing keys | KMS (asymmetric) | `kms:Sign` permission only |

Rules: never `echo` secrets, never pass them as CLI args (visible in process lists), never put them in CDK context / CloudFormation parameters in plain text, use `NoEcho` if unavoidable, and scan the repo for leaks (GitHub secret scanning / push protection, `gitleaks`).

### 2.5 Automated tests in the pipeline (test pyramid for GenAI apps)

```
                ▲ slow, expensive, few
               ╱ ╲   LLM eval (golden set, LLM-as-judge)   – stage, nightly
              ╱   ╲  E2E / smoke tests                      – after each deploy
             ╱     ╲ Integration tests (real AWS in dev)    – after dev deploy
            ╱       ╲ IaC tests (cdk assertions, cdk-nag)   – every PR
           ╱         ╲ Unit tests (mock Bedrock with stubs) – every PR
          ▔▔▔▔▔▔▔▔▔▔▔▔▔ + lint, type check, SAST, dependency & image scans
```

Mock Bedrock in unit tests with `botocore.stub.Stubber`:

```python
import io, json, boto3
from botocore.stub import Stubber
from app import summariser

def test_summarise_uses_model_output():
    client = boto3.client("bedrock-runtime", region_name="ap-south-1")
    stub = Stubber(client)
    stub.add_response("converse", {
        "output": {"message": {"role": "assistant", "content": [{"text": "Short summary"}]}},
        "stopReason": "end_turn",
        "usage": {"inputTokens": 10, "outputTokens": 3, "totalTokens": 13},
        "metrics": {"latencyMs": 100},
    })
    with stub:
        assert summariser.summarise(client, "long text") == "Short summary"
```

LLM evaluation gate (runs in stage):

```python
# tests/eval/run_eval.py — fail the pipeline if quality drops
import json, statistics, sys
from app.rag import answer
from app.judge import score   # e.g. LLM-as-judge or Bedrock model evaluation results

cases = [json.loads(l) for l in open("tests/eval/golden.jsonl")]
scores = [score(c["question"], answer(c["question"]), c["expected"]) for c in cases]
avg = statistics.mean(scores)
print(f"faithfulness={avg:.3f} on {len(cases)} cases")
sys.exit(0 if avg >= 0.85 else 1)
```

> ⚠️ **Cost warning**: Eval suites call real models. 200 cases × 3 calls (answer + judge) per pipeline run adds up — run full evals on stage/nightly, a small smoke set on PRs, and use a cheaper judge model where acceptable.

---

## Part 3 — Advanced / Production

### 3.1 Deployment strategies compared

| Strategy | How it works | Rollback speed | Cost | Risk |
|---|---|---|---|---|
| All-at-once | Replace everything | Slow (redeploy) | Lowest | Highest |
| Rolling | Replace in batches | Medium | Low | Medium |
| Blue/green | Full new environment (green), switch traffic at once | Instant (switch back) | 2× during deploy | Low |
| Canary | Send small % (e.g. 10%) to new version, wait, then 100% | Instant | Low | Lowest |
| Linear | Shift traffic in equal steps (10% every minute) | Instant | Low | Low |
| Feature flags | Deploy code dark, turn on for some users | Instant (flag off) | Low | Low — separates deploy from release |

### 3.2 Canary for Lambda (alias + CodeDeploy)

Lambda **versions** are immutable snapshots; an **alias** (`live`) points to a version and can split traffic between two versions. CodeDeploy shifts the weight and watches alarms.

SAM template:

```yaml
Transform: AWS::Serverless-2016-10-31
Resources:
  SummariseFn:
    Type: AWS::Serverless::Function
    Properties:
      Runtime: python3.12
      Handler: app.handler
      CodeUri: src/
      AutoPublishAlias: live
      DeploymentPreference:
        Type: Canary10Percent5Minutes
        Alarms:
          - !Ref ErrorsAlarm
          - !Ref LatencyAlarm
        Hooks:
          PreTraffic: !Ref PreTrafficHookFn
```

CDK equivalent:

```python
from aws_cdk import aws_codedeploy as cd, aws_lambda as _lambda, aws_cloudwatch as cw, Duration

fn = _lambda.Function(self, "Summarise", runtime=_lambda.Runtime.PYTHON_3_12,
                      handler="app.handler", code=_lambda.Code.from_asset("src"))
alias = _lambda.Alias(self, "Live", alias_name="live", version=fn.current_version)

errors = cw.Alarm(self, "CanaryErrors",
    metric=alias.metric_errors(period=Duration.minutes(1)),
    threshold=1, evaluation_periods=1)

cd.LambdaDeploymentGroup(self, "DG", alias=alias,
    deployment_config=cd.LambdaDeploymentConfig.CANARY_10PERCENT_5MINUTES,
    alarms=[errors], auto_rollback=cd.AutoRollbackConfig(deployment_in_alarm=True, failed_deployment=True))
```

API Gateway / event sources must invoke the **alias** ARN, not `$LATEST`.

### 3.3 Blue/green and canary for ECS

Two ways:
1. **ECS native blue/green** (released 2025): the ECS service itself manages blue and green task sets with two target groups, a production listener rule and an optional test listener rule, bake time, and **lifecycle hooks** (Lambda functions that can run tests at stages like post-test-traffic-shift). ECS has also added native **canary and linear** strategies. Check the ECS docs for current CloudFormation/CDK support.
2. **CodeDeploy** deployment controller (`deploymentController: CODE_DEPLOY`) with configs like `CodeDeployDefault.ECSCanary10Percent5Minutes`, `ECSLinear10PercentEvery1Minutes`, `ECSAllAtOnce` and `appspec.yaml`.

```
                ALB listener :443
          ┌──────────┴──────────┐
   90% ── │ TG-blue  (v1 tasks) │
   10% ── │ TG-green (v2 tasks) │   ← canary; alarms watched for 5 minutes
          └─────────────────────┘
   alarm fires → traffic back to 100% blue, green tasks stopped
   no alarm    → 100% green, blue kept for bake time, then terminated
```

Alarms to wire into automatic rollback:
- ALB `HTTPCode_Target_5XX_Count` / request count (error rate via metric math)
- `TargetResponseTime` p99
- Application metrics: LLM error rate, guardrail intervention rate spike, empty-answer rate

### 3.4 Rollback strategy (write it down!)

| Failure type | Detection | Rollback mechanism | Target time |
|---|---|---|---|
| Bad app code | Canary alarms | CodeDeploy/ECS auto rollback | < 5 min |
| Bad config (feature flag, prompt) | Error/quality metrics | AppConfig rollback or flag off | < 2 min |
| Bad infra change (IaC) | CFN failure | CFN automatic rollback; or redeploy previous commit | < 30 min |
| Bad DB migration | Errors after deploy | **Expand/contract** migrations (no destructive schema change in the same release) — roll forward | varies |
| Model behaviour change (new model version) | Eval metrics, user feedback | Pin model ID; switch back via config | < 5 min |

Principles:
- **Roll back the artifact, not the code**: redeploy the previous image digest/Lambda version. Keep the last N artifacts.
- **Database changes are not reversible by redeploy**: use expand → migrate → contract over multiple releases.
- **Prompts and model IDs are configuration**: version them (S3/AppConfig/Bedrock Prompt Management versions) so you can roll back without a code deploy.
- **Practise**: run a rollback drill before go-live with the customer's on-call team.

### 3.5 AWS AppConfig for safe config changes

AppConfig deploys configuration (feature flags, prompt templates, model IDs, thresholds) gradually with validators and automatic rollback on CloudWatch alarms. The app fetches config via the AppConfig agent/Lambda extension (cached).

```bash
aws appconfig start-deployment --application-id <app> --environment-id <env> \
  --configuration-profile-id <profile> --configuration-version 7 \
  --deployment-strategy-id AppConfig.Canary10Percent20Minutes
```

This separates **deploy** (code) from **release** (behaviour) — a key practice for GenAI where prompt tweaks are frequent.

### 3.6 Pipeline security & governance

- Separate **deploy roles per environment**, least-privilege, trusted only by matching OIDC `sub`.
- Protected `main` branch: required reviews, status checks, signed commits optionally.
- Artifact integrity: deploy by **image digest**; optionally sign images (AWS Signer / Notation) and verify.
- **SBOM** generation (e.g. `syft`) and storage per release for audit.
- Audit: CloudTrail shows `AssumeRoleWithWebIdentity` with the GitHub `sub` — you can answer "which workflow run deployed this?".
- Change management: many Indian banks/insurers require a change ticket ID — add it as a pipeline input and tag the deployment.

### 3.7 DORA metrics

Measure the delivery performance of the team you are helping:
- Deployment frequency
- Lead time for changes (commit → prod)
- Change failure rate
- Time to restore service (MTTR)

Show these before/after your engagement — a powerful story for the customer's leadership.

---

## Real-world FDE scenario

**Customer**: A private-sector bank in Mumbai ("NorthStar Bank") is launching a GenAI assistant for relationship managers. Their rules: (1) no static cloud credentials anywhere; (2) builds must run inside the bank's AWS accounts; (3) every prod change needs a change ticket and two approvers; (4) RBI audit wants evidence of who deployed what.

**Design**:
- Code in GitHub Enterprise. Workflows run on **CodeBuild-hosted GitHub Actions runners** inside the bank's tooling account VPC (meets rule 2) — developers keep the GitHub UX.
- OIDC roles per environment; prod role trusts only `repo:northstar/rm-assistant:environment:prod` (rule 1).
- GitHub Environment `prod` requires 2 reviewers from the CAB group and a `change_ticket` workflow input (rule 3). The ticket ID is added as a tag on the CloudFormation stack and as a deployment annotation in CloudWatch.
- CloudTrail Lake query proves who deployed: `AssumeRoleWithWebIdentity` events joined with GitHub run IDs (rule 4).
- ECS canary (10% for 10 minutes) with alarms on 5xx rate, p95 latency and **guardrail block rate**.
- Prompts in Bedrock Prompt Management with versions; the app reads the prompt version from AppConfig.

**Incident during week 3**: A prompt change made answers longer; latency p95 went from 4 s to 11 s. The AppConfig deployment (canary 10% for 20 minutes) triggered the latency alarm and **rolled back automatically** in 6 minutes. No customer complaints. The bank's CTO used this example in the steering committee.

**Trade-off**: CodeBuild-hosted runners cost more per minute than GitHub-hosted, and cold-start adds ~30-60 s per job. Accepted for compliance.

---

## Common mistakes & how to avoid them

| Mistake | Risk | Fix |
|---|---|---|
| Long-lived access keys in GitHub secrets | Key leak → account compromise | OIDC roles |
| OIDC trust with wildcard `sub` | Any repo/branch can deploy to prod | Pin repo + environment/branch |
| Forgetting `id-token: write` | "Credentials could not be loaded" | Add permission at workflow/job level |
| Rebuilding image per environment | Prod runs untested artifact | Build once, promote by digest |
| Deploying `$LATEST` Lambda | No rollback, no canary | Versions + aliases |
| No alarms tied to deployment | Bad deploy stays in prod | Canary + alarm-based auto rollback |
| Destructive DB migrations with app deploy | Can't roll back | Expand/contract pattern |
| Secrets echoed in logs | Leak | Masking, never print, use Secrets Manager at runtime |
| `cancel-in-progress: true` on deploy jobs | Half-applied CloudFormation | Don't cancel deploys |
| No smoke test after deploy | Broken release "succeeds" | Automated smoke test + health checks |
| LLM eval only manual | Silent quality regressions | Golden set eval gate in stage |
| Pipeline role with AdministratorAccess everywhere | Compromised pipeline = full takeover | Least privilege, separate roles per env |

## Best practices / strategies

1. **Trunk-based development** with short-lived branches + feature flags.
2. **Pipeline as code**, reviewed like app code.
3. **Fail fast**: lint and unit tests first, slow tests later.
4. **Immutable artifacts** tagged with git SHA, promoted across environments.
5. **Multi-account** environments; deploy roles assumed via OIDC per account.
6. **Progressive delivery** (canary/linear) with alarm-based auto rollback for anything user-facing.
7. **Treat prompts, model IDs and guardrail configs as versioned config** with their own safe rollout.
8. **Ephemeral preview environments** for PRs (deploy stack `App-pr-123`, destroy on merge) — great for demos, watch cost.
9. **Record deployments** as CloudWatch annotations / events so dashboards show "deploy happened here".
10. **Make rollback boring**: one command or one click, practised regularly.

---

## Hands-on labs

> ⚠️ Costs: GitHub Actions free minutes usually cover these labs. AWS cost is small (Lambda, CodeDeploy for Lambda is free). Delete stacks after.

### Lab 1 (Easy) — GitHub Actions OIDC to AWS

**Tasks**: Create the OIDC provider and a role trusted only by your repo's `main` branch. Write a workflow that runs `aws sts get-caller-identity` and lists S3 buckets. Then try from another branch and confirm it fails.

**Acceptance criteria**: Workflow on `main` prints the assumed role ARN; workflow on `feature/x` fails with `Not authorized to perform sts:AssumeRoleWithWebIdentity`.

**Cleanup**: delete role and OIDC provider (if not reused).

<details><summary>Solution</summary>

```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com

cat > trust.json <<EOF
{"Version":"2012-10-17","Statement":[{"Effect":"Allow",
 "Principal":{"Federated":"arn:aws:iam::$ACCOUNT:oidc-provider/token.actions.githubusercontent.com"},
 "Action":"sts:AssumeRoleWithWebIdentity",
 "Condition":{"StringEquals":{
   "token.actions.githubusercontent.com:aud":"sts.amazonaws.com",
   "token.actions.githubusercontent.com:sub":"repo:<you>/<repo>:ref:refs/heads/main"}}}]}
EOF
aws iam create-role --role-name gh-lab --assume-role-policy-document file://trust.json
aws iam attach-role-policy --role-name gh-lab --policy-arn arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess
```

```yaml
name: oidc-lab
on: [push, workflow_dispatch]
permissions: {id-token: write, contents: read}
jobs:
  whoami:
    runs-on: ubuntu-latest
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with: {role-to-assume: "arn:aws:iam::<ACCOUNT>:role/gh-lab", aws-region: ap-south-1}
      - run: aws sts get-caller-identity && aws s3 ls
```

Cleanup: `aws iam detach-role-policy ...`, `aws iam delete-role --role-name gh-lab`, `aws iam delete-open-id-connect-provider --open-id-connect-provider-arn <arn>`.
</details>

### Lab 2 (Medium) — CI with tests, CDK synth and cdk-nag

**Tasks**: For your Module 2.10 CDK project, create a PR workflow that runs ruff, pytest (app + infra), `cdk synth` with cdk-nag, and posts `cdk diff` output (against dev) as a PR comment.

**Acceptance criteria**: PR shows a green check; a PR that disables bucket encryption fails due to a test/cdk-nag.

**Cleanup**: none.

<details><summary>Solution</summary>

```yaml
name: pr
on: pull_request
permissions: {id-token: write, contents: read, pull-requests: write}
jobs:
  check:
    runs-on: ubuntu-latest
    environment: dev
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.12", cache: pip}
      - run: pip install -r infra/requirements.txt -r requirements-dev.txt && npm i -g aws-cdk
      - run: ruff check . && pytest -q
      - run: cd infra && cdk synth --quiet
      - uses: aws-actions/configure-aws-credentials@v4
        with: {role-to-assume: "arn:aws:iam::111111111111:role/gh-deploy-dev", aws-region: ap-south-1}
      - run: cd infra && cdk diff App-dev --no-color > ../diff.txt 2>&1 || true
      - run: gh pr comment ${{ github.event.pull_request.number }} --body-file <(printf '```\n'; head -c 60000 diff.txt; printf '\n```')
        env: {GH_TOKEN: "${{ github.token }}"}
```

Note: the dev role's trust must include `environment:dev`. PRs from forks don't get OIDC tokens with write permissions by default — good.
</details>

### Lab 3 (Medium) — Lambda canary with automatic rollback

**Tasks**: Deploy the CDK Lambda + alias + `LambdaDeploymentGroup` (3.2). Deploy v2 that throws errors on 50% of calls while you invoke the alias in a loop. Observe CodeDeploy roll back.

**Acceptance criteria**: CodeDeploy deployment status `Stopped`/`Failed` with rollback; alias points back to the old version.

**Cleanup**: `cdk destroy`.

<details><summary>Solution</summary>

```python
# src/app.py v2
import random
def handler(event, context):
    if random.random() < 0.5:
        raise RuntimeError("bad release")
    return {"ok": True}
```

```bash
cdk deploy &               # starts CodeDeploy canary
while true; do aws lambda invoke --function-name <fn>:live /dev/null --query FunctionError; sleep 1; done
aws deploy list-deployments --application-name <app> --deployment-group-name <dg>
aws deploy get-deployment --deployment-id <id> --query 'deploymentInfo.[status,rollbackInfo]'
aws lambda get-alias --function-name <fn> --name live
```

The CloudFormation stack update also fails and rolls back because CodeDeploy reports failure. Make the alarm sensitive enough for the lab (`threshold=1`, 1-minute period).
</details>

### Lab 4 (Hard) — Multi-environment pipeline with approvals and smoke tests

**Tasks**: Implement `deploy.yml` + `_deploy.yml` (2.2) with GitHub Environments `dev`, `prod` (same AWS account is OK for the lab, different stack names). Require a reviewer for `prod`. Promote the same image tag.

**Acceptance criteria**: Merge to main deploys dev automatically, waits for approval, then deploys prod with the **same** image digest (verify via `aws ecs describe-task-definition`).

**Cleanup**: `cdk destroy App-dev App-prod`; delete ECR images.

<details><summary>Solution</summary>

Configure in GitHub: Settings → Environments → `prod` → Required reviewers → yourself; Deployment branches → `main` only. Create roles `gh-deploy-dev` (sub `...:environment:dev`) and `gh-deploy-prod` (sub `...:environment:prod`).

Verify same image:

```bash
for e in dev prod; do
  TD=$(aws ecs describe-services --cluster <c-$e> --services <s-$e> --query 'services[0].taskDefinition' --output text)
  aws ecs describe-task-definition --task-definition $TD --query 'taskDefinition.containerDefinitions[0].image'
done
```

For stricter promotion, resolve the digest once in `build` (`aws ecr describe-images --query 'imageDetails[0].imageDigest'`) and pass `repo@sha256:...` to all environments.
</details>

### Lab 5 (Hard) — LLM evaluation gate

**Tasks**: Create 20 golden Q&A pairs for a small RAG/prompt app. Write `run_eval.py` that uses a Bedrock model as judge (score 0-1 for correctness). Add a stage job that fails below 0.8. Introduce a bad prompt change and watch the pipeline block it.

**Acceptance criteria**: Good prompt passes; bad prompt fails the gate; the job logs per-case scores and total tokens used.

**Cleanup**: none (just watch Bedrock cost: ~40 model calls per run).

<details><summary>Solution</summary>

```python
import json, boto3, re
brt = boto3.client("bedrock-runtime")
JUDGE = "anthropic.claude-3-haiku-20240307-v1:0"

def score(question, answer, expected) -> float:
    prompt = (f"Question: {question}\nExpected: {expected}\nAnswer: {answer}\n"
              "Rate if Answer is factually consistent with Expected. Reply only with a number 0 to 1.")
    r = brt.converse(modelId=JUDGE, messages=[{"role": "user", "content": [{"text": prompt}]}],
                     inferenceConfig={"maxTokens": 5, "temperature": 0})
    m = re.search(r"[01](?:\.\d+)?", r["output"]["message"]["content"][0]["text"])
    return float(m.group()) if m else 0.0
```

Tips: set `temperature=0`, keep the judge prompt versioned, log failures as a JUnit report so CI shows them, and spot-check judge accuracy manually (LLM judges can be wrong). Amazon Bedrock also offers managed model/RAG evaluation jobs for larger suites.
</details>

---

## Interview questions

<details><summary>1. How does GitHub Actions authenticate to AWS without access keys?</summary>

Through OIDC: AWS IAM has an OIDC identity provider for `token.actions.githubusercontent.com`. The workflow (with `id-token: write`) requests a signed JWT; `configure-aws-credentials` calls `AssumeRoleWithWebIdentity`. STS validates the signature, audience (`sts.amazonaws.com`) and the role trust policy conditions on `sub` (repo + branch/environment), then returns temporary credentials (~1 h).
</details>

<details><summary>2. Blue/green vs canary — what's the difference and when to use each?</summary>

Blue/green runs two full environments and switches all traffic at once with instant switch-back; good when you need full pre-production validation on the green stack (test listener) and can afford double capacity briefly. Canary sends a small % of real traffic to the new version for a period, watched by alarms, then shifts the rest; minimises blast radius. Both support fast rollback; canary catches issues that only appear with real traffic.
</details>

<details><summary>3. How do you design rollback for a release with a database schema change?</summary>

Use expand/contract: release 1 adds new columns/tables (backward-compatible), app writes both; migrate data; release 2 reads new; release 3 removes old. Each step can be rolled back by redeploying the previous artifact because the schema supports both versions. Never combine destructive migrations with app deploys.
</details>

<details><summary>4. What's "build once, deploy many" and why does it matter?</summary>

Build a single immutable artifact (image digest, zip) and promote it through all environments with environment-specific config injected at deploy/runtime. It guarantees prod runs exactly what was tested, makes rollback simple, and avoids "works in stage" drift.
</details>

<details><summary>5. How would you add quality gates for a GenAI app in CI/CD?</summary>

Unit tests with stubbed model clients; prompt/template tests; golden-set evaluation in stage using metrics like correctness/faithfulness with LLM-as-judge or Bedrock evaluation jobs; guardrail tests (prompt injection, PII); latency/token budget checks; canary in prod watching error rate, latency, guardrail interventions and user feedback; versioned prompts/model IDs for instant rollback.
</details>

<details><summary>6. GitHub Actions or CodePipeline for a customer?</summary>

Depends on the customer's existing tools and compliance. GitHub Actions: better developer UX, ecosystem; use OIDC; for "builds must run in our account", use CodeBuild-hosted runners or self-hosted runners. CodePipeline/CodeBuild: native AWS IAM, runs in-account/VPC, integrates with CodeDeploy, CDK Pipelines for multi-account. Choose what the customer's team will maintain.
</details>

<details><summary>7. How do you protect the pipeline itself from being an attack path?</summary>

Least-privilege per-environment deploy roles with precise OIDC trust; protected branches and environments with reviewers; pinned action SHAs; minimal workflow permissions; no secrets in logs; dependency/image scanning; signed artifacts and deploy-by-digest; CloudTrail auditing; separate tooling account; restrict who can edit workflow files (CODEOWNERS).
</details>

<details><summary>8. What are Lambda versions and aliases, and why do they matter for deployments?</summary>

A version is an immutable snapshot of code + config; an alias is a named pointer to a version that can split traffic between two versions with weights. Callers invoke the alias; CodeDeploy shifts weights gradually (canary/linear) and rolls back by pointing the alias to the old version.
</details>

## Self-check

1. Which workflow permission is required for OIDC?
2. What OIDC claim do you restrict in the IAM trust policy to limit which repo/environment can deploy?
3. Name two CodeDeploy predefined configurations for Lambda.
4. Why shouldn't you cancel an in-progress deployment job?
5. What AWS service lets you roll out feature flags/prompt config gradually with alarm rollback?

<details><summary>Answers</summary>

1. `id-token: write`.
2. `token.actions.githubusercontent.com:sub` (plus `aud`).
3. e.g. `Canary10Percent5Minutes`, `Linear10PercentEvery1Minute`, `AllAtOnce`.
4. It can leave CloudFormation/CodeDeploy in a half-applied state requiring manual recovery.
5. AWS AppConfig.
</details>

## Further reading

- Configuring OpenID Connect in AWS (GitHub Docs) — https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services
- GitHub Actions security hardening — https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions
- GitHub deployment environments — https://docs.github.com/en/actions/managing-workflow-runs-and-deployments/managing-deployments/managing-environments-for-deployment
- aws-actions/configure-aws-credentials — https://github.com/aws-actions/configure-aws-credentials
- IAM OIDC identity providers — https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html
- AWS CodePipeline User Guide — https://docs.aws.amazon.com/codepipeline/latest/userguide/welcome.html
- CodeBuild buildspec reference — https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html
- CodeBuild-hosted GitHub Actions runners — https://docs.aws.amazon.com/codebuild/latest/userguide/action-runner.html
- CodeDeploy deployment configurations — https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-configurations.html
- ECS deployment types (rolling, blue/green, canary, linear) — https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-types.html
- SAM gradual deployments — https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/automating-updates-to-serverless-apps.html
- CDK Pipelines — https://docs.aws.amazon.com/cdk/v2/guide/cdk_pipeline.html
- AWS AppConfig — https://docs.aws.amazon.com/appconfig/latest/userguide/what-is-appconfig.html
