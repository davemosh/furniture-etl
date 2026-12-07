# Mbao Furniture: ETL pipeline

A practice ETL project. It takes three messy sales exports (an online shop, three showroom branches, and
mobile-money payments), cleans them, loads one reporting database, and checks its own work.

**Result:** [2,275] rows from 3 sources cleaned, loaded and verified in [0.6] seconds.

## Run it

```
pip install -r requirements.txt
python make_dummy_data.py     # creates the raw files in data/raw
python pipeline.py            # extract, clean, load, check
python queries.py             # answers the business questions
python -m unittest -v         # run the tests
```

## What it does

| Step | File | What happens |
|---|---|---|
| Extract | `extract.py` | Reads the 4 raw files exactly as they are |
| Clean | `clean_web.py`, `clean_showroom.py`, `clean_payments.py` | Standardises dates, prices, cities, phones, item names; removes duplicates; rejects bad rows with a reason |
| Load | `load.py` | Loads a star schema into SQLite (one transaction, safe to re-run) |
| Check | `checks.py` | Reconciles every row, checks links and totals, logs each run |

## Results on the sample data

- 2,275 rows read, 70 rejected (29 duplicates, 41 real errors, about 3.4% of sales rows)
- 46 payments held back: 41 belong to rejected orders, 5 belong to orders that do not exist
- Completed revenue: 1,036,727,000 TZS, the same number from three independent cuts (city, category, total)
- 34 completed orders were paid less than their total

## Design decisions

See `PROBLEMS.md` (what was wrong in the data), `CLEANING_RULES.md` (what we do about it) and `DESIGN.md`
(the database design). Nothing is guessed: unclear rows are rejected with a reason and saved, never deleted.

## Known limits

- Full refresh on each run; a larger system would load one day at a time.
- Checks run after loading; a larger system would load into a staging copy first.