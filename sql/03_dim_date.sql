create or replace table dim_date as
select
    cast(d as date) as date_id,
    dayname(d) as day_name,
    isodow(d) as iso_dow,
    isodow(d) >= 6 as is_weekend
from generate_series(timestamp '2024-01-01', timestamp '2024-01-31', interval 1 day) as g(d);
