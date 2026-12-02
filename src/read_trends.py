"""Read Google Trends CSV exports and write one long table for dbt.

Each export has a few lines of text above the table. This script finds the
header row itself, so it does not depend on how many lines come first. It
prints the column names it found. You map those names to metros by hand in a
small spec file. A file usually holds one metro, a file with several columns works too.

Usage:
  python src/read_trends.py                       # real data: data_raw/trends, spec/series_map.csv
  python src/read_trends.py --raw data_fake/trends --map data_fake/series_map.csv

Output: data_interim/trends_long.csv, data_interim/settings.csv, data_interim/source.json
"""

import argparse
import csv
import json
import re
import sys
import tomllib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data_interim"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default="data_raw/trends", help="folder with the CSV exports")
    parser.add_argument("--map", default="spec/series_map.csv", help="file, column -> metro")
    args = parser.parse_args()
    raw_dir, map_path = ROOT / args.raw, ROOT / args.map

    with open(ROOT / "config.toml", "rb") as f:
        cfg = tomllib.load(f)

    files = sorted(raw_dir.glob("*.csv"))
    if not files:
        sys.exit(f"No CSV files in {args.raw}. Put the Trends downloads there first.")

    rows = []
    for path in files:
        header, body = read_export(path)
        print(f"\n{path.name}: {len(body)} weeks, columns found:")
        for col in header[1:]:
            print(f"  {col}")
        dates = pd.to_datetime([r[0] for r in body], format="%Y-%m-%d")
        gap = (dates[1] - dates[0]).days
        print(f"  first row {dates[0].date()} ({dates[0].day_name()}), last row {dates[-1].date()}, rows {gap} days apart")
        for r in body:
            for col, value in zip(header[1:], r[1:]):
                rows.append({"file_name": path.name, "column_name": col, "week": r[0], "value_text": value.strip()})
    long = pd.DataFrame(rows)

    if not map_path.exists():
        write_draft_map(long, map_path)
        sys.exit(f"\nNo map yet. Check the draft, then save it as {args.map} and run this again.")

    series_map = pd.read_csv(map_path, dtype=str).fillna("")
    long = long.merge(series_map, on=["file_name", "column_name"], how="left")
    unmapped = long.loc[long["metro"].isna(), ["file_name", "column_name"]].drop_duplicates()
    if len(unmapped):
        print("\nThese columns have no row in the map. dbt's tests will stop on them:")
        print(unmapped.to_string(index=False))
    # Each file is scaled to its own highest week, so two files cannot be mixed for one metro.
    files_per_metro = long.dropna(subset=["metro"]).groupby("metro")["file_name"].unique()
    repeated = files_per_metro[files_per_metro.apply(len) > 1]
    if len(repeated):
        print("\nThese metros appear in more than one file:")
        for metro, names in repeated.items():
            print(f"  {metro}: {', '.join(names)}")
        sys.exit("Keep one download per metro: remove the extra rows from the map or the extra files.")

    INTERIM.mkdir(exist_ok=True)
    long.to_csv(INTERIM / "trends_long.csv", index=False)
    # dbt reads the launch date from here, so config.toml stays the only place to edit it.
    (INTERIM / "settings.csv").write_text(f"launch_date\n{cfg['launch_date']}\n")
    # Invented files carry a marker; everything downstream keeps their results apart.
    source = "invented" if (raw_dir / "INVENTED_DATA.txt").exists() else "real"
    meta = {"data_source": source, "raw_folder": args.raw, "files": [p.name for p in files]}
    (INTERIM / "source.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"\nWrote {len(long)} rows to data_interim/trends_long.csv (data source: {source})")


def read_export(path):
    """Return the header row and the data rows of one export."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        lines = [r for r in csv.reader(f)]
    # The header is the first row whose next row starts with a date like 2025-01-05.
    for i in range(len(lines) - 1):
        if lines[i] and lines[i + 1] and is_date(lines[i + 1][0]) and not is_date(lines[i][0]):
            body = [r for r in lines[i + 1:] if r and is_date(r[0])]
            return lines[i], body
    sys.exit(f"Could not find a header row followed by dates in {path.name}. "
             "Paste its first five lines into the chat with Claude.")


def is_date(text):
    return re.fullmatch(r"\d{4}-\d{2}-\d{2}", text.strip()) is not None


def write_draft_map(long, map_path):
    """Write a map with a guess for each column: the text in brackets, if any."""
    draft = long[["file_name", "column_name"]].drop_duplicates().copy()
    guess = draft["column_name"].str.extract(r"\(([^)]*)\)\s*$")[0]
    draft["metro"] = guess.fillna("")
    out = map_path.with_name(map_path.stem + "_draft.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    draft.to_csv(out, index=False)
    print(f"\nWrote a draft map to {out.relative_to(ROOT)}:")
    print(draft.to_string(index=False))


if __name__ == "__main__":
    main()
