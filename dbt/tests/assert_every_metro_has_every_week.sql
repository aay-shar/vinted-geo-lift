-- Fails for each metro that misses weeks. All downloads must cover the same weeks,
-- so a gap means one download used a different time range.
select metro, count(*) as n_weeks
from {{ ref('trends_panel') }}
group by metro
having count(*) <> (select count(distinct week) from {{ ref('trends_panel') }})
