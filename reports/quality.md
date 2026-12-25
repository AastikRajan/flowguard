# FlowGuard quality report

- Rows in: 600,000
- Rows quarantined (distinct): 42,112 (7.02%)
- Rows in fact_trips: 557,888

## Rows breaking each rule

A row can break more than one rule, so these can sum to more than the distinct total.

| Rule | Rows breaking it | Missing | Out of range |
|---|---:|---:|---:|
| pickup_before_dropoff | 173 | 0 | 173 |
| duration_1min_to_6h | 7,439 | 0 | 7,439 |
| fare_non_negative | 7,715 | 0 | 7,715 |
| passenger_count_0_to_6 | 28,523 | 28,518 | 5 |
| pickup_zone_exists | 0 | 0 | 0 |
| dropoff_zone_exists | 0 | 0 | 0 |
| pickup_in_jan_2024 | 3 | 0 | 3 |
| dropoff_in_jan_2024 | 112 | 0 | 112 |

## Mart row counts

| Mart | Rows |
|---|---:|
| mart_hourly_demand | 3,258 |
| mart_zone_daily_revenue | 5,055 |

## Top 10 fare-per-mile anomalies (of 310 flagged zone-hours)

| Zone | Hour | Trips | Fare/mile | Zone median | Robust z |
|---|---|---:|---:|---:|---:|
| Upper West Side North | 2024-01-10 23:00 | 6 | 17.65 | 6.46 | 15.4 |
| SoHo | 2024-01-17 18:00 | 9 | 20.76 | 6.75 | 12.7 |
| East Harlem South | 2024-01-26 19:00 | 6 | 18.25 | 6.30 | 11.5 |
| Clinton East | 2024-01-16 11:00 | 17 | 16.11 | 6.23 | 10.0 |
| Midtown Center | 2024-01-05 06:00 | 5 | 15.50 | 6.57 | 9.6 |
| Lower East Side | 2024-01-20 15:00 | 7 | 14.39 | 6.04 | 9.3 |
| TriBeCa/Civic Center | 2024-01-02 16:00 | 7 | 12.36 | 5.91 | 9.0 |
| Midtown North | 2024-01-16 10:00 | 18 | 13.78 | 6.53 | 8.5 |
| Midtown North | 2024-01-16 09:00 | 12 | 13.67 | 6.53 | 8.3 |
| JFK Airport | 2024-01-11 03:00 | 5 | 4.90 | 3.91 | 8.3 |
