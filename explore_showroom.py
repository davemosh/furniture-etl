import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

shop = pd.read_csv("data/raw/showroom_sales.csv", sep=";")
products = pd.read_csv("data/raw/products.csv")

print(shop.head(10))
print()
print(shop.info())
print()
print(shop["branch"].value_counts())
print()
print(shop["payment_method"].value_counts())
print()
print(shop["quantity"].value_counts())
print("\nDuplicate receipt numbers:", shop["receipt_no"].duplicated().sum())

print("\nSample of dates:")
print(shop["date"].sample(12, random_state=1))
print("\nSample of prices:")
print(shop["price_tsh"].sample(12, random_state=2))

print("\nDifferent item spellings:", shop["item"].nunique())
print("After lower-casing:", shop["item"].str.lower().nunique())
print("Products in the catalogue:", len(products))

cat = products["name"].str.lower().str.replace("-", " ", regex=False)
items = shop["item"].str.lower().str.replace("-", " ", regex=False).str.strip()
print("\nItems that still do not match the catalogue:")
print(items[~items.isin(cat)].value_counts())

parts = shop["date"].str.extract(r"^(\d{1,2})[/-](\d{1,2})")
first = pd.to_numeric(parts[0])
second = pd.to_numeric(parts[1])
print("\nFirst number above 12:", (first > 12).sum())
print("Second number above 12:", (second > 12).sum())
print("\nDates that do not fit dd/mm or dd-mm:")
print(shop.loc[parts[0].isna(), ["receipt_no", "date"]])