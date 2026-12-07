import pandas as pd

from extract import extract_products, extract_web
from helpers import (clean_city, clean_name, clean_phone, clean_status, clean_text,
                     to_number, to_whole_number)

TZ = "Africa/Dar_es_Salaam"
VALID_STATUSES = {"completed", "pending", "cancelled", "refunded"}


def parse_datetime(text):
    """Return a timestamp in Tanzania time, or None if it cannot be read."""
    try:
        ts = pd.Timestamp(text)
    except (ValueError, TypeError):
        return None
    if pd.isna(ts):
        return None
    if ts.tzinfo is None:
        return ts.tz_localize(TZ)       # no timezone given: it is already Tanzania time
    return ts.tz_convert(TZ)


def clean_web(raw, valid_skus):
    clean, rejects = [], []
    seen = set()
    now = pd.Timestamp.now(tz=TZ)

    for line_number, row in enumerate(raw.to_dict("records"), start=2):   # line 1 is the header
        def reject(reason):
            rejects.append({"source": "web_orders", "line": line_number,
                            "key": row["order_id"], "reason": reason, "raw": str(row)})

        order_id = clean_text(row["order_id"])
        if order_id in seen:
            reject("duplicate")
            continue
        seen.add(order_id)

        ordered_at = parse_datetime(row["created_at"])
        if ordered_at is None:
            reject("bad_date")
            continue
        if ordered_at > now:
            reject("future_date")
            continue

        sku = clean_text(row["sku"]).upper()
        if sku == "":
            reject("missing_sku")
            continue
        if sku not in valid_skus:
            reject("unknown_sku")
            continue

        qty = to_whole_number(row["qty"])
        if qty is None or qty < 1:
            reject("bad_quantity")
            continue

        unit_price = to_number(row["unit_price"])
        if unit_price is None or unit_price <= 0:
            reject("bad_price")
            continue

        status = clean_status(row["status"])
        if status not in VALID_STATUSES:
            reject("bad_status")
            continue

        city = clean_city(row["city"])
        if city is None:
            reject("unknown_city")
            continue

        discount = to_number(row["discount"]) or 0
        clean.append({
            "order_id": order_id,
            "ordered_at": ordered_at,
            "order_date": ordered_at.date(),
            "customer_name": clean_name(row["customer_name"]),
            "phone": clean_phone(row["phone"]),
            "city": city,
            "sku": sku,
            "qty": qty,
            "unit_price": unit_price,
            "discount": discount,
            "line_total": qty * unit_price - discount,
            "status": status,
            "source": "web",
        })

    return pd.DataFrame(clean), pd.DataFrame(rejects)


if __name__ == "__main__":
    raw = extract_web()
    valid_skus = set(extract_products()["product_id"])
    clean, rejects = clean_web(raw, valid_skus)

    print(f"Rows read:     {len(raw)}")
    print(f"Clean rows:    {len(clean)}")
    print(f"Rejected rows: {len(rejects)}")
    print()
    print(rejects["reason"].value_counts())
    print()
    print(clean.head(5).to_string())
    assert len(raw) == len(clean) + len(rejects), "Rows went missing!"
    print("\nCheck passed: every row is either clean or rejected.")