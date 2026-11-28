---
paths:
  - "**/Dockerfile*"
  - "**/*.dockerfile"
  - "**/docker-compose*.yml"
  - "**/docker-compose*.yaml"
  - "**/compose*.yml"
  - "**/compose*.yaml"
  - "**/.dockerignore"
  - "**/*.tf"
  - "**/*.tfvars"
  - ".github/**"
  - ".gitlab-ci.yml"
  - "**/k8s/**"
  - "**/kubernetes/**"
  - "**/helm/**"
  - "**/charts/**"
  - "**/manifests/**"
  - ".pre-commit-config.yaml"
  - "**/requirements*.txt"
  - "**/pyproject.toml"
  - "**/poetry.lock"
  - "**/uv.lock"
  - "**/package.json"
  - "**/package-lock.json"
  - "**/infra/**"
  - "**/deploy/**"
  - "**/argocd/**"
  - "**/flux/**"
---

# GitOps Hardening and Pre-Commit Hooks (detail of `gitops.md`)

> **On-demand detail.** This file is path-scoped: Claude Code loads it only when a matching file is read or edited. Read it directly before starting a task of this kind even if no matching file has been opened yet. Split out of the always-on rule set on 2026-10-14 (mirroring project-veritas) to stay under the 150k-char instruction limit; content is unchanged.

### 7.2 Dependency Security

- All dependencies must be pinned to exact versions in lock files.
- Dependency updates are standalone PRs, never bundled with feature work.
- Automated vulnerability scanning (Dependabot, Snyk, or Trivy) must run on PRs.
- No transitive dependency should introduce a known critical CVE without documented acceptance and a remediation timeline.

### 7.3 Container Hardening

- Production images use multi-stage builds with minimal base images (`alpine`, `distroless`).
- Containers run as non-root users.
- No secrets baked into images.
- Images are tagged with commit SHA; `:latest` is prohibited in production.
- Image scanning (Trivy or equivalent) runs before deployment.
- `.dockerignore` must exclude datasets, literature, `.env`, `.git`, and IDE files.

### 7.4 Infrastructure as Code

- Infrastructure changes go through the same PR process as application code.
- Terraform/IaC state is stored remotely with locking enabled.
- No manual console edits to infrastructure. All changes are codified.
- Network policies follow least-privilege: deny-all default, explicit allow rules.

### 7.5 Drift Management

- Drift is a signal, not a failure.
- Drift must be corrected by reconciliation (re-apply declared state), not patched manually.
- Persistent drift indicates a broken declaration or policy gap and must be investigated.
- Drift detection should run on a schedule (minimum daily for production).

### 7.6 Audit and Observability

- All deployments are logged with: who, what, when, from which commit.
- Rollback events are logged and reviewed.
- Access to production systems requires justification and is time-bounded.
- Logs, metrics, and alerts are environment-scoped and actionable.
- Structured logging (JSON) is mandatory for services.

### 7.7 Backup and Recovery

- Database backups run on schedule with verified restore procedures.
- Recovery time objectives (RTO) and recovery point objectives (RPO) are documented per service.
- Disaster recovery is tested at least quarterly.
- Backup configurations are declared in Git, not configured manually.

### 7.8 Supply Chain Security

- Third-party actions in CI/CD pipelines are pinned to SHA, not tags.
- SBOM (Software Bill of Materials) generation is recommended for production releases.
- Build provenance should be traceable: every artifact maps to a specific commit.
- No unsigned or unverified external dependencies in production paths.

---

## 8. Pre-Commit Hooks

The following hooks enforce rules at commit time. Install with:

```bash
pip install pre-commit
pre-commit install
pre-commit install --hook-type commit-msg
```

### Configuration

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: forbid-imperative-ops
        name: Forbid imperative operations in committed files
        entry: bash -c 'if git diff --cached --diff-filter=ACM -p | grep -qE "(kubectl|terraform|helm)\s+(apply|patch|upgrade)"; then echo "ERROR: Imperative operations detected. Use declarative GitOps." && exit 1; fi'
        language: system
        types: [text]

      - id: secret-scan
        name: Secret detection
        entry: bash -c 'if git diff --cached --diff-filter=ACM -p | grep -qE "(AKIA[0-9A-Z]{16}|-----BEGIN (RSA |EC |DSA )?PRIVATE KEY-----|sk-[a-zA-Z0-9]{20,}|ghp_[a-zA-Z0-9]{36})"; then echo "ERROR: Potential secret detected. Remove immediately." && exit 1; fi'
        language: system
        types: [text]

      - id: no-direct-main
        name: Prevent direct commits to main
        entry: bash -c 'BRANCH=$(git rev-parse --abbrev-ref HEAD); if [ "$BRANCH" = "main" ]; then echo "ERROR: Direct commits to main are prohibited. Use a feature branch." && exit 1; fi'
        language: system
        pass_filenames: false

      - id: no-large-files
        name: Prevent large file commits
        entry: bash -c 'LARGE=$(git diff --cached --name-only --diff-filter=ACM | xargs -I{} find {} -size +50M 2>/dev/null); if [ -n "$LARGE" ]; then echo "ERROR: Large files detected (>50MB). Use Git LFS or exclude:" && echo "$LARGE" && exit 1; fi'
        language: system
        pass_filenames: false

      - id: conventional-commit
        name: Enforce conventional commit format
        entry: bash -c 'MSG=$(head -1 "$1"); if ! echo "$MSG" | grep -qE "^(feat|fix|docs|lit|refactor|chore|test|ci|perf|style|build|revert)(\(.+\))?: .{3,}"; then echo "ERROR: Commit message must follow conventional format: type: description" && exit 1; fi'
        language: system
        stages: [commit-msg]
```

---
