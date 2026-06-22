select
  snapshot_date,
  route,
  origin,
  destination,
  departure_date,
  carrier,
  fare_class,
  cast(price_usd as numeric) as price_usd
from {{ source('farecast', 'flight_fares_raw') }}
where price_usd is not null
  and price_usd > 0
