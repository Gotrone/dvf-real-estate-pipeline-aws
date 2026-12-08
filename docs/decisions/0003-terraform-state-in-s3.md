# ADR 0003: Terraform state in S3 with native locking

**Decision.** The state lives in a dedicated S3 bucket (`dvf-pipeline-tfstate-<account-id>`),
with versioning, default encryption and a public access block. Locking uses a lock file in S3
(`use_lockfile = true`, Terraform >= 1.10), so no DynamoDB table is needed. The bucket is created
once with the AWS CLI, outside Terraform (see
[terraform-state-backend.md](../terraform-state-backend.md)).

**Why.** The stack had first been applied from AWS CloudShell, whose local state is lost with the
environment. The 7 existing resources were imported, and `terraform plan` then reported no changes.

**Cost.** One extra bucket (about 0.01 MB of state) and a manual bootstrap step. CI uses
`terraform init -backend=false`, so it needs no credentials.
