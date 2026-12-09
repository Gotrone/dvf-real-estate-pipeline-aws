-- Example analysis on the gold star schema, Herault 2024.
-- Run on Athena (workgroup dvf-pipeline-wg), each statement separately.
-- Sales flagged as mixed use, multi-commune or price outlier are excluded from price analyses.

-- (a) Median price per m2 by commune and property type (houses and apartments),
--     communes with at least 10 sales of that type.
SELECT
    c.commune_name,
    p.property_type_label,
    count(*)                              AS sales,
    approx_percentile(f.price_per_m2, 0.5) AS median_price_per_m2
FROM dvf_gold.fact_sale f
JOIN dvf_gold.dim_commune       c ON c.commune_code      = f.commune_code
JOIN dvf_gold.dim_property_type p ON p.property_type_key = f.property_type_key
JOIN dvf_gold.dim_date          d ON d.date_key          = f.date_key
WHERE d.year = 2024
  AND p.property_type_key IN ('Maison', 'Appartement')
  AND f.price_per_m2 IS NOT NULL
  AND NOT f.is_mixed_use
  AND NOT f.is_multi_commune
  AND NOT f.is_price_outlier
GROUP BY c.commune_name, p.property_type_label
HAVING count(*) >= 10
ORDER BY p.property_type_label, median_price_per_m2 DESC;

-- (b) Number of sales per month (all sales in fact_sale).
SELECT d.month, count(*) AS sales
FROM dvf_gold.fact_sale f
JOIN dvf_gold.dim_date d ON d.date_key = f.date_key
WHERE d.year = 2024
GROUP BY d.month
ORDER BY d.month;
