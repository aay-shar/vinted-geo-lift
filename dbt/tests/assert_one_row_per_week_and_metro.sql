-- Fails for each week and place that appears more than once in the final table,
-- for example when two columns are mapped to the same place, or two masked
-- ranges in config.toml overlap.
select week, metro, count(*) as n_rows
from {{ ref('trends_indexed') }}
group by week, metro
having count(*) > 1
