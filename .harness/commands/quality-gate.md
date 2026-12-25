---
description: Run the full local quality gate (lint, types, architecture, SAST, tests+coverage, security) — mirrors CI
---

Run every gate and report pass/fail for each. Stop and surface the first failure with its output;
don't mark the work done unless all are green. These are the same Taskfile targets CI runs, so a
green local gate means a green CI.

## Run

```bash
task check:all        # every gate below up to check:architecture
task check:security   # dependency CVEs / secrets / Dockerfile misconfig
```

If the `Dockerfile` or the dependencies changed: `task check:image`.

If infrastructure under `infra/` changed, also:

```bash
task terragrunt:fmt     # then confirm `git diff` shows no formatting changes left
task terragrunt:trivy   # IaC misconfig (HIGH/CRITICAL)
task terragrunt:plan ENV=local   # optional; requires `task floci:up`
```

If `docs/` or `mkdocs.yml` changed: `task docs:build` (strict).

## What each step maps to in CI

| Local | CI job | Checks |
|-------|--------|--------|
| `task check:linter` | `ci.yml` → check:linter | ruff lint + format check |
| `task check:types` | `ci.yml` → check:types | mypy with django-stubs |
| `task check:migrations` | `ci.yml` → check:migrations | every model change has a migration |
| `task check:sast` | `ci.yml` → check:sast | bandit SAST |
| `task check:architecture` | `ci.yml` → check:architecture | import-linter contracts; the harness and docs name only what exists |
| `task test:coverage` | `ci.yml` → test:coverage | pytest against Postgres + Redis service containers (`USE_POSTGRES_TEST=1`), `fail_under = 97` |
| `task check:security` | `ci.yml` → check:security | Trivy fs scan (vuln, secret, misconfig; HIGH/CRITICAL, unfixed ignored; `infra/` skipped) |
| `task check:image` | `ci.yml` → check:image | builds the production image and scans it |
| `task docs:build` | `ci.yml` → docs:build | strict MkDocs build |
| `task terragrunt:trivy` | `cd.yml` → trivy | Trivy IaC scan of `infra/` (runs on `infra/**` changes) |

Locally `task test:coverage` uses in-memory SQLite. For Postgres parity with CI, run it with
`USE_POSTGRES_TEST=1 POSTGRES_PORT=5433` while `task docker:up` is running.

## If it fails

- **Lint/format** → `task fix:linter`, then re-run. Don't relax ruff config.
- **Types** → fix the annotations; don't add blanket `type: ignore` or loosen `[tool.mypy]`.
- **Migrations** → `task makemigrations`, then review the generated file.
- **Architecture contract** → the violation is a real boundary break. Fix the imports (move shared
  code to `apps.common`); changing a contract is the Architect's decision.
- **Bandit / Trivy** → fix the finding; suppress only with a justified, narrowly scoped exception.
- **Coverage** → add the missing tests; never lower `fail_under`.

Do not merge on a red gate.
