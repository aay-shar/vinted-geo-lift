# Google Trends downloads

Term: vinted (search term, not topic) · Category: All categories · Web Search
Time range: 2024-01-01 to 2026-05-16, which gives weekly rows
Page: classic Explore, one request and one file per place

## data_raw/trends/ (read by the pipeline)

- new_york.csv: New York NY metro, downloaded 5 December 2026
- Thirteen states, downloaded 6 December 2026: arizona.csv, california.csv, florida.csv, georgia.csv, illinois.csv, massachusetts.csv, michigan.csv, north_carolina.csv, ohio.csv, pennsylvania.csv, texas.csv, virginia.csv, washington.csv (Washington state)

The column header reads "vinted" in the New York file and "Vinted" in the state files. Both are the same search term.

California, Texas and Florida pass the rule in config.toml (at most 20% of clean weeks at 0 or "<1"). The other ten states stay in the folder so the rule can be checked; the pipeline leaves them out.

## data_raw/metros_dec2026/ (not read by the pipeline)

Weekly downloads for twelve other metros, made the same way. Only Los Angeles passes the same rule, and one comparison place is not enough, so the comparison places are states. The files are kept as the record of that decision.

## Replaced

The first downloads, on 3 December 2026, came from the new Explore page, which gives monthly rows for this time range. The weekly files above replaced them. The monthly files remain in the Git history only.
