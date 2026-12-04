"""SQLite layer: schema creation, loading the cleaned data, and running SQL files."""
import json
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_id              INTEGER PRIMARY KEY,
    order_date            TEXT    NOT NULL,
    order_month           TEXT    NOT NULL,
    weekday               TEXT    NOT NULL,
    customer_id           INTEGER NOT NULL,
    restaurant_name       TEXT    NOT NULL,
    cuisine_type          TEXT    NOT NULL,
    customer_orders       INTEGER,
    restaurant_rating     REAL    CHECK (restaurant_rating IS NULL OR restaurant_rating BETWEEN 1 AND 5),
    rating_available      INTEGER NOT NULL DEFAULT 0,
    delivery_time_minutes INTEGER NOT NULL CHECK (delivery_time_minutes > 0),
    order_amount          REAL    NOT NULL CHECK (order_amount > 0),
    city                  TEXT    NOT NULL,
    delivery_category     TEXT    NOT NULL,
    is_amount_outlier     INTEGER NOT NULL DEFAULT 0,
    is_delivery_outlier   INTEGER NOT NULL DEFAULT 0,
    cuisine_code          INTEGER,
    city_code             INTEGER,
    restaurant_code       INTEGER
);
CREATE TABLE IF NOT EXISTS cleaning_report (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    report_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_orders_cuisine    ON orders(cuisine_type);
CREATE INDEX IF NOT EXISTS idx_orders_city       ON orders(city);
CREATE INDEX IF NOT EXISTS idx_orders_restaurant ON orders(restaurant_name);
CREATE INDEX IF NOT EXISTS idx_orders_customer   ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_month      ON orders(order_month);
"""

ORDER_COLUMNS = ["order_id", "order_date", "order_month", "weekday", "customer_id", "restaurant_name",
                 "cuisine_type", "customer_orders", "restaurant_rating", "rating_available",
                 "delivery_time_minutes", "order_amount", "city", "delivery_category",
                 "is_amount_outlier", "is_delivery_outlier", "cuisine_code", "city_code", "restaurant_code"]


def get_connection(db_path=None) -> sqlite3.Connection:
    path = Path(db_path or config.DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=None, reset=False) -> None:
    """Create tables. Safe to call any number of times. reset=True drops the data tables first."""
    with get_connection(db_path) as conn:
        if reset:
            conn.executescript("DROP TABLE IF EXISTS orders; DROP TABLE IF EXISTS cleaning_report;")
        conn.executescript(SCHEMA)


def load_orders(df: pd.DataFrame, report: dict | None = None, db_path=None) -> dict:
    """Insert cleaned rows. INSERT OR IGNORE on the primary key => re-running never duplicates."""
    init_db(db_path)
    data = df.copy()
    if pd.api.types.is_datetime64_any_dtype(data["order_date"]):
        data["order_date"] = data["order_date"].dt.strftime("%Y-%m-%d")
    data = data[ORDER_COLUMNS].astype(object).where(data[ORDER_COLUMNS].notna(), None)
    rows = [tuple(r) for r in data.itertuples(index=False, name=None)]
    placeholders = ",".join("?" * len(ORDER_COLUMNS))
    with get_connection(db_path) as conn:
        before = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        conn.executemany(f"INSERT OR IGNORE INTO orders ({','.join(ORDER_COLUMNS)}) VALUES ({placeholders})", rows)
        after = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        if report is not None:
            conn.execute("INSERT OR REPLACE INTO cleaning_report (id, report_json) VALUES (1, ?)",
                         (json.dumps(report),))
    return {"attempted": len(rows), "inserted": after - before, "ignored_duplicates": len(rows) - (after - before),
            "total_in_db": after}


def query(sql: str, params=(), db_path=None) -> list[dict]:
    with get_connection(db_path) as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def parse_sql_file(path=None) -> list[dict]:
    """Split queries.sql into [{id, title, purpose, sql}] using the '-- Qn | title' markers."""
    text = Path(path or config.SQL_FILE).read_text(encoding="utf-8")
    items = []
    for block in re.split(r"(?m)^-- (?=Q\d+ \|)", text)[1:]:
        lines = block.strip().splitlines()
        qid, title = [p.strip() for p in lines[0].split("|", 1)]
        purpose = ""
        body = []
        for ln in lines[1:]:
            if ln.startswith("-- Purpose:"):
                purpose = ln.replace("-- Purpose:", "").strip()
            elif not ln.startswith("--"):
                body.append(ln)
        items.append({"id": qid, "title": title, "purpose": purpose, "sql": "\n".join(body).strip()})
    return items


def run_sql_file(path=None, db_path=None) -> list[dict]:
    """Execute every query in queries.sql and return the real output rows."""
    results = []
    for q in parse_sql_file(path):
        rows = query(q["sql"], db_path=db_path)
        results.append({**q, "columns": list(rows[0].keys()) if rows else [], "rows": rows})
    return results


def db_ready(db_path=None) -> bool:
    try:
        return query("SELECT COUNT(*) AS n FROM orders", db_path=db_path)[0]["n"] > 0
    except sqlite3.Error:
        return False


if __name__ == "__main__":
    from preprocessing.clean_data import clean_dataset
    cleaned, rep = clean_dataset()
    print(load_orders(cleaned, rep))
    for r in run_sql_file():
        print(f"\n{r['id']} | {r['title']}  ({len(r['rows'])} rows)")
        for row in r["rows"][:3]:
            print("   ", row)
