# Agent Harness

Work on this repo is split across a small team of role-specialized agents, coordinated by a
**Lead**. Each role has a charter in its `role.md` defining its mission, responsibilities, inputs,
outputs, and — importantly — its **boundaries** (what it must not do) and **hand-offs** (who owns
what it must not do).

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
6. **Done = `/quality-gate` green** (`.claude/commands/quality-gate.md`), which mirrors CI.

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

The concrete rules, skills, and gate live under [`.claude/`](../.claude/README.md).
