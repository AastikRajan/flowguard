"""Data contract: named rules over raw_trips. Violations go to `quarantine`.

Each rule is a SQL predicate that is TRUE when a row BREAKS the rule. NULLs count as
breaking (coalesce), so a missing value is never waved through.
A row can break several rules; quarantine holds one line per (trip_id, rule).
"""

INNER_RULES = {
    "pickup_before_dropoff": "tpep_pickup_datetime < tpep_dropoff_datetime",
    "duration_1min_to_6h": "date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) between 60 and 21600",
    "fare_non_negative": "fare_amount >= 0",
    "passenger_count_0_to_6": "passenger_count between 0 and 6",
    "pickup_zone_exists": "PULocationID in (select LocationID from raw_zones)",
    "dropoff_zone_exists": "DOLocationID in (select LocationID from raw_zones)",
    "pickup_in_jan_2024": "tpep_pickup_datetime >= timestamp '2024-01-01' and tpep_pickup_datetime < timestamp '2024-02-01'",
    "dropoff_in_jan_2024": "tpep_dropoff_datetime >= timestamp '2024-01-01' and tpep_dropoff_datetime < timestamp '2024-02-01'",
}

RULES = {name: f"not coalesce({pred}, false)" for name, pred in INNER_RULES.items()}


def apply_contracts(con):
    """Rebuild `quarantine` from raw_trips. Returns {rule: rows_broken}."""
    parts = [
        f"select trip_id, '{name}' as rule, ({INNER_RULES[name]}) is null as missing from raw_trips where {pred}"
        for name, pred in RULES.items()
    ]
    con.execute("create or replace table quarantine as " + " union all ".join(parts))
    counts_rows = con.execute("select rule, count(*) as total, count_if(missing) as missing, count_if(not missing) as out_of_range from quarantine group by rule").fetchall()
    counts = {r[0]: {"total": r[1], "missing": r[2], "out_of_range": r[3]} for r in counts_rows}
    return {name: counts.get(name, {"total": 0, "missing": 0, "out_of_range": 0}) for name in RULES}
