import datetime as dt

import duckdb
import pytest

from flowguard import contracts, ingest, pipeline
from flowguard import anomalies as anom

D = dt.datetime


def good(**kw):
    row = dict(tpep_pickup_datetime=D(2024, 1, 5, 10, 0), tpep_dropoff_datetime=D(2024, 1, 5, 10, 20),
               passenger_count=1.0, PULocationID=1, DOLocationID=2, fare_amount=10.0, trip_distance=2.0)
    row.update(kw)
    return row


def make_con(rows):
    con = duckdb.connect()
    con.execute("create table raw_zones as select * from (values (1,'A','a','x'),(2,'B','b','y')) t(LocationID,Borough,Zone,service_zone)")
    con.execute("""create table raw_trips(trip_id int, tpep_pickup_datetime timestamp, tpep_dropoff_datetime timestamp,
        passenger_count double, PULocationID int, DOLocationID int, fare_amount double, trip_distance double)""")
    for i, r in enumerate(rows, 1):
        con.execute("insert into raw_trips values (?,?,?,?,?,?,?,?)", [i, *r.values()])
    return con


CASES = {
    "pickup_before_dropoff": good(tpep_dropoff_datetime=D(2024, 1, 5, 9, 0)),
    "duration_1min_to_6h": good(tpep_dropoff_datetime=D(2024, 1, 5, 10, 0, 30)),
    "fare_non_negative": good(fare_amount=-1.0),
    "passenger_count_0_to_6": good(passenger_count=7.0),
    "pickup_zone_exists": good(PULocationID=999),
    "dropoff_zone_exists": good(DOLocationID=999),
    "pickup_in_jan_2024": good(tpep_pickup_datetime=D(2023, 12, 31, 23, 0), tpep_dropoff_datetime=D(2023, 12, 31, 23, 30)),
    "dropoff_in_jan_2024": good(tpep_pickup_datetime=D(2024, 1, 31, 23, 50), tpep_dropoff_datetime=D(2024, 2, 1, 0, 10)),
}


def test_every_rule_has_a_case():
    assert set(CASES) == set(contracts.RULES)


@pytest.mark.parametrize("rule", list(CASES))
def test_rule_catches_bad_row_only(rule):
    con = make_con([good(), CASES[rule]])
    counts = contracts.apply_contracts(con)
    assert counts[rule]["total"] == 1
    flagged = con.execute("select trip_id from quarantine where rule=?", [rule]).fetchall()
    assert flagged == [(2,)]
    assert con.execute("select count(*) from quarantine where trip_id=1").fetchone()[0] == 0


def test_null_passenger_count_is_quarantined():
    con = make_con([good(passenger_count=None)])
    assert contracts.apply_contracts(con)["passenger_count_0_to_6"]["total"] == 1


@pytest.fixture(scope="module")
def sample_db(tmp_path_factory):
    db = tmp_path_factory.mktemp("wh") / "t.duckdb"
    con, r = pipeline.run(db, *ingest.SYNTHETIC)
    return db, con, r


def test_marts_reconcile_with_fact(sample_db):
    _, con, r = sample_db
    fact = con.execute("select count(*), sum(total_amount) from fact_trips").fetchone()
    assert con.execute("select sum(trips) from mart_hourly_demand").fetchone()[0] == fact[0]
    m = con.execute("select sum(trips), sum(revenue) from mart_zone_daily_revenue").fetchone()
    assert m[0] == fact[0]
    assert m[1] == pytest.approx(fact[1])


def test_synthetic_run_finds_what_was_planted(sample_db):
    _, _, r = sample_db
    assert r["rows_in"] == 8000
    assert r["quarantined_rows"] == 640
    assert all(r["per_rule"][rule]["total"] >= 80 for rule in contracts.RULES if rule != "dropoff_in_jan_2024")
    top = r["anomalies"].iloc[0]
    assert (top.zone, str(top.pickup_hour)) == ("Synthetic zone 3", "2024-01-11 03:00:00")


def test_no_row_lost(sample_db):
    _, _, r = sample_db
    fact_rows = r["fact_rows"]
    distinct_quarantined_trip_ids = r["quarantined_rows"]
    input_rows = r["rows_in"]
    assert fact_rows + distinct_quarantined_trip_ids == input_rows


def test_idempotent(sample_db):
    db, con, r1 = sample_db
    con.close()
    con2, r2 = pipeline.run(db, *ingest.SYNTHETIC)
    for k in ("rows_in", "quarantined_rows", "per_rule", "fact_rows", "marts"):
        assert r1[k] == r2[k]
    assert len(r1["anomalies"]) == len(r2["anomalies"])


def test_anomaly_flagged():
    con = duckdb.connect()
    con.execute("create table dim_zone(zone_id int, zone varchar)")
    con.execute("insert into dim_zone values (1, 'A')")
    con.execute("create table fact_trips(pu_zone_id int, pickup_hour timestamp, trip_distance double, fare_amount double)")

    # Insert 24 hours of normal data: 5 trips each hour, fare=1.0, distance=1.0 (fare_per_mile = 1.0)
    # We need zone_mad > 0, so we should make some vary slightly
    for h in range(24):
        fare = 1.0 if h % 2 == 0 else 1.1
        for _ in range(5):
            con.execute(f"insert into fact_trips values (1, timestamp '2024-01-01 00:00:00' + interval {h} hour, 1.0, {fare})")

    # Insert 1 hour of outlier data: 5 trips, fare=10.0, distance=1.0 (fare_per_mile = 10.0)
    for _ in range(5):
        con.execute(f"insert into fact_trips values (1, timestamp '2024-01-02 00:00:00', 1.0, 10.0)")

    df = anom.find_anomalies(con)
    assert len(df) == 1
    assert df.iloc[0].fare_per_mile == 10.0


def test_anomaly_min_trips():
    con = duckdb.connect()
    con.execute("create table dim_zone(zone_id int, zone varchar)")
    con.execute("insert into dim_zone values (1, 'A')")
    con.execute("create table fact_trips(pu_zone_id int, pickup_hour timestamp, trip_distance double, fare_amount double)")

    # Fares vary (1.0 / 1.1) so the zone's MAD is above zero and the zone is scored
    for h in range(24):
        fare = 1.0 if h % 2 == 0 else 1.1
        for _ in range(5):
            con.execute(f"insert into fact_trips values (1, timestamp '2024-01-01 00:00:00' + interval {h} hour, 1.0, {fare})")

    # Outlier hour only has 4 trips: below MIN_TRIPS, so it is never scored
    for _ in range(4):
        con.execute(f"insert into fact_trips values (1, timestamp '2024-01-02 00:00:00', 1.0, 100.0)")

    df = anom.find_anomalies(con)
    assert len(df) == 0


def test_anomaly_zero_mad():
    con = duckdb.connect()
    con.execute("create table dim_zone(zone_id int, zone varchar)")
    con.execute("insert into dim_zone values (1, 'A')")
    con.execute("create table fact_trips(pu_zone_id int, pickup_hour timestamp, trip_distance double, fare_amount double)")

    for h in range(25):
        for _ in range(5):
            con.execute(f"insert into fact_trips values (1, timestamp '2024-01-01 00:00:00' + interval {h} hour, 1.0, 2.0)")

    df = anom.find_anomalies(con)
    assert len(df) == 0
