# Agent Harness

Work on this repo is split across a small team of role-specialized agents, coordinated by a
**Lead**. Each role has a charter in its `role.md` defining its mission, responsibilities, inputs,
outputs, and — importantly — its **boundaries** (what it must not do) and **hand-offs** (who owns
what it must not do).

## Layout

Everything an AI coding agent needs to work on this project lives in this folder, whichever
model or tool drives it:

```
.harness/
├── <role>/role.md   # the team: architect, developer, devops, lead, sre, tester
├── agents/          # specialists to delegate to: architect (reviews), tester (writes tests)
├── rules/           # always-on constraints: architecture, coding-style, testing, operations
├── skills/          # step-by-step procedures: add-app, add-endpoint
├── commands/        # runnable workflows: quality-gate
└── hooks/           # programs a tool runs by itself: lint and format each edited Python file
```

Tool-specific folders only **link** here. `AGENTS.md` at the project root is the entry point
most tools read; `CLAUDE.md` and `.claude/{agents,commands,rules,skills}` are symlinks into
this folder. To support another tool, add a link — do not copy the content. Only
`.claude/settings.json` is specific to one tool: it connects the hook, allows the quality-gate
tasks and denies reading `.env`.

## What enforces what

Guidance can be forgotten, so whatever can be checked is checked:

| Rule | Enforced by |
|------|-------------|
| App isolation, shared kernel, models and selectors stay pure | `task check:architecture` |
| Style | the edit hook, `task check:linter` |
| Types | `task check:types` |
| Every model change has a migration | `task check:migrations` |
| Insecure Python code | `task check:sast` |
| Tests and 97% coverage | `task test:coverage` |
| Known vulnerabilities, committed secrets | `task check:security`, `task check:image` |
| This harness: every task, link and skill it names exists | `tests/architecture/test_harness.py` |

## The team

| Role | File | Owns |
|------|------|------|
| **Lead** | [`lead/role.md`](lead/role.md) | Planning, sequencing, final go/no-go |
| **Developer** | [`developer/role.md`](developer/role.md) | Services, selectors, thin `adrf` APIs, migrations |
| **Architect** | [`architect/role.md`](architect/role.md) | Styleguide layout, app boundaries, import-linter contracts |
| **Tester** | [`tester/role.md`](tester/role.md) | Test strategy, must-cover branches, ≥97% coverage gate |
| **DevOps** | [`devops/role.md`](devops/role.md) | Taskfile, compose stack, CI/CD, Terraform/Terragrunt, cost guardrail |
| **SRE** | [`sre/role.md`](sre/role.md) | `/health/`, JSON logs, OpenTelemetry, edge middleware, runbooks |

## How to use the roles

1. **Start with the Lead.** The Lead reads the request, breaks it into tasks, and delegates to the
   owning role(s).
2. **Each role stays in its lane.** When a task crosses a boundary (e.g. a Developer change that
   needs an import-linter contract edit), the role hands off to the owner rather than reaching
   across.
3. **The Architect guards the boundaries.** Anything touching app isolation, `apps.common`, or the
   contracts in `pyproject.toml` goes through the Architect.
4. **The Tester gates correctness.** No change merges without tests and `task test:coverage` ≥ 97%.
5. **DevOps and SRE own the runtime.** Stack, CI/CD, and IaC are DevOps; health, telemetry, and
   failure modes are SRE.
6. **Done = `/quality-gate` green** (`.harness/commands/quality-gate.md`), which mirrors CI.

## Shared conventions every role enforces

- **Async everywhere** — async ORM in the request path; sync-only APIs via `sync_to_async`.
- **Styleguide split** — writes in `services/`, reads in `selectors/`, thin APIs, `Serializer`
  over `ModelSerializer`.
- **Boundaries** — feature apps independent, `apps.common` the only shared kernel, models don't
  import services/apis, selectors don't import services (import-linter).
- **Auth** — every API authenticated via Keycloak bearer tokens; roles gated with `HasRole` /
  `HasAnyRole`; the dev-bypass headers exist only in `local`/`test` settings.
- **Cost-bounded serverless infra** — mandatory `Service`/`Environment` tags, $250/mo guardrail.
- **KISS / YAGNI** — overengineering is a defect.

The concrete rules, skills, and gate live under [`rules/`](rules/), [`skills/`](skills/) and
[`commands/`](commands/).

## Rules, skills and commands

### How it is used

- **Rules** are always-on constraints. Before writing or changing code, read
  `rules/architecture.md`, `rules/coding-style.md`, `rules/testing.md` and `rules/operations.md` and
  treat them as non-negotiable. They mirror what is machine-checked: import-linter contracts
  (`task check:architecture`), ruff/mypy/bandit (`task check:all`), and `fail_under = 97`
  (`task test:coverage`).
- **Skills** are step-by-step procedures for recurring structural tasks — adding an endpoint to an
  existing app, or adding a new feature app. They keep new code shaped like `apps/users`.
- **Commands** are runnable workflows. `/quality-gate` is the pre-merge check; it calls the same
  tasks as `.github/workflows/ci.yml` (and `cd.yml` for `infra/` changes), so green locally means
  green in CI.

### Source of truth

The code and its config win: `pyproject.toml` (contracts, coverage, tool config), `Taskfile.yml`,
`.github/workflows/`, and `config/settings/`. The narrative lives in the MkDocs site under `docs/`
(`task docs:serve`). If this folder disagrees with them, update this folder.
