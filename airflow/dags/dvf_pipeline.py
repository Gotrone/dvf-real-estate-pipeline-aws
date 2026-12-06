"""Local orchestration of the DVF pipeline: download -> bronze Parquet -> dbt build (DuckDB).

Trigger with a config such as {"year": 2024, "department": "34"}.
"""
from __future__ import annotations

from datetime import datetime

from airflow.models.param import Param
from airflow.operators.bash import BashOperator

from airflow import DAG

PROJECT = "/opt/dvf"
RAW = f"{PROJECT}/data/raw"
BRONZE = f"{PROJECT}/data/bronze"

with DAG(
    dag_id="dvf_pipeline",
    description="DVF open data: download, convert to bronze Parquet, build the dbt star schema",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    params={
        "year": Param(2024, type="integer", minimum=2014, description="DVF publication year"),
        "department": Param("34", type="string", description="Department code, e.g. 34, 2A, 971"),
    },
    tags=["dvf"],
) as dag:
    download = BashOperator(
        task_id="download",
        bash_command=(
            f"python -m dvf_pipeline.cli download --year {{{{ params.year }}}} "
            f"--department {{{{ params.department }}}} --dest {RAW}"
        ),
    )

    bronze = BashOperator(
        task_id="bronze",
        bash_command=(
            f"python -m dvf_pipeline.cli bronze --input {RAW}/dvf_{{{{ params.year }}}}_{{{{ params.department }}}}.csv.gz "
            f"--out {BRONZE} --year {{{{ params.year }}}} --department {{{{ params.department }}}}"
        ),
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        cwd=f"{PROJECT}/dbt",
        bash_command="dbt build --profiles-dir .",
        env={"DVF_BRONZE_GLOB": f"{BRONZE}/**/*.parquet", "PATH": "/home/airflow/.local/bin:/usr/bin:/bin"},
    )

    download >> bronze >> dbt_build
