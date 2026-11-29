-- Small helpers so the same models run on DuckDB (local, CI) and Athena (AWS).

-- Integer date key such as 20240131, without strftime / date_format.
{% macro date_key(date_col) -%}
    cast(year({{ date_col }}) * 10000 + month({{ date_col }}) * 100 + day({{ date_col }}) as integer)
{%- endmacro %}

-- Bronze layer: Parquet files on DuckDB, the Glue table dvf_bronze on Athena.
{% macro bronze_relation() -%}
    {%- if target.type == 'athena' -%}
        {{ source('bronze', 'dvf_bronze') }}
    {%- else -%}
        read_parquet('{{ env_var("DVF_BRONZE_GLOB", "../data/bronze/**/*.parquet") }}', hive_partitioning = true)
    {%- endif -%}
{%- endmacro %}
