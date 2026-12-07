import sqlite3

import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.float_format", "{:,.0f}".format)

QUERIES = {
    "1. Revenue by city (completed orders)": """
        SELECT c.city, COUNT(*) AS orders, SUM(s.line_total) AS revenue
        FROM fact_sales s
        JOIN dim_city c ON s.city_id = c.city_id
        WHERE s.status = 'completed'
        GROUP BY c.city
        ORDER BY revenue DESC
    """,
    "1b. Revenue per day, latest 7 days": """
        SELECT d.date, SUM(s.line_total) AS revenue
        FROM fact_sales s
        JOIN dim_date d ON s.date_key = d.date_key
        WHERE s.status = 'completed'
        GROUP BY d.date
        ORDER BY d.date DESC
        LIMIT 7
    """,
    "2. Top 5 products by revenue": """
        SELECT p.name, SUM(s.qty) AS units, SUM(s.line_total) AS revenue
        FROM fact_sales s
        JOIN dim_product p ON s.product_id = p.product_id
        WHERE s.status = 'completed'
        GROUP BY p.name
        ORDER BY revenue DESC
        LIMIT 5
    """,
    "3. Revenue by category": """
        SELECT p.category, SUM(s.line_total) AS revenue
        FROM fact_sales s
        JOIN dim_product p ON s.product_id = p.product_id
        WHERE s.status = 'completed'
        GROUP BY p.category
        ORDER BY revenue DESC
    """,
    "4a. Do payments match completed orders? (summary)": """
        SELECT COUNT(*) AS completed_orders,
               SUM(CASE WHEN paid = 0 THEN 1 ELSE 0 END) AS unpaid,
               SUM(CASE WHEN paid > 0 AND paid < line_total - 1 THEN 1 ELSE 0 END) AS underpaid,
               SUM(CASE WHEN paid > line_total + 1 THEN 1 ELSE 0 END) AS overpaid
        FROM (
            SELECT s.order_id, s.line_total, COALESCE(SUM(p.amount), 0) AS paid
            FROM fact_sales s
            LEFT JOIN fact_payments p ON p.order_id = s.order_id
            WHERE s.status = 'completed'
            GROUP BY s.order_id
        )
    """,
    "4b. The 5 biggest payment gaps": """
        SELECT s.order_id, s.line_total AS order_total, COALESCE(SUM(p.amount), 0) AS paid
        FROM fact_sales s
        LEFT JOIN fact_payments p ON p.order_id = s.order_id
        WHERE s.status = 'completed'
        GROUP BY s.order_id
        HAVING ABS(paid - s.line_total) > 1
        ORDER BY s.line_total - paid DESC
        LIMIT 5
    """,
}

if __name__ == "__main__":
    db = sqlite3.connect("data/mbao.db")
    for title, sql in QUERIES.items():
        print(f"\n{title}")
        print(pd.read_sql_query(sql, db).to_string(index=False))
    db.close()