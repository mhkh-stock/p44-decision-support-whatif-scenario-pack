#!/usr/bin/env python3
"""Build the live-formula scenario workbook for P44.

Every scenario/sensitivity/break-even/staffing cell is a formula over
Base_Data + Inputs — change Inputs!B2 (chosen price change), B3 (cost
inflation) or B4 (elasticity scale) and the Overview moves. Ranges
follow the actual category/scenario/staffing counts in the summary,
and demand is floored at zero exactly as in the Python model
((1+e*x)*((1+e*x)>0) per category). Post-2007 functions carry the
_xlfn. prefix so LibreOffice calculates them.

Run: python3 src/build_workbook.py
Output: outputs/scenario_workbook_SAMPLE.xlsx
"""
import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
if not (OUT / "scenario_summary.json").exists():
    print("FAIL: outputs/scenario_summary.json not found; "
          "run src/analysis.py first", file=sys.stderr)
    raise SystemExit(1)
S = json.loads((OUT / "scenario_summary.json").read_text())
PRICE_CHANGES = [s["price_change"] for s in S["scenarios"]]
REC_X = S["recommended"]["price_change"]
CUT_X = -0.10

HDR = PatternFill("solid", fgColor="1F4E5F")
HDR_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=13, color="1F4E5F")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")
MONEY, PCT, NUM = '#,##0', '0.0%', '#,##0'


def header(ws, row, values, widths=None):
    for i, v in enumerate(values, 1):
        c = ws.cell(row=row, column=i, value=v)
        c.fill, c.font = HDR, HDR_FONT
        c.alignment = Alignment(horizontal="center", wrap_text=True)
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = ws.cell(row=row + 1, column=1).coordinate


def main():
    wb = Workbook()
    fx = S["fixed_costs"]
    n_cat = len(S["categories"])
    cat_last = 1 + n_cat            # Base_Data data rows 2..cat_last
    cat_total = cat_last + 1
    n_scen = len(PRICE_CHANGES)
    scen_last = 1 + n_scen          # scenario rows 2..scen_last
    row_of = {x: 2 + i for i, x in enumerate(PRICE_CHANGES)}
    base_row, rec_row, cut_row = row_of[0.0], row_of[REC_X], row_of[CUT_X]

    # --- Inputs -------------------------------------------------------
    ws = wb.active
    ws.title = "Inputs"
    ws["A1"] = "P44 SAMPLE — scenario inputs (yellow cells drive the model)"
    ws["A1"].font = TITLE_FONT
    inputs = [
        ("Chosen price change", REC_X, PCT),
        ("Cost inflation", 0.0, PCT),
        ("Elasticity scale (1 = as assumed)", 1.0, '0.00'),
        ("Rent (PKR/month)", fx["rent"], MONEY),
        ("Utilities (PKR/month)", fx["utilities"], MONEY),
        ("Other fixed (PKR/month)", fx["other_fixed"], MONEY),
        ("Staff count", fx["staff_count"], '0'),
        ("Wage per staff (PKR/month)", fx["wage_per_staff"], MONEY),
        ("Capacity units / staff / month", fx["capacity_units_per_staff"], NUM),
    ]
    for i, (label, value, fmt) in enumerate(inputs, 2):
        ws.cell(row=i, column=1, value=label)
        c = ws.cell(row=i, column=2, value=value)
        c.fill, c.number_format = INPUT_FILL, fmt
    ws["A12"] = "Total fixed costs (PKR/month)"
    ws["B12"] = "=SUM(B5:B7)+B8*B9"
    ws["B12"].number_format = MONEY
    ws["B12"].font = Font(bold=True)
    ws.column_dimensions["A"].width = 42
    ws.column_dimensions["B"].width = 18
    ws["A14"] = ("Demand model: units' = units x max(0, 1 + elasticity x "
                 "price change). Elasticities are assumptions — see "
                 "Method sheet.")

    # --- Base_Data ----------------------------------------------------
    ws = wb.create_sheet("Base_Data")
    header(ws, 1, ["Category", "Units/month", "Price PKR", "Cost PKR",
                   "Elasticity assumed", "Revenue/month", "Gross profit/month"],
           [20, 14, 12, 12, 18, 16, 18])
    for i, c in enumerate(S["categories"], 2):
        ws.cell(row=i, column=1, value=c["category"])
        ws.cell(row=i, column=2, value=c["units_per_month"]).number_format = NUM
        ws.cell(row=i, column=3, value=c["unit_price_pkr"]).number_format = MONEY
        ws.cell(row=i, column=4, value=c["unit_cost_pkr"]).number_format = MONEY
        ws.cell(row=i, column=5, value=c["elasticity_assumed"]).number_format = '0.0'
        ws.cell(row=i, column=6, value=f"=B{i}*C{i}").number_format = MONEY
        ws.cell(row=i, column=7, value=f"=B{i}*(C{i}-D{i})").number_format = MONEY
    ws.cell(row=cat_total, column=1,
            value="TOTAL (baseline month)").font = Font(bold=True)
    for col in "BFG":
        c = ws[f"{col}{cat_total}"]
        c.value = f"=SUM({col}2:{col}{cat_last})"
        c.font = Font(bold=True)
        c.number_format = NUM if col == "B" else MONEY

    B, P, K, E = (f"Base_Data!$B$2:$B${cat_last}",
                  f"Base_Data!$C$2:$C${cat_last}",
                  f"Base_Data!$D$2:$D${cat_last}",
                  f"Base_Data!$E$2:$E${cat_last}")

    def demand(x_ref, e_ref=None):
        """Per-category floored demand factor, as an array expression."""
        e = e_ref if e_ref is not None else E
        return f"(1+{e}*{x_ref})*((1+{e}*{x_ref})>0)"

    # --- Scenarios ----------------------------------------------------
    ws = wb.create_sheet("Scenarios")
    header(ws, 1, ["Price change", "Units/month", "Revenue PKR",
                   "Gross profit PKR", "Fixed costs PKR", "Net profit PKR",
                   "Net vs base PKR", "Volume retention"],
           [14, 14, 16, 16, 15, 16, 16, 16])
    for i, x in enumerate(PRICE_CHANGES, 2):
        d = demand(f"$A{i}")
        ws.cell(row=i, column=1, value=x).number_format = PCT
        ws.cell(row=i, column=2,
                value=f"=SUMPRODUCT({B}*{d})").number_format = NUM
        ws.cell(row=i, column=3,
                value=f"=SUMPRODUCT({B}*{d}*{P}*(1+$A{i}))"
                ).number_format = MONEY
        ws.cell(row=i, column=4,
                value=f"=SUMPRODUCT({B}*{d}*({P}*(1+$A{i})-{K}))"
                ).number_format = MONEY
        ws.cell(row=i, column=5, value="=Inputs!$B$12").number_format = MONEY
        ws.cell(row=i, column=6, value=f"=D{i}-E{i}").number_format = MONEY
        ws.cell(row=i, column=7,
                value=f"=F{i}-$F${base_row}").number_format = MONEY
        ws.cell(row=i, column=8,
                value=f"=IF($B${base_row}=0,0,B{i}/$B${base_row})"
                ).number_format = PCT

    # --- Sensitivity grids ---------------------------------------------
    def grid(title, col_values, formula):
        ws = wb.create_sheet(title)
        header(ws, 1, ["Price change \\ assumption"] + col_values,
               [24] + [16] * len(col_values))
        for j in range(2, 2 + len(col_values)):
            ws.cell(row=1, column=j).number_format = \
                '0.0' if title == "Sensitivity_E" else PCT
        for i, x in enumerate(PRICE_CHANGES, 2):
            ws.cell(row=i, column=1, value=x).number_format = PCT
            for j in range(2, 2 + len(col_values)):
                col = get_column_letter(j)
                c = ws.cell(row=i, column=j, value=formula(col, i))
                c.number_format = MONEY
        return ws

    grid("Sensitivity_E", S["sensitivity_elasticity"]["elasticities"],
         lambda col, i: f"=SUMPRODUCT({B}*{demand(f'$A{i}', f'{col}$1')}"
                        f"*({P}*(1+$A{i})-{K}))-Inputs!$B$12")
    grid("Sensitivity_C", S["sensitivity_cost"]["cost_inflations"],
         lambda col, i: f"=SUMPRODUCT({B}*{demand(f'$A{i}')}"
                        f"*({P}*(1+$A{i})-{K}*(1+{col}$1)))-Inputs!$B$12")

    # --- BreakEven ------------------------------------------------------
    ws = wb.create_sheet("BreakEven")
    header(ws, 1, ["Price change", "Modelled units", "Contribution/unit PKR",
                   "Break-even units", "Break-even % of modelled",
                   "GP at same volume PKR", "Retention to match base GP"],
           [14, 15, 20, 16, 20, 20, 22])
    for i, x in enumerate(PRICE_CHANGES, 2):
        ws.cell(row=i, column=1, value=x).number_format = PCT
        ws.cell(row=i, column=2, value=f"=Scenarios!B{i}").number_format = NUM
        ws.cell(row=i, column=3,
                value=f"=IF(B{i}=0,0,Scenarios!D{i}/B{i})"
                ).number_format = '#,##0.00'
        ws.cell(row=i, column=4,
                value=f'=IF(C{i}>0,Inputs!$B$12/C{i},"no break-even")'
                ).number_format = NUM
        ws.cell(row=i, column=5,
                value=f'=IF(OR(B{i}=0,C{i}<=0),"n/a",D{i}/B{i})'
                ).number_format = PCT
        ws.cell(row=i, column=6,
                value=f"=SUMPRODUCT({B}*({P}*(1+$A{i})-{K}))").number_format = MONEY
        ws.cell(row=i, column=7,
                value=f'=IF(F{i}>0,Scenarios!$D${base_row}/F{i},"n/a")'
                ).number_format = PCT

    # --- Staffing -------------------------------------------------------
    ws = wb.create_sheet("Staffing")
    header(ws, 1, ["Staff", "Staff cost PKR", "Capacity units",
                   "Utilisation base", f"Utilisation {REC_X:+.0%}",
                   f"Utilisation {CUT_X:+.0%}", f"Feasible {REC_X:+.0%}?",
                   f"Feasible {CUT_X:+.0%}?", f"Net at {REC_X:+.0%} PKR"],
           [10, 15, 15, 16, 16, 16, 14, 14, 16])
    for i, s in enumerate(S["staffing"], 2):
        n = s["staff"]
        ws.cell(row=i, column=1, value=n)
        ws.cell(row=i, column=2, value=f"=A{i}*Inputs!$B$9").number_format = MONEY
        ws.cell(row=i, column=3, value=f"=A{i}*Inputs!$B$10").number_format = NUM
        ws.cell(row=i, column=4,
                value=f"=IF(C{i}=0,0,Scenarios!$B${base_row}/C{i})"
                ).number_format = PCT
        ws.cell(row=i, column=5,
                value=f"=IF(C{i}=0,0,Scenarios!$B${rec_row}/C{i})"
                ).number_format = PCT
        ws.cell(row=i, column=6,
                value=f"=IF(C{i}=0,0,Scenarios!$B${cut_row}/C{i})"
                ).number_format = PCT
        ws.cell(row=i, column=7,
                value=f'=IF(Scenarios!$B${rec_row}<=C{i},"Yes","No")')
        ws.cell(row=i, column=8,
                value=f'=IF(Scenarios!$B${cut_row}<=C{i},"Yes","No")')
        ws.cell(row=i, column=9,
                value=f"=Scenarios!$D${rec_row}-SUM(Inputs!$B$5:$B$7)-B{i}"
                ).number_format = MONEY

    # --- Overview -------------------------------------------------------
    ws = wb.create_sheet("Overview", 0)
    ws["A1"] = ("P44 SAMPLE — Mianwali General Store (fictional): "
                "what if we change prices?")
    ws["A1"].font = TITLE_FONT
    x, ci, es = "Inputs!$B$2", "Inputs!$B$3", "Inputs!$B$4"
    d = demand(x, f"{E}*{es}")
    rows = [
        ("Chosen price change (Inputs!B2)", f"={x}", PCT),
        ("Chosen scenario units/month",
         f"=SUMPRODUCT({B}*{d})", NUM),
        ("Chosen scenario revenue PKR",
         f"=SUMPRODUCT({B}*{d}*{P}*(1+{x}))", MONEY),
        ("Chosen scenario gross profit PKR",
         f"=SUMPRODUCT({B}*{d}*({P}*(1+{x})-{K}*(1+{ci})))",
         MONEY),
        ("Fixed costs PKR", "=Inputs!$B$12", MONEY),
        ("Chosen scenario net profit PKR", "=B5-B6", MONEY),
        ("Base net profit PKR (0%)", f"=Scenarios!F{base_row}", MONEY),
        ("Chosen gain vs base PKR", "=B7-B8", MONEY),
        ("Best modelled net PKR", f"=MAX(Scenarios!F2:F{scen_last})", MONEY),
        ("Best modelled price change",
         f"=_xlfn.MAXIFS(Scenarios!A2:A{scen_last},"
         f"Scenarios!F2:F{scen_last},B10)", PCT),
        ("Worst modelled net PKR", f"=MIN(Scenarios!F2:F{scen_last})", MONEY),
        (f"Scenarios beating base (of {n_scen})",
         f'=COUNTIF(Scenarios!G2:G{scen_last},">0")', '0'),
        (f"Recommended {REC_X:+.0%} net PKR", f"=Scenarios!F{rec_row}", MONEY),
        (f"Break-even units at {REC_X:+.0%}", f"=BreakEven!D{rec_row}", NUM),
    ]
    for i, (label, formula, fmt) in enumerate(rows, 2):
        ws.cell(row=i, column=1, value=label)
        c = ws.cell(row=i, column=2, value=formula)
        c.number_format = fmt
        if i in (7, 14):
            c.font = Font(bold=True)
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 20
    ws["A17"] = ("Change Inputs!B2/B3/B4 and this page moves. "
                 f"Recommendation: {REC_X:+.0%} staged, review volume, "
                 "then consider the next step — see Method sheet for "
                 "limits.")

    # --- Method ---------------------------------------------------------
    ws = wb.create_sheet("Method")
    ws.column_dimensions["A"].width = 110
    hist = S["history"]
    lines = [
        "P44 SAMPLE — method and honest limits",
        "",
        f"Baseline: {hist['days']} days of SAMPLE daily sales "
        f"({hist['categories']} categories) in SQLite;",
        f"baseline month = {hist['days']}-day totals x 30/{hist['days']}, "
        "units valued at today's shelf price/cost. See Base_Data sheet.",
        "Demand model: units' = units x max(0, 1 + elasticity x price "
        "change);",
        "modelled range -10%..+20% only.",
        "Elasticities are ASSUMPTIONS per category (revenue-weighted "
        f"{S['weighted_elasticity']}), not estimates:",
        "the SAMPLE shelf price never changed, so history cannot identify",
        "them. That is why Sensitivity_E exists — read the decision across",
        "the whole grid, not one cell.",
        "Sensitivity_C varies unit-cost inflation at the central elasticities.",
        "Break-even: fixed costs / contribution per unit (mix held).",
        "'Retention to match base GP' = volume scale at which gross profit",
        "falls back to today's gross profit.",
        f"Staffing: capacity = staff x {fx['capacity_units_per_staff']:,} "
        "units/month; utilisation above",
        "100% means the scenario cannot be served with that headcount.",
        "Not modelled: competitor reaction, customer mix shift beyond",
        "category elasticity, stock-outs, one-off repricing costs.",
        "Mianwali General Store is fictional; no real client data.",
    ]
    for i, line in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=line)
        if i == 1:
            c.font = TITLE_FONT

    wb.save(OUT / "scenario_workbook_SAMPLE.xlsx")
    print("wrote outputs/scenario_workbook_SAMPLE.xlsx "
          f"({len(wb.sheetnames)} sheets: {', '.join(wb.sheetnames)})")


if __name__ == "__main__":
    main()
