REJECT_LIMIT = 0.10    # warn if more than 10% of a source's rows are real errors
VOLUME_LIMIT = 0.50      # warn if today's row count differs from the last run by more than 50%

LOG_SQL = """
CREATE TABLE IF NOT EXISTS etl_runs (
    run_id         INTEGER PRIMARY KEY,
    started_at     TEXT,
    seconds        REAL,
    rows_read      INTEGER,
    rows_loaded    INTEGER,
    rows_rejected  INTEGER,
    status         TEXT
);

CREATE TABLE IF NOT EXISTS dq_checks (
    run_id    INTEGER,
    name      TEXT,
    passed    INTEGER,
    critical  INTEGER,
    detail    TEXT
);
"""


def create_log_tables(db):
    db.executescript(LOG_SQL)


def run_checks(db, tables, summary):
    """Return a list of (name, passed, critical, detail). Critical failures mean the data cannot be trusted."""
    checks = []

    for source, read, clean, rejected, unmatched in summary:
        checks.append((f"{source}: every row accounted for", read == clean + rejected + unmatched, True,
                       f"{read} read = {clean} clean + {rejected} rejected + {unmatched} unmatched"))

    broken_links = db.execute("PRAGMA foreign_key_check").fetchall()
    checks.append(("No broken links between tables", len(broken_links) == 0, True,
                   f"{len(broken_links)} broken links"))

    bad_amounts = db.execute("SELECT COUNT(*) FROM fact_sales WHERE line_total <= 0 OR qty < 1").fetchone()[0]
    checks.append(("No zero or negative sales", bad_amounts == 0, True, f"{bad_amounts} bad rows"))

    sales = tables["sales"]
    expected = sales.loc[sales["status"] == "completed", "line_total"].sum()
    actual = db.execute("SELECT SUM(line_total) FROM fact_sales WHERE status = 'completed'").fetchone()[0]
    checks.append(("Database revenue matches cleaned data", abs(expected - actual) < 1, True,
                   f"{expected:,.0f} vs {actual:,.0f} TZS"))

    rejects = tables["rejects"]
    for source, read, *_ in summary:
        errors = ((rejects["source"] == source) & (rejects["reason"] != "duplicate")).sum()
        rate = errors / read
        checks.append((f"{source}: error rate under {REJECT_LIMIT:.0%}", rate <= REJECT_LIMIT, False,
                       f"{errors} of {read} rows ({rate:.1%})"))

    previous = db.execute("SELECT rows_read FROM etl_runs ORDER BY run_id DESC LIMIT 1").fetchone()
    if previous:
        now = sum(row[1] for row in summary)
        change = now / previous[0] - 1
        checks.append(("Row count similar to last run", abs(change) <= VOLUME_LIMIT, False,
                       f"{now} rows now, {previous[0]} last time ({change:+.0%})"))

    return checks


def overall_status(checks):
    if any(not passed and critical for _, passed, critical, _ in checks):
        return "failed"
    if any(not passed for _, passed, _, _ in checks):
        return "warning"
    return "success"


def write_log(db, started, seconds, summary, tables, checks, status):
    with db:
        cursor = db.execute(
            "INSERT INTO etl_runs (started_at, seconds, rows_read, rows_loaded, rows_rejected, status) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (started.strftime("%Y-%m-%d %H:%M:%S"), round(seconds, 2), sum(row[1] for row in summary),
             db.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
             + db.execute("SELECT COUNT(*) FROM fact_payments").fetchone()[0],
             len(tables["rejects"]), status))
        run_id = cursor.lastrowid
        db.executemany("INSERT INTO dq_checks VALUES (?, ?, ?, ?, ?)",
                       [(run_id, name, int(passed), int(critical), detail)
                        for name, passed, critical, detail in checks])
    return run_id