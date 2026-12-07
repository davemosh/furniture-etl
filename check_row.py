from extract import extract_products, extract_showroom
from clean_showroom import clean_showroom

clean, rejects = clean_showroom(extract_showroom(), extract_products())
print(rejects[rejects["key"] == "R20096"][["line", "reason", "raw"]].to_string())