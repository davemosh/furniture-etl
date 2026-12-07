from pathlib import Path
import pandas as pd

RAW = Path("data/raw")


def extract_products():
    return pd.read_csv(RAW / "products.csv")


def extract_web():
    return pd.read_csv(RAW / "web_orders.csv", dtype=str, keep_default_na=False)


def extract_showroom():
    return pd.read_csv(RAW / "showroom_sales.csv", sep=";", dtype=str, keep_default_na=False)


def extract_payments():
        return pd.read_json(RAW / "payments.jsonl", lines=True, dtype=False)


if __name__ == "__main__":
    for name, func in [("products", extract_products), ("web", extract_web),
                       ("showroom", extract_showroom), ("payments", extract_payments)]:
        df = func()
        print(f"{name:10} {len(df):>5} rows, {len(df.columns)} columns")