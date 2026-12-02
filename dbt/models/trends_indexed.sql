-- The table the model reads. Each week is marked pre or post launch, and each value
-- becomes an index: 100 x value / that metro's average pre-launch week. The index
-- removes each download's own scale, so metros can be mixed, and the lift reads as
-- a share of a normal pre-launch week.

with settings as (
    select cast(launch_date as date) as launch_date
    from {{ source('interim', 'settings') }}
),

marked as (
    select
        panel.week,
        panel.metro,
        panel.value,
        panel.is_low,
        -- A week counts as post-launch if any of its seven days is on or after the launch date.
        panel.week + 6 >= settings.launch_date as is_post
    from {{ ref('trends_panel') }} as panel
    cross join settings
),

pre_launch as (
    select metro, avg(value) as pre_launch_avg
    from marked
    where not is_post
    group by metro
)

select
    marked.week,
    marked.metro,
    marked.value,
    marked.is_low,
    marked.is_post,
    pre_launch.pre_launch_avg,
    -- Empty when a metro has no search interest at all before launch.
    100 * marked.value / nullif(pre_launch.pre_launch_avg, 0) as interest_index
from marked
inner join pre_launch on marked.metro = pre_launch.metro
