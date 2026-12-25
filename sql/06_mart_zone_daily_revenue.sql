-- Revenue per pickup zone per day.
create or replace table mart_zone_daily_revenue as
select f.pu_zone_id as zone_id, z.zone, f.date_id,
       count(*) as trips, sum(f.total_amount) as revenue, sum(f.fare_amount) as fare_revenue
from fact_trips f
join dim_zone z on z.zone_id = f.pu_zone_id
group by 1, 2, 3;
