from datetime import datetime

import pandas as pd

from extract import extract_products, extract_showroom
from helpers import (clean_branch, clean_payment, clean_text, normalise_item,
                     to_number, to_whole_number)

DATE_FORMATS = ["%d/%m/%Y", "%d-%m-%y"]          # day first, as we found in the data


def parse_date(text):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    return None


def clean_showroom(raw, products):
    # catalogue lookup: normalised name -> product_id
    catalogue = {normalise_item(name): pid
                 for pid, name in zip(products["product_id"], products["name"])}
    clean, rejects = [], []
    seen = set()
    today = datetime.now().date()

    for line_number, row in enumerate(raw.to_dict("records"), start=2):
        def reject(reason):
            rejects.append({"source": "showroom_sales", "line": line_number,
                            "key": row["receipt_no"], "reason": reason, "raw": str(row)})

        receipt = clean_text(row["receipt_no"])
        if receipt in seen:
            reject("duplicate")
            continue
        seen.add(receipt)

        order_date = parse_date(row["date"])
        if order_date is None:
            reject("bad_date")
            continue
        if order_date > today:
            reject("future_date")
            continue

        sku = catalogue.get(normalise_item(row["item"]))
        if sku is None:
            reject("unknown_item")
            continue

        qty = to_whole_number(row["quantity"])
        if qty is None or qty < 1:
            reject("bad_quantity")
            continue

        unit_price = to_number(row["price_tsh"])
        if unit_price is None or unit_price <= 0:
            reject("bad_price")
            continue

        city = clean_branch(row["branch"])
        if city is None:
            reject("unknown_branch")
            continue

        payment = clean_payment(row["payment_method"])
        if payment is None:
            reject("unknown_payment_method")
            continue

        clean.append({
            "order_id": receipt,
            "order_date": order_date,
            "city": city,
            "sku": sku,
            "qty": qty,
            "unit_price": unit_price,
            "discount": 0,
            "line_total": qty * unit_price,
            "status": "completed",
            "payment_method": payment,
            "source": "showroom",
        })

    return pd.DataFrame(clean), pd.DataFrame(rejects)


if __name__ == "__main__":
    raw = extract_showroom()
    clean, rejects = clean_showroom(raw, extract_products())

    print(f"Rows read:     {len(raw)}")
    print(f"Clean rows:    {len(clean)}")
    print(f"Rejected rows: {len(rejects)}")
    print()
    print(rejects["reason"].value_counts())
    print()
    print(clean.head(5).to_string())
    assert len(raw) == len(clean) + len(rejects), "Rows went missing!"
    print("\nCheck passed: every row is either clean or rejected.")