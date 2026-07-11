# CI/CD

## CI — `.github/workflows/ci.yml`

Runs on every push to `main` and every PR:

- **quality** — ruff (lint + format), mypy (django-stubs), import-linter contracts.
- **test** — pytest with Postgres + Redis service containers, parallel + randomized,
  coverage gate ≥97% (uploads `coverage.xml`).
- **trivy** — filesystem scan for vulnerabilities, secrets, and misconfigurations
  (HIGH/CRITICAL, unfixed ignored).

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
task check:all      # = quality job
task test:coverage  # = test job
task trivy          # = trivy job
```
