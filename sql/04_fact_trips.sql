create or replace table fact_trips as
select
    trip_id,
    cast(pickup_ts as date) as date_id,
    date_trunc('hour', pickup_ts) as pickup_hour,
    hour(pickup_ts) as hour_of_day,
    pu_zone_id,
    do_zone_id,
    passenger_count,
    trip_distance,
    duration_min,
    fare_amount,
    tip_amount,
    total_amount
from stg_trips;
