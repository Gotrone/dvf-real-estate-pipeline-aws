# ADR 0005: deployment in eu-north-1

**Decision.** The stack is deployed in `eu-north-1` (Stockholm), and every Terraform command
passes `-var region=eu-north-1`.

**Why.** The Terraform default is `eu-west-3` (Paris), but the AWS free plan used for this project
restricted it to `eu-north-1`.

**Consequences.** The `region` variable default does not match the deployment: omitting the
variable makes Terraform plan to recreate everything in another region. The Athena price used in
the cost report is the list price and should be checked for this region.
