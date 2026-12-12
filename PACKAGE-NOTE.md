# P44 — Package Note (Fiverr-ready)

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
general store, 90 days, 6 categories.
The skill and the method are real, the business is not. The sample
shows the full decision: baseline net PKR 408,867/month;
+10% prices modelled at PKR 631,989 (+54.6% vs base)
with volume retention 81.5% against a
66.8% safety floor; a 10% cut
collapsing net to PKR 18,728 and outgrowing staffing capacity.
Elasticities are labelled assumptions and stress-tested,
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
