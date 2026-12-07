import pandas as pd

from schema import connect, create_schema
from transform import run_transform


def date_key(d):
    return int(d.strftime("%Y%m%d"))


def load(db, tables):
    sales = tables["sales"]
    payments = tables["payments"]
    payments = payments.assign(pay_date=payments["paid_at"].map(lambda t: t.date()))

    with db:                                   # one transaction: all of it succeeds, or none of it
        # 1. empty the tables (children first), so running twice never doubles anything
        for table in ["fact_payments", "fact_sales", "dim_date", "dim_city", "dim_product",
                      "rejects", "unmatched_payments"]:
            db.execute(f"DELETE FROM {table}")

        # 2. dimensions
        products = tables["products"]
        db.executemany(
            "INSERT INTO dim_product VALUES (?, ?, ?, ?, ?)",
            products[["product_id", "name", "category", "unit_cost_tzs", "list_price_tzs"]].values.tolist())

        cities = sorted(sales["city"].unique())
        db.executemany("INSERT INTO dim_city (city) VALUES (?)", [(c,) for c in cities])
        city_id = dict(db.execute("SELECT city, city_id FROM dim_city"))

        all_dates = sorted(set(sales["order_date"]) | set(payments["pay_date"]))
        db.executemany(
            "INSERT INTO dim_date VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(date_key(d), d.isoformat(), d.year, d.month, d.strftime("%B"),
              d.strftime("%A"), int(d.weekday() >= 5)) for d in all_dates])

        # 3. facts
        db.executemany(
            "INSERT INTO fact_sales VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(r.order_id, date_key(r.order_date), city_id[r.city], r.sku, r.source, r.status,
              int(r.qty), float(r.unit_price), float(r.discount), float(r.line_total))
             for r in sales.itertuples()])

        db.executemany(
            "INSERT INTO fact_payments VALUES (?, ?, ?, ?, ?)",
            [(r.payment_ref, r.order_id, date_key(r.pay_date), r.method, float(r.amount))
             for r in payments.itertuples()])

        # 4. the audit tables
        rejects = tables["rejects"]
        db.executemany(
            "INSERT INTO rejects (source, line, key, reason, raw) VALUES (?, ?, ?, ?, ?)",
            rejects[["source", "line", "key", "reason", "raw"]].values.tolist())

        unmatched = tables["unmatched_payments"]
        db.executemany(
            "INSERT INTO unmatched_payments VALUES (?, ?, ?, ?, ?, ?)",
            [(r.payment_ref, r.order_id, r.method, float(r.amount), str(r.paid_at), r.reason)
             for r in unmatched.itertuples()])


if __name__ == "__main__":
    tables, summary = run_transform()
    db = connect()
    create_schema(db)
    load(db, tables)

    print("Rows in each table:")
    for table in ["dim_product", "dim_city", "dim_date", "fact_sales", "fact_payments",
                  "rejects", "unmatched_payments"]:
        count = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:<20}{count:>6}")

    sales = tables["sales"]
    expected = sales.loc[sales["status"] == "completed", "line_total"].sum()
    actual = db.execute("SELECT SUM(line_total) FROM fact_sales WHERE status = 'completed'").fetchone()[0]
    print(f"\nCompleted revenue in pandas:   {expected:,.0f} TZS")
    print(f"Completed revenue in database: {actual:,.0f} TZS")
    assert abs(expected - actual) < 1, "The database total does not match!"
    print("Check passed: the database matches the cleaned data.")
    db.close()