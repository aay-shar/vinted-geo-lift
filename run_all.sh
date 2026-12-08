#!/usr/bin/env bash
# Rebuild everything from the raw files: read, plot, dbt, model and the checks.
# Usage: bash run_all.sh            real data in data_raw/trends
#        bash run_all.sh invented   invented data in data_fake/trends
set -euo pipefail
cd "$(dirname "$0")"

if [ "${1:-real}" = "invented" ]; then
  python src/read_trends.py --raw data_fake/trends --map data_fake/series_map.csv
else
  python src/read_trends.py
fi
python src/plot_raw.py
dbt build --project-dir dbt --profiles-dir dbt
python src/fit_model.py
python src/check_holdout.py
python src/check_placebo_time.py
python src/check_sensitivity.py
python src/check_placebo.py      # skips itself when there are too few comparison places
if [ "${1:-real}" = "invented" ]; then
  python tests/check_known_truth.py
fi
echo "Done. Results are in outputs/$( [ "${1:-real}" = "invented" ] && echo invented || echo real )/"
