"""Run the whole pipeline: ingest -> contracts -> SQL models -> anomalies -> report.

    python -m flowguard.pipeline               # the 600,000-trip sample, after scripts/make_data.py
    python -m flowguard.pipeline --synthetic   # the small invented data in tests/data, no download
"""
import sys
from pathlib import Path

import duckdb

from . import ingest as ing
from .anomalies import find_anomalies
from .contracts import apply_contracts

SQL_DIR = ing.ROOT / "sql"
MARTS = ["mart_hourly_demand", "mart_zone_daily_revenue"]


def run_models(con, sql_dir=SQL_DIR):
    for f in sorted(Path(sql_dir).glob("*.sql")):
        con.execute(f.read_text())


def run(db=ing.DB, trips=ing.TRIPS, zones=ing.ZONES, report_path=None):
    con = duckdb.connect(str(db))
    rows_in = ing.ingest(con, trips, zones)
    per_rule = apply_contracts(con)
    run_models(con)
    anomalies = find_anomalies(con)
    q_rows = con.execute("select count(distinct trip_id) from quarantine").fetchone()[0]
    result = {
        "rows_in": rows_in,
        "quarantined_rows": q_rows,
        "per_rule": per_rule,
        "fact_rows": con.execute("select count(*) from fact_trips").fetchone()[0],
        "marts": {m: con.execute(f"select count(*) from {m}").fetchone()[0] for m in MARTS},
        "anomalies": anomalies,
    }
    if report_path:
        from .report import write_report
        write_report(result, report_path)
    return con, result


if __name__ == "__main__":
    if "--synthetic" in sys.argv:
        trips, zones = ing.SYNTHETIC
        con, r = run(db=":memory:", trips=trips, zones=zones, report_path=ing.ROOT / "reports" / "quality_synthetic.md")
    elif ing.TRIPS.exists() and ing.ZONES.exists():
        con, r = run(report_path=ing.ROOT / "reports" / "quality.md")
    else:
        sys.exit("No taxi data yet: run `python scripts/make_data.py` first, or use --synthetic.")
    print(f"in={r['rows_in']} quarantined={r['quarantined_rows']} fact={r['fact_rows']} marts={r['marts']}")
