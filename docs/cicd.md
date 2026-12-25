# CI/CD

## CI — `.github/workflows/ci.yml`

Runs on every push to `main` and every PR:

Every gate is its own job, named after the task it runs:

- **check:linter**, **check:types** — ruff (lint + format), mypy (django-stubs).
- **check:migrations** — every model change has a migration.
- **check:architecture** — import-linter contracts; the harness and docs name only what exists.
- **check:sast** — bandit.
- **check:security**, **check:image** — Trivy scans of the source tree and of the production
  image (HIGH/CRITICAL, unfixed ignored). A finding fails the job.
- **docs:build** — strict MkDocs build.
- **test:coverage** — pytest with Postgres + Redis service containers, parallel + randomized,
  coverage gate ≥97%.

Actions are pinned by commit; Renovate (`renovate.json`) proposes updates once its GitHub App is
installed on the repository.

## CD (infra) — `.github/workflows/cd.yml`

Runs on changes under `infra/**` (and manual dispatch with a `dev`/`prod` choice):

1. **trivy** — IaC misconfiguration scan of `infra/`.
2. **plan** — `terragrunt run-all init` + `plan` (gated on the `AWS_DEPLOY_ROLE_ARN`
   repo variable; assumes the role via OIDC).
3. **infracost** — cost breakdown to the job summary (gated on `INFRACOST_API_KEY`).
4. **deploy** — `terragrunt run-all apply`, **intentionally skipped** (`if: false`)
   until you flip it to a manual/environment-gated condition.

### Required config to enable the gated steps

| Name                  | Type        | Purpose                          |
|-----------------------|-------------|----------------------------------|
| `AWS_DEPLOY_ROLE_ARN` | repo var    | OIDC role for terragrunt plan    |
| `INFRACOST_API_KEY`   | repo secret | Infracost cost estimation        |

## Local mirrors

Everything CI does is runnable locally via the Taskfile:

```bash
task check:all        # linter, types, migrations, SAST, tests + coverage, architecture
task check:security   # Trivy: dependencies, secrets, Dockerfile
task check:image      # Trivy: the production image
```
