#!/usr/bin/env python3
"""Charts for P44, all read from outputs/scenario_summary.json.

Run: python3 src/build_charts.py
Outputs: outputs/scenario_curve.png, outputs/sensitivity_heatmap.png,
         outputs/breakeven_chart.png, outputs/history_daily.png
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
if not (OUT / "scenario_summary.json").exists():
    print("FAIL: outputs/scenario_summary.json not found; "
          "run src/analysis.py first", file=sys.stderr)
    raise SystemExit(1)
S = json.loads((OUT / "scenario_summary.json").read_text())
plt.rcParams.update({"figure.dpi": 150, "font.size": 9})


def scenario_curve():
    scen = S["scenarios"]
    x = [s["price_change"] * 100 for s in scen]
    net = [s["net_profit"] / 1000 for s in scen]
    rows = S["sensitivity_elasticity"]["rows"]
    elas = S["sensitivity_elasticity"]["elasticities"]
    e_lo, e_hi = min(elas), max(elas)
    lo = [r[f"e_{e_lo}"] / 1000 for r in rows]
    hi = [r[f"e_{e_hi}"] / 1000 for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.fill_between(x, lo, hi, alpha=0.18,
                    label="Elasticity " + f"{e_hi} … {e_lo}".replace("-", "−") + " band")
    ax.plot(x, net, marker="o", lw=2, label="Central (per-category elasticity)")
    ax.axhline(S["base_month"]["net_profit"] / 1000, ls="--", color="grey",
               label="Base net profit")
    rec_x = S["recommended"]["price_change"] * 100
    ax.axvline(rec_x, ls=":", color="green")
    ax.annotate(f"Recommended\n{rec_x:+.0f}% staged",
                (rec_x, S["recommended"]["net_profit"] / 1000),
                xytext=(rec_x + 1, round(S["base_month"]["net_profit"] / 1000) + 21),
                arrowprops={"arrowstyle": "->"})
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
    x_max = max(10000, int(np.ceil(max(base["units"], rec["units"])
                                   * 1.15 / 10000.0)) * 10000)
    rec_label = f"{S['recommended']['price_change']:+.0%} prices"
    for label, gp, units, colour in (
            ("Base prices", base["gross_profit"], base["units"], "tab:blue"),
            (rec_label, rec["gross_profit"], rec["units"], "tab:green")):
        per_unit = gp / units if units else 0
        xs = np.array([0, x_max])
        ax.plot(xs, xs * per_unit / 1000, label=f"Gross profit — {label}",
                color=colour)
        ax.plot([units], [gp / 1000], "o", color=colour)
        ax.annotate(f"modelled {units:,.0f} units", (units, gp / 1000),
                    xytext=(max(0, units - 6500), gp / 1000 + 90),
                    fontsize=8)
    ax.axhline(fixed, ls="--", color="red",
               label=f"Fixed costs PKR {fixed:,.0f}k/month")
    ax.set_xlabel("Units sold per month (mix held constant)")
    ax.set_ylabel("PKR 000 / month")
    ax.set_title("P44 SAMPLE — break-even: gross profit vs fixed costs")
    ax.legend(fontsize=8); ax.grid(alpha=0.3); ax.set_xlim(0, x_max)
    fig.tight_layout(); fig.savefig(OUT / "breakeven_chart.png"); plt.close(fig)


def history():
    daily = {}
    with open(ROOT / "data/raw/daily_sales_SAMPLE.csv", newline="") as f:
        for r in csv.DictReader(f):
            daily[r["sale_date"]] = daily.get(r["sale_date"], 0) \
                + int(r["revenue_pkr"])
    days = sorted(daily)
    if not days:
        print("FAIL: no daily sales rows for history chart",
              file=sys.stderr)
        raise SystemExit(1)
    rev = [daily[d] / 1000 for d in days]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.plot(range(len(days)), rev, lw=1)
    ax.axhline(sum(rev) / len(rev), ls="--", color="grey",
               label=f"Mean PKR {sum(rev) / len(rev):,.0f}k/day")
    n = len(days)
    ticks = sorted({round(f * (n - 1)) for f in (0, 0.325, 0.66, 1.0)})
    ax.set_xticks(ticks, [days[i] for i in ticks])
    ax.set_ylabel("Revenue (PKR 000 / day)")
    ax.set_title(f"P44 SAMPLE — {n}-day daily revenue history "
                 "(baseline source)")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(OUT / "history_daily.png"); plt.close(fig)


if __name__ == "__main__":
    scenario_curve(); heatmap(); breakeven(); history()
    print("wrote 4 charts")
