# Module 1.8 — Git & GitHub

> Phase 1 · Foundations | Level: Beginner → Advanced | Est. time: 10 hours

## Why this matters for an FDE

As an FDE you rarely work alone. You push code into the customer's repositories, follow their branching rules, open pull requests that their engineers review, and hand over a clean history they can maintain. You will also rescue situations: a teammate force-pushed over `main`, a secret was committed, a merge conflict blocks a demo in one hour. Git skill is visible in every interaction with the customer's team. A tidy PR with a clear description and green CI builds trust faster than any slide deck.

## Learning objectives

- [ ] Explain Git's model: working tree, staging area, commits, branches, remotes
- [ ] Use everyday commands confidently: `status`, `add`, `commit`, `log`, `diff`, `switch`, `restore`
- [ ] Branch, merge, rebase and choose between merge and rebase
- [ ] Resolve merge conflicts calmly
- [ ] Follow a PR workflow on GitHub with reviews and protected branches
- [ ] Choose a branching strategy (trunk-based, GitHub Flow, GitFlow) for a team
- [ ] Write Conventional Commits and use them for changelogs and versions
- [ ] Write GitHub Actions workflows for CI (lint, test, build) with secure AWS access via OIDC
- [ ] Recover from mistakes with `reflog`, `revert`, `reset`, and remove leaked secrets

---

## Part 1 — Basics

### 1.1 What Git is

Git is a **version control system**: it records snapshots of your project over time, so you can see who changed what and why, go back, and work in parallel safely.

**Analogy:** a video game with save points. Each **commit** is a save point. A **branch** is a separate storyline where you can try something risky without losing the main game. **Merging** brings the storylines together.

Git is **distributed**: every clone has the full history. GitHub (or GitLab, CodeCommit, Bitbucket) is a **remote** server where the team shares commits and reviews them.

### 1.2 The three areas

```
 Working tree  --git add-->  Staging area (index)  --git commit-->  Repository (.git)
   (your files)                (next commit draft)                    (history)
```

- **Working tree:** files on disk you edit.
- **Staging area:** what will go into the next commit. Lets you commit only part of your changes.
- **Repository:** the committed history.

### 1.3 Setup

```bash
git --version
git config --global user.name "Ravi Kumar"
git config --global user.email "ravi@example.com"
git config --global init.defaultBranch main
git config --global pull.rebase true          # rebase local commits on pull (cleaner history)
git config --global core.autocrlf input       # macOS/Linux; on Windows use: true
git config --global --list
```

Authenticate to GitHub with the GitHub CLI (simplest) or SSH keys:

```bash
gh auth login
# or SSH:
ssh-keygen -t ed25519 -C "ravi@example.com"
# add ~/.ssh/id_ed25519.pub in GitHub → Settings → SSH and GPG keys
ssh -T git@github.com
```

### 1.4 Everyday commands

```bash
mkdir ticket-bot && cd ticket-bot
git init
echo "# Ticket Bot" > README.md
git status                       # what changed?
git add README.md                # stage
git commit -m "docs: add readme" # save point
git log --oneline --graph --decorate --all
```

Output:

```
* 3f2a1c9 (HEAD -> main) docs: add readme
```

| Task | Command |
|------|---------|
| See changes not yet staged | `git diff` |
| See staged changes | `git diff --staged` |
| Stage part of a file interactively | `git add -p` |
| Unstage a file | `git restore --staged app.py` |
| Discard local changes in a file | `git restore app.py` (careful: destructive) |
| Rename / delete tracked file | `git mv a b`, `git rm file` |
| Show a commit | `git show <sha>` |
| Who changed this line? | `git blame app.py` |
| Search history for a string | `git log -S "invoke_model" --oneline` |
| Temporarily shelve work | `git stash push -m "wip"`, `git stash pop` |

### 1.5 .gitignore

Never commit virtual environments, secrets, build outputs or large data.

```gitignore
# Python
__pycache__/
*.py[cod]
.venv/
.pytest_cache/
.mypy_cache/
.ruff_cache/
dist/
*.egg-info/

# Secrets and local config
.env
*.pem
credentials.json

# Data and notebooks output
data/raw/
*.parquet
.ipynb_checkpoints/

# IDE / OS
.vscode/
.idea/
.DS_Store
```

If a file was already committed, `.gitignore` does not remove it. Run `git rm --cached .env` and commit.

### 1.6 Remotes: clone, fetch, pull, push

```bash
git clone git@github.com:acme/ticket-bot.git
git remote -v                        # origin -> the GitHub URL
git fetch origin                     # download new commits, do not change your files
git pull                             # fetch + integrate (rebase, given our config)
git push -u origin feature/classify  # first push of a branch; -u sets upstream
git push                             # later pushes
```

`fetch` is always safe. `pull` changes your branch. When unsure, `fetch` and look first: `git log --oneline main..origin/main`.

---

## Part 2 — Intermediate

### 2.1 Branches

A branch is just a **movable pointer to a commit**. Creating one is instant and cheap.

```bash
git switch -c feature/bedrock-classifier   # create and switch
# ... edit, add, commit ...
git switch main
git branch -vv                             # list with upstream info
git branch -d feature/bedrock-classifier   # delete merged branch
```

`HEAD` = "where you are now" — normally pointing to a branch.

Branch naming conventions (agree with the customer team):

```
feature/<ticket-id>-short-desc     feature/AI-142-streaming-chat
fix/<ticket-id>-short-desc         fix/AI-150-timeout-on-large-pdf
chore/upgrade-boto3
docs/runbook-throttling
```

### 2.2 Merge vs rebase

Both integrate changes from one branch into another. They differ in the **history** they produce.

**Merge** creates a new "merge commit" with two parents. History shows exactly what happened, including parallel work.

```
      A---B---C  feature
     /         \
D---E---F---G---M  main      (M = merge commit)
```

**Rebase** re-applies your commits on top of the latest target, creating **new commits** (new SHAs). History becomes a straight line.

```
Before:        A---B---C feature            After rebase onto main:
              /                                             A'--B'--C' feature
         D---E---F---G main                                /
                                             D---E---F---G main
```

```bash
# update your feature branch with the latest main
git switch feature/bedrock-classifier
git fetch origin
git rebase origin/main          # replay your commits on top of main
# if conflicts: fix, git add <file>, git rebase --continue   (or git rebase --abort)
git push --force-with-lease     # required because SHAs changed
```

| | Merge | Rebase |
|---|-------|--------|
| History | True, non-linear | Clean, linear |
| Rewrites commits | No | Yes (new SHAs) |
| Safe on shared branches | Yes | **No** — only on your own branches |
| Conflict resolution | Once | Possibly once per replayed commit |
| Typical use | Merging PRs into `main` (merge commit or squash) | Updating your feature branch; cleaning up before PR |

**The golden rule of rebase:** never rebase commits that others have already based work on (for example `main`). Rebasing your own feature branch is fine.

`--force-with-lease` is the safe force push: it refuses if someone else pushed to the branch since you last fetched. Never use plain `--force` on shared branches.

**Interactive rebase** — clean up before review:

```bash
git rebase -i origin/main
```

```
pick 1a2b3c4 feat: add bedrock client
pick 5d6e7f8 wip
pick 9a0b1c2 fix typo
pick 3d4e5f6 feat: add classification endpoint

# change to:
pick 1a2b3c4 feat: add bedrock client
fixup 5d6e7f8 wip
fixup 9a0b1c2 fix typo
pick 3d4e5f6 feat: add classification endpoint
```

`fixup` folds a commit into the previous one; `squash` does the same but lets you edit the message; `reword` edits a message; `drop` removes a commit. Tip: `git commit --fixup <sha>` then `git rebase -i --autosquash` automates this.

**GitHub merge options for PRs:**

| Option | Result | When |
|--------|--------|------|
| Create a merge commit | All commits + merge commit | Want full detail |
| Squash and merge | One commit per PR on `main` | Most teams; clean history; PR title becomes the commit message |
| Rebase and merge | PR commits replayed linearly | Teams that curate commits carefully |

### 2.3 Resolving merge conflicts

A conflict happens when two branches change the **same lines** (or one deletes a file the other edits). Git cannot guess, so it asks you.

```bash
git switch main && git pull
git switch feature/prompt-v2
git rebase main
# CONFLICT (content): Merge conflict in app/prompts.py
git status        # shows "both modified: app/prompts.py"
```

The file contains markers:

```python
SYSTEM_PROMPT = (
<<<<<<< HEAD
    "You are a support assistant for Acme Bank. Answer in under 120 words."
=======
    "You are a helpful assistant for Acme Bank. Always cite the policy section."
>>>>>>> 4c1d2e3 (feat: require policy citations)
)
```

During a **rebase**, `HEAD` (top) is the branch you are rebasing **onto** (main), and the bottom is **your** commit being replayed. During a **merge**, `HEAD` is your current branch. This confuses everyone once — read the labels.

Resolve by writing the correct final content (often a combination), then:

```python
SYSTEM_PROMPT = (
    "You are a support assistant for Acme Bank. Answer in under 120 words. "
    "Always cite the policy section."
)
```

```bash
git add app/prompts.py
git rebase --continue          # or: git merge --continue / git commit for merges
# run tests before pushing!
pytest -q
git push --force-with-lease
```

Tips:
- `git config --global merge.conflictstyle zdiff3` shows the common ancestor too — much easier decisions.
- Use your editor's merge tool (VS Code shows "Accept Current / Incoming / Both").
- `git checkout --ours file` / `--theirs file` to take one side entirely (meaning flips in rebase!).
- Prevent conflicts: small PRs, merge often, avoid mass reformatting mixed with logic changes.

### 2.4 Pull request workflow

1. Create a branch from up-to-date `main`.
2. Commit small, logical changes with clear messages.
3. Push and open a PR (`gh pr create --fill` or the web UI). Use a **draft PR** early for visibility.
4. CI runs (lint, type check, tests, security scan).
5. Reviewers comment; you push fixes (new commits are fine during review).
6. Update with `main` if required; resolve conflicts.
7. Approval + green checks → merge (usually squash) → delete branch.
8. Deployment pipeline takes over.

**A good PR description:**

```markdown
## What
Add streaming endpoint `POST /v1/chat/stream` using Bedrock ConverseStream (SSE).

## Why
Agents waited ~12 s for full answers. Streaming gives first token in < 1 s (AI-142).

## How
- New `BedrockLLM.stream()` bridging boto3 stream to asyncio via a queue
- SSE events: token, done (with usage), error
- Stops generation when the client disconnects

## Testing
- Unit tests with FakeLLM (6 new), including disconnect and error paths
- Manual: `curl -N` against dev; screenshot of time-to-first-token in the dashboard

## Risks / rollout
Behind feature flag `chat_streaming`. ALB idle timeout raised to 120 s.
```

**Reviewing others' code** (you will do this for customers too): be kind and specific, separate "must fix" from "nit", ask questions instead of commanding, and approve when it is good enough — not perfect.

```bash
gh pr list
gh pr checkout 57          # test a colleague's PR locally
gh pr review 57 --approve -b "LGTM, tested locally with sample tickets"
gh pr merge 57 --squash --delete-branch
```

### 2.5 Protected branches and repository settings

Configure on `main` (GitHub → Settings → Rules / Branch protection):

- Require pull request reviews (1–2 approvals), dismiss stale approvals on new commits.
- Require status checks to pass (CI jobs) and branch to be up to date.
- Require linear history (if the team squashes/rebases).
- Block force pushes and deletions.
- Require signed commits (regulated customers).
- `CODEOWNERS` file to auto-request reviews:

```
# .github/CODEOWNERS
*                 @acme/platform-team
/app/prompts/     @acme/ai-team
/infra/           @acme/cloud-team
```

### 2.6 Branching strategies

| Strategy | How it works | Good for | Weakness |
|----------|-------------|----------|----------|
| **Trunk-based** | Everyone merges small changes to `main` daily; feature flags hide unfinished work | High-performing teams with strong CI/CD | Needs discipline, good tests, feature flags |
| **GitHub Flow** | Short-lived feature branches → PR → `main` → deploy | Most web services, FDE projects | Release management for multiple versions is manual |
| **GitFlow** | `develop`, `feature/*`, `release/*`, `hotfix/*`, `main` | Versioned products with scheduled releases (mobile apps, on-prem software) | Heavy; long-lived branches cause big merges |
| Release branches | `main` + `release/1.4` cut for stabilisation | Supporting multiple versions | Back-porting fixes |

FDE default: **GitHub Flow with short-lived branches** (hours to 2 days), squash merges, and feature flags. Adapt to the customer's existing process — do not fight it in week one.

### 2.7 Conventional Commits

A simple, machine-readable message format:

```
<type>(<optional scope>): <short summary in imperative mood>

<optional body: why, not how>

<optional footer: BREAKING CHANGE: ..., Refs: AI-142>
```

| Type | Use for | SemVer impact |
|------|---------|---------------|
| `feat` | New feature | minor |
| `fix` | Bug fix | patch |
| `docs` | Documentation | none |
| `refactor` | Code change, no behaviour change | none |
| `perf` | Performance | patch |
| `test` | Tests only | none |
| `build` / `ci` | Build system, CI config | none |
| `chore` | Maintenance | none |
| `feat!` or `BREAKING CHANGE:` footer | Incompatible API change | **major** |

Examples:

```
feat(chat): stream bedrock responses over SSE
fix(classifier): retry on ThrottlingException with jitter
docs(runbook): add steps for Bedrock quota increase
refactor(db)!: rename tickets.priority to severity

BREAKING CHANGE: API field `priority` renamed to `severity`.
Refs: AI-188
```

Benefits: auto-generated changelogs and version bumps (release-please, semantic-release), easier review, easier `git log` searching.

---

## Part 3 — Advanced / Production

### 3.1 Undoing things safely

| Situation | Command | Rewrites history? |
|-----------|---------|-------------------|
| Fix the last commit message / add a forgotten file (not pushed) | `git commit --amend` | Yes |
| Undo a pushed commit on a shared branch | `git revert <sha>` (creates an inverse commit) | No — **safe** |
| Move branch back, keep changes in working tree | `git reset --soft HEAD~1` / `--mixed` | Yes |
| Move branch back, **discard** changes | `git reset --hard HEAD~1` | Yes — destructive |
| "I lost a commit!" | `git reflog` then `git switch -c rescue <sha>` | No |
| Bring one commit to another branch | `git cherry-pick <sha>` | No (new commit) |
| Find which commit introduced a bug | `git bisect` | No |

**reflog** records every place `HEAD` has been for ~90 days. It saves you after a bad reset or rebase:

```bash
git reflog
# 9c1e2f3 HEAD@{0}: reset: moving to HEAD~3
# 7a8b9c0 HEAD@{1}: commit: feat: add retry
git reset --hard 7a8b9c0         # go back to before the mistake
```

**bisect** — binary search for the bad commit:

```bash
git bisect start
git bisect bad                    # current commit is broken
git bisect good v1.3.0            # this tag was fine
# Git checks out a middle commit; run tests, then mark:
git bisect good   # or: git bisect bad
# ...repeat until Git prints "<sha> is the first bad commit"
git bisect run pytest -q tests/test_classifier.py   # fully automatic
git bisect reset
```

### 3.2 A secret was committed — what now?

1. **Rotate the secret immediately** (revoke the key in AWS IAM / the provider). Assume it is compromised the moment it was pushed — bots scan GitHub within minutes.
2. Remove it from the code; use environment variables / Secrets Manager.
3. If required, purge from history with `git filter-repo` (or BFG), force-push, and ask everyone to re-clone. GitHub support can clear cached views.
4. Prevent recurrence: enable **GitHub secret scanning + push protection**, add a pre-commit hook (e.g. `gitleaks`), and use OIDC instead of long-lived AWS keys in CI.

```bash
pip install git-filter-repo
git filter-repo --path config/secrets.json --invert-paths
git push origin --force --all
```

Rotating is the real fix. History rewriting is only cleanup.

### 3.3 Tags and releases

```bash
git tag -a v1.4.0 -m "Streaming chat, retry improvements"
git push origin v1.4.0
gh release create v1.4.0 --generate-notes
```

Use **SemVer**: `MAJOR.MINOR.PATCH`. Container images and Lambda versions should reference the tag or commit SHA — never just `latest`.

### 3.4 GitHub Actions basics

GitHub Actions runs **workflows** (YAML in `.github/workflows/`) on **events** (push, pull_request, schedule, manual). A workflow has **jobs**; each job runs on a **runner** and has **steps** (shell commands or reusable **actions**).

```yaml
# .github/workflows/ci.yml
name: CI

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read                 # least privilege by default

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true       # cancel older runs for the same branch

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    strategy:
      matrix:
        python-version: ["3.11", "3.12"]
    steps:
      - uses: actions/checkout@v4

      - uses: astral-sh/setup-uv@v3
        with:
          enable-cache: true

      - name: Set up Python
        run: uv python install ${{ matrix.python-version }}

      - name: Install dependencies
        run: uv sync --frozen --all-extras

      - name: Lint and format check
        run: |
          uv run ruff check .
          uv run ruff format --check .

      - name: Type check
        run: uv run mypy src

      - name: Tests
        run: uv run pytest -q --junitxml=report.xml

      - name: Upload test report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: test-report-${{ matrix.python-version }}
          path: report.xml
```

Key concepts:

| Concept | Meaning |
|---------|---------|
| `on` | Trigger events (`push`, `pull_request`, `workflow_dispatch`, `schedule`) |
| `jobs.<id>.needs` | Job dependencies (build → deploy) |
| `matrix` | Run the same job with different parameters |
| `secrets.X` / `vars.X` | Encrypted secrets / plain config variables |
| `environment` | Named target (staging/prod) with protection rules and required reviewers |
| `permissions` | Scopes of the automatic `GITHUB_TOKEN` — keep minimal |
| Caching | `actions/cache` or built-in caching in setup actions |
| Artifacts | Files passed between jobs or kept for download |

### 3.5 Deploying to AWS securely with OIDC

Do **not** store long-lived AWS access keys in GitHub secrets. Use **OpenID Connect (OIDC)**: GitHub issues a short-lived token; AWS IAM trusts it for a specific repository and branch, and returns temporary credentials.

IAM role trust policy (created once by the cloud team):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
        "token.actions.githubusercontent.com:sub": "repo:acme/ticket-bot:environment:production"
      }
    }
  }]
}
```

Deploy workflow:

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

permissions:
  id-token: write          # needed for OIDC
  contents: read

jobs:
  build-and-push:
    runs-on: ubuntu-latest
    environment: production        # requires approval if configured
    steps:
      - uses: actions/checkout@v4

      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/gha-ticket-bot-deploy
          aws-region: ap-south-1

      - id: ecr
        uses: aws-actions/amazon-ecr-login@v2

      - name: Build and push image
        env:
          REGISTRY: ${{ steps.ecr.outputs.registry }}
        run: |
          IMAGE="$REGISTRY/ticket-bot:${GITHUB_SHA::12}"
          docker build -t "$IMAGE" .
          docker push "$IMAGE"
          echo "image=$IMAGE" >> "$GITHUB_OUTPUT"
```

Security practices for Actions:

- Pin third-party actions to a **full commit SHA** (tags can be moved): `uses: some/action@<40-char-sha>`.
- Set `permissions:` explicitly; default to `contents: read`.
- Be careful with `pull_request_target` — it runs with secrets on untrusted code from forks.
- Never `echo` secrets; GitHub masks known secrets but not derived values.
- Use environments with required reviewers for production.
- Enable Dependabot for dependency and action updates.

### 3.6 Monorepo vs polyrepo, and large files

| | Monorepo | Polyrepo |
|---|----------|----------|
| Pros | Atomic changes across services, shared tooling | Clear ownership, simpler CI per repo |
| Cons | Needs path-based CI (`paths:` filters), bigger clones | Cross-repo changes are hard, version drift |

Large files (model weights, datasets): do **not** commit them. Use S3 (with versioning) and reference by URI, or Git LFS for moderate binary assets.

### 3.7 Useful advanced commands

```bash
git log --oneline --graph --all -20            # visual history
git log --author="ravi" --since="2 weeks ago"  # filter
git diff main...feature/x                      # changes on feature since it branched
git range-diff main@{1} main feature           # compare two versions of a rebased branch
git worktree add ../hotfix main                # second working dir, no stash needed
git sparse-checkout set services/chat          # only check out part of a monorepo
git commit -S -m "..."                         # signed commit
git shortlog -sn                               # contributors by commit count
git clean -fdx -n                              # preview deleting untracked files (-n = dry run)
```

---

## Real-world FDE scenario

**Customer:** A pharmaceutical company's internal "regulatory document assistant". Their team: 4 engineers, a GitFlow process with long-lived `develop` and monthly releases. The FDE joins to add RAG and streaming in 6 weeks.

**Week 1 observations:** `develop` was 180 commits ahead of `main`; release merges took 2 days of conflict resolution; CI ran only nightly; AWS access keys were stored as GitHub secrets; one engineer pushed directly to `develop`.

**Decisions and actions:**

1. **Did not force a new process on day 1.** The FDE worked within GitFlow but kept feature branches short (≤ 2 days) and rebased daily on `develop`, so their PRs never conflicted badly.
2. **CI on every PR** (ruff, mypy, pytest with moto, 6 minutes) and branch protection on `develop` and `main` with required checks and one approval. Direct pushes stopped.
3. **OIDC for AWS.** Replaced stored access keys with an IAM role restricted to `repo:pharma/reg-assistant:environment:staging|production`. The security team closed an audit finding the same week.
4. **Conventional Commits + release-please.** Changelogs became automatic — important because regulated releases need documented change history for validation.
5. **Secret incident.** A contractor committed a vendor API key in a notebook. The FDE led the response: revoked the key within 20 minutes, rotated it in Secrets Manager, removed the file with `git filter-repo`, and enabled push protection and a `gitleaks` pre-commit hook.
6. **Proposal for later:** after 4 weeks of smooth PRs, the team agreed to move to GitHub Flow + release tags with feature flags. Release prep dropped from 2 days to 1 hour.

Lesson: the FDE improved the team's way of working step by step, with evidence, while still shipping features.

---

## Common mistakes & how to avoid them

| Mistake | Effect | Fix |
|---------|--------|-----|
| Committing `.env`, keys, `.venv`, data files | Leaks, huge repos | `.gitignore` from day one; secret scanning + push protection |
| Rebasing / force-pushing shared branches | Teammates lose work, confusing history | Only rebase your own branches; `--force-with-lease` |
| Giant PRs (2,000+ lines) | Slow, shallow reviews; conflicts | Small PRs; stack them; feature flags |
| Messages like "fix", "wip", "update" | History useless for debugging | Conventional Commits; squash WIP commits |
| Resolving conflicts without running tests | Broken `main` | Always test after resolving |
| `git reset --hard` without checking | Lost work | `git stash` first; `reflog` to recover |
| Long-lived feature branches | Painful merges | Merge/rebase daily; trunk-based where possible |
| Long-lived AWS keys in CI secrets | Credential theft risk | GitHub OIDC + IAM role with tight `sub` condition |
| Actions pinned to mutable tags | Supply-chain attack risk | Pin to commit SHA; Dependabot updates |
| Mixing reformatting and logic changes | Unreadable diffs, conflicts | Separate formatting-only PR (and `.git-blame-ignore-revs`) |

## Best practices / strategies

- Commit early, commit often locally; clean up with interactive rebase before opening a PR.
- One logical change per commit; one purpose per PR; aim for < 400 changed lines.
- Pull/rebase from `main` at least daily on active branches.
- Write PR descriptions for a reader who has no context: what, why, how, testing, risk.
- Protect `main`: reviews, required checks, no force pushes.
- Make CI fast (< 10 minutes) — slow CI encourages skipping it.
- Use `git revert` on shared branches; never rewrite published history.
- Tag releases and deploy by immutable SHA/tag.
- Use OIDC for cloud access from CI; least-privilege `permissions:` in workflows.
- Learn `reflog`, `bisect` and `--force-with-lease` — they turn panics into 2-minute fixes.

---

## Hands-on labs

### Lab 1 (Easy) — First repository

Create a repository `ticket-bot` with a README, a `.gitignore` for Python, and a `classifier.py`. Make 3 commits using Conventional Commits. Push to a new GitHub repo with `gh repo create`.

**Acceptance criteria:** `git log --oneline` shows 3 well-formed messages; `.venv` and `.env` are ignored (verify with `git status --ignored`); the repo is visible on GitHub.

<details><summary>Solution</summary>

```bash
mkdir ticket-bot && cd ticket-bot && git init
printf ".venv/\n.env\n__pycache__/\n" > .gitignore
echo "# Ticket Bot" > README.md
git add . && git commit -m "chore: initial project skeleton"
echo 'def classify(t: str) -> str: return "billing" if "charge" in t else "other"' > classifier.py
git add classifier.py && git commit -m "feat(classifier): add keyword classifier"
echo "Run: python classifier.py" >> README.md
git commit -am "docs: add usage to readme"
python -m venv .venv && echo "KEY=x" > .env && git status --ignored
gh repo create ticket-bot --private --source=. --push
```
</details>

### Lab 2 (Medium) — Conflict practice

1. On `main`, create `prompts.py` with `SYSTEM = "You are a helpful assistant."` and commit.
2. Branch `feature/a` changes it to `"You are a banking assistant."`; branch `feature/b` changes it to `"You are a helpful assistant. Cite sources."`
3. Merge `feature/a` into `main`. Then rebase `feature/b` onto `main` and resolve the conflict so the final text is `"You are a banking assistant. Cite sources."`

**Acceptance criteria:** linear history (`git log --graph` shows no merge commit for b after fast-forward merge); you can explain which side was `HEAD` during the rebase.

<details><summary>Solution</summary>

```bash
git switch -c feature/a main  # edit, commit
git switch -c feature/b main  # edit, commit
git switch main && git merge --ff-only feature/a
git switch feature/b && git rebase main
# resolve markers in prompts.py -> "You are a banking assistant. Cite sources."
git add prompts.py && git rebase --continue
git switch main && git merge --ff-only feature/b
git log --oneline --graph
```
During the rebase, `HEAD`/"ours" was `main` (with feature/a's change); "theirs" was the feature/b commit being replayed.
</details>

### Lab 3 (Medium) — Clean history and recovery

Make 5 messy commits ("wip", "fix", "typo", ...) on a branch. Use `git rebase -i` to turn them into 2 meaningful commits. Then run `git reset --hard HEAD~2` by "accident" and recover the commits with `reflog`.

**Acceptance criteria:** final branch has 2 Conventional Commits; recovery done without re-typing any code.

<details><summary>Solution hints</summary>

`git rebase -i HEAD~5` → use `pick`, `fixup`, `reword`. After the bad reset: `git reflog` → find the entry before `reset: moving to HEAD~2` → `git reset --hard HEAD@{1}`.
</details>

### Lab 4 (Hard) — CI pipeline with GitHub Actions

Add `.github/workflows/ci.yml` to the Module 1.3 or 1.5 project that runs ruff, mypy and pytest on PRs with a Python 3.11/3.12 matrix and dependency caching. Protect `main` so the checks are required.

**Acceptance criteria:** a PR with a lint error shows a red check and cannot be merged; fixing it turns the check green; `permissions: contents: read` is set; the workflow finishes in under 5 minutes.

<details><summary>Solution hints</summary>

Use the workflow in Part 3.4. In repo settings → Rules → New branch ruleset → target `main` → "Require status checks to pass" → add `test (3.11)` and `test (3.12)`. Test by opening a PR with an unused import.
</details>

### Lab 5 (Hard) — OIDC deploy to AWS

Create an IAM OIDC identity provider for GitHub, a role trusted only by your repository's `main` branch (`repo:<owner>/<repo>:ref:refs/heads/main`), with permission to push to one ECR repository. Write a deploy workflow that builds and pushes your FastAPI image tagged with the commit SHA.

**Acceptance criteria:** no AWS keys stored in GitHub; the workflow on a feature branch **fails** to assume the role (proves the condition works); the image appears in ECR with the SHA tag.

<details><summary>Solution hints</summary>

- Provider URL: `https://token.actions.githubusercontent.com`, audience `sts.amazonaws.com`.
- Role permissions: `ecr:GetAuthorizationToken` (resource `*`) plus `ecr:BatchCheckLayerAvailability`, `ecr:InitiateLayerUpload`, `ecr:UploadLayerPart`, `ecr:CompleteLayerUpload`, `ecr:PutImage` on the repository ARN.
- Workflow needs `permissions: id-token: write`.
- To test the negative case, temporarily trigger the workflow with `workflow_dispatch` from a feature branch.
</details>

---

## Interview questions

1. **Explain the difference between `git fetch` and `git pull`.**
<details><summary>Answer</summary>
`fetch` downloads new commits and updates remote-tracking branches (`origin/main`) without changing your local branch or files. `pull` = fetch + integrate (merge or rebase) into the current branch.
</details>

2. **Merge vs rebase — when do you use each?**
<details><summary>Answer</summary>
Rebase to update or clean up your own unpublished/feature branch for a linear history. Merge (or squash-merge via PR) to integrate into shared branches. Never rebase shared history others depend on.
</details>

3. **How do you undo a commit that is already pushed to main?**
<details><summary>Answer</summary>
`git revert <sha>` creates a new commit that reverses it, preserving history and not disrupting others. Avoid reset + force-push on shared branches.
</details>

4. **What is `--force-with-lease` and why prefer it?**
<details><summary>Answer</summary>
It force-pushes only if the remote branch is still where you last saw it. If someone else pushed in the meantime, it refuses, so you do not overwrite their work. Plain `--force` overwrites blindly.
</details>

5. **You committed an AWS key and pushed it. What do you do?**
<details><summary>Answer</summary>
Immediately deactivate/rotate the key and check CloudTrail for misuse; remove it from code and move to Secrets Manager/OIDC; purge from history if policy requires (git filter-repo) and force-push with team coordination; enable secret scanning/push protection and pre-commit hooks to prevent recurrence.
</details>

6. **Compare trunk-based development and GitFlow.**
<details><summary>Answer</summary>
Trunk-based: small changes merged to main frequently, feature flags, continuous delivery; fewer conflicts, needs strong CI. GitFlow: long-lived develop/release/hotfix branches for scheduled releases; more ceremony and merge pain; suits versioned products with multiple supported releases.
</details>

7. **What are Conventional Commits good for?**
<details><summary>Answer</summary>
A consistent, machine-readable commit format that enables automatic changelogs and semantic version bumps, clearer history, and easier review and search.
</details>

8. **How do GitHub Actions get AWS credentials securely?**
<details><summary>Answer</summary>
Via OIDC: the workflow requests an ID token (`id-token: write`), `configure-aws-credentials` exchanges it with STS `AssumeRoleWithWebIdentity` for short-lived credentials. The IAM role's trust policy restricts audience and subject (repo, branch, or environment). No long-lived keys stored.
</details>

9. **How would you find which commit introduced a regression?**
<details><summary>Answer</summary>
`git bisect` with a known good and bad commit; automate with `git bisect run <test command>`. It binary-searches the history, so even 1,000 commits take about 10 steps.
</details>

---

## Self-check

1. What are the three areas of Git?
2. Which command shows every position `HEAD` has had recently?
3. What does `git add -p` let you do?
4. Which Conventional Commit type causes a minor version bump?
5. What permission must a workflow have to use AWS OIDC?

<details><summary>Answers</summary>

1. Working tree, staging area (index), repository. 2. `git reflog`. 3. Stage parts (hunks) of a file interactively. 4. `feat`. 5. `id-token: write`.
</details>

## Further reading

- Pro Git book — https://git-scm.com/book/en/v2
- Git reference — https://git-scm.com/docs
- git rebase — https://git-scm.com/docs/git-rebase
- git reflog — https://git-scm.com/docs/git-reflog
- GitHub Docs: About pull requests — https://docs.github.com/en/pull-requests
- GitHub Docs: Protected branches & rulesets — https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository
- GitHub Actions documentation — https://docs.github.com/en/actions
- Security hardening for GitHub Actions — https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions
- Configuring OIDC in AWS — https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services
- GitHub secret scanning — https://docs.github.com/en/code-security/secret-scanning
- Conventional Commits — https://www.conventionalcommits.org/en/v1.0.0/
- Semantic Versioning — https://semver.org/
