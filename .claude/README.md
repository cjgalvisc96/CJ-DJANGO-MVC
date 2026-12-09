# Claude Code Harness

This directory configures Claude Code for AI-assisted development of CJ-DJANGO-MVC. It encodes the
project's hard rules, reusable procedures, and the pre-merge gate so an agent can contribute without
re-deriving the architecture each session. `CLAUDE.md` at the repo root is the entry point and
points here.

## Contents

```
.claude/
├── rules/
│   ├── architecture.md     # Styleguide layout, import-linter boundaries, async, auth/RBAC
│   ├── coding-style.md     # services/selectors/APIs, errors, caching, ruff/mypy/bandit
│   └── testing.md          # coverage ≥97%, SQLite locally / Postgres in CI, must-cover branches
├── skills/
│   ├── add-endpoint/SKILL.md   # selector/service → thin adrf API → URL → tests
│   └── add-app/SKILL.md        # new feature app: scaffold, register, extend contracts, migrate
└── commands/
    └── quality-gate.md     # /quality-gate — runs the same Taskfile targets as CI
```

## How it is used

- **Rules** are always-on constraints. Before writing or changing code, read
  `rules/architecture.md`, `rules/coding-style.md`, and `rules/testing.md` and treat them as
  non-negotiable. They mirror what is machine-checked: import-linter contracts
  (`task check:architecture`), ruff/mypy/bandit (`task check:all`), and `fail_under = 97`
  (`task test:coverage`).
- **Skills** are step-by-step procedures for recurring structural tasks — adding an endpoint to an
  existing app, or adding a new feature app. They keep new code shaped like `apps/users`.
- **Commands** are runnable workflows. `/quality-gate` is the pre-merge check; it calls the same
  tasks as `.github/workflows/ci.yml` (and `cd.yml` for `infra/` changes), so green locally means
  green in CI.

## Relationship to the agent harness

The role-based team lives under [`.agents/`](../.agents/README.md) (Lead, Developer, Architect,
Tester, DevOps, SRE). The `.claude/` rules and skills are the concrete conventions those roles
enforce: the Architect owns `rules/architecture.md` and the import-linter contracts, the Developer
follows the skills and `rules/coding-style.md`, the Tester owns `rules/testing.md`, and the Lead
uses `/quality-gate` as the definition of done.

## Source of truth

The code and its config win: `pyproject.toml` (contracts, coverage, tool config), `Taskfile.yml`,
`.github/workflows/`, and `config/settings/`. The narrative lives in the MkDocs site under `docs/`
(`task docs:serve`). If this directory disagrees with them, update this directory.
