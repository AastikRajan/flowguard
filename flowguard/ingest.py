"""Load the raw trip sample and zone lookup into DuckDB."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
TRIPS = ROOT / "data" / "yellow_tripdata_2024-01_sample.parquet"
ZONES = ROOT / "data" / "taxi_zone_lookup.csv"
SYNTHETIC = (ROOT / "tests" / "data" / "trips_synthetic.parquet", ROOT / "tests" / "data" / "zones_synthetic.csv")
DB = ROOT / "warehouse.duckdb"


def ingest(con, trips=TRIPS, zones=ZONES):
    """Create raw_trips (with a stable trip_id) and raw_zones. Safe to re-run."""
    con.execute(
        f"""create or replace table raw_trips as
            select row_number() over () as trip_id, *
            from read_parquet('{trips}')"""
    )
    con.execute(
        f"create or replace table raw_zones as select * from read_csv_auto('{zones}')"
    )
    return con.execute("select count(*) from raw_trips").fetchone()[0]


if __name__ == "__main__":
    c = duckdb.connect(str(DB))
    print(f"ingested {ingest(c)} trips")
