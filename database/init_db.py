"""Creates database/food_delivery.db from data/cleaned_food_order.csv and verifies it."""
import os
import sqlite3
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "database", "food_delivery.db")
CLEAN = os.path.join(ROOT, "data", "cleaned_food_order.csv")

SCHEMA = """
DROP TABLE IF EXISTS orders;
CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    restaurant_name TEXT NOT NULL,
    cuisine_type TEXT NOT NULL,
    cost_of_the_order REAL NOT NULL CHECK (cost_of_the_order > 0),
    day_of_the_week TEXT NOT NULL CHECK (day_of_the_week IN ('Weekday','Weekend')),
    rating INTEGER CHECK (rating IS NULL OR rating BETWEEN 1 AND 5),
    food_preparation_time INTEGER NOT NULL,
    delivery_time INTEGER NOT NULL,
    is_weekend INTEGER,
    cuisine_code INTEGER,
    rating_available INTEGER,
    total_time INTEGER,
    delivery_speed TEXT
);
CREATE INDEX idx_orders_cuisine ON orders(cuisine_type);
CREATE INDEX idx_orders_restaurant ON orders(restaurant_name);
CREATE INDEX idx_orders_customer ON orders(customer_id);
"""


def init_db(db_path=DB, csv_path=CLEAN):
    df = pd.read_csv(csv_path)
    df["rating"] = df["rating"].astype("Int64").astype(object).where(df["rating"].notna(), None)
    con = sqlite3.connect(db_path)
    try:
        con.executescript(SCHEMA)
        df.to_sql("orders", con, if_exists="append", index=False)
        con.commit()
        n_db = con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        n_null = con.execute("SELECT COUNT(*) FROM orders WHERE rating IS NULL").fetchone()[0]
        n_zero = con.execute("SELECT COUNT(*) FROM orders WHERE rating = 0").fetchone()[0]
    finally:
        con.close()
    # verification: database must mirror the cleaned CSV exactly
    assert n_db == len(df), f"row mismatch: db={n_db} csv={len(df)}"
    assert n_null == int(df["rating"].isna().sum()), "NULL rating count differs from CSV"
    assert n_zero == 0, "ratings must never be stored as 0"
    print(f"Database ready: {db_path} ({n_db} rows, {n_null} NULL ratings, 0 zero ratings) - verified against CSV")
    return n_db


if __name__ == "__main__":
    init_db()
