#!/usr/bin/env python3
"""Build the 3-page scenario report PDF for P44 (reportlab).

Every number is read from outputs/scenario_summary.json.
Run: python3 src/build_report.py
Output: outputs/scenario_report_SAMPLE.pdf
"""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
S = json.loads((OUT / "scenario_summary.json").read_text())
ST = getSampleStyleSheet()
TEAL = colors.HexColor("#1F4E5F")


def pkr(x):
    return f"PKR {x:,.0f}"


def table(data, widths):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B9CBD2")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EEF4F6")]),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#5A6B72"))
    canvas.drawString(15 * mm, 12 * mm,
                      "P44 SAMPLE — Mianwali General Store is fictional; "
                      "demo data, not real client work.")
    canvas.drawRightString(195 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def main():
    base, rec, best = S["base_month"], S["recommended"], S["best_scenario"]
    cut = S["price_cut_10"]
    story = [
        Paragraph("P44 — Decision Support / What-If Scenario Pack",
                  ST["Title"]),
        Paragraph("What happens if Mianwali General Store (SAMPLE, "
                  "fictional) changes its prices?", ST["Heading2"]),
        Paragraph(
            f"Baseline month (90 days of SAMPLE history, "
            f"{S['history']['start']} to {S['history']['end']}, totals/3): "
            f"revenue {pkr(base['revenue'])}, gross profit "
            f"{pkr(base['gross_profit'])} ({S['base_margin_pct']:.1f}% "
            f"margin), fixed costs {pkr(S['fixed_costs']['total_monthly'])}, "
            f"net profit <b>{pkr(base['net_profit'])}/month</b> on "
            f"{base['units']:,.0f} units. Demand response uses stated "
            f"per-category elasticity assumptions (revenue-weighted "
            f"{S['weighted_elasticity']}); the SAMPLE shelf price never "
            f"changed, so elasticity cannot be estimated from history — "
            f"it is stress-tested instead (page 2).", ST["BodyText"]),
        Spacer(1, 4 * mm),
        Paragraph("Recommendation", ST["Heading2"]),
        Paragraph(
            f"<b>Raise prices 10% as a staged first step, review volume "
            f"for one month, then consider +15%.</b> At +10% the model "
            f"gives net {pkr(rec['net_profit'])}/month "
            f"({rec['net_vs_base']:+,.0f}, +{rec['net_gain_pct']:.1f}% vs "
            f"base) on {rec['volume_retention_pct']:.1f}% of today's "
            f"volume. The modelled optimum is {best['price_change']:+.0%} "
            f"({pkr(best['net_profit'])}), but the extra gain over +15% "
            f"is small and it loses to +10% if demand is more elastic "
            f"than assumed — staging buys the real elasticity reading "
            f"before committing. A 10% price <i>cut</i> is the dangerous "
            f"direction: net falls to {pkr(cut['net_profit'])} "
            f"({cut['net_vs_base']:+,.0f}) and volume outgrows staffing "
            f"capacity.", ST["BodyText"]),
        Spacer(1, 4 * mm),
        Paragraph("Scenario ladder (central elasticities)", ST["Heading2"]),
    ]
    rows = [["Price change", "Units/mo", "Revenue", "Gross profit",
             "Net profit", "Net vs base"]]
    for s in S["scenarios"]:
        rows.append([f"{s['price_change']:+.0%}", f"{s['units']:,.0f}",
                     pkr(s["revenue"]), pkr(s["gross_profit"]),
                     pkr(s["net_profit"]), f"{s['net_vs_base']:+,.0f}"])
    story += [table(rows, [28 * mm, 24 * mm, 32 * mm, 32 * mm, 32 * mm,
                           28 * mm]),
              Spacer(1, 4 * mm),
              Image(str(OUT / "scenario_curve.png"), width=170 * mm,
                    height=99 * mm),
              PageBreak(),
              Paragraph("Sensitivity — read the decision across the grid",
                        ST["Heading2"]),
              Paragraph(
                  "Net profit (PKR/month) by price change and uniform "
                  "elasticity assumption. The +10% row beats base at "
                  "every elasticity shown; +20% only wins if demand is "
                  "inelastic. That asymmetry is the case for staging.",
                  ST["BodyText"]), Spacer(1, 3 * mm)]
    elas = S["sensitivity_elasticity"]["elasticities"]
    rows = [["Price \\ elasticity"] + [str(e) for e in elas]]
    for r in S["sensitivity_elasticity"]["rows"]:
        rows.append([f"{r['price_change']:+.0%}"]
                    + [f"{r[f'e_{e}']:,.0f}" for e in elas])
    story += [table(rows, [32 * mm] + [29 * mm] * len(elas)),
              Spacer(1, 4 * mm),
              Paragraph("Net profit by price change and unit-cost "
                        "inflation (central elasticities). Cost inflation "
                        "is the bigger threat: +10% costs with no price "
                        "rise nearly wipes out net profit; the +10% price "
                        "rise is also the hedge.", ST["BodyText"]),
              Spacer(1, 3 * mm)]
    costs = S["sensitivity_cost"]["cost_inflations"]
    rows = [["Price \\ cost inflation"] + [f"+{c:.0%}" for c in costs]]
    for r in S["sensitivity_cost"]["rows"]:
        rows.append([f"{r['price_change']:+.0%}"]
                    + [f"{r[f'c_{c}']:,.0f}" for c in costs])
    story += [table(rows, [38 * mm] + [34 * mm] * len(costs)),
              Spacer(1, 4 * mm),
              Image(str(OUT / "sensitivity_heatmap.png"), width=165 * mm,
                    height=101 * mm),
              PageBreak(),
              Paragraph("Break-even and staffing", ST["Heading2"]),
              Paragraph(
                  f"Break-even volume at today's prices is "
                  f"{S['breakeven_base_units']:,.0f} units/month against "
                  f"{base['units']:,.0f} modelled — a healthy cushion. "
                  f"At +10% prices break-even falls to "
                  f"{rec['breakeven_units']:,.0f} units, and volume could "
                  f"fall to {rec['retention_to_match_base_gp_pct']:.1f}% "
                  f"of today before gross profit drops back to today's "
                  f"level; the model predicts "
                  f"{rec['volume_retention_pct']:.1f}% retention. That "
                  f"gap is the safety margin of the recommendation.",
                  ST["BodyText"]), Spacer(1, 3 * mm)]
    rows = [["Staff", "Staff cost", "Capacity", "Util. base",
             "Util. +10%", "Util. -10%", "Net at +10%"]]
    for s in S["staffing"]:
        rows.append([str(s["staff"]), pkr(s["staff_cost"]),
                     f"{s['capacity_units']:,}",
                     f"{s['utilisation_base_pct']:.0f}%",
                     f"{s['utilisation_recommended_pct']:.0f}%",
                     f"{s['utilisation_price_cut_pct']:.0f}%",
                     pkr(s["net_at_recommended"])])
    story += [table(rows, [16 * mm, 28 * mm, 24 * mm, 24 * mm, 24 * mm,
                           24 * mm, 32 * mm]),
              Spacer(1, 3 * mm),
              Paragraph(
                  "Staffing is secondary but binding in one direction: "
                  "at +10% prices 5 staff could physically serve the "
                  "lower volume (saving one wage), though service risk "
                  "argues for holding 6 through the trial month; at "
                  "-10% prices even 6 staff are over capacity, so a "
                  "price cut also forces a hire.", ST["BodyText"]),
              Spacer(1, 4 * mm),
              Image(str(OUT / "breakeven_chart.png"), width=165 * mm,
                    height=96 * mm),
              Spacer(1, 4 * mm),
              Paragraph("Honest limits", ST["Heading2"]),
              Paragraph(
                  "Elasticities are assumptions, not measurements; the "
                  "linear demand model is only claimed for -10%..+20%; "
                  "competitor reaction, mix shift beyond category "
                  "elasticity, stock-outs and repricing costs are not "
                  "modelled; fixed costs are held at baseline. The "
                  "workbook (scenario_workbook_SAMPLE.xlsx) lets the "
                  "owner move every assumption and watch the decision "
                  "change — that, not any single number, is the "
                  "deliverable. SAMPLE data throughout: Mianwali General "
                  "Store is fictional and this is never claimed as real "
                  "client work.", ST["BodyText"])]
    doc = SimpleDocTemplate(str(OUT / "scenario_report_SAMPLE.pdf"),
                            pagesize=A4, leftMargin=15 * mm,
                            rightMargin=15 * mm, topMargin=15 * mm,
                            bottomMargin=16 * mm,
                            title="P44 SAMPLE — Decision Support / What-If",
                            author="Muhammad Hashir")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print("wrote outputs/scenario_report_SAMPLE.pdf")


if __name__ == "__main__":
    main()
