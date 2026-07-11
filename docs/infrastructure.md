# Infrastructure (serverless AWS)

Terraform modules + Terragrunt live config under `infra/`, deploying the app with
**no always-on compute**.

## Topology

| Concern   | Service                                          | Cost model    |
|-----------|--------------------------------------------------|---------------|
| Compute   | Lambda (container, ASGI) + API Gateway HTTP API  | per-request   |
| Database  | Aurora Serverless v2 PostgreSQL (floor 0.5 ACU)  | per-ACU-second|
| Cache     | ElastiCache Serverless (Valkey/Redis)            | per-use       |
| Registry  | ECR (immutable tags, lifecycle-capped)           | storage       |
| Secrets   | Secrets Manager (app config + RDS-managed creds) | per-secret    |
| Egress    | 1 NAT gateway (dev) + free S3 gateway endpoint   | ~$33/mo fixed |

The only meaningful fixed cost is the NAT gateway (~$33/mo dev, ~$66/mo prod HA);
everything else is usage-based — comfortably under the repo's $250/mo cost
guardrail.

## Layout

```
infra/
├── terraform/modules/   network · ecr · secrets · database · cache · app
└── terragrunt/
    ├── root.hcl         # remote state (S3+DynamoDB), provider + default tags
    └── live/{dev,prod}/ # env.hcl + one dir per module
```

`root.hcl` applies the org-mandated `Service` + `Environment` tags via the AWS
provider's `default_tags`, so every taggable resource is compliant by construction.

## Environments

- **dev** — cost-optimized: single NAT, deletion protection off, small caps.
- **prod** — one NAT per AZ, Aurora deletion protection on, higher caps and
  reserved Lambda concurrency.

## Deploy

```bash
cd infra/terragrunt/live/dev
terragrunt run-all init
terragrunt run-all plan
terragrunt run-all apply
```

Prerequisites per env: an S3 state bucket and a DynamoDB lock table (named in
`env.hcl`), plus AWS credentials. The `prod` image must bundle an ASGI-to-Lambda
adapter (AWS Lambda Web Adapter or Mangum) before first deploy.
