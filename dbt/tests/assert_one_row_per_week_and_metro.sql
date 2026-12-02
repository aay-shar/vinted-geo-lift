-- Fails for each week and metro that appears more than once in the panel,
-- for example when two columns are mapped to the same metro.
select week, metro, count(*) as n_rows
from {{ ref('trends_panel') }}
group by week, metro
having count(*) > 1
