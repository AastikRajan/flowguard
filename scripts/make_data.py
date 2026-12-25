"""Download the taxi data and draw the 600,000-trip sample that the results in the README come from.

    python scripts/make_data.py

Fetches the January 2024 yellow-taxi month (about 50 MB) and the zone lookup from the NYC Taxi & Limousine
Commission into data/ (not committed), then draws the sample with a fixed seed, in pickup order.
"""
import sys
import urllib.request
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from flowguard.ingest import TRIPS, ZONES  # noqa: E402

BASE = "https://d37ci6vzurychx.cloudfront.net"
MONTH = TRIPS.parent / "yellow_tripdata_2024-01.parquet"


def main():
    TRIPS.parent.mkdir(exist_ok=True)
    for url, path in ((f"{BASE}/trip-data/{MONTH.name}", MONTH), (f"{BASE}/misc/{ZONES.name}", ZONES)):
        if not path.exists():
            urllib.request.urlretrieve(url, path)
    full = pd.read_parquet(MONTH)
    sample = full.sample(600_000, random_state=7).sort_values("tpep_pickup_datetime").reset_index(drop=True)
    sample.to_parquet(TRIPS, index=False)
    print(f"full month: {len(full):,} trips; sample: {len(sample):,}, "
          f"pickups {sample.tpep_pickup_datetime.min()} to {sample.tpep_pickup_datetime.max()}")


if __name__ == "__main__":
    main()
