-- P44 Decision Support / What-If Scenario Pack — SQLite schema.
-- SAMPLE data only (Mianwali General Store is fictional).

DROP VIEW IF EXISTS vw_category_monthly;
DROP VIEW IF EXISTS vw_daily_totals;
DROP TABLE IF EXISTS fact_daily_sales;
DROP TABLE IF EXISTS dim_category;
DROP TABLE IF EXISTS raw_daily_sales;
DROP TABLE IF EXISTS audit_load_log;

CREATE TABLE raw_daily_sales (
    sale_date        TEXT NOT NULL,
    category         TEXT NOT NULL,
    units            REAL NOT NULL CHECK (units >= 0),
    unit_price_pkr   REAL NOT NULL CHECK (unit_price_pkr > 0),
    unit_cost_pkr    REAL NOT NULL CHECK (unit_cost_pkr >= 0),
    revenue_pkr      REAL NOT NULL,
    gross_profit_pkr REAL NOT NULL
);

CREATE TABLE dim_category (
    category                 TEXT PRIMARY KEY,
    unit_price_pkr           REAL NOT NULL CHECK (unit_price_pkr > 0),
    unit_cost_pkr            REAL NOT NULL CHECK (unit_cost_pkr >= 0),
    mean_units_per_day       REAL NOT NULL,
    price_elasticity_assumed REAL NOT NULL
        CHECK (price_elasticity_assumed <= 0)
);

CREATE TABLE fact_daily_sales (
    sale_date        TEXT NOT NULL,
    category         TEXT NOT NULL REFERENCES dim_category(category),
    units            REAL NOT NULL,
    unit_price_pkr   REAL NOT NULL,
    unit_cost_pkr    REAL NOT NULL,
    revenue_pkr      REAL NOT NULL,
    gross_profit_pkr REAL NOT NULL,
    PRIMARY KEY (sale_date, category)
);

CREATE TABLE audit_load_log (
    load_id    INTEGER PRIMARY KEY,
    table_name TEXT    NOT NULL,
    row_count  INTEGER NOT NULL,
    loaded_at  TEXT    NOT NULL
);

-- Baseline month = history totals scaled to a 30-day month
-- (totals x 30 / distinct history days; 90 days -> totals / 3).
-- Units come from history; revenue/GP value those units at today's
-- shelf price and unit cost from dim_category, so a price change
-- inside the history cannot silently break the baseline tie-out.
CREATE VIEW vw_category_monthly AS
SELECT f.category,
       SUM(f.units) * 30.0
           / (SELECT COUNT(DISTINCT sale_date) FROM fact_daily_sales)
           AS units_per_month,
       c.unit_price_pkr,
       c.unit_cost_pkr,
       c.price_elasticity_assumed,
       SUM(f.units) * 30.0
           / (SELECT COUNT(DISTINCT sale_date) FROM fact_daily_sales)
           * c.unit_price_pkr AS revenue_per_month,
       SUM(f.units) * 30.0
           / (SELECT COUNT(DISTINCT sale_date) FROM fact_daily_sales)
           * (c.unit_price_pkr - c.unit_cost_pkr)
           AS gross_profit_per_month
FROM fact_daily_sales f
JOIN dim_category c ON c.category = f.category
GROUP BY f.category;

CREATE VIEW vw_daily_totals AS
SELECT sale_date,
       SUM(units)            AS units,
       SUM(revenue_pkr)      AS revenue_pkr,
       SUM(gross_profit_pkr) AS gross_profit_pkr
FROM fact_daily_sales
GROUP BY sale_date;
