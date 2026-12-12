#!/usr/bin/env python3
"""Build the SQLite warehouse from the SAMPLE CSVs (P44).

Inputs are validated before anything is written: a bad client file
fails cleanly with the reason and the previous warehouse is kept.
The new warehouse is built beside the old one and swapped in only
on success.

Run: python3 src/build_pipeline.py
Output: data/processed/scenario_warehouse.db (local only, not uploaded)
"""
import csv
import sqlite3
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, DB = ROOT / "data" / "raw", ROOT / "data" / "processed" / "scenario_warehouse.db"
CAT_COLS = ["category", "unit_price_pkr", "unit_cost_pkr",
            "price_elasticity_assumed"]
DAILY_COLS = ["sale_date", "category", "units", "unit_price_pkr",
              "unit_cost_pkr", "revenue_pkr", "gross_profit_pkr"]


def fail(msg):
    print(f"FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def read_csv(path, required):
    if not path.exists():
        fail(f"missing input file {path.relative_to(ROOT)}")
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        missing = [c for c in required if c not in cols]
        if missing:
            fail(f"{path.name}: missing column(s) {', '.join(missing)}")
        rows = list(reader)
    if not rows:
        fail(f"{path.name}: no data rows")
    return rows


def num(row, col, where):
    try:
        return float(row[col])
    except (TypeError, ValueError):
        fail(f"{where}: {col} is not a number ({row.get(col)!r})")


def validate(cats, daily):
    seen = set()
    for r in cats:
        name = (r["category"] or "").strip()
        if not name:
            fail("categories_SAMPLE.csv: blank category name")
        if name in seen:
            fail(f"categories_SAMPLE.csv: duplicate category {name!r}")
        seen.add(name)
        if num(r, "unit_price_pkr", name) <= 0:
            fail(f"category {name!r}: unit_price_pkr must be > 0")
        if num(r, "unit_cost_pkr", name) < 0:
            fail(f"category {name!r}: unit_cost_pkr must be >= 0")
        if num(r, "price_elasticity_assumed", name) > 0:
            fail(f"category {name!r}: elasticity assumption must be <= 0")
        if r.get("mean_units_per_day") not in (None, ""):
            num(r, "mean_units_per_day", name)
    keys = set()
    for i, r in enumerate(daily, 2):
        where = f"daily_sales_SAMPLE.csv line {i}"
        try:
            date.fromisoformat((r["sale_date"] or "").strip())
        except ValueError:
            fail(f"{where}: sale_date is not YYYY-MM-DD ({r['sale_date']!r})")
        if r["category"] not in seen:
            fail(f"{where}: category {r['category']!r} is not in "
                 "categories_SAMPLE.csv")
        key = (r["sale_date"], r["category"])
        if key in keys:
            fail(f"{where}: duplicate row for {key[0]} / {key[1]}")
        keys.add(key)
        units = num(r, "units", where)
        price = num(r, "unit_price_pkr", where)
        cost = num(r, "unit_cost_pkr", where)
        if units < 0:
            fail(f"{where}: units must be >= 0")
        if price <= 0 or cost < 0:
            fail(f"{where}: unit_price_pkr must be > 0 and "
                 "unit_cost_pkr >= 0")
        if abs(num(r, "revenue_pkr", where) - units * price) > 0.51:
            fail(f"{where}: revenue_pkr != units x unit_price_pkr")
        if abs(num(r, "gross_profit_pkr", where)
               - units * (price - cost)) > 0.51:
            fail(f"{where}: gross_profit_pkr != units x (price - cost)")


def load(con, table, rows, cols):
    con.executemany(
        f"INSERT INTO {table} ({','.join(cols)}) "
        f"VALUES ({','.join('?' * len(cols))})",
        [[r[c] for c in cols] for r in rows])
    con.execute("INSERT INTO audit_load_log (table_name, row_count, loaded_at)"
                " VALUES (?,?,?)",
                (table, len(rows), datetime.now(timezone.utc).isoformat()))
    return len(rows)


def main():
    cats = read_csv(RAW / "categories_SAMPLE.csv", CAT_COLS)
    daily = read_csv(RAW / "daily_sales_SAMPLE.csv", DAILY_COLS)
    validate(cats, daily)
    days = len({r["sale_date"] for r in daily})
    for r in cats:  # mean_units_per_day is descriptive; derive if absent
        if r.get("mean_units_per_day") in (None, ""):
            r["mean_units_per_day"] = sum(
                float(d["units"]) for d in daily
                if d["category"] == r["category"]) / days
    DB.parent.mkdir(parents=True, exist_ok=True)
    tmp = DB.with_name(DB.name + ".tmp")
    if tmp.exists():
        tmp.unlink()
    con = sqlite3.connect(tmp)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        con.executescript((ROOT / "data" / "schema.sql").read_text())
        n_cat = load(con, "dim_category", cats,
                     CAT_COLS[:3] + ["mean_units_per_day",
                                     "price_elasticity_assumed"])
        n_raw = load(con, "raw_daily_sales", daily, DAILY_COLS)
        con.execute(
            "INSERT INTO fact_daily_sales SELECT sale_date, category, units,"
            " unit_price_pkr, unit_cost_pkr, revenue_pkr, gross_profit_pkr"
            " FROM raw_daily_sales")
        con.execute("INSERT INTO audit_load_log (table_name, row_count,"
                    " loaded_at) VALUES ('fact_daily_sales', ?, ?)",
                    (n_raw, datetime.now(timezone.utc).isoformat()))
        con.commit()
        rev = con.execute(
            "SELECT SUM(revenue_pkr) FROM fact_daily_sales").fetchone()[0]
    except sqlite3.Error as e:
        con.close()
        tmp.unlink(missing_ok=True)
        fail(f"warehouse build failed ({e}); previous warehouse kept")
    con.close()
    tmp.replace(DB)
    print(f"warehouse built: {n_cat} categories, {n_raw} daily rows, "
          f"{days}-day revenue PKR {rev:,.0f}")


if __name__ == "__main__":
    main()
