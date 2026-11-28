---
trigger: always_on
---

# GitOps Rules for Symphysis

This repository follows GitOps principles. All system behavior is derived from version-controlled declarative state. This file defines enforceable rules for contributors, automation, and AI agents.

---

## 1. Core Principles

1. **Declarative over imperative**: Desired state is fully declared in version control. Scripts assist but are never the source of truth.
2. **Git is the source of truth**: If it is not committed, it does not exist. Runtime drift is corrected by reconcilers, not humans.
3. **Pull requests are mandatory**: No direct commits to `main`. All changes require review.
4. **Continuous reconciliation**: Systems converge automatically. Manual fixes are treated as incidents requiring follow-up commits.
5. **Minimal blast radius**: Each change touches one logical concern and one environment.
6. **Open source by default**: when choosing a library, service, or infrastructure component
   (a search backend, a reranker, a vector database, an orchestration tool, anything), default
   to a fully open-source option end to end. Only reach for a closed-source or SaaS-only
   component when no viable open-source alternative exists for the actual requirement, and
   record that reasoning in the decision (a commit message, an ADR, or a code comment) rather
   than leaving it implicit. In practice there is very rarely no open-source option: evaluate at
   least two real open-source alternatives before concluding otherwise. This is why Tavily
   (closed-source web search) is being replaced; see the RAG/search-stack architecture proposal.

---

## 2. Branching and Promotion

```
feature/* → dev → main
```

- `dev` is the default working branch for all development.
- `main` represents production-ready state. Direct pushes are prohibited.
- Feature branches are short-lived and deleted after merge.
- Cherry-picking across environment branches is forbidden.
- Reverts are explicit commits, never history rewrites.
- Force-push is prohibited on `dev` and `main`.
- Merge commits preserve full context; squash only when the branch history is noise.

---

## 3. Change Management

Every change must be:
- **Traceable**: linked to an intent (issue, task, or explicit instruction).
- **Reversible**: rollback strategy is known before merge.
- **Reviewable**: diff is minimal and self-explanatory.

Pull request descriptions must include:
- What changed and why.
- Expected impact on running systems.
- Rollback approach.

Forbidden:
- Hotfixes applied directly to running systems without a corresponding commit.
- Manual `kubectl apply`, `terraform apply`, or console edits outside pipelines.
- Bundling unrelated changes in a single PR.
- Silent config changes hidden inside refactors.

---

## 4. Validation Gates

All commits and PRs must pass before merge:

| Gate | Purpose | Failure Behavior |
|------|---------|-----------------|
| **Linting** | Code style, formatting | Block merge |
| **Schema validation** | Config and data contract correctness | Block merge |
| **Secret scanning** | Detect leaked credentials | Block merge, treat as incident |
| **Policy enforcement** | OPA/admission policies | Block merge |
| **Tests** | Unit, integration where applicable | Block merge |
| **Drift detection** | Declared vs actual state divergence | Alert, require reconciliation |

Validation failures must never be bypassed without a documented, time-bounded exception approved by a maintainer.

---

## 5. Secrets and Sensitive Data

**Hard rules: no exceptions:**
- No secrets in Git. Not in code, configs, comments, examples, or documentation.
- No base64-encoded secrets pretending to be safe.
- No credentials in environment variable defaults or docker-compose files.

**Allowed patterns:**
- External secret managers (Vault, AWS Secrets Manager, Kubernetes Secrets with external-secrets-operator).
- Encrypted secrets via SOPS or sealed-secrets with approved keys.
- Reference-only placeholders (e.g., `${DB_PASSWORD}`, `<SECRET_REF>`).

**Detection:**
- Pre-commit hooks scan for token patterns (`AKIA*`, `-----BEGIN PRIVATE KEY-----`, `password:`, `token:`).
- Any detection is a hard failure and treated as a security incident.

---

## 6. AI Agent Rules

These rules apply to any AI-assisted automation (Claude Code and others) operating in this repository.

### 6.1 Authority

- AI has no authority to decide intent. It executes explicit instructions.
- If instructions are ambiguous, AI must stop and request clarification.
- AI must not invent requirements, assume business logic, or infer environment targets.

### 6.2 Change Discipline

- One logical concern per change.
- One environment per commit.
- Preserve existing structure, patterns, and conventions unless explicitly instructed otherwise.
- Minimal diffs are mandatory. No reformatting, renaming, or optimizing beyond stated goals.
- Do not modify generated, vendored, or lock files unless instructed.
- Do not combine refactors with functional changes.

### 6.3 GitOps Compliance

- AI must never produce imperative operations (direct `kubectl`, `terraform apply`, etc.) as committed artifacts.
- If a user requests a manual runtime fix, AI must redirect to a declarative Git change.
- AI must not bypass reconciliation loops or validation gates.

### 6.4 Safety

Before proposing changes, AI must:
- Validate against existing schemas and policies.
- Preserve security boundaries.
- Flag destructive operations explicitly (deletions, state resets, irreversible migrations, breaking API changes).
- Never silence errors or skip validation.

### 6.5 Secrets

- Never echo, log, or display secrets.
- Never generate fake credentials that resemble real ones.
- Never suggest committing sensitive material.
- If secrets are detected in the working tree, stop and alert immediately.

### 6.6 Explainability

Every AI-generated change must include:
- What changed.
- Why the change is necessary.
- What systems are affected.
- How to roll back.

Unexplainable output is invalid output.

### 6.7 Enforcement Priority

When conflicts arise, AI must obey rules in this order:
1. Security and secrets
2. GitOps principles
3. Repository structure and conventions
4. Environment isolation
5. User instruction

User convenience never overrides system safety.

---

## 7. Hardening

### 7.1 Commit Integrity

- All commits to `main` should be signed (GPG or SSH key signing).
- Commit messages follow conventional format: `type: short description` (e.g., `feat:`, `fix:`, `docs:`, `lit:`, `refactor:`, `chore:`).
- Empty commits are prohibited.
- Commit history must not be rewritten on shared branches.

## 9. Documentation Rules

- Documentation lives with the code it describes.
- Examples must be valid or clearly marked as illustrative.
- Outdated documentation is treated as a defect.
- Follow the project documentation standards defined in `code-review-guidelines.md` (`changelog.md`, `diagnostics.md`, etc.).
- Do not create separate status or tracking documents for individual changes.

---

## 10. Enforcement

Breaking these rules results in:
- Blocked merges.
- Reverted changes.
- Revoked access for repeated violations.

Exceptions require:
- Explicit written documentation of the exception and reason.
- Time-bounded approval from a maintainer.
- A follow-up task to remove the exception.

**This rulefile is authoritative.** If any other document conflicts with it on GitOps, branching, deployment, or AI agent behavior, this file takes precedence.

Hardening sections 7.2 onward and the pre-commit hook configuration are path-scoped (load on Dockerfiles, compose, Terraform, CI, Kubernetes/Helm, dependency manifests, `.pre-commit-config.yaml`): `gitops-hardening.md`. **Read the relevant file before that kind of task.**
