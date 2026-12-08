FROM apache/airflow:2.10.5-python3.11
USER root
# dbt-athena pulls dependencies that may need a compiler on some platforms.
RUN apt-get update && apt-get install -y --no-install-recommends gcc python3-dev \
    && rm -rf /var/lib/apt/lists/*
USER airflow
# The project source is mounted at /opt/dvf and put on PYTHONPATH (see docker-compose.yml).
RUN pip install --no-cache-dir "duckdb>=1.1" "requests>=2.31" "dbt-duckdb>=1.9" "dbt-athena>=1.9"
