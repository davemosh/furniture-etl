import pandas as pd

rejects = pd.read_csv("data/clean/rejects.csv")
print(rejects.groupby(["source", "reason"]).size())
print("\nTotal rejected:", len(rejects))