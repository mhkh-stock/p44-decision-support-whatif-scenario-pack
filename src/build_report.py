#!/usr/bin/env python3
"""Build the 3-page scenario report PDF for P44 (reportlab).

Every number is read from outputs/scenario_summary.json.
Run: python3 src/build_report.py
Output: outputs/scenario_report_SAMPLE.pdf
"""
import json
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
if not (OUT / "scenario_summary.json").exists():
    print("FAIL: outputs/scenario_summary.json not found; "
          "run src/analysis.py first", file=sys.stderr)
    raise SystemExit(1)
S = json.loads((OUT / "scenario_summary.json").read_text())
N = S["narrative"]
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
    gain = (f"+{rec['net_gain_pct']:.1f}% vs base"
            if rec["net_gain_pct"] is not None else "vs base")
    if rec["beats_base"]:
        rec_text = (
            f"<b>Raise prices 10% as a staged first step, review volume "
            f"for one month, then consider +15%.</b> At +10% the model "
            f"gives net {pkr(rec['net_profit'])}/month "
            f"({rec['net_vs_base']:+,.0f}, {gain}) on "
            f"{rec['volume_retention_pct']:.1f}% of today's volume. ")
    else:
        rec_text = (
            f"<b>Do not raise prices on these assumptions.</b> At +10% "
            f"the model gives net {pkr(rec['net_profit'])}/month "
            f"({rec['net_vs_base']:+,.0f}, {gain}) on "
            f"{rec['volume_retention_pct']:.1f}% of today's volume, so "
            f"holding prices beats the rise; re-check the elasticity "
            f"assumptions first. ")
    loses = (" and it loses to +10% if demand is more elastic "
             "than assumed" if N["best_loses_to_recommended_at_most_elastic"]
             else "")
    small = ("the extra gain over the next step is small"
             if N["best_margin_over_next"] < 25000
             else f"it beats the next step by "
                  f"{pkr(N['best_margin_over_next'])}")
    cut_cap = (" and volume outgrows staffing capacity"
               if not N["cut_feasible_at_current_staff"]
               else " while volume rises")
    cost_net = N["cost_plus10_no_rise_net"]
    cost_effect = ("nearly wipes out net profit"
                   if 0 <= cost_net < 50000
                   else "pushes net profit below zero" if cost_net < 0
                   else f"cuts net profit to {pkr(cost_net)}")
    staff_now = S["fixed_costs"]["staff_count"]
    if N["one_fewer_staff_feasible_at_recommended"]:
        staff_text = (
            f"Staffing is secondary but binding in one direction: "
            f"at +10% prices {staff_now - 1} staff could physically "
            f"serve the lower volume (saving one wage), though service "
            f"risk argues for holding {staff_now} through the trial "
            f"month")
    else:
        staff_text = (
            f"Staffing is secondary but binding in one direction: "
            f"at +10% prices the current {staff_now} staff are still "
            f"needed for the modelled volume")
    staff_text += (
        f"; at -10% prices even {staff_now} staff are over capacity, "
        f"so a price cut also forces a hire."
        if not N["cut_feasible_at_current_staff"]
        else "; at -10% prices the current staff can still serve "
             "the higher volume.")
    sens_text = (
        "Net profit (PKR/month) by price change and uniform "
        "elasticity assumption. The +10% row beats base at "
        "every elasticity shown; that robustness is the case "
        "for staging."
        if rec["beats_base_all_elasticities"] else
        "Net profit (PKR/month) by price change and uniform "
        "elasticity assumption. The +10% row does not beat base "
        "at every elasticity shown, so the decision depends on "
        "the real elasticity — measure it before committing.")
    story = [
        Paragraph("P44 — Decision Support / What-If Scenario Pack",
                  ST["Title"]),
        Paragraph("What happens if Mianwali General Store (SAMPLE, "
                  "fictional) changes its prices?", ST["Heading2"]),
        Paragraph(
            f"Baseline month ({S['history']['days']} days of SAMPLE "
            f"history, {S['history']['start']} to {S['history']['end']}, "
            f"totals x 30/{S['history']['days']}): "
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
            rec_text
            + f"The modelled optimum is {best['price_change']:+.0%} "
            f"({pkr(best['net_profit'])}), but {small}{loses} — "
            f"staging buys the real elasticity reading before "
            f"committing. A 10% price <i>cut</i> is the dangerous "
            f"direction: net falls to {pkr(cut['net_profit'])} "
            f"({cut['net_vs_base']:+,.0f}){cut_cap}.", ST["BodyText"]),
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
              Paragraph(sens_text, ST["BodyText"]),
              Spacer(1, 3 * mm)]
    elas = S["sensitivity_elasticity"]["elasticities"]
    rows = [["Price \\ elasticity"] + [str(e) for e in elas]]
    for r in S["sensitivity_elasticity"]["rows"]:
        rows.append([f"{r['price_change']:+.0%}"]
                    + [f"{r[f'e_{e}']:,.0f}" for e in elas])
    story += [table(rows, [32 * mm] + [29 * mm] * len(elas)),
              Spacer(1, 4 * mm),
              Paragraph("Net profit by price change and unit-cost "
                        "inflation (central elasticities). Cost inflation "
                        f"is the bigger threat: +10% costs with no price "
                        f"rise {cost_effect}; the +10% price "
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
                  (f"Break-even volume at today's prices is "
                   f"{S['breakeven_base_units']:,.0f} units/month against "
                   f"{base['units']:,.0f} modelled. "
                   f"At +10% prices break-even is "
                   f"{rec['breakeven_units']:,.0f} units, and volume "
                   f"could fall to "
                   f"{rec['retention_to_match_base_gp_pct']:.1f}% "
                   f"of today before gross profit drops back to today's "
                   f"level; the model predicts "
                   f"{rec['volume_retention_pct']:.1f}% retention. That "
                   f"gap is the safety margin of the recommendation.")
                  if rec["breakeven_units"] is not None
                  and S["breakeven_base_units"] is not None
                  and rec["retention_to_match_base_gp_pct"] is not None
                  else "No break-even exists at these margins: "
                       "contribution per unit is not positive.",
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
              Paragraph(staff_text, ST["BodyText"]),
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
