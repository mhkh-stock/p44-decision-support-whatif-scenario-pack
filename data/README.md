# Data — P44 Decision Support / What-If Scenario Pack

All data is SAMPLE: Mianwali General Store is fictional and every
value is invented (seed 44). No real business or person is involved.

## Files

| File | Rows | What it is |
|---|---:|---|
| `raw/daily_sales_SAMPLE.csv` | 540 | Daily units/revenue/GP by category, 2026-09-14 – 2026-12-12 (90 days) |
| `raw/categories_SAMPLE.csv` | 6 | Shelf price, unit cost, mean units/day, elasticity assumption |
| `raw/data_manifest.json` | — | Generation contract + fixed costs + model assumptions |
| `processed/scenario_warehouse.db` | — | Built SQLite warehouse (NOT committed; rebuilds from scripts) |
| `schema.sql` | — | Raw + fact + dimension + audit + 2 views DDL |

## Baseline month by category (90-day totals x 30/90)

| Category | Price PKR | Cost PKR | Elasticity (assumed) | Units/month | Revenue/month |
|---|---:|---:|---:|---:|---:|
| Dairy & Eggs | 180 | 148 | -1.5 | 4,526 | PKR 814,620 |
| Fresh Produce | 150 | 118 | -1.7 | 5,095 | PKR 764,200 |
| Household | 350 | 272 | -2.0 | 2,051 | PKR 717,733 |
| Personal Care | 260 | 190 | -2.2 | 1,797 | PKR 467,220 |
| Snacks & Drinks | 120 | 88 | -2.4 | 6,777 | PKR 813,240 |
| Staples | 420 | 365 | -1.1 | 3,062 | PKR 1,286,040 |

Baseline month totals: 23,307 units, revenue
PKR 4,863,053, gross profit PKR 978,867
(20.1% margin), fixed costs
PKR 570,000/month (rent PKR 180,000, utilities
PKR 65,000, other PKR 55,000, staff
6 × PKR 45,000), net
PKR 408,867/month.

## Known quirks of this SAMPLE

- Shelf price and unit cost are constant per category across the
  90 days, so elasticity **cannot** be estimated from this
  history — the values above are stated assumptions, stress-tested in
  the sensitivity grid. The same warning applies to real clients
  whose prices never changed.
- Daily units are Poisson draws around a mean with a weekend lift
  (×1.18) and a small upward trend (+5.4% over the quarter).
- Baseline month = 90-day totals x 30/90 (a 30-day
  month), units valued at today's shelf price/cost; no seasonal
  adjustment.
- Demand model is linear and claimed only for -10%..+20% price change.
