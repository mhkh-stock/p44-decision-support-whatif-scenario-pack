#!/usr/bin/env python3
"""Scenario model for P44 — the single source of every headline number.

Reads the baseline month from the warehouse view vw_category_monthly,
then models a uniform shelf-price change of -10%..+20%:

    units' = units x max(0, 1 + elasticity x price_change)
    revenue' = units' x price x (1 + price_change)
    gross profit' = units' x (price x (1 + price_change)
                              - cost x (1 + cost_inflation))
    net' = gross profit' - fixed costs (rent + utilities + other
           + staff x wage)

Elasticities are stated assumptions (per category), stress-tested in
two sensitivity grids: price x elasticity and price x cost inflation.
Also: break-even volume/retention per scenario and a staffing table.

Run: python3 src/analysis.py
Outputs: outputs/scenario_summary.json (single source),
         outputs/scenarios_SAMPLE.csv, outputs/sensitivity_elasticity_SAMPLE.csv,
         outputs/sensitivity_cost_SAMPLE.csv, outputs/breakeven_SAMPLE.csv,
         outputs/staffing_SAMPLE.csv
"""
import csv
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT, DB = ROOT / "outputs", ROOT / "data" / "processed" / "scenario_warehouse.db"
PRICE_CHANGES = [-0.10, -0.05, 0.0, 0.05, 0.10, 0.15, 0.20]
ELASTICITY_GRID = [-0.6, -1.0, -1.4, -1.8, -2.2]
COST_GRID = [0.0, 0.05, 0.10, 0.15]
RECOMMENDED = 0.10   # staged first step; modelled optimum reported too


def fail(msg):
    print(f"FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def load_base():
    if not DB.exists():
        fail("warehouse not found; run src/build_pipeline.py first")
    manifest_path = ROOT / "data/raw/data_manifest.json"
    if not manifest_path.exists():
        fail("data/raw/data_manifest.json not found (fixed costs live there)")
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    cats = [dict(r) for r in con.execute(
        "SELECT * FROM vw_category_monthly ORDER BY category")]
    hist = con.execute(
        "SELECT COUNT(DISTINCT sale_date) d, MIN(sale_date) lo,"
        " MAX(sale_date) hi, SUM(units) u, SUM(revenue_pkr) r,"
        " SUM(gross_profit_pkr) g FROM fact_daily_sales").fetchone()
    con.close()
    if not cats or not hist["d"]:
        fail("warehouse has no sales history; rebuild with "
             "src/build_pipeline.py")
    try:
        manifest = json.loads(manifest_path.read_text())
        fx = manifest["fixed_costs_monthly_pkr"]
        for k in ("rent", "utilities", "other_fixed", "staff_count",
                  "wage_per_staff", "capacity_units_per_staff"):
            v = float(fx[k])
            fx[k] = int(v) if v == int(v) else v
    except (ValueError, KeyError, TypeError) as e:
        fail(f"data_manifest.json fixed costs unreadable ({e})")
    return cats, dict(hist), fx


def scenario(cats, fixed_total, price_change, elasticity=None,
             cost_inflation=0.0, elasticity_scale=1.0):
    """One modelled month. elasticity=None -> per-category assumptions."""
    units = revenue = gp = gp_same_volume = 0.0
    for c in cats:
        e = elasticity if elasticity is not None \
            else c["price_elasticity_assumed"] * elasticity_scale
        factor = max(0.0, 1.0 + e * price_change)
        u = c["units_per_month"] * factor
        p = c["unit_price_pkr"] * (1 + price_change)
        k = c["unit_cost_pkr"] * (1 + cost_inflation)
        units += u
        revenue += u * p
        gp += u * (p - k)
        gp_same_volume += c["units_per_month"] * (p - k)
    return {"price_change": price_change, "units": units,
            "revenue": revenue, "gross_profit": gp,
            "gross_profit_same_volume": gp_same_volume,
            "fixed_costs": fixed_total, "net_profit": gp - fixed_total}


def r2(x):
    return round(float(x), 2)


def num(x):
    """Keep whole numbers whole in the JSON (180, not 180.0)."""
    v = float(x)
    return int(v) if v == int(v) else v


def main():
    cats, hist, fx = load_base()
    fixed_total = (fx["rent"] + fx["utilities"] + fx["other_fixed"]
                   + fx["staff_count"] * fx["wage_per_staff"])
    nonstaff_fixed = fx["rent"] + fx["utilities"] + fx["other_fixed"]
    base = scenario(cats, fixed_total, 0.0)
    scen = [scenario(cats, fixed_total, x) for x in PRICE_CHANGES]
    if base["units"] <= 0 or base["revenue"] <= 0:
        fail("baseline month has no units/revenue; check the history")
    for s in scen:
        s["net_vs_base"] = s["net_profit"] - base["net_profit"]
        s["volume_retention"] = s["units"] / base["units"]
    best = max(scen, key=lambda s: s["net_profit"])
    rec = [s for s in scen if s["price_change"] == RECOMMENDED][0]
    cut = [s for s in scen if s["price_change"] == -0.10][0]

    sens_e = [{"price_change": x,
               **{f"e_{e}": scenario(cats, fixed_total, x, elasticity=e)
                  ["net_profit"] for e in ELASTICITY_GRID}}
              for x in PRICE_CHANGES]
    sens_c = [{"price_change": x,
               **{f"c_{c}": scenario(cats, fixed_total, x, cost_inflation=c)
                  ["net_profit"] for c in COST_GRID}}
              for x in PRICE_CHANGES]

    breakeven = []
    for s in scen:
        contrib_per_unit = (s["gross_profit"] / s["units"]
                            if s["units"] > 0 else 0.0)
        # No break-even exists when contribution is not positive.
        be_units = (fixed_total / contrib_per_unit
                    if contrib_per_unit > 0 else None)
        breakeven.append({
            "price_change": s["price_change"],
            "modelled_units": s["units"],
            "contribution_per_unit": contrib_per_unit,
            "breakeven_units": be_units,
            "breakeven_retention_of_modelled":
                (be_units / s["units"]
                 if be_units is not None and s["units"] > 0 else None),
            # volume scale (mix held) at which GP falls back to base GP
            "retention_to_match_base_gp":
                (base["gross_profit"] / s["gross_profit_same_volume"]
                 if s["gross_profit_same_volume"] > 0 else None),
        })
    rec_be = [b for b in breakeven if b["price_change"] == RECOMMENDED][0]
    base_be = [b for b in breakeven if b["price_change"] == 0.0][0]

    staff_now = int(fx["staff_count"])
    staffing = []
    for n in sorted({max(1, staff_now - 1), staff_now, staff_now + 1}):
        capacity = n * fx["capacity_units_per_staff"]
        staffing.append({
            "staff": n, "staff_cost": n * fx["wage_per_staff"],
            "capacity_units": capacity,
            "utilisation_base_pct": 100 * base["units"] / capacity,
            "utilisation_recommended_pct": 100 * rec["units"] / capacity,
            "utilisation_price_cut_pct": 100 * cut["units"] / capacity,
            "feasible_recommended": rec["units"] <= capacity,
            "feasible_price_cut": cut["units"] <= capacity,
            "net_at_recommended": rec["gross_profit"] - nonstaff_fixed
                                  - n * fx["wage_per_staff"],
        })

    weighted_e = sum(c["price_elasticity_assumed"] * c["revenue_per_month"]
                     for c in cats) / base["revenue"]
    summary = {
        "sample": True,
        "business": "Mianwali General Store (fictional)",
        "history": {"days": hist["d"], "start": hist["lo"], "end": hist["hi"],
                    "units_90d": num(hist["u"]),
                    "revenue_90d": num(hist["r"]),
                    "gross_profit_90d": num(hist["g"]),
                    "categories": len(cats),
                    "baseline_scale": 30.0 / hist["d"]},
        "fixed_costs": {**fx, "nonstaff_fixed": nonstaff_fixed,
                        "total_monthly": fixed_total},
        "base_month": {k: r2(base[k]) for k in
                       ("units", "revenue", "gross_profit", "net_profit")},
        "base_margin_pct": r2(100 * base["gross_profit"] / base["revenue"]),
        "weighted_elasticity": r2(weighted_e),
        "categories": [{
            "category": c["category"],
            "units_per_month": r2(c["units_per_month"]),
            "unit_price_pkr": num(c["unit_price_pkr"]),
            "unit_cost_pkr": num(c["unit_cost_pkr"]),
            "elasticity_assumed": c["price_elasticity_assumed"],
            "revenue_per_month": r2(c["revenue_per_month"]),
            "gross_profit_per_month": r2(c["gross_profit_per_month"]),
        } for c in cats],
        "scenarios": [{k: (r2(v) if isinstance(v, float) else v)
                       for k, v in s.items()} for s in scen],
        "best_scenario": {"price_change": best["price_change"],
                          "net_profit": r2(best["net_profit"]),
                          "net_vs_base": r2(best["net_vs_base"])},
        "recommended": {
            "price_change": RECOMMENDED,
            "units": r2(rec["units"]), "revenue": r2(rec["revenue"]),
            "gross_profit": r2(rec["gross_profit"]),
            "net_profit": r2(rec["net_profit"]),
            "net_vs_base": r2(rec["net_vs_base"]),
            "net_gain_pct": (r2(100 * rec["net_vs_base"]
                                / base["net_profit"])
                             if base["net_profit"] > 0 else None),
            "volume_retention_pct": r2(100 * rec["volume_retention"]),
            "retention_to_match_base_gp_pct":
                (r2(100 * rec_be["retention_to_match_base_gp"])
                 if rec_be["retention_to_match_base_gp"] is not None
                 else None),
            "breakeven_units": (r2(rec_be["breakeven_units"])
                                if rec_be["breakeven_units"] is not None
                                else None),
            "beats_base": rec["net_profit"] > base["net_profit"],
            "beats_base_all_elasticities": all(
                scenario(cats, fixed_total, RECOMMENDED, elasticity=e)
                ["net_profit"] > base["net_profit"]
                for e in ELASTICITY_GRID),
        },
        "price_cut_10": {"net_profit": r2(cut["net_profit"]),
                         "net_vs_base": r2(cut["net_vs_base"]),
                         "units": r2(cut["units"])},
        "breakeven_base_units": (r2(base_be["breakeven_units"])
                                 if base_be["breakeven_units"] is not None
                                 else None),
        "narrative": {
            "best_margin_over_next": r2(
                best["net_profit"] - sorted(
                    (s["net_profit"] for s in scen), reverse=True)[1]),
            "best_loses_to_recommended_at_most_elastic": (
                scenario(cats, fixed_total, best["price_change"],
                         elasticity=min(ELASTICITY_GRID))["net_profit"]
                < scenario(cats, fixed_total, RECOMMENDED,
                           elasticity=min(ELASTICITY_GRID))["net_profit"]),
            "cost_plus10_no_rise_net": r2(scenario(
                cats, fixed_total, 0.0, cost_inflation=0.10)["net_profit"]),
            "cut_feasible_at_current_staff":
                cut["units"] <= staff_now * fx["capacity_units_per_staff"],
            "one_fewer_staff_feasible_at_recommended": (
                staff_now > 1 and rec["units"]
                <= (staff_now - 1) * fx["capacity_units_per_staff"]),
        },
        "sensitivity_elasticity": {
            "elasticities": ELASTICITY_GRID,
            "rows": [{k: r2(v) for k, v in row.items()} for row in sens_e]},
        "sensitivity_cost": {
            "cost_inflations": COST_GRID,
            "rows": [{k: r2(v) for k, v in row.items()} for row in sens_c]},
        "staffing": [{k: (r2(v) if isinstance(v, float) else v)
                      for k, v in s.items()} for s in staffing],
        "assumptions": [
            f"Uniform price change across all {len(cats)} categories.",
            "Linear demand: units' = units x (1 + elasticity x price "
            "change), floored at zero; modelled range -10%..+20% only.",
            "Elasticities are assumptions, not estimates: the SAMPLE "
            "shelf price never changed, so history cannot identify them.",
            "Unit costs and fixed costs held at baseline except where a "
            "sensitivity grid varies them; no competitor reaction, no "
            "mix shift beyond category elasticities, no stock-outs.",
            f"Baseline month = {hist['d']}-day totals x 30/{hist['d']} "
            "(a 30-day month), units valued at today's shelf price/cost.",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "scenario_summary.json").write_text(json.dumps(summary, indent=2))

    def dump(name, rows):
        with open(OUT / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            for row in rows:
                w.writerow({k: (round(v, 4) if isinstance(v, float) else v)
                            for k, v in row.items()})
    dump("scenarios_SAMPLE.csv", scen)
    dump("sensitivity_elasticity_SAMPLE.csv", sens_e)
    dump("sensitivity_cost_SAMPLE.csv", sens_c)
    dump("breakeven_SAMPLE.csv", breakeven)
    dump("staffing_SAMPLE.csv", staffing)
    print(f"base month: revenue PKR {base['revenue']:,.0f}, "
          f"net PKR {base['net_profit']:,.0f}")
    print(f"recommended {RECOMMENDED:+.0%}: net PKR {rec['net_profit']:,.0f} "
          f"({rec['net_vs_base']:+,.0f} vs base); "
          f"modelled optimum {best['price_change']:+.0%} "
          f"net PKR {best['net_profit']:,.0f}")


if __name__ == "__main__":
    main()
