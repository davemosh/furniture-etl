import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

pay = pd.read_json("data/raw/payments.jsonl", lines=True)
web = pd.read_csv("data/raw/web_orders.csv")
shop = pd.read_csv("data/raw/showroom_sales.csv", sep=";")

print(pay.head(5))
print()
print(pay.info())
print()
print(pay["method"].value_counts())
print("\nDuplicate payment_ref:", pay["payment_ref"].duplicated().sum())
print("Payments per order_ref, most:")
print(pay["order_ref"].value_counts().head(5))

known = set(web["order_id"]) | set(shop["receipt_no"])
orphans = pay[~pay["order_ref"].isin(known)]
print("\nPayments whose order_ref is in neither sales file:", len(orphans))
print(orphans[["payment_ref", "order_ref", "amount_tzs"]])

print("\nStatus values:")
print(pay["status"].value_counts())

print("\nAll rows with a repeated payment_ref:")
print(pay[pay["payment_ref"].duplicated(keep=False)].sort_values("payment_ref"))








