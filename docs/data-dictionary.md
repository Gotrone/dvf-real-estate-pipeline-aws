# Data dictionary

Gold tables of the star schema (`dvf_gold` on Athena, same models on DuckDB). Definitions come
from `dbt/models/marts/*.sql` and `schema.yml`. Types are the logical types of the model
output (see the SQL for exact engine types).

## fact_sale

Grain: one row per sale (`id_mutation` in the source). DVF repeats the total price on every
line of a sale, so lines are aggregated first. Only sales of nature `Vente` with a positive
price are kept.

| Column | Type | Meaning | Rule |
|---|---|---|---|
| `sale_id` | string | Sale identifier | `id_mutation` of the source; unique, not null (tested) |
| `date_key` | integer | Date of the sale, as `YYYYMMDD` | Earliest line date of the sale; foreign key to `dim_date`; not null (tested) |
| `commune_code` | string | Main commune of the sale | Commune with the largest dwelling built area; ties (and sales without dwelling) go to the lowest code; foreign key to `dim_commune` |
| `property_type_key` | string | Dwelling type of the sale | Type (`Maison` or `Appartement`) with the largest built area, else `Terrain / autre`; foreign key to `dim_property_type` |
| `sale_value_eur` | decimal | Total sale price in EUR | Maximum of the line values (the price is repeated on each line); not null (tested) |
| `built_area_m2` | number | Built area of the dwellings | Sum over houses and apartments only (dependencies excluded), after deduplication; null without dwelling |
| `dwelling_units` | integer | Number of dwellings | Sum of deduplicated dwelling units; 0 without dwelling |
| `land_area_m2` | number | Land area | Sum of distinct land areas per parcel, disposition and land use |
| `price_per_m2` | number | Price per m2 of built area | `sale_value_eur / built_area_m2` when `built_area_m2 > 0`, else null |
| `is_mixed_use` | boolean | Sale mixing housing and commercial use | At least one dwelling and one `Local industriel. commercial ou assimilé` unit |
| `is_multi_commune` | boolean | Sale spanning several communes | More than one distinct commune code |
| `is_price_outlier` | boolean | Atypical price or area | `price_per_m2` below 300 or above 30,000 EUR, or built area under 9 m2 (judgement thresholds, not validated against an external reference) |

The three flags are meant to exclude atypical sales from price analyses. Deduplication of
dwellings and land is a heuristic: DVF has no unique dwelling identifier.

## dim_date

One row per distinct sale date in the staging table.

| Column | Type | Meaning |
|---|---|---|
| `date_key` | integer | `YYYYMMDD`; unique, not null (tested) |
| `date_day` | date | Calendar date |
| `year` | integer | Year |
| `quarter` | integer | Quarter (1 to 4) |
| `month` | integer | Month (1 to 12) |

## dim_commune

One row per distinct commune found in the data (derived from the source, not an official list).

| Column | Type | Meaning |
|---|---|---|
| `commune_code` | string | Commune code of the source (`code_commune`); unique, not null (tested) |
| `commune_name` | string | Commune name (`nom_commune`) |
| `department_code` | string | Department code (`code_departement`) |

## dim_property_type

Fixed list of three rows.

| `property_type_key` | `property_type_label` |
|---|---|
| `Maison` | House |
| `Appartement` | Apartment |
| `Terrain / autre` | Land / other |

`property_type_key` is unique and not null (tested).
