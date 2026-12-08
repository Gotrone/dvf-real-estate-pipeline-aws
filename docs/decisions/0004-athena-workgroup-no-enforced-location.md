# ADR 0004: Athena workgroup without an enforced result location

**Context.** Query results expire after 7 days (S3 lifecycle rule). With the workgroup configuration
enforced, dbt-athena wrote the gold tables under the workgroup's result location, so the same
expiration rule covered them. Moving the results to `athena-results/queries/` did not change this:
the tables followed the new location.

**Decision.** Set `enforce_workgroup_configuration = false`. The `s3_data_dir` of the dbt profile
is honoured and the tables live under `gold/dvf_gold/<table>`, outside the expiration rule. Query
results go to `athena-results/queries/` and still expire after 7 days. The per-query scan cap
(1 GiB) is unchanged.

**Cost.** The workgroup no longer forces its result location on clients: a client that sets its
own location is not constrained.
