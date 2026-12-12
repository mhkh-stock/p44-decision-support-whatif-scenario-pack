# P44 — Decision Support / What-If Scenario Pack: Full Documentation

I am Muhammad Hashir. I built this project as a SAMPLE delivery. It
answers one pricing decision with numbers, not a guess.

Mianwali General Store is a fictional business. The sales history is
demo data. No real business or person is involved. I do not claim this
as real client work. The method is the real product. The same method
runs on a real shop's history in the same way.

Every number in this document comes from the code, the SAMPLE data, or
the outputs in this repo. I checked each number before writing it.

## 1. Overview

I built a what-if pack for a price change. It takes 90 days of daily
sales by category. It builds a baseline month from that history. It
then models price changes from -10% to +20%.

The pack gives a scenario ladder, two sensitivity grids, break-even
volume, a staffing check, and one staged recommendation. The owner can
change the yellow input cells in the workbook. Every scenario moves
with the new inputs.

The SAMPLE history runs from 2026-09-14 to 2026-12-12. That is 90
days and 6 categories. The baseline month makes net profit of
PKR 408,867. My staged recommendation is a +10% price rise first. It
models net profit of PKR 631,989 a month. That is PKR 223,122 more
than base, or +54.6%.

I used Python 3.12, SQL on SQLite, Excel with live formulas,
matplotlib for charts, and reportlab for the PDF report. The pinned
versions are in `requirements.txt`. There is no server and no paid
service in this project.

## 2. Business problem

A shop owner faces rising costs. The hard question is simple. If I
raise prices 10%, how much volume do I lose? Do I actually make more
money? What if I cut prices instead?

Guessing fails in both directions. A rise can empty the shop. A cut
can fill it with volume that makes almost no profit. The owner needs
the decision modelled before it is taken.

The model must also show where it breaks. Demand may fall more than
expected. Costs may rise again. Staff may not serve the extra volume
after a cut. A single forecast hides all of that. This pack shows the
range, the safety margin, and the staffing effect.

## 3. What it delivers

I deliver five things.

First, a baseline month built from history. I never type the baseline
by hand. It comes from the warehouse view.

Second, a price ladder. It covers -10%, -5%, 0%, +5%, +10%, +15%, and
+20%. Each step shows units, revenue, gross profit, net profit, gain
against base, and volume retention.

Third, two sensitivity grids. One grid varies demand elasticity from
-0.6 to -2.2. The other varies unit-cost inflation from 0% to +15%.
The owner can see where the decision stops working.

Fourth, break-even and staffing. I show the units needed to cover
fixed costs at each price. I also show the volume floor that keeps
gross profit at today's level. I check staff capacity for one fewer,
current, and one more staff member.

Fifth, a staged recommendation with honest limits. The deliverable is
a live Excel workbook and a 3-page PDF decision report. The repo also
holds the data, the SQL, the charts, and the checks.

## 4. Data

All data is SAMPLE data. I generated it with seed 44 in
`src/generate_data.py`. That script is for the sample only. I do not
run it on a real client.

| File | Rows | What it holds |
|---|---:|---|
| `data/raw/daily_sales_SAMPLE.csv` | 540 | Daily units, price, cost, revenue, and gross profit by category |
| `data/raw/categories_SAMPLE.csv` | 6 | Shelf price, unit cost, mean units a day, assumed elasticity |
| `data/raw/data_manifest.json` | — | Seed, dates, fixed costs, and model assumptions |

The 540 daily rows are 90 days times 6 categories. The 90-day totals
are 69,921 units, revenue of PKR 14,589,160, and gross profit of
PKR 2,936,600.

Daily units are Poisson draws around a mean. I added a weekend lift of
×1.18. I also added a small upward trend of +5.4% over the quarter.
Shelf price and unit cost stay constant per category. That fact
matters. It means elasticity cannot be estimated from this history.

The baseline month by category is:

| Category | Price PKR | Cost PKR | Elasticity (assumed) | Units/month | Revenue/month |
|---|---:|---:|---:|---:|---:|
| Dairy & Eggs | 180 | 148 | -1.5 | 4,526 | PKR 814,620 |
| Fresh Produce | 150 | 118 | -1.7 | 5,095 | PKR 764,200 |
| Household | 350 | 272 | -2.0 | 2,051 | PKR 717,733 |
| Personal Care | 260 | 190 | -2.2 | 1,797 | PKR 467,220 |
| Snacks & Drinks | 120 | 88 | -2.4 | 6,777 | PKR 813,240 |
| Staples | 420 | 365 | -1.1 | 3,062 | PKR 1,286,040 |

Units and revenue in this table are rounded. The exact values sit in
`outputs/scenario_summary.json`.

Monthly fixed costs total PKR 570,000. Rent is PKR 180,000. Utilities
are PKR 65,000. Other fixed costs are PKR 55,000. Staff cost is
6 staff at PKR 45,000 each, which is PKR 270,000. One staff member
can serve 4,200 units a month in this SAMPLE.

## 5. Architecture / pipeline

The pipeline has one direction. History goes in. A decision comes out.

```text
Daily sales history (SAMPLE)
        |
        v
SQLite warehouse  ->  baseline month (vw_category_monthly)
        |
        +-- elasticity assumptions (stated, not estimated)
        v
Price ladder -10%..+20% + 2 sensitivity grids
+ break-even + staffing
        |
        v
Live Excel workbook + 3-page PDF report + CSVs + charts
        |
        v
Independent checks (raw CSV recompute + SQL what-if + recalc)
```

`src/build_pipeline.py` loads the CSVs into SQLite. It validates the
inputs before it writes anything. Unknown categories fail. Duplicate
days fail. Negative units fail. Broken revenue arithmetic fails. On a
failure, the previous warehouse stays in place.

`src/analysis.py` is the single source for the model numbers. It reads
the baseline view. It writes `outputs/scenario_summary.json` and the
SAMPLE CSVs. Every other file reads that summary.

`src/build_charts.py` makes 4 charts from the summary.
`src/build_workbook.py` builds the workbook with live formulas.
`src/recalc.py` recalculates the workbook in LibreOffice.
`src/build_report.py` builds the PDF report. `src/build_method.py`
renders `docs/method.md` as a PDF. `src/build_docs.py` generates the
README, the package note, and the data README from the summary, so the
docs cannot drift from the numbers.

`src/run_all.py` runs every step in order and ends with the checks.
With `--client`, it skips SAMPLE generation and uses the CSVs already
in `data/raw/`.

## 6. Database design

The schema is in `data/schema.sql`. It has 4 tables and 2 views.

`raw_daily_sales` holds the history as landed. `dim_category` holds
one row per category. It stores shelf price, unit cost, mean units a
day, and the assumed elasticity. A check keeps elasticity at or below
zero. `fact_daily_sales` holds the clean daily fact. Its primary key
is sale date plus category. It references `dim_category`.
`audit_load_log` records each load with its row count and time.

`vw_category_monthly` is the baseline month. It scales history totals
to a 30-day month. For 90 days, that is totals times 30/90, or totals
divided by 3. Units come from history. Revenue and gross profit value
those units at today's shelf price and unit cost. So a price change
inside the history cannot break the baseline tie-out.

`vw_daily_totals` gives units, revenue, and gross profit per day. I
use it for the history chart and the weekend check.

The built database is `data/processed/scenario_warehouse.db`. It is
generated locally. It is not stored in the repo. The scripts rebuild
it from the CSVs.

## 7. Transformation & analysis logic

The baseline month is 23,307 units. Revenue is PKR 4,863,053. Gross
profit is PKR 978,867. That is a 20.1% margin. Fixed costs are
PKR 570,000. Net profit is PKR 408,867 a month.

The demand model is linear and stated plainly:

```text
units'        = units x max(0, 1 + elasticity x price change)
revenue'      = units' x price x (1 + price change)
gross profit' = units' x (price x (1 + price change)
                          - cost x (1 + cost inflation))
net'          = gross profit' - fixed costs
```

I apply the model per category. Each category has its own assumed
elasticity. Staples are least elastic at -1.1. Snacks & Drinks are
most elastic at -2.4. The revenue-weighted elasticity is -1.72.

Elasticity is an assumption, not an estimate. The SAMPLE shelf price
never changed. History cannot identify elasticity from constant
prices. Pretending to estimate it would be fabrication. So I state
the values, stress-test them in a grid, and stage the move. The trial
month measures the real response.

The elasticity grid uses one uniform elasticity for all categories. It
runs from -0.6 to -2.2 in 5 steps. The cost grid runs from 0% to +15%
unit-cost inflation in 4 steps. Both grids show net profit for each of
the 7 price steps.

Break-even uses contribution per unit. Contribution is gross profit
divided by units, with the mix held constant. Break-even units are
fixed costs divided by contribution per unit. I also compute the
retention floor. That is base gross profit divided by gross profit at
the new prices with today's volume. Below that floor, the rise stops
paying.

Staffing capacity is staff count times 4,200 units. Utilisation above
100% means the scenario cannot be served. I price one fewer, current,
and one more staff member.

My recommendation rule is strict. The staged move must beat base
across the whole elasticity grid. It must keep a wide retention safety
margin. It must be measurable after one month. I do not recommend the
grid maximum by default. If the staged move does not beat base, the
pack says so plainly.

`sql/analysis_queries.sql` holds 10 queries. Q1 to Q6 describe the
baseline. Q7 to Q10 re-run the what-if in pure SQL. That gives an
independent cross-check of the Python model.

## 8. Outputs

| Output | What it is |
|---|---|
| `outputs/scenario_workbook_SAMPLE.xlsx` | The deliverable workbook, 9 sheets, live formulas |
| `outputs/scenario_report_SAMPLE.pdf` | The deliverable 3-page decision report |
| `outputs/scenario_summary.json` | Machine-readable headline numbers |
| `outputs/scenarios_SAMPLE.csv` | The 7-step price ladder as data |
| `outputs/sensitivity_elasticity_SAMPLE.csv` | Price × elasticity net-profit grid |
| `outputs/sensitivity_cost_SAMPLE.csv` | Price × cost-inflation net-profit grid |
| `outputs/breakeven_SAMPLE.csv` | Break-even units and retention floor per step |
| `outputs/staffing_SAMPLE.csv` | Capacity, utilisation, and net for 5, 6, and 7 staff |
| `outputs/scenario_curve.png` | Net profit by price change, with elasticity band |
| `outputs/sensitivity_heatmap.png` | Price × elasticity heatmap |
| `outputs/breakeven_chart.png` | Gross profit against fixed costs, base vs +10% |
| `outputs/history_daily.png` | 90-day daily revenue history |
| `docs/method.md` + `docs/method.pdf` | The run-book: model, grids, break-even, limits |

The workbook sheets are Overview, Inputs, Base_Data, Scenarios,
Sensitivity_E, Sensitivity_C, BreakEven, Staffing, and Method. The
yellow cells on Inputs drive everything. Every grid cell is a live
formula over Base_Data and Inputs. The workbook uses the `_xlfn.`
prefix for MAXIFS so LibreOffice calculates it correctly.

## 9. Data-quality checks

`src/checks.py` is the verification suite. I ran it on this SAMPLE. It
passed all 1,442 checks, with 0 failed. It prints
`ALL CHECKS PASSED (1442 checks)`.

The checks do not trust the build. They recompute the model
independently from the raw CSVs. They re-run the what-if in SQL. They
recalculate the workbook in LibreOffice and compare the cells. So
Python, SQL, and Excel must all agree.

The pipeline also validates before it writes. Unknown categories,
duplicate days, negative units, and broken revenue arithmetic fail
cleanly. The old warehouse is kept on a failure.

## 10. How to run

1. Install the pinned tools: `pip install -r requirements.txt`.
2. Rebuild the SAMPLE and run every check: `python3 src/run_all.py`.
3. Open `outputs/scenario_workbook_SAMPLE.xlsx` and change the yellow
   cells on Inputs.
4. Read `outputs/scenario_report_SAMPLE.pdf` for the decision.
5. For a real client, put their CSVs in `data/raw/`, set their fixed
   costs and elasticity assumptions, and run
   `python3 src/run_all.py --client`.

The recalculation step needs LibreOffice. Everything else is Python
and SQLite.

## 11. Results

All results below are SAMPLE results. They prove the method. They are
not a real shop's results.

The price ladder is:

| Price change | Units/month | Revenue | Net profit | Net vs base |
|---|---:|---:|---:|---:|
| -10% | 27,621 | PKR 5,128,324 | PKR 18,728 | -390,139 |
| -5% | 25,464 | PKR 5,016,566 | PKR 234,674 | -174,192 |
| +0% | 23,307 | PKR 4,863,053 | PKR 408,867 | +0 |
| +5% | 21,150 | PKR 4,667,787 | PKR 541,305 | +132,438 |
| +10% | 18,993 | PKR 4,430,766 | PKR 631,989 | +223,122 |
| +15% | 16,836 | PKR 4,151,991 | PKR 680,918 | +272,052 |
| +20% | 14,680 | PKR 3,831,462 | PKR 688,094 | +279,227 |

Units and money are rounded to whole rupees here. Exact values sit in
`outputs/scenarios_SAMPLE.csv`.

I recommend +10% first, staged. Net profit rises from PKR 408,867 to
PKR 631,989. Volume retention is 81.5% of today. The retention floor
is 66.8%. So volume can fall much further than modelled before gross
profit drops back to today's level. That gap is the safety margin.

The modelled optimum is +20%, at PKR 688,094. But it beats +15% by
only PKR 7,176. At the most elastic grid column, -2.2, +20% makes
PKR 522,827. That is less than +10% at the same elasticity, which
makes PKR 572,834. So +20% loses if demand is more elastic than
assumed. Staging buys the real elasticity reading first. After one
month of real volume, the owner can consider +15%.

The +10% step beats base at every elasticity in the grid. Even at
-2.2, it makes PKR 572,834 against base PKR 408,867.

A 10% price cut is the dangerous direction. Net profit collapses to
PKR 18,728. Volume rises to 27,621 units. Six staff can serve 25,200
units. Utilisation would be 109.6%. The cut forces a seventh hire.

Cost inflation is the bigger threat. A 10% rise in unit costs with no
price rise leaves net profit of only PKR 20,448. With a +10% price
rise, the same cost shock leaves PKR 309,111. The price rise is also
the hedge.

Break-even volume falls from 13,572 units a month at today's prices
to 9,007 units at +10%. At +10%, 5 staff could serve the lower volume
at 90.4% utilisation. That saves one wage and lifts net to
PKR 676,989. I still advise holding 6 staff through the trial month.
Service stays safe while the real response is measured.

## 12. Limitations & honest notes

The business is fictional. The data is SAMPLE data. The numbers prove
the method only.

Elasticities are assumed, not measured. The shelf price never changed
in the history, so no honest estimate exists. The grid and the staged
trial handle that risk. They do not remove it.

The price change is uniform across all 6 categories. Category-by-
category pricing is a follow-on analysis. The model has no competitor
reaction. It has no mix shift beyond category elasticity. It has no
stock-outs and no one-off repricing costs. Fixed costs stay at
baseline, except in the staffing scenarios.

The demand model is linear. I claim it only inside the modelled range,
from -10% to +20%. Outside that range, demand curves bend. Do not
extrapolate this model beyond it.

The baseline month has no seasonal adjustment. It is 90-day totals
scaled to 30 days. A real client with strong seasons needs that stated
and handled.

This pack informs the decision. The owner still decides. It is not
market research, not a demand forecast beyond the stated model, and
not accounting or tax advice.

## 13. File structure

```text
p44-decision-support-whatif-scenario-pack/
├── README.md                 Short version of this document
├── DOCUMENTATION.md          This file
├── PACKAGE-NOTE.md           Service note and tiers
├── LICENSE
├── requirements.txt          Pinned Python versions
├── data/
│   ├── README.md             Data inventory and quirks
│   ├── schema.sql            Raw + fact + dimension + audit + 2 views
│   ├── raw/
│   │   ├── daily_sales_SAMPLE.csv    540 rows, 90 days × 6 categories
│   │   ├── categories_SAMPLE.csv     6 categories, price/cost/elasticity
│   │   └── data_manifest.json        Seed, fixed costs, assumptions
│   └── processed/
│       └── scenario_warehouse.db     Built locally, not in the repo
├── docs/
│   ├── method.md             Run-book
│   └── method.pdf            Run-book as PDF
├── sql/
│   └── analysis_queries.sql  10 queries, baseline + SQL what-if
├── src/
│   ├── generate_data.py      Makes the SAMPLE history, seed 44
│   ├── build_pipeline.py     Validates and builds the warehouse
│   ├── analysis.py           Scenario model, summary JSON + CSVs
│   ├── build_charts.py       4 charts from the summary
│   ├── build_workbook.py     9-sheet live-formula workbook
│   ├── recalc.py             LibreOffice recalculation
│   ├── build_report.py       3-page PDF decision report
│   ├── build_method.py       method.md to PDF
│   ├── build_docs.py         README and notes from the summary
│   ├── checks.py             1,442 independent checks
│   └── run_all.py            One-command rebuild + checks
└── outputs/
    ├── scenario_workbook_SAMPLE.xlsx
    ├── scenario_report_SAMPLE.pdf
    ├── scenario_summary.json
    ├── scenarios_SAMPLE.csv
    ├── sensitivity_elasticity_SAMPLE.csv
    ├── sensitivity_cost_SAMPLE.csv
    ├── breakeven_SAMPLE.csv
    ├── staffing_SAMPLE.csv
    ├── scenario_curve.png
    ├── sensitivity_heatmap.png
    ├── breakeven_chart.png
    └── history_daily.png
```

I left `README.md` untouched when adding this file. That is the whole
project. One decision in, a priced range of outcomes out, with the
assumptions stated and every number checked three ways.
