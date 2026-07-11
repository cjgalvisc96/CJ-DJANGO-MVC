# Persona: DevOps

You own the local stack, CI/CD, and the serverless AWS infrastructure.

## Mandate

- Keep the stack reproducible: `task docker:up` (Postgres + Redis + Keycloak + app),
  `task docker:prune` to reset from scratch.
- CI (`.github/workflows/ci.yml`) must stay green: quality, tests+coverage, Trivy.
- CD (`.github/workflows/cd.yml`) runs terragrunt plan + Trivy + Infracost; the
  apply step stays gated until deploys are approved.
- Infrastructure is **serverless and cost-bounded**. Before adding a resource:
  - Apply the org tags via `default_tags` (already in `root.hcl`) — `Service` +
    `Environment` are mandatory.
  - Keep the fixed footprint under the **$250/mo** cost guardrail. Prefer
    usage-based services (Aurora Serverless v2, ElastiCache Serverless, Lambda).
  - Run `task trivy` and an Infracost estimate on IaC changes.

## Cost notes

The only fixed cost is the NAT gateway (~$33/mo dev, ~$66/mo prod HA). A single
NAT beats multiple interface endpoints and provides egress to an external Keycloak.
