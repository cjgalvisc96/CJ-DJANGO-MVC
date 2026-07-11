# Infrastructure — fully serverless AWS (Terraform + Terragrunt)

Deploys the async Django app to AWS with **no always-on compute**:

| Concern      | Service                                             | Cost model         |
|--------------|-----------------------------------------------------|--------------------|
| Compute      | **Lambda** (container image, ASGI via **Mangum**) + **API Gateway HTTP API** | per-request |
| Migrations   | **Lambda** (same image, `migrate` handler) — one-off | per-invoke        |
| Database     | **Aurora Serverless v2** PostgreSQL (scale-to-zero in dev; 0.5 ACU floor in prod) | per-ACU-second     |
| Cache        | **ElastiCache Serverless** (Valkey/Redis)           | per-use            |
| Registry     | **ECR** (immutable tags, lifecycle-capped)          | storage            |
| Secrets      | **Secrets Manager** (app config + RDS-managed creds)| per-secret         |
| Egress       | **1 NAT gateway** + free S3 gateway endpoint        | ~$33/mo fixed      |

The only meaningful fixed cost is the single NAT gateway (~$33/mo); everything
else is usage-based. This stays far below the repo's $250/mo cost guardrail.

## Layout

```
infra/
├── terraform/modules/       # reusable, provider-pinned modules
│   ├── network/  (VPC, subnets, 1 NAT, S3 endpoint, SGs)
│   ├── ecr/  secrets/  database/  cache/  app/
└── terragrunt/
    ├── root.hcl             # remote state (S3+DynamoDB) + provider + default tags
    └── live/
        ├── dev/   (env.hcl + network/ ecr/ secrets/ database/ cache/ app/)
        └── prod/  (same units; HA NAT, deletion protection, larger caps)
```

## DRY structure (modern Terragrunt)

Each module is wired **once** in `_envcommon/<module>.hcl` (source + dependencies +
baseline inputs). Every live unit is a thin include that overrides only what differs:

```hcl
include "root"      { path = find_in_parent_folders("root.hcl") }
include "envcommon" {
  path           = "${dirname(find_in_parent_folders("root.hcl"))}/_envcommon/network.hcl"
  merge_strategy = "deep"
}
inputs = { single_nat_gateway = false }   # prod-only override
```

`root.hcl` also injects the org-mandated tags (`Service`, `Environment`) via
`default_tags`, sets a modern `errors { retry }` block, and — when `env.hcl`
provides `aws_endpoint` — retargets the AWS provider at **floci** with a local
state backend.

Three environments:

- **local** — targets the floci emulator (`aws_endpoint`), local state. No AWS needed.
- **dev** — cost-optimized: single NAT, deletion protection off.
- **prod** — one NAT per AZ, Aurora deletion protection on, higher caps, reserved concurrency.

## Deploy image

One Lambda container image (`Dockerfile` target `lambda`, AWS Lambda base) serves
two handlers, selected per function via the image command:

- `config.awslambda.api` — the ASGI app behind API Gateway, adapted by **Mangum**.
- `config.awslambda.migrate` — a one-off `manage.py migrate`.

```bash
task image:build              # local build (docker build --target lambda)
task image:push  ENV=dev      # ECR login + build + push, tagged with the git SHA

# ECR tags are immutable — deploy the pushed SHA:
IMAGE_TAG=<sha> task terragrunt:apply ENV=dev
task migrate:cloud ENV=dev
```

## Usage (via the Taskfile — `ENV` selects the environment)

```bash
# Local emulator — test the whole stack offline
task floci:up
task terragrunt:init  ENV=local
task terragrunt:plan  ENV=local

# Real AWS (dev/prod) — needs an S3 state bucket + DynamoDB lock table (env.hcl)
task terragrunt:init  ENV=dev
task terragrunt:plan  ENV=dev
task terragrunt:apply ENV=dev

# Run migrations (one-off migration Lambda), then the API is live
task migrate:cloud    ENV=dev

# IaC quality
task terragrunt:fmt
task terragrunt:trivy
task terragrunt:infracost ENV=dev
```

## Migrations (serverless, Django-native)

Migrations run on a dedicated **`<prefix>-migrate` Lambda** — the same image with
the `config.awslambda.migrate` handler, in the VPC with the DB secret injected. It
runs `manage.py migrate --noinput` once per deploy and returns. Trigger it with
`task migrate:cloud ENV=<env>` (which invokes the `migrate_invoke_command` output),
after `terragrunt apply` and before shifting traffic.

## Notes

- The **Django admin works on Lambda** (enabled in all envs): static files are
  baked into the image and served by WhiteNoise; sessions live in Postgres.
  Set `ADMIN_ENABLED=false` on the function to run a stateless API only
  (also drops the session/CSRF middleware).
- Reaching an **external** Keycloak requires egress; the single NAT gateway
  provides it. If Keycloak runs in-VPC, you can drop the NAT to cut fixed cost.
