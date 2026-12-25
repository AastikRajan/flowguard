"""Make the small synthetic taxi data in tests/data/ that the tests and the trial run use.

    python scripts/make_synthetic.py

Every trip and zone is invented (fixed seed); nothing is taken from the real records. About 1 trip in 12 is
broken on purpose, so that each contract rule has something to catch.
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent.parent / "tests" / "data"
N_TRIPS, N_ZONES = 8000, 8


def main():
    rng = np.random.default_rng(0)
    OUT.mkdir(exist_ok=True)
    boroughs = ["North", "South"]
    pd.DataFrame({
        "LocationID": range(1, N_ZONES + 1),
        "Borough": [boroughs[i % 2] for i in range(N_ZONES)],
        "Zone": [f"Synthetic zone {i}" for i in range(1, N_ZONES + 1)],
        "service_zone": "Synthetic",
    }).to_csv(OUT / "zones_synthetic.csv", index=False, lineterminator="\n")

    # Two days of trips, so that the zones have enough hours to be scored for anomalies
    pickup = pd.Timestamp("2024-01-10") + pd.to_timedelta(rng.integers(0, 48 * 3600, N_TRIPS), unit="s")
    minutes = rng.uniform(4, 40, N_TRIPS).round(1)
    distance = (minutes * rng.uniform(0.15, 0.35, N_TRIPS)).round(2)
    df = pd.DataFrame({
        "tpep_pickup_datetime": pickup,
        "tpep_dropoff_datetime": pickup + pd.to_timedelta((minutes * 60).round(), unit="s"),
        "passenger_count": rng.integers(1, 5, N_TRIPS).astype(float),
        "trip_distance": distance,
        "PULocationID": rng.integers(1, N_ZONES + 1, N_TRIPS),
        "DOLocationID": rng.integers(1, N_ZONES + 1, N_TRIPS),
        "payment_type": rng.integers(1, 3, N_TRIPS),
        "fare_amount": (3 + 3 * distance + 0.5 * minutes).round(2),
    })
    # One unusual zone-hour: fares five times the normal level
    odd = (df.PULocationID == 3) & (df.tpep_pickup_datetime.dt.floor("h") == pd.Timestamp("2024-01-11 03:00"))
    df.loc[odd, "fare_amount"] *= 5

    broken = np.array_split(rng.choice(N_TRIPS, 640, replace=False), 8)
    df.loc[broken[0], "tpep_dropoff_datetime"] = df.tpep_pickup_datetime - pd.Timedelta(minutes=5)
    df.loc[broken[1], "tpep_dropoff_datetime"] = df.tpep_pickup_datetime + pd.Timedelta(hours=7)
    df.loc[broken[2], "fare_amount"] *= -1
    df.loc[broken[3], "passenger_count"] = np.nan
    df.loc[broken[4], "PULocationID"] = 99
    df.loc[broken[5], "DOLocationID"] = 99
    df.loc[broken[6], ["tpep_pickup_datetime", "tpep_dropoff_datetime"]] -= pd.Timedelta(days=30)
    df.loc[broken[7], "passenger_count"] = 9.0

    df["tip_amount"] = (df.fare_amount.clip(lower=0) * 0.15).round(2)
    df["total_amount"] = (df.fare_amount + df.tip_amount).round(2)
    df.to_parquet(OUT / "trips_synthetic.parquet", index=False)
    print(f"{N_TRIPS} synthetic trips, {len(np.concatenate(broken))} broken on purpose")


if __name__ == "__main__":
    main()
