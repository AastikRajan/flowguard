-- Trips that passed the contract, with derived duration.
create or replace table stg_trips as
select
    t.trip_id,
    t.tpep_pickup_datetime  as pickup_ts,
    t.tpep_dropoff_datetime as dropoff_ts,
    date_diff('second', t.tpep_pickup_datetime, t.tpep_dropoff_datetime) / 60.0 as duration_min,
    cast(t.passenger_count as integer) as passenger_count,
    t.trip_distance,
    t.PULocationID as pu_zone_id,
    t.DOLocationID as do_zone_id,
    t.payment_type,
    t.fare_amount,
    t.tip_amount,
    t.total_amount
from raw_trips t
where t.trip_id not in (select trip_id from quarantine);
