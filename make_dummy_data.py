#!/usr/bin/env python3
"""
Creates the raw practice data for the Mbao Furniture ETL exercise.

    python make_dummy_data.py

Writes four files into data/raw/ :
    products.csv         the product catalogue (clean, your lookup table)
    web_orders.csv       online shop orders
    showroom_sales.csv   in-store sales from three branches
    payments.jsonl       mobile-money and card payments (for the stretch goal)

The data is deliberately messy, like real exports. Finding the problems is part of the exercise.
Standard library only. Same seed = same data every time.
"""
import csv, json, random
from datetime import datetime, timedelta
from pathlib import Path

OUT = Path("data/raw")
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(2026)

# ---------------------------------------------------------------- catalogue
CATALOG = [
    ("Living Room", [("3-Seater Sofa", 1450000), ("2-Seater Sofa", 980000), ("Coffee Table", 320000), ("TV Stand", 410000),
                     ("Armchair", 520000), ("Side Table", 150000)]),
    ("Bedroom", [("Queen Bed Frame", 890000), ("King Bed Frame", 1150000), ("Wardrobe 3-Door", 1280000),
                 ("Bedside Table", 180000), ("Dressing Table", 540000)]),
    ("Dining", [("Dining Table 6-Seater", 1350000), ("Dining Chair", 140000), ("Sideboard", 760000), ("Bar Stool", 120000)]),
    ("Office", [("Office Desk", 620000), ("Ergonomic Chair", 480000), ("Bookshelf", 390000), ("Filing Cabinet", 350000)]),
    ("Outdoor", [("Garden Bench", 430000), ("Patio Set 4-Piece", 1650000), ("Sun Lounger", 380000)]),
]
products = []
for cat, items in CATALOG:
    for name, price in items:
        pid = f"MB-{1001 + len(products)}"
        products.append(dict(product_id=pid, name=name, category=cat, list_price_tzs=price,
                             unit_cost_tzs=int(price * rng.uniform(.5, .7) / 1000) * 1000))
with open(OUT / "products.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(products[0]))
    w.writeheader(); w.writerows(products)


def name_variants(name):
    v = {name, name.lower(), name.upper(), name.replace("-", " "), name.replace("-", " ").lower()}
    if "Seater" in name:
        v.add(name.replace("-Seater", " seater")); v.add(name.replace("3-Seater", "three seater"))
    return sorted(v)


# ---------------------------------------------------------------- helpers
DAYS = 30
end = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
start = end - timedelta(days=DAYS)
FIRST = ["Amina", "Juma", "Neema", "Baraka", "Zawadi", "Hassan", "Fatuma", "Emmanuel", "Grace", "Salim", "Rehema", "Daudi",
         "Mwajuma", "Peter", "Asha", "Joseph", "Halima", "Elias", "Upendo", "Rashid"]
LAST = ["Mushi", "Kimaro", "Mwakyusa", "Ally", "Msuya", "Shayo", "Massawe", "Komba", "Bakari", "Mrema", "Lyimo", "Nyerere"]
CITIES = {"Dar es Salaam": ["Dar es Salaam", "dar es salaam", "Dar-es-Salaam", "DSM", "dar", "Dar es salaam "],
          "Arusha": ["Arusha", "arusha", "ARUSHA", "Arusha "], "Mwanza": ["Mwanza", "mwanza", "Mwanza "],
          "Dodoma": ["Dodoma", "dodoma"], "Zanzibar": ["Zanzibar", "Zanzibar City", "zanzibar"]}
counts = {}


def note(k, n=1):
    counts[k] = counts.get(k, 0) + n


def phone():
    n = f"{rng.choice([6, 7])}{rng.randint(10000000, 99999999)}"
    return rng.choice([f"+255{n}", f"0{n}", f"255{n}", f"+255 {n[:3]} {n[3:6]} {n[6:]}", f"0{n[:2]}-{n[2:]}"])


def money(p, style):
    return {"plain": f"{p}", "comma": f"{p:,}", "dec": f"{p}.00", "tsh": f"TSh {p:,}", "tzs": f"TZS {p:,}"}[style]


# ---------------------------------------------------------------- web orders
web, orders_for_pay = [], []
for i in range(1, 761):
    t = start + timedelta(days=rng.randint(0, DAYS - 1), hours=rng.randint(6, 23), minutes=rng.randint(0, 59), seconds=rng.randint(0, 59))
    p = rng.choice(products)
    oid = f"W-{10000 + i}"
    city_key = rng.choices(list(CITIES), [.5, .2, .15, .08, .07])[0]
    status = rng.choices(["completed", "Completed", "COMPLETED", "cancelled", "refunded", "pending"], [50, 15, 5, 8, 4, 8])[0]
    price = p["list_price_tzs"]
    disc = rng.choice([0, 0, 0, 0, int(price * .05), int(price * .1)])
    row = dict(order_id=oid, created_at=t.strftime(rng.choice(["%Y-%m-%dT%H:%M:%S+03:00", "%Y-%m-%d %H:%M"])),
               customer_name=rng.choice([f"{rng.choice(FIRST)} {rng.choice(LAST)}", f" {rng.choice(FIRST)} {rng.choice(LAST).upper()} "]),
               phone=phone(), city=rng.choice(CITIES[city_key]), sku=p["product_id"], qty=rng.choice([1, 1, 1, 2, 3]),
               unit_price=money(price, rng.choice(["plain", "comma", "dec"])), discount=disc, status=status)
    web.append(row)
    orders_for_pay.append((oid, row["qty"] * price - disc, t, status))
# injected mess
for r in rng.sample(web, 14): web.append(dict(r)); note("web: duplicate order rows", 1)
for r in rng.sample(web, 8): r["qty"] = rng.choice(["", "0", "-1", "two"]); note("web: bad quantity")
for r in rng.sample(web, 6): r["sku"] = rng.choice(["", "MB-9999", "mb-1003"]); note("web: missing/unknown/lowercase sku")
for r in rng.sample(web, 5): r["unit_price"] = rng.choice(["", "0", "N/A"]); note("web: missing/zero price")
for r in rng.sample(web, 4): r["created_at"] = (end + timedelta(days=rng.randint(3, 40))).strftime("%Y-%m-%d %H:%M"); note("web: future dates")
for r in rng.sample(web, 4): r["created_at"] = rng.choice(["", "not a date", "31/02/2026"]); note("web: unreadable date")
rng.shuffle(web)
with open(OUT / "web_orders.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(web[0]))
    w.writeheader(); w.writerows(web)

# ---------------------------------------------------------------- showroom sales
shop, receipts = [], []
BRANCH = ["Dar", "DSM Mikocheni", "Arusha", "ARUSHA", "Mwanza", "mwanza"]
for i in range(1, 421):
    d = start + timedelta(days=rng.randint(0, DAYS - 1))
    p = rng.choice(products)
    rno = f"R{20000 + i}"
    price = p["list_price_tzs"]
    row = dict(receipt_no=rno, date=d.strftime(rng.choice(["%d/%m/%Y", "%d/%m/%Y", "%d-%m-%y"])), branch=rng.choice(BRANCH),
               item=rng.choice(name_variants(p["name"])), quantity=rng.choice([1, 1, 1, 2, 4]),
               price_tsh=money(price, rng.choice(["tsh", "tzs", "comma", "plain"])),
               payment_method=rng.choice(["cash", "Cash", "CASH", "M-Pesa", "mpesa", "Tigo Pesa", "Card", "card"]),
               salesperson=rng.choice(FIRST))
    shop.append(row)
    receipts.append((rno, row["quantity"] * price, d))
for r in rng.sample(shop, 9): shop.append(dict(r)); note("showroom: duplicate receipt rows")
for r in rng.sample(shop, 6): r["quantity"] = rng.choice(["", "0", "-2"]); note("showroom: bad quantity")
for r in rng.sample(shop, 5): r["item"] = rng.choice(["Sofa", "table", "chair??", "misc item"]); note("showroom: ambiguous/unknown item name")
for r in rng.sample(shop, 4): r["price_tsh"] = rng.choice(["", "free", "TSh 0"]); note("showroom: missing/zero price")
for r in rng.sample(shop, 3): r["date"] = rng.choice(["", "yesterday", "45/13/2026"]); note("showroom: unreadable date")
rng.shuffle(shop)
with open(OUT / "showroom_sales.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(shop[0]), delimiter=";")
    w.writeheader(); w.writerows(shop)

# ---------------------------------------------------------------- payments (stretch goal)
pays = []
for oid, amt, t, status in orders_for_pay + [(r, a, d) + ("completed",) for r, a, d in receipts]:
    if status in ("cancelled", "pending") and rng.random() < .8:
        continue
    paid_amt = amt if rng.random() > .03 else int(amt * rng.choice([.5, .9]))             # a few short-paid
    pays.append({"payment_ref": f"PAY{rng.randint(10**7, 10**8 - 1)}", "order_ref": oid, "method": rng.choice(["mpesa", "tigopesa", "card", "cash"]),
                 "amount_tzs": paid_amt, "paid_at": (t + timedelta(minutes=rng.randint(1, 600))).isoformat(), "status": "success"})
for r in rng.sample(pays, 6): pays.append(dict(r)); note("payments: duplicate payment rows")
for _ in range(5):
    pays.append({"payment_ref": f"PAY{rng.randint(10**7, 10**8 - 1)}", "order_ref": f"W-{rng.randint(90000, 99999)}", "method": "mpesa",
                 "amount_tzs": rng.randint(100000, 900000), "paid_at": start.isoformat(), "status": "success"}); note("payments: payment for an order that does not exist")
rng.shuffle(pays)
with open(OUT / "payments.jsonl", "w", encoding="utf-8") as f:
    for p in pays: f.write(json.dumps(p) + "\n")

print(f"Created {len(products)} products, {len(web)} web order rows, {len(shop)} showroom rows, {len(pays)} payment rows in {OUT}/")
