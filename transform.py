from pathlib import Path

import pandas as pd

from clean_payments import clean_payments
from clean_showroom import clean_showroom
from clean_web import clean_web
from extract import extract_payments, extract_products, extract_showroom, extract_web

OUT = Path("data/clean")


def run_transform():
    products = extract_products()
    web_raw, shop_raw, pay_raw = extract_web(), extract_showroom(), extract_payments()

    web, web_rej = clean_web(web_raw, set(products["product_id"]))
    shop, shop_rej = clean_showroom(shop_raw, products)

    sales_ids = set(web["order_id"]) | set(shop["order_id"])
    rejected_ids = set(web_rej["key"]) | set(shop_rej["key"])
    pay, pay_rej, unmatched = clean_payments(pay_raw, sales_ids, rejected_ids)

    tables = {
        "products": products,
        "sales": pd.concat([web, shop], ignore_index=True),
        "payments": pay,
        "unmatched_payments": unmatched,
        "rejects": pd.concat([web_rej, shop_rej, pay_rej], ignore_index=True),
    }
    summary = [
        ("web_orders", len(web_raw), len(web), len(web_rej), 0),
        ("showroom_sales", len(shop_raw), len(shop), len(shop_rej), 0),
        ("payments", len(pay_raw), len(pay), len(pay_rej), len(unmatched)),
    ]
    return tables, summary


if __name__ == "__main__":
    tables, summary = run_transform()

    OUT.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(OUT / f"{name}.csv", index=False)

    print(f"{'Source':<16}{'Read':>6}{'Clean':>7}{'Rejected':>10}{'Unmatched':>11}")
    for source, read, clean, rejected, unmatched in summary:
        print(f"{source:<16}{read:>6}{clean:>7}{rejected:>10}{unmatched:>11}")
        assert read == clean + rejected + unmatched, f"Rows went missing in {source}!"

    sales = tables["sales"]
    assert sales["order_id"].is_unique, "Duplicate order ids in sales!"
    completed = sales[sales["status"] == "completed"]
    print(f"\nSales rows: {len(sales)}   completed: {len(completed)}")
    print(f"Completed revenue: {completed['line_total'].sum():,.0f} TZS")
    print(f"\nSaved {len(tables)} files in {OUT}/")