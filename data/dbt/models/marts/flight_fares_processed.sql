with windowed as (
  select * from {{ ref('int_flight_fares_windowed') }}
),
with_label as (
  select
    *,
    round(
      safe_divide(price_usd - price_lag_7d, price_lag_7d), 4
    ) as price_change_7d_pct,
    case
      when safe_divide(price_usd - price_lag_7d, price_lag_7d) > {{ var('flat_threshold', 0.03) }}
        then 'UP'
      when safe_divide(price_usd - price_lag_7d, price_lag_7d) < -{{ var('flat_threshold', 0.03) }}
        then 'DOWN'
      else 'FLAT'
    end as price_direction_label
  from windowed
  where price_lag_7d is not null
),
with_holiday_flags as (
  select
    w.*,
    coalesce(logical_or(
      w.departure_date between h.start_date and h.end_date
      and (h.affected_routes = 'all' or instr(h.affected_routes, w.route) > 0)
    ), false) as is_festival_window,
    coalesce(logical_or(
      h.type = 'school_holiday'
      and w.departure_date between h.start_date and h.end_date
    ), false) as is_school_holiday
  from with_label w
  left join {{ ref('apac_holidays') }} h
    on w.departure_date between h.start_date and h.end_date
  group by all
)
select * from with_holiday_flags
