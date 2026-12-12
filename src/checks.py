#!/usr/bin/env python3
"""Verification suite for P44. Independent recompute, 0 failures required.

A. files exist  B. baseline recomputed from raw CSVs + DB tie-outs
C. scenarios/grids/break-even/staffing recomputed from scratch
D. what-if re-run in pure SQL  E. workbook formulas + LibreOffice recalc
F. PDF/PNG/JSON artefacts  G. SAMPLE labelling + README numbers + LICENSE
"""
import csv
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT, DB = ROOT / "outputs", ROOT / "data/processed/scenario_warehouse.db"
passed, failed = 0, []


def check(name, cond):
    global passed
    if cond:
        passed += 1
    else:
        failed.append(name)
        print("FAIL:", name)


def close(a, b, tol=1.0):
    return a is not None and b is not None and abs(float(a) - float(b)) <= tol


# A. files
for rel in ["README.md", "PACKAGE-NOTE.md", "requirements.txt", ".gitignore",
            "LICENSE", "data/README.md", "data/schema.sql",
            "data/raw/daily_sales_SAMPLE.csv",
            "data/raw/categories_SAMPLE.csv", "data/raw/data_manifest.json",
            "docs/method.md", "docs/method.pdf", "sql/analysis_queries.sql",
            "outputs/scenario_summary.json", "outputs/scenarios_SAMPLE.csv",
            "outputs/sensitivity_elasticity_SAMPLE.csv",
            "outputs/sensitivity_cost_SAMPLE.csv",
            "outputs/breakeven_SAMPLE.csv", "outputs/staffing_SAMPLE.csv",
            "outputs/scenario_workbook_SAMPLE.xlsx",
            "outputs/scenario_report_SAMPLE.pdf",
            "outputs/scenario_curve.png", "outputs/sensitivity_heatmap.png",
            "outputs/breakeven_chart.png", "outputs/history_daily.png"]:
    check(f"A exists {rel}", (ROOT / rel).exists() and (ROOT / rel).stat().st_size > 0)
check("A warehouse db exists", DB.exists())

if failed:
    print(f"\n{passed} checks passed, {len(failed)} failed")
    print("FAILED:", "; ".join(failed[:20]))
    sys.exit(1)
S = json.loads((OUT / "scenario_summary.json").read_text())
manifest = json.loads((ROOT / "data/raw/data_manifest.json").read_text())
fx = manifest["fixed_costs_monthly_pkr"]
fixed = fx["rent"] + fx["utilities"] + fx["other_fixed"] \
    + fx["staff_count"] * fx["wage_per_staff"]

# B. baseline from raw CSVs (independent of analysis.py and the DB)
with open(ROOT / "data/raw/categories_SAMPLE.csv", newline="") as f:
    cat_rows = {r["category"]: r for r in csv.DictReader(f)}
tot = {}
days = set()
with open(ROOT / "data/raw/daily_sales_SAMPLE.csv", newline="") as f:
    daily = list(csv.DictReader(f))
for r in daily:
    days.add(r["sale_date"])
    t = tot.setdefault(r["category"], {"units": 0, "revenue": 0, "gp": 0})
    t["units"] += float(r["units"])
    t["revenue"] += float(r["revenue_pkr"])
    t["gp"] += float(r["gross_profit_pkr"])
    check("B row revenue = units x price",
          close(float(r["revenue_pkr"]),
                float(r["units"]) * float(r["unit_price_pkr"]), 0.51))
    check("B row GP = units x (price-cost)",
          close(float(r["gross_profit_pkr"]),
                float(r["units"]) * (float(r["unit_price_pkr"])
                                     - float(r["unit_cost_pkr"])), 0.51))
check("B days match summary", len(days) == S["history"]["days"])
check("B categories match summary",
      len(tot) == S["history"]["categories"] == len(cat_rows))
check("B baseline scale = 30/days",
      close(S["history"]["baseline_scale"], 30.0 / len(days), 1e-9))
check("B history revenue", close(
    sum(t["revenue"] for t in tot.values()), S["history"]["revenue_90d"], 0.51))
check("B history GP", close(
    sum(t["gp"] for t in tot.values()), S["history"]["gross_profit_90d"], 0.51))
check("B history units", close(
    sum(t["units"] for t in tot.values()), S["history"]["units_90d"], 0.51))

scale = 30.0 / len(days)
cats = []
for name, t in sorted(tot.items()):
    c = cat_rows[name]
    cats.append({"category": name, "units": t["units"] * scale,
                 "price": float(c["unit_price_pkr"]),
                 "cost": float(c["unit_cost_pkr"]),
                 "e": float(c["price_elasticity_assumed"])})
for sc in S["categories"]:
    mine = [c for c in cats if c["category"] == sc["category"]][0]
    check(f"B {sc['category']} units/month",
          close(mine["units"], sc["units_per_month"], 0.01))
    check(f"B {sc['category']} revenue/month",
          close(mine["units"] * mine["price"], sc["revenue_per_month"], 0.01))
    check(f"B {sc['category']} GP/month",
          close(mine["units"] * (mine["price"] - mine["cost"]),
                sc["gross_profit_per_month"], 0.01))
    check(f"B {sc['category']} elasticity not positive", mine["e"] <= 0)

con = sqlite3.connect(DB)
check("B DB fact rows", con.execute(
    "SELECT COUNT(*) FROM fact_daily_sales").fetchone()[0] == len(daily))
check("B DB raw = fact revenue", con.execute(
    "SELECT (SELECT SUM(revenue_pkr) FROM raw_daily_sales) ="
    " (SELECT SUM(revenue_pkr) FROM fact_daily_sales)").fetchone()[0] == 1)
check("B DB view revenue = base month", close(con.execute(
    "SELECT SUM(revenue_per_month) FROM vw_category_monthly").fetchone()[0],
    S["base_month"]["revenue"], 0.01))
check("B DB daily view days", con.execute(
    "SELECT COUNT(*) FROM vw_daily_totals").fetchone()[0] == len(days))
check("B DB audit log rows", con.execute(
    "SELECT COUNT(*) FROM audit_load_log").fetchone()[0] == 3)
check("B fixed total", fixed == S["fixed_costs"]["total_monthly"])
check("B base net = GP - fixed", close(
    S["base_month"]["gross_profit"] - fixed, S["base_month"]["net_profit"], 0.01))
check("B base margin", close(
    100 * S["base_month"]["gross_profit"] / S["base_month"]["revenue"],
    S["base_margin_pct"], 0.05))


# C. model recomputed from scratch
def model(x, elasticity=None, cost_inflation=0.0):
    units = revenue = gp = gp_same = 0.0
    for c in cats:
        e = elasticity if elasticity is not None else c["e"]
        u = c["units"] * max(0.0, 1 + e * x)
        p, k = c["price"] * (1 + x), c["cost"] * (1 + cost_inflation)
        units += u
        revenue += u * p
        gp += u * (p - k)
        gp_same += c["units"] * (p - k)
    return units, revenue, gp, gp_same, gp - fixed


base_net = model(0.0)[4]
for s in S["scenarios"]:
    u, rev, gp, _same, net = model(s["price_change"])
    check(f"C scenario {s['price_change']:+.0%} units", close(u, s["units"], 0.01))
    check(f"C scenario {s['price_change']:+.0%} revenue", close(rev, s["revenue"], 0.01))
    check(f"C scenario {s['price_change']:+.0%} GP", close(gp, s["gross_profit"], 0.01))
    check(f"C scenario {s['price_change']:+.0%} net", close(net, s["net_profit"], 0.01))
    check(f"C scenario {s['price_change']:+.0%} vs base",
          close(net - base_net, s["net_vs_base"], 0.01))
best_x = max(S["scenarios"], key=lambda s: s["net_profit"])["price_change"]
check("C best scenario is grid max", best_x == S["best_scenario"]["price_change"])
rec = S["recommended"]
u, rev, gp, same, net = model(0.10)
check("C recommended net", close(net, rec["net_profit"], 0.01))
check("C recommended retention floor",
      close(100 * model(0.0)[2] / same,
            rec["retention_to_match_base_gp_pct"], 0.05))
check("C recommended beats-base flag matches model",
      rec["beats_base"]
      == (rec["net_profit"] > S["base_month"]["net_profit"]))
for row in S["sensitivity_elasticity"]["rows"]:
    for e in S["sensitivity_elasticity"]["elasticities"]:
        check(f"C sensE {row['price_change']:+.0%} e={e}",
              close(model(row["price_change"], elasticity=e)[4],
                    row[f"e_{e}"], 0.01))
for row in S["sensitivity_cost"]["rows"]:
    for ci in S["sensitivity_cost"]["cost_inflations"]:
        check(f"C sensC {row['price_change']:+.0%} c={ci}",
              close(model(row["price_change"], cost_inflation=ci)[4],
                    row[f"c_{ci}"], 0.01))
# recommendation robustness flag must match the grid, either way
row10 = [r for r in S["sensitivity_elasticity"]["rows"]
         if r["price_change"] == 0.10][0]
check("C +10% all-elasticities flag matches grid",
      rec["beats_base_all_elasticities"] == all(
          row10[f"e_{e}"] > base_net
          for e in S["sensitivity_elasticity"]["elasticities"]))
with open(OUT / "breakeven_SAMPLE.csv", newline="") as f:
    be_rows = list(csv.DictReader(f))
for r in be_rows:
    x = float(r["price_change"])
    u, _rev, gp, same, _net = model(x)
    if gp > 0 and u > 0:
        check(f"C breakeven {x:+.0%} units",
              close(fixed / (gp / u), float(r["breakeven_units"]), 0.5))
    else:
        check(f"C breakeven {x:+.0%} none when no contribution",
              r["breakeven_units"] == "")
    if same > 0:
        check(f"C breakeven {x:+.0%} retention floor",
              close(model(0.0)[2] / same,
                    float(r["retention_to_match_base_gp"]), 0.001))
if model(0.0)[2] > 0:
    check("C base breakeven units",
          close(fixed / (model(0.0)[2] / model(0.0)[0]),
                S["breakeven_base_units"], 0.5))
else:
    check("C base breakeven none", S["breakeven_base_units"] is None)
check("C staffing rows around current headcount",
      [s["staff"] for s in S["staffing"]] == sorted(
          {max(1, fx["staff_count"] - 1), fx["staff_count"],
           fx["staff_count"] + 1}))
for s in S["staffing"]:
    cap = s["staff"] * fx["capacity_units_per_staff"]
    check(f"C staffing {s['staff']} capacity", cap == s["capacity_units"])
    check(f"C staffing {s['staff']} feasible +10%",
          s["feasible_recommended"] == (model(0.10)[0] <= cap))
    check(f"C staffing {s['staff']} feasible -10%",
          s["feasible_price_cut"] == (model(-0.10)[0] <= cap))
    check(f"C staffing {s['staff']} net at +10%", close(
        model(0.10)[2] - (fx["rent"] + fx["utilities"] + fx["other_fixed"])
        - s["staff"] * fx["wage_per_staff"], s["net_at_recommended"], 0.01))

# D. what-if in pure SQL (same formulas as sql/analysis_queries.sql Q8/Q10)
sql_rows = con.execute(
    "WITH changes(x) AS (VALUES (-0.10), (-0.05), (0.0), (0.05),"
    " (0.10), (0.15), (0.20))"
    " SELECT x, SUM(units_per_month"
    "     * MAX(0, 1 + price_elasticity_assumed * x)),"
    " SUM(units_per_month * MAX(0, 1 + price_elasticity_assumed * x)"
    "     * (unit_price_pkr * (1 + x) - unit_cost_pkr)) - ?"
    " FROM vw_category_monthly CROSS JOIN changes GROUP BY x ORDER BY x",
    (fixed,)).fetchall()
check("D SQL file floors demand", "MAX(0," in
      (ROOT / "sql/analysis_queries.sql").read_text())
for (x, u_sql, net_sql), s in zip(sql_rows, S["scenarios"]):
    check(f"D SQL ladder {x:+.0%} units", close(u_sql, s["units"], 0.5))
    check(f"D SQL ladder {x:+.0%} net", close(net_sql, s["net_profit"], 0.5))
if S["breakeven_base_units"] is not None:
    be_sql = con.execute(
        "SELECT ? / (SUM(gross_profit_per_month) / SUM(units_per_month))"
        " FROM vw_category_monthly", (float(fixed),)).fetchone()[0]
    check("D SQL breakeven base",
          close(be_sql, S["breakeven_base_units"], 0.5))
con.close()

# E. workbook formulas + LibreOffice recalc
from openpyxl import load_workbook
wb = load_workbook(OUT / "scenario_workbook_SAMPLE.xlsx")
check("E sheet names", wb.sheetnames == [
    "Overview", "Inputs", "Base_Data", "Scenarios", "Sensitivity_E",
    "Sensitivity_C", "BreakEven", "Staffing", "Method"])
check("E Inputs chosen price = +10%", wb["Inputs"]["B2"].value == 0.10)
check("E Inputs fixed formula", wb["Inputs"]["B12"].value == "=SUM(B5:B7)+B8*B9")
scen_last = 1 + len(S["scenarios"])
rec_row = 2 + [s["price_change"] for s in S["scenarios"]].index(
    S["recommended"]["price_change"])
staff_last = 1 + len(S["staffing"])
for sheet, cells in [("Scenarios", ["B2", f"C{rec_row}", f"D{rec_row}",
                                    f"F{rec_row}", f"G{rec_row}",
                                    f"H{rec_row}"]),
                     ("Sensitivity_E", ["B2", f"F{scen_last}"]),
                     ("Sensitivity_C", ["B2", f"E{scen_last}"]),
                     ("BreakEven", [f"D{rec_row}", f"G{rec_row}"]),
                     ("Staffing", ["I2", f"G{staff_last}"]),
                     ("Overview", ["B3", "B7", "B10", "B11", "B13"])]:
    for cell in cells:
        v = wb[sheet][cell].value
        check(f"E {sheet}!{cell} is formula",
              isinstance(v, str) and v.startswith("="))
check("E MAXIFS carries _xlfn. prefix",
      "_xlfn.MAXIFS" in str(wb["Overview"]["B11"].value))
check("E scenario GP uses SUMPRODUCT",
      "SUMPRODUCT" in str(wb["Scenarios"][f"D{rec_row}"].value))
cat_last = 1 + len(S["categories"])
check("E Base_Data range covers every category",
      f"$B${cat_last}" in str(wb["Scenarios"]["B2"].value)
      and wb["Base_Data"].cell(row=cat_last + 1, column=1).value
      == "TOTAL (baseline month)")
check("E workbook demand floored at zero",
      ">0)" in str(wb["Scenarios"]["B2"].value)
      and ">0)" in str(wb["Overview"]["B3"].value))
check("E Staffing rows match summary",
      [wb["Staffing"].cell(row=i, column=1).value
       for i in range(2, staff_last + 1)]
      == [s["staff"] for s in S["staffing"]])

recalc_path = OUT / ".recalc" / "scenario_workbook_SAMPLE.xlsx"
check("E recalc copy exists (run src/recalc.py)", recalc_path.exists())
if recalc_path.exists():
    rw = load_workbook(recalc_path, data_only=True)
    errors = []
    for ws in rw.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("#"):
                    errors.append(f"{ws.title}!{c.coordinate}={c.value}")
    check(f"E recalc zero error cells {errors[:3]}", not errors)
    check("E recalc Inputs fixed", close(rw["Inputs"]["B12"].value, fixed, 0.5))
    for i, s in enumerate(S["scenarios"], 2):
        check(f"E recalc Scenarios net row{i}",
              close(rw["Scenarios"][f"F{i}"].value, s["net_profit"], 1.0))
        check(f"E recalc Scenarios units row{i}",
              close(rw["Scenarios"][f"B{i}"].value, s["units"], 1.0))
    for i, row in enumerate(S["sensitivity_elasticity"]["rows"], 2):
        for j, e in enumerate(S["sensitivity_elasticity"]["elasticities"], 2):
            from openpyxl.utils import get_column_letter
            check(f"E recalc SensE {get_column_letter(j)}{i}",
                  close(rw["Sensitivity_E"][f"{get_column_letter(j)}{i}"].value,
                        row[f"e_{e}"], 1.0))
    for i, row in enumerate(S["sensitivity_cost"]["rows"], 2):
        for j, ci in enumerate(S["sensitivity_cost"]["cost_inflations"], 2):
            from openpyxl.utils import get_column_letter
            check(f"E recalc SensC {get_column_letter(j)}{i}",
                  close(rw["Sensitivity_C"][f"{get_column_letter(j)}{i}"].value,
                        row[f"c_{ci}"], 1.0))
    check("E recalc Overview chosen net = recommended",
          close(rw["Overview"]["B7"].value, rec["net_profit"], 1.0))
    check("E recalc Overview best price",
          close(rw["Overview"]["B11"].value,
                S["best_scenario"]["price_change"], 0.001))
    check("E recalc Overview scenarios beating base",
          rw["Overview"]["B13"].value
          == sum(1 for s in S["scenarios"] if s["net_vs_base"] > 0))
    if rec["breakeven_units"] is not None:
        check("E recalc BreakEven +10% units",
              close(rw["BreakEven"][f"D{rec_row}"].value,
                    rec["breakeven_units"], 1.0))
    for i, s in enumerate(S["staffing"], 2):
        check(f"E recalc Staffing net row{i}",
              close(rw["Staffing"][f"I{i}"].value, s["net_at_recommended"], 1.0))
        check(f"E recalc Staffing feasible row{i}",
              rw["Staffing"][f"G{i}"].value
              == ("Yes" if s["feasible_recommended"] else "No"))

# F. artefacts
for rel in ["outputs/scenario_report_SAMPLE.pdf", "docs/method.pdf"]:
    data = (ROOT / rel).read_bytes()
    check(f"F {rel} is PDF", data.startswith(b"%PDF") and len(data) > 5000)
for rel in ["outputs/scenario_curve.png", "outputs/sensitivity_heatmap.png",
            "outputs/breakeven_chart.png", "outputs/history_daily.png"]:
    data = (ROOT / rel).read_bytes()
    check(f"F {rel} is PNG", data.startswith(b"\x89PNG") and len(data) > 5000)
check("F summary labelled SAMPLE", S["sample"] is True)
check("F manifest labelled SAMPLE", manifest["sample"] is True)

# G. labelling, README numbers, LICENSE
readme = (ROOT / "README.md").read_text()
package = (ROOT / "PACKAGE-NOTE.md").read_text()
data_readme = (ROOT / "data/README.md").read_text()
method = (ROOT / "docs/method.md").read_text()
for name, text in [("README", readme), ("PACKAGE-NOTE", package),
                   ("data/README", data_readme), ("method", method)]:
    check(f"G {name} says SAMPLE", "SAMPLE" in text)
    check(f"G {name} says fictional", "fictional" in text.lower())
    check(f"G {name} names the business", "Mianwali General Store" in text)
check("G README never claims real client work",
      "never claimed as real client work" in readme)
for label, value in [("base net", S["base_month"]["net_profit"]),
                     ("recommended net", rec["net_profit"]),
                     ("price-cut net", S["price_cut_10"]["net_profit"]),
                     ("base revenue", S["base_month"]["revenue"])]:
    check(f"G README {label} matches summary",
          f"PKR {value:,.0f}" in readme)
for tier in ["$20", "$65", "$140"]:
    check(f"G PACKAGE-NOTE tier {tier}", tier in package)
check("G README recommendation matches model",
      ("Recommended: +10% prices, staged" in readme)
      == S["recommended"]["beats_base"])
check("G README staffing headcount current",
      f"holding {fx['staff_count']}" in readme
      or f"current {fx['staff_count']} staff" in readme)
check("G elasticity assumption stated in README",
      "assumption, not an estimate" in readme)
lic = (ROOT / "LICENSE").read_text()
check("G LICENSE all rights reserved",
      "All Rights Reserved" in lic and "Muhammad Hashir" in lic)
check("G LICENSE is 270 bytes", (ROOT / "LICENSE").stat().st_size == 270)
check("G .gitignore excludes db + recalc",
      "*.db" in (ROOT / ".gitignore").read_text()
      and ".recalc" in (ROOT / ".gitignore").read_text())

print(f"\n{passed} checks passed, {len(failed)} failed")
if failed:
    print("FAILED:", "; ".join(failed[:20]))
    sys.exit(1)
print(f"ALL CHECKS PASSED ({passed} checks)")
