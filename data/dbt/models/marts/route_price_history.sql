select
  route,
  snapshot_date as date,
  round(avg(price_usd), 2) as price_usd
from {{ ref('flight_fares_processed') }}
group by route, snapshot_date
order by route, snapshot_date
