"""Read-only cost and usage report for the DVF lake (no keys: uses AWS_PROFILE / default chain).

Usage: AWS_PROFILE=<profile> python scripts/cost_report.py
Prints Markdown figures: Athena scan volume and estimated cost, S3 size and object counts,
and the budget status. Cost Explorer is intentionally not called (it bills per request).
"""
from __future__ import annotations

import os

import boto3
from botocore.exceptions import ClientError

REGION = os.environ.get("AWS_REGION", "eu-north-1")
WORKGROUP = "dvf-pipeline-wg"
BUDGET = "dvf-pipeline-monthly"
USD_PER_TB_SCANNED = 5.0  # Athena list price; check the current price for your region


def athena_usage(session: boto3.Session) -> tuple[int, int, int]:
    athena = session.client("athena")
    ids: list[str] = []
    for page in athena.get_paginator("list_query_executions").paginate(WorkGroup=WORKGROUP):
        ids += page["QueryExecutionIds"]
    scanned = billed = 0
    for i in range(0, len(ids), 50):
        for q in athena.batch_get_query_execution(QueryExecutionIds=ids[i : i + 50])[
            "QueryExecutions"
        ]:
            n = q.get("Statistics", {}).get("DataScannedInBytes", 0)
            scanned += n
            billed += max(n, 10_000_000)  # Athena bills at least 10 MB per query
    return len(ids), scanned, billed


def bucket_usage(session: boto3.Session, bucket: str) -> dict[str, tuple[int, int]]:
    """Return {top-level prefix: (objects, bytes)}."""
    s3 = session.client("s3")
    out: dict[str, list[int]] = {}
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket):
        for obj in page.get("Contents", []):
            top = obj["Key"].split("/", 1)[0] if "/" in obj["Key"] else "(root)"
            agg = out.setdefault(top, [0, 0])
            agg[0] += 1
            agg[1] += obj["Size"]
    return {k: (v[0], v[1]) for k, v in out.items()}


def main() -> None:
    session = boto3.Session(region_name=REGION)
    account = session.client("sts").get_caller_identity()["Account"]
    n_queries, scanned, billed = athena_usage(session)
    print(f"## Athena (workgroup {WORKGROUP})")
    print(f"- queries: {n_queries}")
    print(f"- data scanned: {scanned / 1e6:.1f} MB")
    print(f"- billed volume (10 MB minimum per query): {billed / 1e6:.0f} MB")
    print(f"- estimated cost: {billed / 1e12 * USD_PER_TB_SCANNED:.4f} USD "
          f"(at {USD_PER_TB_SCANNED} USD/TB)")
    for bucket in (f"dvf-pipeline-lake-{account}", f"dvf-pipeline-tfstate-{account}"):
        print(f"\n## S3 {bucket}")
        try:
            usage = bucket_usage(session, bucket)
        except ClientError as exc:  # report and continue
            print(f"- unavailable: {exc.response['Error']['Code']}")
            continue
        total_objs = sum(v[0] for v in usage.values())
        total_bytes = sum(v[1] for v in usage.values())
        print(f"- total: {total_objs} objects, {total_bytes / 1e6:.2f} MB")
        for prefix, (n, size) in sorted(usage.items()):
            print(f"  - {prefix}/: {n} objects, {size / 1e6:.2f} MB")
    b = session.client("budgets").describe_budget(AccountId=account, BudgetName=BUDGET)["Budget"]
    print(f"\n## Budget {BUDGET}")
    print(f"- limit: {b['BudgetLimit']['Amount']} {b['BudgetLimit']['Unit']} per month")
    print(f"- actual spend this month: {b['CalculatedSpend']['ActualSpend']['Amount']} "
          f"{b['CalculatedSpend']['ActualSpend']['Unit']}")


if __name__ == "__main__":
    main()
