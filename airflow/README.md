# Local Airflow

A single-container Airflow (SQLite metadata DB, development only) that orchestrates the pipeline:
`download` -> `bronze` (Parquet) -> `dbt_build` (DuckDB star schema). The repository is mounted
at `/opt/dvf`; data lands in `data/` (ignored by Git).

```bash
docker compose -f airflow/docker-compose.yml up --build
# UI: http://localhost:8080 (user admin, password printed in the container logs)
```

Trigger `dvf_pipeline` with a config such as `{"year": 2024, "department": "34"}`.

Tested without Airflow's scheduler, on the synthetic fixture (no real download):

```bash
docker compose -f airflow/docker-compose.yml run --rm --no-deps --entrypoint bash airflow -c \
  'airflow db migrate && airflow tasks test dvf_pipeline bronze 2026-01-01'
```

Scope: local DuckDB only. Orchestrating the Athena run and the S3 upload is not done.
