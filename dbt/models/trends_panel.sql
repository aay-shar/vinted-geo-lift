-- The weekly panel: one row per week and metro. Each metro comes from its own
-- download, so its values are on its own scale (its highest week = 100).
-- The tests check that no metro is in it twice and that no week is missing.

select
    week,
    metro,
    value,
    is_low
from {{ ref('stg_trends') }}
