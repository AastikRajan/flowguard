-- Hourly demand per pickup borough.
create or replace table mart_hourly_demand as
select z.borough, f.pickup_hour, count(*) as trips
from fact_trips f
join dim_zone z on z.zone_id = f.pu_zone_id
group by 1, 2;
