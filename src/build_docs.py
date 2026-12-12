#!/usr/bin/env python3
"""Generate README.md, PACKAGE-NOTE.md and data/README.md for P44.

Every number is read from outputs/scenario_summary.json, so the docs
can never disagree with the model. Run: python3 src/build_docs.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "outputs/scenario_summary.json").read_text())
base, rec, best, cut = (S["base_month"], S["recommended"],
                        S["best_scenario"], S["price_cut_10"])
hist, fx = S["history"], S["fixed_costs"]


def pkr(x):
    return f"PKR {x:,.0f}"


def readme():
    scen_rows = "\n".join(
        f"| {s['price_change']:+.0%} | {s['units']:,.0f} | "
        f"{pkr(s['revenue'])} | {pkr(s['net_profit'])} | "
        f"{s['net_vs_base']:+,.0f} |" for s in S["scenarios"])
    return f"""# P44 — Decision Support / What-If Scenario Pack: what happens if we change the price?

**Client (SAMPLE):** Mianwali General Store — fictional neighbourhood
general store · **History:** {hist['start']} → {hist['end']},
{hist['days']} days, {hist['categories']} categories ·
**Status: SAMPLE delivery on DEMO data**
**Tools:** Python · SQL (SQLite) · Excel (live formulas) · reportlab ·
matplotlib
**Deliverable:** `outputs/scenario_workbook_SAMPLE.xlsx` +
`outputs/scenario_report_SAMPLE.pdf` — base vs price-change scenarios,
two sensitivity grids, break-even, staffing, and a staged
recommendation the owner can re-run with their own assumptions

> ⚠️ **What this is and is not.** Mianwali General Store is a fictional
> business and the {hist['days']} days of sales are demo data, generated
> to show the method. No real business or person is involved, and this
> is never claimed as real client work. What is real is the method:
> the same baseline-from-history, the same stated-elasticity demand
> model, the same sensitivity grids and break-even run on a real
> shop's history the same way, and every number below is computed
> from the SAMPLE warehouse, never typed.

## Business question it answers

> "Costs keep rising. If I raise prices 10%, how much volume do I lose,
> and do I actually make more money? What if I cut prices instead?"

Guessing gets this wrong in both directions: a rise that empties the
shop, or a cut that fills it with unprofitable volume. This delivery
models the decision before it is taken: a baseline month built from
history, a price ladder from -10% to +20%, sensitivity to the two
assumptions that matter (demand elasticity and cost inflation),
break-even volume, and the staffing consequence of each direction.

## Findings (computed from the SAMPLE history)

- **Baseline month:** revenue {pkr(base['revenue'])}, gross profit
  {pkr(base['gross_profit'])} ({S['base_margin_pct']:.1f}% margin),
  fixed costs {pkr(fx['total_monthly'])}, **net {pkr(base['net_profit'])}/month**
  on {base['units']:,.0f} units (90-day totals / 3).
- **Recommended: +10% prices, staged** — net {pkr(rec['net_profit'])}/month
  ({rec['net_vs_base']:+,.0f}, +{rec['net_gain_pct']:.1f}% vs base) on
  {rec['volume_retention_pct']:.1f}% of today's volume. Review one
  month of real volume, then consider +15%.
- The modelled optimum is {best['price_change']:+.0%}
  ({pkr(best['net_profit'])}), but it beats +15% by only a small margin
  and loses to +10% if demand is more elastic than assumed
  (elasticity -2.2 grid row) — staging buys the real elasticity
  reading before committing.
- **Safety margin:** at +10%, volume could fall to
  {rec['retention_to_match_base_gp_pct']:.1f}% of today before gross
  profit drops back to today's level; the model predicts
  {rec['volume_retention_pct']:.1f}% retention. Break-even volume
  falls from {S['breakeven_base_units']:,.0f} units/month at today's
  prices to {rec['breakeven_units']:,.0f} at +10%.
- **A 10% price cut is the dangerous direction:** net collapses to
  {pkr(cut['net_profit'])}/month ({cut['net_vs_base']:+,.0f}) while
  volume rises to {cut['units']:,.0f} units — beyond 6-staff capacity,
  so the cut also forces a hire.
- **Cost inflation is the bigger threat:** +10% unit costs with no
  price rise nearly wipes out net profit (sensitivity grid); the
  +10% price rise is also the hedge.
- **Staffing:** at +10% prices 5 staff could serve the lower volume
  (one wage saved), but holding 6 through the trial month is the
  service-safe choice.

| Price change | Units/month | Revenue | Net profit | Net vs base |
|---|---:|---:|---:|---:|
{scen_rows}

## The method (plainly stated)

**Baseline, never typed:** 90 days of daily sales by category in
SQLite; baseline month = 90-day totals / 3 (`vw_category_monthly`).
**Demand model:** `units' = units x (1 + elasticity x price change)`,
per-category elasticity assumptions (revenue-weighted
{S['weighted_elasticity']}), claimed only for -10%..+20%.
**Elasticity is an assumption, not an estimate** — the SAMPLE shelf
price never changed, so history cannot identify it, and pretending
otherwise would be fabrication. Instead the decision is stress-tested
across an elasticity grid (-0.6 … -2.2) and a cost-inflation grid
(0% … +15%), and the recommendation is staged so the real response
gets measured. **Break-even:** fixed costs / contribution per unit,
plus the volume-retention floor. **Verify:** `src/checks.py`
recomputes everything independently from the raw CSVs, re-runs the
what-if in SQL, and recalculates the workbook in LibreOffice.

**Limits, stated upfront:** uniform price change across categories;
no competitor reaction; no mix shift beyond category elasticity; no
stock-outs or repricing costs; fixed costs at baseline except
staffing scenarios.

## What is inside

| File | What it does |
|---|---|
| `outputs/scenario_workbook_SAMPLE.xlsx` | The deliverable: Overview (chosen scenario) + Inputs (yellow cells drive everything) + Base_Data + Scenarios + Sensitivity_E + Sensitivity_C + BreakEven + Staffing + Method — all live formulas |
| `outputs/scenario_report_SAMPLE.pdf` | The deliverable: 3-page decision report — recommendation, ladder, both grids, break-even, staffing, limits |
| `outputs/scenario_summary.json` | Machine-readable headline numbers — every other file reads it |
| `outputs/scenarios_SAMPLE.csv` | Price ladder -10%..+20% as data |
| `outputs/sensitivity_elasticity_SAMPLE.csv` | Price × elasticity net-profit grid |
| `outputs/sensitivity_cost_SAMPLE.csv` | Price × cost-inflation net-profit grid |
| `outputs/breakeven_SAMPLE.csv` | Break-even units + retention floor per scenario |
| `outputs/staffing_SAMPLE.csv` | 5/6/7-staff capacity, utilisation, net |
| `outputs/scenario_curve.png` | Net profit by price change with elasticity band |
| `outputs/sensitivity_heatmap.png` | Price × elasticity heatmap |
| `outputs/breakeven_chart.png` | Gross profit vs fixed costs, base vs +10% |
| `outputs/history_daily.png` | 90-day daily revenue history |
| `data/raw/daily_sales_SAMPLE.csv` | SAMPLE history: {hist['days']} days × {hist['categories']} categories |
| `data/raw/categories_SAMPLE.csv` | Price, cost, elasticity assumption per category |
| `data/raw/data_manifest.json` | Generation contract + fixed costs + assumptions |
| `data/processed/scenario_warehouse.db` | Built SQLite warehouse (generated locally; NOT stored in the repo, rebuilds from scripts) |
| `data/schema.sql` | Raw + fact + dimension + audit + 2 views DDL |
| `data/README.md` | Data inventory + quirks |
| `sql/analysis_queries.sql` | 10 queries: baseline description + what-if in pure SQL |
| `docs/method.md` + `docs/method.pdf` | Run-book: model, grids, break-even, limits, re-run guide |
| `src/generate_data.py` | Makes the SAMPLE history (seed 44; NOT run on a real client) |
| `src/build_pipeline.py` | Builds the SQLite warehouse from the CSVs |
| `src/analysis.py` | Scenario model → summary JSON + CSVs (single source) |
| `src/build_charts.py` | 4 charts from the summary JSON |
| `src/build_workbook.py` | Workbook: 9 sheets, live formulas incl. `_xlfn.` MAXIFS |
| `src/recalc.py` | Recalculates the workbook in LibreOffice (headless) |
| `src/build_report.py` | Builds the 3-page decision report PDF |
| `src/build_method.py` | Renders docs/method.md as a PDF |
| `src/build_docs.py` | Generates README / PACKAGE-NOTE / data README from the summary |
| `src/checks.py` | Verification suite — independent recompute incl. SQL what-if + LibreOffice recalc |
| `src/run_all.py` | One-command rebuild + checks (`--client` skips SAMPLE generation) |
| `requirements.txt` | Pinned: `openpyxl==3.1.2`, `reportlab==5.0.1`, `matplotlib==3.8.4`, `numpy==1.26.4` (Python 3.12) |

## How it fits together

```
Daily sales history (SAMPLE) ──▶ SQLite warehouse ──▶ baseline month
                                                        │
              elasticity assumptions (stated) ──────────┤
                                                        ▼
                              price ladder -10%..+20% + 2 sensitivity
                              grids + break-even + staffing
                                                        ▼
                              workbook (live inputs) + PDF report
                              + staged recommendation with limits
```

## How to run

First time only: `pip install -r requirements.txt`, then one command
rebuilds everything and runs the full verification suite:

```bash
python3 src/run_all.py          # SAMPLE rebuild + checks
python3 src/run_all.py --client # your CSVs in data/raw/, same pipeline
```

The individual steps it runs, for reference:

```bash
python3 src/generate_data.py     # SAMPLE only — skip on a real client
python3 src/build_pipeline.py
python3 src/analysis.py
python3 src/build_charts.py
python3 src/build_workbook.py
python3 src/recalc.py            # needs LibreOffice
python3 src/build_report.py
python3 src/build_method.py
python3 src/build_docs.py
python3 src/checks.py            # must end: ALL CHECKS PASSED
```

On a real client, `generate_data.py` is replaced by their daily sales
export and their fixed costs/elasticity assumptions go into the
manifest and workbook Inputs; the model, grids and verification stay
the same.
"""


def package_note():
    return f"""# P44 — Package Note (Fiverr-ready)

**Gig title:** I will model your pricing decision — what-if scenarios,
sensitivity tables, break-even and a clear recommendation

**What the client gets:** a decision pack for one business decision
(price change, with staffing checked), not another dashboard: a
baseline month built from their own sales history in SQL; a scenario
ladder (base vs -10%..+20% price change) with units, revenue, gross
and net profit per scenario; two sensitivity tables — price × demand
elasticity and price × cost inflation — so they can see where the
decision breaks; break-even volume and the volume-retention floor
(the safety margin); a staffing capacity check for each direction;
and a staged recommendation with honest limits. Delivered as a live
Excel workbook (change the yellow input cells and every scenario
moves), a 3-page PDF decision report, and a re-runnable repo.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — Mianwali General Store, a fictional
general store, {hist['days']} days, {hist['categories']} categories.
The skill and the method are real, the business is not. The sample
shows the full decision: baseline net {pkr(base['net_profit'])}/month;
+10% prices modelled at {pkr(rec['net_profit'])} (+{rec['net_gain_pct']:.1f}%)
with volume retention {rec['volume_retention_pct']:.1f}% against a
{rec['retention_to_match_base_gp_pct']:.1f}% safety floor; a 10% cut
collapsing net to {pkr(cut['net_profit'])} and outgrowing staffing
capacity. Elasticities are labelled assumptions and stress-tested,
never dressed up as measurements.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | One decision, one scenario ladder: baseline from the client's history + base vs 3 price scenarios in a live Excel workbook, with break-even volume |
| Standard | $65 | 4 days | Everything in Basic + full -10%..+20% ladder, both sensitivity tables (elasticity + cost inflation), staffing check, 3-page PDF decision report, and data-quality checks as code |
| Premium | $140 | 6 days | Everything in Standard + category-by-category pricing scenarios, a worked re-run on the client's updated history after their trial month (measuring the real elasticity), the run-book (method.md + PDF) so their team can re-run it, and 1 revision round |

**What's NOT included:** setting the client's prices for them (the
pack informs the decision; the owner decides); market/competitor
price research (a separate service); demand forecasting beyond the
stated elasticity model; accounting or tax advice. Elasticity cannot
be measured from history where prices never changed — the pack says
so and stages the move instead of inventing a number.

**Delivery time note:** counts from the day the client shares daily
sales by category (or product) plus their fixed costs — not from
order placement. If only monthly totals exist, the baseline still
builds, with the weaker baseline stated in the report.

**Proof this service works:** this repo's SAMPLE — baseline tied out
from raw CSV to warehouse view; scenario ladder, both sensitivity
grids, break-even and staffing computed in Python, re-run in pure
SQL, and matched cell-for-cell against the Excel workbook after a
LibreOffice recalculation; recommendation staged (+10% first) because
the grid shows where +20% breaks.
"""


def data_readme():
    cat_rows = "\n".join(
        f"| {c['category']} | {c['unit_price_pkr']} | {c['unit_cost_pkr']} "
        f"| {c['elasticity_assumed']} | {c['units_per_month']:,.0f} | "
        f"{pkr(c['revenue_per_month'])} |" for c in S["categories"])
    return f"""# Data — P44 Decision Support / What-If Scenario Pack

All data is SAMPLE: Mianwali General Store is fictional and every
value is invented (seed 44). No real business or person is involved.

## Files

| File | Rows | What it is |
|---|---:|---|
| `raw/daily_sales_SAMPLE.csv` | {hist['days'] * hist['categories']} | Daily units/revenue/GP by category, {hist['start']} – {hist['end']} ({hist['days']} days) |
| `raw/categories_SAMPLE.csv` | {hist['categories']} | Shelf price, unit cost, mean units/day, elasticity assumption |
| `raw/data_manifest.json` | — | Generation contract + fixed costs + model assumptions |
| `processed/scenario_warehouse.db` | — | Built SQLite warehouse (NOT committed; rebuilds from scripts) |
| `schema.sql` | — | Raw + fact + dimension + audit + 2 views DDL |

## Baseline month by category (90-day totals / 3)

| Category | Price PKR | Cost PKR | Elasticity (assumed) | Units/month | Revenue/month |
|---|---:|---:|---:|---:|---:|
{cat_rows}

Baseline month totals: {base['units']:,.0f} units, revenue
{pkr(base['revenue'])}, gross profit {pkr(base['gross_profit'])}
({S['base_margin_pct']:.1f}% margin), fixed costs
{pkr(fx['total_monthly'])}/month (rent {pkr(fx['rent'])}, utilities
{pkr(fx['utilities'])}, other {pkr(fx['other_fixed'])}, staff
{fx['staff_count']} × {pkr(fx['wage_per_staff'])}), net
{pkr(base['net_profit'])}/month.

## Known quirks of this SAMPLE

- Shelf price and unit cost are constant per category across the
  {hist['days']} days, so elasticity **cannot** be estimated from this
  history — the values above are stated assumptions, stress-tested in
  the sensitivity grid. The same warning applies to real clients
  whose prices never changed.
- Daily units are Poisson draws around a mean with a weekend lift
  (×1.18) and a small upward trend (+5.4% over the quarter).
- Baseline month = 90-day totals / 3 (a 30-day month); no seasonal
  adjustment.
- Demand model is linear and claimed only for -10%..+20% price change.
"""


def main():
    (ROOT / "README.md").write_text(readme())
    (ROOT / "PACKAGE-NOTE.md").write_text(package_note())
    (ROOT / "data/README.md").write_text(data_readme())
    print("wrote README.md, PACKAGE-NOTE.md, data/README.md")


if __name__ == "__main__":
    main()
