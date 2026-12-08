-- Fails for each row where the index is defined but below zero. Zero is allowed:
-- a week shown as 0 has index 0. An empty index means no interest in the clean
-- weeks, and the model leaves that place out.
select week, metro, interest_index
from {{ ref('trends_indexed') }}
where interest_index < 0
