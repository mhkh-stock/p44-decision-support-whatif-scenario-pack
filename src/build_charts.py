#!/usr/bin/env python3
"""Charts for P44, all read from outputs/scenario_summary.json.

Run: python3 src/build_charts.py
Outputs: outputs/scenario_curve.png, outputs/sensitivity_heatmap.png,
         outputs/breakeven_chart.png, outputs/history_daily.png
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
S = json.loads((OUT / "scenario_summary.json").read_text())
plt.rcParams.update({"figure.dpi": 150, "font.size": 9})


def scenario_curve():
    scen = S["scenarios"]
    x = [s["price_change"] * 100 for s in scen]
    net = [s["net_profit"] / 1000 for s in scen]
    rows = S["sensitivity_elasticity"]["rows"]
    lo = [r["e_-2.2"] / 1000 for r in rows]
    hi = [r["e_-0.6"] / 1000 for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.fill_between(x, lo, hi, alpha=0.18, label="Elasticity −0.6 … −2.2 band")
    ax.plot(x, net, marker="o", lw=2, label="Central (per-category elasticity)")
    ax.axhline(S["base_month"]["net_profit"] / 1000, ls="--", color="grey",
               label="Base net profit")
    ax.axvline(10, ls=":", color="green")
    ax.annotate("Recommended\n+10% staged", (10, S["recommended"]["net_profit"] / 1000),
                xytext=(11, 430), arrowprops={"arrowstyle": "->"})
    ax.set_xlabel("Uniform price change (%)")
    ax.set_ylabel("Net profit (PKR 000 / month)")
    ax.set_title("P44 SAMPLE — net profit by price change\n"
                 "Mianwali General Store (fictional)")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(OUT / "scenario_curve.png"); plt.close(fig)


def heatmap():
    rows = S["sensitivity_elasticity"]["rows"]
    cols = [f"e_{e}" for e in S["sensitivity_elasticity"]["elasticities"]]
    grid = np.array([[r[c] / 1000 for c in cols] for r in rows])
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    im = ax.imshow(grid, cmap="RdYlGn", aspect="auto")
    ax.set_xticks(range(len(cols)),
                  [str(e) for e in S["sensitivity_elasticity"]["elasticities"]])
    ax.set_yticks(range(len(rows)),
                  [f"{r['price_change']:+.0%}" for r in rows])
    ax.set_xlabel("Uniform elasticity assumption")
    ax.set_ylabel("Price change")
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            ax.text(j, i, f"{grid[i, j]:,.0f}", ha="center", va="center",
                    fontsize=8)
    ax.set_title("P44 SAMPLE — sensitivity: net profit (PKR 000/month)\n"
                 "price change × elasticity")
    fig.colorbar(im, ax=ax, shrink=0.9)
    fig.tight_layout(); fig.savefig(OUT / "sensitivity_heatmap.png")
    plt.close(fig)


def breakeven():
    fixed = S["fixed_costs"]["total_monthly"] / 1000
    base, rec = S["base_month"], S["recommended"]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    for label, gp, units, colour in (
            ("Base prices", base["gross_profit"], base["units"], "tab:blue"),
            ("+10% prices", rec["gross_profit"], rec["units"], "tab:green")):
        per_unit = gp / units
        xs = np.array([0, 30000])
        ax.plot(xs, xs * per_unit / 1000, label=f"Gross profit — {label}",
                color=colour)
        ax.plot([units], [gp / 1000], "o", color=colour)
        ax.annotate(f"modelled {units:,.0f} units", (units, gp / 1000),
                    xytext=(units - 6500, gp / 1000 + 90), fontsize=8)
    ax.axhline(fixed, ls="--", color="red",
               label=f"Fixed costs PKR {fixed:,.0f}k/month")
    ax.set_xlabel("Units sold per month (mix held constant)")
    ax.set_ylabel("PKR 000 / month")
    ax.set_title("P44 SAMPLE — break-even: gross profit vs fixed costs")
    ax.legend(fontsize=8); ax.grid(alpha=0.3); ax.set_xlim(0, 30000)
    fig.tight_layout(); fig.savefig(OUT / "breakeven_chart.png"); plt.close(fig)


def history():
    daily = {}
    with open(ROOT / "data/raw/daily_sales_SAMPLE.csv", newline="") as f:
        for r in csv.DictReader(f):
            daily[r["sale_date"]] = daily.get(r["sale_date"], 0) \
                + int(r["revenue_pkr"])
    days = sorted(daily)
    rev = [daily[d] / 1000 for d in days]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.plot(range(len(days)), rev, lw=1)
    ax.axhline(sum(rev) / len(rev), ls="--", color="grey",
               label=f"Mean PKR {sum(rev) / len(rev):,.0f}k/day")
    ax.set_xticks([0, 29, 59, 89], [days[i] for i in (0, 29, 59, 89)])
    ax.set_ylabel("Revenue (PKR 000 / day)")
    ax.set_title("P44 SAMPLE — 90-day daily revenue history (baseline source)")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(OUT / "history_daily.png"); plt.close(fig)


if __name__ == "__main__":
    scenario_curve(); heatmap(); breakeven(); history()
    print("wrote 4 charts")
