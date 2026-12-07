"""Everything the dashboard needs from the reporting database. No Streamlit code here,
so every function can be tested on its own."""
import sqlite3
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).parent / "data" / "mbao.db"

SALES_SQL = """
SELECT s.order_id, d.date, c.city, p.category, p.name AS product, s.status, s.qty,
       s.line_total AS total,
       COALESCE((SELECT SUM(f.amount) FROM fact_payments f WHERE f.order_id = s.order_id), 0) AS paid,
       s.source
FROM fact_sales s
JOIN dim_date d    ON s.date_key = d.date_key
JOIN dim_city c    ON s.city_id = c.city_id
JOIN dim_product p ON s.product_id = p.product_id
"""


def query(sql, db_path=DB_PATH, **options):
    db = sqlite3.connect(db_path)
    try:
        return pd.read_sql_query(sql, db, **options)
    finally:
        db.close()


def load_sales(db_path=DB_PATH):
    return query(SALES_SQL, db_path, parse_dates=["date"])


def load_quality(db_path=DB_PATH):
    runs = query("SELECT * FROM etl_runs ORDER BY run_id DESC LIMIT 10", db_path)
    last = int(runs.iloc[0]["run_id"])
    return {
        "runs": runs,
        "checks": query(f"SELECT name, passed, critical, detail FROM dq_checks WHERE run_id = {last}", db_path),
        "rejects": query("SELECT reason, COUNT(*) AS rows FROM rejects GROUP BY reason ORDER BY rows DESC", db_path),
        "held_payments": int(query("SELECT COUNT(*) AS n FROM unmatched_payments", db_path).iloc[0]["n"]),
    }


def filter_sales(df, cities, categories, start, end):
    mask = (df["city"].isin(cities) & df["category"].isin(categories)
            & (df["date"] >= pd.Timestamp(start)) & (df["date"] <= pd.Timestamp(end)))
    return df[mask]


def completed(df):
    return df[df["status"] == "completed"]          # only completed orders count as revenue


def payment_gaps(df):
    done = completed(df)
    short = done[done["paid"] < done["total"] - 1].copy()
    short["gap"] = short["total"] - short["paid"]
    return short.sort_values("gap", ascending=False)[["order_id", "city", "product", "total", "paid", "gap"]]


def kpis(df):
    done = completed(df)
    gaps = payment_gaps(df)
    revenue = done["total"].sum()
    return {
        "revenue": revenue,
        "orders": len(done),
        "units": int(done["qty"].sum()),
        "average_order": revenue / len(done) if len(done) else 0,
        "refunded": df.loc[df["status"] == "refunded", "total"].sum(),
        "short_paid_orders": len(gaps),
        "short_paid_amount": gaps["gap"].sum() if len(gaps) else 0,
    }


def daily_revenue(df):
    return completed(df).groupby("date", as_index=False)["total"].sum().rename(columns={"total": "revenue"})


def revenue_by(df, column):
    out = completed(df).groupby(column, as_index=False)["total"].sum().rename(columns={"total": "revenue"})
    return out.sort_values("revenue", ascending=False)


def top_products(df, by="revenue", n=8):
    out = (completed(df).groupby("product", as_index=False)
           .agg(units=("qty", "sum"), revenue=("total", "sum")))
    return out.sort_values(by, ascending=False).head(n)