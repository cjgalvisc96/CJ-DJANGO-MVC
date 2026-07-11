---
description: Run the full local quality gate (lint, types, architecture, tests+coverage, security)
---

Run every gate and report pass/fail for each. Stop and surface the first failure
with its output; don't mark the work done unless all are green.

```bash
task check:all        # ruff (lint+format), mypy (django-stubs), import-linter
task test:coverage    # pytest (parallel + randomized), coverage ≥97%
task trivy            # vulnerabilities / secrets / misconfig
```

If infrastructure under `infra/` changed, also:

```bash
task terragrunt:fmt
task terragrunt:trivy
task terragrunt:plan ENV=local   # requires `task floci:up`
```
