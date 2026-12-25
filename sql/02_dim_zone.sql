create or replace table dim_zone as
select LocationID as zone_id, Borough as borough, Zone as zone, service_zone
from raw_zones;
