select
  route,
  avg(route_volatility_30d) as volatility_30d,
  max(snapshot_date)        as last_updated
from {{ ref('flight_fares_processed') }}
where snapshot_date >= date_sub(current_date(), interval 30 day)
group by route
