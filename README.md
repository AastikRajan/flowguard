# FlowGuard

A batch pipeline that loads NYC yellow-taxi trips into DuckDB, checks them against a data contract, quarantines bad rows with the rule they broke, builds a small star schema and two marts, and flags unusual fare-per-mile zone-hours.

Data: 600,000 trips drawn at random (fixed seed) from the 2,964,624 yellow-taxi trips of January 2024, plus the zone lookup. Source: NYC Taxi & Limousine Commission, [TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). The records belong to the City of New York and are not in this repo; `make data` downloads them and draws the same sample. The pickup times in it run from 2002-12-31 to 2024-01-31, so some are plainly wrong. The tests use a small synthetic data set in `tests/data/`, invented by `scripts/make_synthetic.py`.

## Why data contracts matter
Dashboards trust their inputs. One negative fare, a dropoff before its pickup, or a trip dated in December skews totals and averages unnoticed. A contract makes the rules explicit and named, and quarantining (instead of dropping) keeps every row accounted for: `fact rows + distinct quarantined trip_ids = input rows`, which a test enforces.

## Architecture
```
parquet + csv --> raw_trips, raw_zones --> contracts (8 named rules)
                                              |-- broken rows --> quarantine (trip_id, rule)
                                              v
                    stg_trips --> fact_trips (+ dim_zone, dim_date)
                                     |--> mart_hourly_demand (borough x hour)
                                     |--> mart_zone_daily_revenue (zone x day)
                                     '--> anomalies (median/MAD) --> reports/quality.md
```

## Run
```
make install     # pip install -r requirements.txt
make synthetic   # try the pipeline on the synthetic data, no download
make test        # python -m pytest -q
make data        # python scripts/make_data.py: downloads about 50 MB
make run         # python -m flowguard.pipeline -> warehouse.duckdb + reports/quality.md
```
SQL models live in `sql/` and run in filename order via a small runner in `flowguard/pipeline.py`. Tests run on GitHub Actions on every push.

## Results
From the 600,000 real trips (`make data run`); the full report is `reports/quality.md`.

- Rows in: 600,000
- Quarantined (distinct rows): 42,112 (7.02%)
- Of these, 14,208 break a time, duration or fare rule; 27,903 are only missing a passenger count
- Rows in `fact_trips`: 557,888
- Marts: `mart_hourly_demand` 3,258 rows, `mart_zone_daily_revenue` 5,055 rows

| Rule | Rows breaking it |
|---|---:|
| pickup_before_dropoff | 173 |
| duration_1min_to_6h | 7,439 |
| fare_non_negative | 7,715 |
| passenger_count_0_to_6 | 28,523 |
| pickup_zone_exists | 0 |
| dropoff_zone_exists | 0 |
| pickup_in_jan_2024 | 3 |
| dropoff_in_jan_2024 | 112 |

![rule failures](reports/rule_failures.png)

A row can break several rules, so the counts overlap. 310 zone-hours were flagged as fare-per-mile anomalies; the top 10 are in `reports/quality.md`.

## Choices
- Rules are plain SQL predicates, no pandera. A NULL value fails its rule. This matters most for `passenger_count`: 28,518 of the 28,523 failures are missing values, not out-of-range ones. Treating them as a separate "unknown" bucket rather than quarantining them is a reasonable alternative.
- Anomalies use fare per mile (sum of fares / sum of distance) per pickup zone-hour, requiring at least 5 trips per zone-hour and 24 zone-hours per zone, with robust z = (x - median) / (1.4826 * MAD) and a cutoff of 3.
- Rows are dropped from the models only via quarantine; the raw tables are kept untouched.

## Limits and next steps
- One month of one sample; the "usual level" per zone is thin for quiet zones.
- Anomalies ignore time-of-day patterns (airport and night rates differ) and low-trip-count noise still shows in the top list.
- Next: contract thresholds in config, a severity level per rule, multiple months, incremental loads.

## Licence
The code is under the MIT licence. The taxi data keep the City of New York's own terms.

Built with AI coding agents (Claude Code, Jules) under my direction.
