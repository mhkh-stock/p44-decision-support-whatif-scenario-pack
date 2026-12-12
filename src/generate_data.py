#!/usr/bin/env python3
"""Generate the SAMPLE sales history for P44 (seed 44).

Mianwali General Store is a fictional neighbourhood general store.
90 days x 6 categories of daily units at a constant shelf price and
unit cost per category, so the pricing decision starts from a clean,
auditable baseline. Weekday/weekend pattern and a small trend are
baked in; every value is invented and labelled SAMPLE.

Run: python3 src/generate_data.py   (SAMPLE only — never on a real client)
Outputs: data/raw/daily_sales_SAMPLE.csv, data/raw/categories_SAMPLE.csv,
         data/raw/data_manifest.json
"""
import csv
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SEED = 44
START = date(2026, 9, 14)          # Monday
DAYS = 90                          # 2026-09-14 .. 2026-12-12

# name, shelf price PKR, unit cost PKR, mean units/day, price elasticity
# Elasticity = % change in units per 1% change in price (assumption,
# stated everywhere; it is NOT estimated from this SAMPLE history
# because the SAMPLE shelf price never changed).
CATEGORIES = [
    ("Staples",        420, 365,  95, -1.1),
    ("Dairy & Eggs",   180, 148, 140, -1.5),
    ("Snacks & Drinks", 120,  88, 210, -2.4),
    ("Household",      350, 272,  65, -2.0),
    ("Personal Care",  260, 190,  55, -2.2),
    ("Fresh Produce",  150, 118, 160, -1.7),
]

# Monthly fixed costs (PKR) — the break-even hurdle.
FIXED = {"rent": 180000, "utilities": 65000, "other_fixed": 55000,
         "staff_count": 6, "wage_per_staff": 45000,
         "capacity_units_per_staff": 4200}


def main():
    rng = np.random.default_rng(SEED)
    RAW.mkdir(parents=True, exist_ok=True)
    rows = []
    for d in range(DAYS):
        day = START + timedelta(days=d)
        weekend = 1.18 if day.weekday() >= 5 else 1.0
        trend = 1.0 + 0.0006 * d            # +5.4% over the quarter
        for name, price, cost, mean_units, _e in CATEGORIES:
            lam = mean_units * weekend * trend
            units = int(rng.poisson(lam))
            rows.append({
                "sale_date": day.isoformat(), "category": name,
                "units": units, "unit_price_pkr": price,
                "unit_cost_pkr": cost,
                "revenue_pkr": units * price,
                "gross_profit_pkr": units * (price - cost),
            })
    with open(RAW / "daily_sales_SAMPLE.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    with open(RAW / "categories_SAMPLE.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["category", "unit_price_pkr", "unit_cost_pkr",
                    "mean_units_per_day", "price_elasticity_assumed"])
        for c in CATEGORIES:
            w.writerow(c)
    manifest = {
        "sample": True,
        "business": "Mianwali General Store (fictional)",
        "seed": SEED, "start": START.isoformat(), "days": DAYS,
        "end": (START + timedelta(days=DAYS - 1)).isoformat(),
        "categories": [c[0] for c in CATEGORIES],
        "daily_rows": len(rows),
        "fixed_costs_monthly_pkr": FIXED,
        "notes": [
            "Shelf price and unit cost are constant per category in the "
            "SAMPLE history, so elasticity cannot be estimated from it; "
            "elasticities are stated assumptions, stress-tested in the "
            "sensitivity grid.",
            "Baseline month = 90-day totals / 3 (a 30-day month).",
            "Demand model: units' = units x (1 + elasticity x price "
            "change), floored at zero. Linear approximation, valid for "
            "the -10%..+20% range modelled, not beyond it.",
        ],
    }
    (RAW / "data_manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"wrote {len(rows)} SAMPLE daily rows, {len(CATEGORIES)} categories")


if __name__ == "__main__":
    main()
