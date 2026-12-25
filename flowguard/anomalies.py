"""Flag zone-hours whose fare per mile is far from that zone's usual level."""
import pandas as pd

MIN_TRIPS = 5        # zone-hours with fewer trips are too noisy to judge
MIN_HOURS = 24       # zones need this many zone-hours to have a "usual level"
THRESHOLD = 3.0      # robust z-score cutoff
MAD_SCALE = 1.4826   # makes MAD comparable to a standard deviation


def find_anomalies(con) -> pd.DataFrame:
    df = con.execute(
        """select f.pu_zone_id as zone_id, z.zone, f.pickup_hour,
                  count(*) as trips, sum(f.fare_amount) / sum(f.trip_distance) as fare_per_mile
           from fact_trips f join dim_zone z on z.zone_id = f.pu_zone_id
           where f.trip_distance > 0
           group by 1, 2, 3
           having count(*) >= ?""",
        [MIN_TRIPS],
    ).df()
    g = df.groupby("zone_id")["fare_per_mile"]
    df["zone_median"] = g.transform("median")
    df["zone_mad"] = (df["fare_per_mile"] - df["zone_median"]).abs().groupby(df["zone_id"]).transform("median")
    df["n_hours"] = g.transform("size")
    df = df[(df.n_hours >= MIN_HOURS) & (df.zone_mad > 0)].copy()
    df["robust_z"] = (df.fare_per_mile - df.zone_median) / (MAD_SCALE * df.zone_mad)
    out = df[df.robust_z.abs() > THRESHOLD].copy()
    out["abs_z"] = out.robust_z.abs()
    return out.sort_values("abs_z", ascending=False).drop(columns="abs_z").reset_index(drop=True)
