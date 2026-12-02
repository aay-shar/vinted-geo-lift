-- One row per metro and week, with the value as a number.
-- Trends writes "<1" for values between 0 and 1. We use 0.5, the middle of that range.
-- is_low marks weeks that are 0 or "<1": such weeks carry rounding more than signal.

select
    file_name,
    column_name,
    metro,
    cast(week as date) as week,
    case
        when value_text = '<1' then 0.5
        when value_text is null or value_text = '' then null
        else cast(value_text as double)
    end as value,
    value_text in ('0', '<1') as is_low
from {{ source('interim', 'trends_long') }}
