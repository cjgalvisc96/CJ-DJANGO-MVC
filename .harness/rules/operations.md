# Rule: Operations

What keeps the service safe to run. `docs/` explains how to operate it.

- **Secrets** stay out of the repository and the logs. `.env` is git-ignored and `.env.example`
  holds placeholders only. Never print or commit the contents of `.env`; in AWS, secrets live in
  Secrets Manager.
- **Schema changes** always ship as a new migration (`task makemigrations`, checked by
  `task check:migrations`). Never edit a migration that has been applied, and never run migrations
  inside the API process: compose has a one-shot `migrate` service, AWS a migration Lambda
  (`task migrate:cloud`).
- **`/health/`** tells the truth: it answers `503` when a dependency the service cannot work without
  (the database) is down. The cache fails open, so its outage is `degraded` with a `200`. The
  endpoint is public, so causes go to the logs, not the response.
- **Redis is optional at runtime**: the cache and the rate limiter fail open. Never make them fail
  closed.
- **Telemetry** is wired at the edges (`telemetry/`, the middleware), never in services or
  selectors. Log identifiers as `extra` fields, and no personal data.
- **Images**: production runs as a non-root user. Versions are pinned, never `latest`, and GitHub
  Actions are pinned by commit; Renovate updates them.
- **Infrastructure** carries the mandatory `Service` and `Environment` tags and stays under the
  $250/month guardrail. Do not enable the CD deploy job or run `task terragrunt:apply` without
  explicit approval.
- **Tasks**: `Taskfile.yml` is the single entry point, and CI (`.github/workflows/ci.yml`) runs the
  same targets. A new check is a task first.
