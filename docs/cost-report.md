# Cost report

Figures measured on 2026-12-08 with `scripts/cost_report.py` (read-only, no keys in the repo).
Scope: **one department-year** (Herault, 2024). Everything below about larger volumes is an
**estimate**, not a measurement.

## Method

- Athena: every query of the `dvf-pipeline-wg` workgroup is listed with
  `list_query_executions`; `DataScannedInBytes` is summed. Athena bills at least 10 MB per query,
  so the billed volume uses that floor. Price assumed: 5 USD per TB scanned (check the current
  price for `eu-north-1`).
- S3: objects are listed per bucket and top-level prefix (size and count).
- Budget: `dvf-pipeline-monthly` is read from AWS Budgets.
- Cost Explorer is **not** queried: it bills per request, and the account's real invoice is only
  visible in the console. The numbers below are therefore usage-based estimates, not billed amounts.

## Measured (2026-12-08)

| Item | Value |
|---|---|
| Athena queries in the workgroup | 120 |
| Data scanned | 13.0 MB |
| Billed volume (10 MB minimum per query) | 1,200 MB |
| Estimated Athena cost | ~0.006 USD |
| Lake bucket | 145 objects, 2.13 MB (`bronze/` 1.72 MB, `athena-results/` 0.41 MB) |
| State bucket | 1 object, 0.01 MB |
| Budget `dvf-pipeline-monthly` | limit 5 USD/month, actual spend 0.00 USD |

The 10 MB minimum dominates: most queries scan far less, so the cost is driven by the number of
queries (dbt runs many small ones), not by data volume.

## Projection (estimate)

Bronze for one department-year is 1.7 MB of Parquet for 69,651 lines. Scaling linearly by line
count (a rough assumption: department sizes vary a lot):

| Scope | Bronze size | One full scan | S3 storage per month |
|---|---|---|---|
| 1 department-year (measured) | 1.7 MB | negligible | < 0.001 USD |
| 1 year, all departments (~100, estimated ~3 million lines) | ~75 MB | ~75 MB, billed ~0.0004 USD | < 0.01 USD |
| France, 5 years (estimated) | ~400 MB | ~0.002 USD per full scan | < 0.01 USD |

Even with these rough numbers, storage and scans stay in cents. The real risks are many small
queries (10 MB floor each), accidental full scans of the bronze table without a partition
filter, and orchestration or compute services added later (Airflow on a server, Glue jobs), which
are not part of the current stack and are not estimated here.

## Levers already in place

- **Parquet, partitioned by year and department**: queries that filter on the partition read only
  the relevant files.
- **Workgroup cap of 1 GiB scanned per query** (enforced): a runaway query costs at most about
  0.005 USD.
- **Athena results expire after 7 days** (S3 lifecycle rule on `athena-results/queries/`; it also matches the dbt tables, see the open issue below).
- **Monthly budget of 5 USD** with an e-mail alert at 80% (an alert, not a block).

## Finding to keep in mind (open issue)

The dbt gold tables (`dvf_gold`) are stored under the workgroup's enforced result location, not
under the `gold/` directory set in the dbt profile. Before 2026-12-08 that was
`athena-results/tables/`; the 7-day expiration rule covered it.

On 2026-12-08 the result location and the expiration rule were both moved to
`athena-results/queries/` (Terraform, 2 in-place changes). **This did not fix the problem**: after
the change, a `dbt build` placed `dvf_gold.fact_sale` at
`athena-results/queries/tables/<id>`, which is still covered by the rule. dbt appears to derive
the table location from the workgroup output location, so any prefix chosen for results also
holds the tables.

Consequence: an old gold table would lose its data files after 7 days. It works in practice
because each DAG run rebuilds the tables. Options to fix it properly (not done, each needs a
decision):

1. Stop enforcing the workgroup configuration so the `gold/` directory of the dbt profile is used
   (this also drops the enforced output location; the per-query scan cap stays).
2. Keep the enforced location but remove the expiration rule and clean old query results by hand.
3. Add expiration rules on the dated result prefixes (`queries/<year>/`) only.

## Regenerate

```bash
AWS_PROFILE=<profile> python scripts/cost_report.py
```
