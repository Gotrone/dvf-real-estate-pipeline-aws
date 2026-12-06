terraform {
  backend "s3" {
    bucket       = "dvf-pipeline-tfstate-165289615584"
    key          = "dvf-pipeline/terraform.tfstate"
    region       = "eu-north-1"
    encrypt      = true
    use_lockfile = true
  }
}
