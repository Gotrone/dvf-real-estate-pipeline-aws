# Terraform state backend

Terraform state lives in an S3 bucket, `dvf-pipeline-tfstate-<account-id>`, in `eu-north-1`.
The bucket is a bootstrap resource: it is created once with the AWS CLI, not by this
Terraform configuration (a backend cannot manage its own bucket).

## Bootstrap the state bucket

```bash
export AWS_PROFILE=<profile> AWS_REGION=eu-north-1
BUCKET=dvf-pipeline-tfstate-<account-id>

aws s3api create-bucket --bucket "$BUCKET" \
  --create-bucket-configuration LocationConstraint=eu-north-1
aws s3api put-public-access-block --bucket "$BUCKET" \
  --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-versioning --bucket "$BUCKET" \
  --versioning-configuration Status=Enabled
# New buckets are encrypted with SSE-S3 (AES256) by default; check with:
aws s3api get-bucket-encryption --bucket "$BUCKET"
```

Then update `bucket` in `terraform/backend.tf` if the account differs.

## Use it

```bash
cd terraform
terraform init                       # add -migrate-state when moving an existing local state
terraform plan -var region=eu-north-1 -var alert_email=you@example.com
```

- Locking uses a lock file in S3 (`use_lockfile = true`, Terraform >= 1.10), so no DynamoDB table is needed.
- The default `region` variable is `eu-west-3`; the stack runs in `eu-north-1`, so pass `-var region=eu-north-1`.
- Versioning keeps previous state versions, which allows rolling back a bad state write.
- CI runs `terraform init -backend=false`, so it needs no AWS credentials.
