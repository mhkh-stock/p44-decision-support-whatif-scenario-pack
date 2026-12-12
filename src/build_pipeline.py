#!/usr/bin/env python3
"""Build the SQLite warehouse from the SAMPLE CSVs (P44).

Run: python3 src/build_pipeline.py
Output: data/processed/scenario_warehouse.db (local only, not uploaded)
"""
import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, DB = ROOT / "data" / "raw", ROOT / "data" / "processed" / "scenario_warehouse.db"


def load(con, table, path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0])
    con.executemany(
        f"INSERT INTO {table} ({','.join(cols)}) "
        f"VALUES ({','.join('?' * len(cols))})",
        [[r[c] for c in cols] for r in rows])
    con.execute("INSERT INTO audit_load_log (table_name, row_count, loaded_at)"
                " VALUES (?,?,?)",
                (table, len(rows), datetime.now(timezone.utc).isoformat()))
    return len(rows)


def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((ROOT / "data" / "schema.sql").read_text())
    n_cat = load(con, "dim_category", RAW / "categories_SAMPLE.csv")
    n_raw = load(con, "raw_daily_sales", RAW / "daily_sales_SAMPLE.csv")
    con.execute(
        "INSERT INTO fact_daily_sales SELECT sale_date, category, units,"
        " unit_price_pkr, unit_cost_pkr, revenue_pkr, gross_profit_pkr"
        " FROM raw_daily_sales")
    con.execute("INSERT INTO audit_load_log (table_name, row_count, loaded_at)"
                " VALUES ('fact_daily_sales', ?, ?)",
                (n_raw, datetime.now(timezone.utc).isoformat()))
    con.commit()
    rev = con.execute("SELECT SUM(revenue_pkr) FROM fact_daily_sales").fetchone()[0]
    print(f"warehouse built: {n_cat} categories, {n_raw} daily rows, "
          f"90-day revenue PKR {rev:,}")
    con.close()


if __name__ == "__main__":
    main()
