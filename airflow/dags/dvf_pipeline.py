"""Orchestration of the DVF pipeline.

target=local  (default): download -> bronze Parquet -> dbt build on DuckDB.
target=athena: download -> bronze -> upload to S3 -> MSCK REPAIR TABLE -> dbt build on Athena.

Trigger with a config such as {"year": 2024, "department": "34", "target": "local"}.
AWS credentials come from the mounted ~/.aws profile (AWS_PROFILE); nothing is stored here.
"""
from __future__ import annotations

import time
from datetime import datetime

from airflow import DAG
from airflow.models.param import Param
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import BranchPythonOperator, PythonOperator

PROJECT = "/opt/dvf"
RAW = f"{PROJECT}/data/raw"
BRONZE = f"{PROJECT}/data/bronze"
BUCKET = "dvf-pipeline-lake-165289615584"
REGION = "eu-north-1"
WORKGROUP = "dvf-pipeline-wg"
DATABASE = "dvf_pipeline_db"
PATH = "/home/airflow/.local/bin:/usr/local/bin:/usr/bin:/bin"


def choose_target(**ctx) -> str:
    return "upload_bronze" if ctx["params"]["target"] == "athena" else "dbt_build_local"


def upload_bronze(**ctx) -> None:
    """Upload this department-year's Parquet to the lake (same key layout as the bronze table)."""
    import boto3

    year, dept = ctx["params"]["year"], ctx["params"]["department"]
    key = f"bronze/year={year}/department={dept}/part.parquet"
    path = f"{BRONZE}/year={year}/department={dept}/part.parquet"
    boto3.Session(region_name=REGION).client("s3").upload_file(path, BUCKET, key)
    print(f"uploaded s3://{BUCKET}/{key}")


def repair_table(**ctx) -> None:
    """Register the new partition in the Glue catalog."""
    import boto3

    athena = boto3.Session(region_name=REGION).client("athena")
    qid = athena.start_query_execution(
        QueryString="MSCK REPAIR TABLE dvf_bronze",
        QueryExecutionContext={"Database": DATABASE},
        WorkGroup=WORKGROUP,
    )["QueryExecutionId"]
    while True:
        state = athena.get_query_execution(QueryExecutionId=qid)["QueryExecution"]["Status"]
        if state["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(2)
    if state["State"] != "SUCCEEDED":
        raise RuntimeError(f"MSCK REPAIR TABLE {state['State']}: {state.get('StateChangeReason')}")


with DAG(
    dag_id="dvf_pipeline",
    description="DVF open data: download, bronze Parquet, dbt star schema (DuckDB or Athena)",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    params={
        "year": Param(2024, type="integer", minimum=2014, description="DVF publication year"),
        "department": Param("34", type="string", description="Department code, e.g. 34, 2A, 971"),
        "target": Param("local", enum=["local", "athena"], description="Where dbt builds"),
    },
    tags=["dvf"],
) as dag:
    download = BashOperator(
        task_id="download",
        bash_command=(
            "python -m dvf_pipeline.cli download --year {{ params.year }} "
            f"--department {{{{ params.department }}}} --dest {RAW}"
        ),
    )

    bronze = BashOperator(
        task_id="bronze",
        bash_command=(
            f"python -m dvf_pipeline.cli bronze "
            f"--input {RAW}/dvf_{{{{ params.year }}}}_{{{{ params.department }}}}.csv.gz "
            f"--out {BRONZE} --year {{{{ params.year }}}} --department {{{{ params.department }}}}"
        ),
    )

    branch = BranchPythonOperator(task_id="choose_target", python_callable=choose_target)

    dbt_build_local = BashOperator(
        task_id="dbt_build_local",
        cwd=f"{PROJECT}/dbt",
        bash_command="dbt build --profiles-dir .",
        env={"DVF_BRONZE_GLOB": f"{BRONZE}/**/*.parquet", "PATH": PATH},
    )

    upload = PythonOperator(task_id="upload_bronze", python_callable=upload_bronze)
    repair = PythonOperator(task_id="repair_table", python_callable=repair_table)

    dbt_build_athena = BashOperator(
        task_id="dbt_build_athena",
        cwd=f"{PROJECT}/dbt",
        bash_command="dbt build --profiles-dir . --target athena",
        env={
            "DVF_LAKE_BUCKET": BUCKET,
            "AWS_REGION": REGION,
            "AWS_PROFILE": "{{ var.value.get('aws_profile', 'dvf-agent') }}",
            "PATH": PATH,
        },
    )

    done = EmptyOperator(task_id="done", trigger_rule="none_failed_min_one_success")

    download >> bronze >> branch
    branch >> dbt_build_local >> done
    branch >> upload >> repair >> dbt_build_athena >> done
