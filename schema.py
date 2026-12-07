import sqlite3
from pathlib import Path

DB_PATH = Path("data/mbao.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS dim_product (
    product_id  TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    category    TEXT NOT NULL,
    unit_cost   REAL,
    list_price  REAL
);

CREATE TABLE IF NOT EXISTS dim_city (
    city_id  INTEGER PRIMARY KEY,
    city     TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key    INTEGER PRIMARY KEY,      -- 20261125 means 25 November 2026
    date        TEXT NOT NULL,
    year        INTEGER,
    month       INTEGER,
    month_name  TEXT,
    weekday     TEXT,
    is_weekend  INTEGER
);

CREATE TABLE IF NOT EXISTS fact_sales (
    order_id    TEXT PRIMARY KEY,
    date_key    INTEGER NOT NULL REFERENCES dim_date(date_key),
    city_id     INTEGER NOT NULL REFERENCES dim_city(city_id),
    product_id  TEXT    NOT NULL REFERENCES dim_product(product_id),
    source      TEXT    NOT NULL,         -- web or showroom
    status      TEXT    NOT NULL,         -- completed, pending, cancelled, refunded
    qty         INTEGER NOT NULL,
    unit_price  REAL    NOT NULL,
    discount    REAL    NOT NULL,
    line_total  REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_payments (
    payment_ref  TEXT PRIMARY KEY,
    order_id     TEXT    NOT NULL REFERENCES fact_sales(order_id),
    date_key     INTEGER NOT NULL REFERENCES dim_date(date_key),
    method       TEXT    NOT NULL,
    amount       REAL    NOT NULL
);

CREATE TABLE IF NOT EXISTS rejects (
    id      INTEGER PRIMARY KEY,
    source  TEXT,
    line    INTEGER,
    key     TEXT,
    reason  TEXT,
    raw     TEXT
);

CREATE TABLE IF NOT EXISTS unmatched_payments (
    payment_ref  TEXT PRIMARY KEY,
    order_id     TEXT,
    method       TEXT,
    amount       REAL,
    paid_at      TEXT,
    reason       TEXT
);
"""


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.execute("PRAGMA foreign_keys = ON")      # make SQLite enforce the REFERENCES rules
    return db


def create_schema(db):
    db.executescript(SCHEMA)


if __name__ == "__main__":
    db = connect()
    create_schema(db)
    tables = [r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
    print("Tables in the database:")
    for t in tables:
        print(" -", t)
    db.close()