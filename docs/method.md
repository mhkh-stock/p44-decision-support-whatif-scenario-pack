# P44 — Method run-book: Decision Support / What-If Scenario Pack

SAMPLE delivery: Mianwali General Store is fictional and every value
is demo data. The method below is the real deliverable; it runs the
same way on a real client's history.

## The decision

One business decision, modelled properly: **what happens if shelf
prices change by -10% to +20%?** Base vs scenarios, two sensitivity
grids, break-even, a staffing check, and a recommendation with its
limits stated. Not a forecast of the future — a map of consequences
under stated assumptions, so the owner chooses with eyes open.

## Step 1 — Baseline from history (never typed)

The daily sales history by category lands in SQLite
(`data/schema.sql`: raw → fact + category dimension + audit log).
The baseline month is the history totals scaled to a 30-day month
(totals x 30 / history days; the SAMPLE's 90 days give totals / 3),
exposed as the view `vw_category_monthly`. Units come from history
and are valued at today's shelf price and unit cost, so a price
change inside the history cannot break the baseline tie-out.
Inputs are validated before anything is written — unknown
categories, duplicate days, negative units or broken revenue
arithmetic fail cleanly and the previous warehouse is kept. Every downstream number reads that view,
so the model cannot drift from the history. `sql/analysis_queries.sql`
Q1–Q6 describe the baseline; Q7–Q10 re-run the what-if in pure SQL as
an independent cross-check of the Python model.

## Step 2 — Demand model (assumption, stated)

```
units'        = units x max(0, 1 + elasticity x price_change)
revenue'      = units' x price x (1 + price_change)
gross profit' = units' x (price x (1 + price_change)
                          - cost x (1 + cost_inflation))
net'          = gross profit' - fixed costs
```

Elasticity is per category (staples least elastic, snacks most) and
is an **assumption, not an estimate**: in the SAMPLE history the
shelf price never changed, so history cannot identify elasticity —
and the same is true for many real small businesses. Pretending to
estimate it from constant-price data would be fabrication. Instead
the pack (a) states the assumed values, (b) stress-tests the decision
across a wide elasticity grid, and (c) recommends a staged move that
measures the real response before committing further.

The linear form is claimed only inside the modelled -10%..+20%
range. Outside it, demand curves bend and this model must not be
extrapolated.

## Step 3 — Scenarios and sensitivity

- **Ladder:** -10%, -5%, 0% (base), +5%, +10%, +15%, +20% at central
  elasticities — units, revenue, gross profit, net, gain vs base,
  volume retention.
- **Sensitivity_E:** price change × uniform elasticity
  (-0.6 … -2.2). Read the recommended row across the whole grid:
  a decision that only works at one elasticity is not a decision.
- **Sensitivity_C:** price change × unit-cost inflation
  (0% … +15%) at central elasticities — the hedge view.

In the workbook every grid cell is a live formula over `Base_Data`
and `Inputs`; in Python the same grids are computed in
`src/analysis.py`. `src/checks.py` proves the two agree after a
LibreOffice recalculation.

## Step 4 — Break-even

Contribution per unit = gross profit / units (mix held constant).
Break-even units = fixed costs / contribution per unit.
"Retention to match base GP" = base gross profit / gross profit at
the new prices with today's volume — the volume floor below which
the price rise stops paying. Compare it with modelled retention:
the gap is the safety margin.

## Step 5 — Staffing (secondary, but binding)

Capacity = staff × units-per-staff-per-month. Utilisation above
100% means the scenario cannot be served. Price rises relax staffing;
price cuts can force a hire — the pack prices both directions
(one fewer / current / one more staff) instead of assuming
headcount is free.

## Step 6 — Recommendation rule

Recommend a staged move that (a) beats base across the whole
elasticity grid, (b) keeps a wide retention safety margin, and
(c) can be measured after one month — not the grid maximum. If the
staged move does not beat base on the stated assumptions, the pack
says so plainly instead of recommending it anyway. State what
would change the answer (elasticity reading after the trial month,
cost inflation, competitor move).

## Honest limits

- Elasticities assumed, not measured (see Step 2).
- Uniform price change across categories; category-by-category
  pricing is a follow-on analysis.
- No competitor reaction, no mix shift beyond category elasticity,
  no stock-outs, no one-off repricing costs.
- Fixed costs held at baseline except staffing scenarios.
- SAMPLE data: proves the method, never claimed as client work.

## Re-run on a real client

Replace `data/raw/` with the client's daily sales by category
(same columns), set their fixed costs and elasticity assumptions in
the manifest/Inputs, then `python3 src/run_all.py --client`.
Generation (`generate_data.py`) is SAMPLE-only and is skipped.
