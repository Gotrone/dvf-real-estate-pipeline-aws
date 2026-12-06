# Terraform

Defines the lake bucket, Glue database, an Athena workgroup with a per-query scan cap, and a
monthly budget alert. It has been applied by hand in `eu-north-1`. CI only runs
`terraform fmt` and `terraform validate` (no credentials needed).

Deployment is a manual, deliberate step:

```bash
cd terraform
terraform init
terraform plan -var alert_email=you@example.com -out=dvf.tfplan   # add -var region=... if needed
terraform apply dvf.tfplan                                        # only after reading the plan
```

State is stored in a versioned, encrypted S3 bucket (see `docs/terraform-state-backend.md`),
with S3-native locking (Terraform >= 1.10). Local `*.tfstate` files stay ignored by Git.
The default `region` variable is `eu-west-3`, but the stack is deployed in `eu-north-1`:
always pass `-var region=eu-north-1`. Plan files contain the variable values, so do not
commit them.
