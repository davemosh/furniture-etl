import sys
import time
from datetime import datetime

from checks import create_log_tables, overall_status, run_checks, write_log
from load import load
from schema import connect, create_schema
from transform import run_transform


def main():
    started = datetime.now()
    t0 = time.perf_counter()

    tables, summary = run_transform()                 # extract + clean
    db = connect()
    create_schema(db)
    create_log_tables(db)
    load(db, tables)                                  # load
    checks = run_checks(db, tables, summary)          # verify
    status = overall_status(checks)
    seconds = time.perf_counter() - t0
    write_log(db, started, seconds, summary, tables, checks, status)

    print("Quality checks:")
    for name, passed, critical, detail in checks:
        mark = "PASS" if passed else ("FAIL" if critical else "WARN")
        print(f"  [{mark}] {name}: {detail}")

    rows = sum(row[1] for row in summary)
    print(f"\nStatus: {status.upper()}")
    print(f"Result: {rows:,} rows processed in {seconds:.1f} seconds ({seconds / 60:.2f} minutes).")
    db.close()
    return 1 if status == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())