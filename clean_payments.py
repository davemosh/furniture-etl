import pandas as pd

from clean_showroom import clean_showroom
from clean_web import clean_web, parse_datetime
from extract import extract_payments, extract_products, extract_showroom, extract_web
from helpers import clean_payment, clean_text


def clean_payments(raw, sales_ids, rejected_ids):
    """sales_ids: order ids in the CLEAN sales tables.
    rejected_ids: order ids we rejected while cleaning sales (they exist, but failed a rule)."""
    clean, rejects, unmatched = [], [], []
    seen = set()

    for line_number, row in enumerate(raw.to_dict("records"), start=1):   # JSON lines have no header
        def reject(reason):
            rejects.append({"source": "payments", "line": line_number,
                            "key": row["payment_ref"], "reason": reason, "raw": str(row)})

        ref = clean_text(row["payment_ref"])
        if ref in seen:
            reject("duplicate")
            continue
        seen.add(ref)

        method = clean_payment(row["method"])
        if method is None:
            reject("unknown_method")
            continue

        amount = row["amount_tzs"]
        if not amount or amount <= 0:
            reject("bad_amount")
            continue

        paid_at = parse_datetime(row["paid_at"])
        if paid_at is None:
            reject("bad_date")
            continue

        if row["status"] != "success":
            reject("not_successful")
            continue

        record = {"payment_ref": ref, "order_id": clean_text(row["order_ref"]),
                  "method": method, "amount": amount, "paid_at": paid_at}
        if record["order_id"] in sales_ids:
            clean.append(record)
        else:                                 # never deleted: someone has to investigate these
            record["reason"] = "order_rejected" if record["order_id"] in rejected_ids else "no_such_order"
            unmatched.append(record)

    return pd.DataFrame(clean), pd.DataFrame(rejects), pd.DataFrame(unmatched)


if __name__ == "__main__":
    products = extract_products()
    web_clean, web_rejects = clean_web(extract_web(), set(products["product_id"]))
    shop_clean, shop_rejects = clean_showroom(extract_showroom(), products)
    sales_ids = set(web_clean["order_id"]) | set(shop_clean["order_id"])
    rejected_ids = set(web_rejects["key"]) | set(shop_rejects["key"])

    raw = extract_payments()
    clean, rejects, unmatched = clean_payments(raw, sales_ids, rejected_ids)

    print(f"Rows read:          {len(raw)}")
    print(f"Clean payments:     {len(clean)}")
    print(f"Rejected rows:      {len(rejects)}")
    print(f"Unmatched payments: {len(unmatched)}")
    print()
    print(rejects["reason"].value_counts())
    print()
    print(unmatched["reason"].value_counts())
    print()
    print(unmatched[unmatched["reason"] == "no_such_order"].to_string())
    assert len(raw) == len(clean) + len(rejects) + len(unmatched), "Rows went missing!"
    print("\nCheck passed: every payment is clean, rejected or unmatched.")