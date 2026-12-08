-- The table the model reads. Each week gets its phase (empty in the clean period)
-- and a mask flag. Each value becomes an index: 100 x value / that place's average
-- clean, unmasked week. The index removes each download's own scale, so places can
-- be mixed, and the lift reads as a share of a normal clean week.

with phases as (
    select
        cast(phase_order as integer) as phase_order,
        name as phase,
        cast(start as date) as phase_start,
        -- A phase runs until the next one starts; the last one has no end.
        lead(cast(start as date)) over (order by cast(phase_order as integer)) as next_start
    from {{ source('interim', 'phases') }}
),

masked as (
    select cast(start as date) as mask_start, cast("end" as date) as mask_end, reason
    from {{ source('interim', 'masked') }}
),

marked as (
    select
        panel.week,
        panel.metro,
        panel.value,
        panel.is_low,
        phases.phase_order,
        phases.phase,
        phases.phase is null as is_clean,
        masked.reason is not null as is_masked,
        masked.reason as mask_reason
    from {{ ref('trends_panel') }} as panel
    left join phases
        on panel.week >= phases.phase_start
        and (phases.next_start is null or panel.week < phases.next_start)
    -- A week is masked when its start date falls in a masked range.
    left join masked
        on panel.week between masked.mask_start and masked.mask_end
),

base as (
    select metro, avg(value) as base_avg
    from marked
    where is_clean and not is_masked
    group by metro
)

select
    marked.*,
    base.base_avg,
    -- Empty when a place has no search interest at all in its clean, unmasked weeks.
    100 * marked.value / nullif(base.base_avg, 0) as interest_index
from marked
inner join base on marked.metro = base.metro
