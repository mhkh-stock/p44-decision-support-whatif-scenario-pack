-- P44 Decision Support / What-If Scenario Pack — analysis queries.
-- SAMPLE warehouse (Mianwali General Store is fictional).
-- Q1-Q6 describe the baseline; Q7-Q10 run the what-if in pure SQL.

-- Q1. History span and totals (the auditable baseline).
SELECT COUNT(DISTINCT sale_date) AS days, MIN(sale_date) AS first_day,
       MAX(sale_date) AS last_day, SUM(units) AS units,
       SUM(revenue_pkr) AS revenue_pkr,
       SUM(gross_profit_pkr) AS gross_profit_pkr
FROM fact_daily_sales;

-- Q2. Baseline month by category (history totals x 30/days).
SELECT * FROM vw_category_monthly ORDER BY revenue_per_month DESC;

-- Q3. Category margin % — thin-margin categories gain most from a rise.
SELECT category, unit_price_pkr, unit_cost_pkr,
       ROUND(100.0 * (unit_price_pkr - unit_cost_pkr) / unit_price_pkr, 1)
           AS margin_pct,
       price_elasticity_assumed
FROM dim_category ORDER BY margin_pct;

-- Q4. Daily revenue pattern (weekend lift check).
SELECT CASE WHEN CAST(strftime('%w', sale_date) AS INTEGER) IN (0, 6)
            THEN 'weekend' ELSE 'weekday' END AS day_type,
       COUNT(*) AS days, ROUND(AVG(revenue_pkr)) AS avg_revenue_pkr
FROM vw_daily_totals GROUP BY day_type;

-- Q5. Monthly trend inside the history (is the baseline stable?).
SELECT strftime('%Y-%m', sale_date) AS month, COUNT(DISTINCT sale_date) AS days,
       SUM(units) AS units, SUM(revenue_pkr) AS revenue_pkr
FROM fact_daily_sales GROUP BY month ORDER BY month;

-- Q6. Revenue-weighted elasticity assumption.
SELECT ROUND(SUM(price_elasticity_assumed * revenue_per_month)
             / SUM(revenue_per_month), 2) AS weighted_elasticity
FROM vw_category_monthly;

-- Q7. What-if in SQL: one price change (edit 0.10) across all categories.
--     units' = units x MAX(0, 1 + elasticity x price_change)
SELECT ROUND(SUM(units_per_month
                 * MAX(0, 1 + price_elasticity_assumed * 0.10))) AS units,
       ROUND(SUM(units_per_month
                 * MAX(0, 1 + price_elasticity_assumed * 0.10)
                 * unit_price_pkr * 1.10)) AS revenue_pkr,
       ROUND(SUM(units_per_month
                 * MAX(0, 1 + price_elasticity_assumed * 0.10)
                 * (unit_price_pkr * 1.10 - unit_cost_pkr)))
           AS gross_profit_pkr
FROM vw_category_monthly;

-- Q8. Scenario ladder -10%..+20% in SQL (net = GP - fixed costs;
--     570000 is this SAMPLE's monthly fixed total from the manifest —
--     replace it with the client's fixed total on a real run).
WITH changes(x) AS (VALUES (-0.10), (-0.05), (0.0), (0.05),
                           (0.10), (0.15), (0.20))
SELECT printf('%+.0f%%', x * 100) AS price_change,
       ROUND(SUM(units_per_month
                 * MAX(0, 1 + price_elasticity_assumed * x))) AS units,
       ROUND(SUM(units_per_month
                 * MAX(0, 1 + price_elasticity_assumed * x)
                 * (unit_price_pkr * (1 + x) - unit_cost_pkr))
             - 570000) AS net_profit_pkr
FROM vw_category_monthly CROSS JOIN changes
GROUP BY x ORDER BY x;

-- Q9. Sensitivity: price change x uniform elasticity (net profit).
WITH changes(x) AS (VALUES (-0.10), (0.0), (0.10), (0.20)),
     elas(e) AS (VALUES (-0.6), (-1.4), (-2.2))
SELECT printf('%+.0f%%', x * 100) AS price_change, e AS elasticity,
       ROUND(SUM(units_per_month * MAX(0, 1 + e * x)
                 * (unit_price_pkr * (1 + x) - unit_cost_pkr))
             - 570000) AS net_profit_pkr
FROM vw_category_monthly CROSS JOIN changes CROSS JOIN elas
GROUP BY x, e ORDER BY x, e;

-- Q10. Break-even units at base prices: fixed / contribution per unit
--      (570000 = SAMPLE fixed total, as in Q8).
SELECT ROUND(570000.0
             / (SUM(gross_profit_per_month) / SUM(units_per_month)))
           AS breakeven_units_per_month,
       ROUND(SUM(units_per_month)) AS base_units_per_month
FROM vw_category_monthly;
