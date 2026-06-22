with base as (
  select * from {{ ref('stg_flight_fares') }}
),
with_lag as (
  select
    *,
    date_diff(departure_date, snapshot_date, day) as days_to_departure,
    extract(dayofweek from departure_date)         as day_of_week,
    lag(price_usd, 7) over (
      partition by route, departure_date, carrier, fare_class
      order by snapshot_date
    ) as price_lag_7d,
    stddev(price_usd) over (
      partition by route
      order by snapshot_date
      rows between 29 preceding and current row
    ) as route_volatility_30d
  from base
)
select * from with_lag
