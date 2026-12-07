import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

web = pd.read_csv("data/raw/web_orders.csv")

print(web.head(10))
print()
print(web["status"].value_counts())
print()
print(web["city"].value_counts())




print("\nDuplicate order_ids:", web["order_id"].duplicated().sum())

print("\nqty values:")
print(web["qty"].value_counts())

price = pd.to_numeric(web["unit_price"].str.replace(",", ""), errors="coerce")
print("\nPrices that are still not numbers after removing commas:")
print(web.loc[price.isna(), ["order_id", "unit_price"]])

print("\nPrices of zero or below:", (price <= 0).sum())

dates = pd.to_datetime(web["created_at"], errors="coerce", format="mixed", utc=True)
print("\nDates pandas could not read:")
print(web.loc[dates.isna(), ["order_id", "created_at"]])
print("\nLatest date in file:", dates.max())