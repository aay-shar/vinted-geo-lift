# Vinted in New York: extra search interest over the national movement

**Question.** How much extra Google search interest in "vinted" did the New York metro have, over and above the national movement, in the months around Vinted's New York-focused US launch (January 2026)?

**Answer.** See [MEMO.md](MEMO.md).

## Method in five lines

1. Weekly Google Trends search interest for "vinted" in the New York metro and a few large US states, downloaded by hand, one file per place.
2. dbt with DuckDB cleans the files, marks each week's phase and masked weeks (set in `config.toml`), indexes each place to its own average clean week, and tests the result.
3. A Bayesian synthetic control, written by hand in PyMC, learns a weighted mix of comparison states that tracks New York in the clean period: the weeks before the first phase, without masked weeks.
4. In each later phase the mix stands in for New York. Lift = actual minus mix, with credible intervals, reported per phase.
5. Checks: a holdout of the last clean weeks, a placebo test in time (pretend launch dates in the clean period), leave-one-state-out and mask sensitivity refits, and recovery of a planted lift in invented data.

In the code and config a "metro" is any place Google Trends reports. The comparison places are states because smaller metros show 0 in most clean weeks.

## Read this before the numbers

Vinted's app has been available in the US since 2013, and US downloads rose across the country after the January 2026 launch. The comparison states are therefore not untouched controls. Every estimate is New York's extra over the national movement. New York's search interest starts to rise in October 2025, before any published event, so the model learns only from the weeks before that and reports each later phase on its own. See MEMO.md for the limits.

## Reproduce

Needs macOS or Linux, [uv](https://docs.astral.sh/uv/) and git.

```sh
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
bash run_all.sh invented     # invented data with a planted lift: checks the code
bash run_all.sh              # the real Google Trends files in data_raw/trends
python src/fill_memo.py      # numbers into MEMO.md (only if MEMO.md does not exist yet)
```

## Layout

| Path | What it is |
|---|---|
| `config.toml` | Phases, masked weeks, places and model settings |
| `data_raw/trends/` | Google Trends CSV exports, as downloaded |
| `spec/series_map.csv` | Which column of which file is which place (edited by hand) |
| `src/read_trends.py` | Finds the table in each export and writes one long file |
| `dbt/` | Staging model, weekly panel, index per place, tests |
| `src/sc_model.py` | The synthetic control model and shared code |
| `src/fit_model.py` | Fits the model, writes the lift per phase and the main chart |
| `src/check_holdout.py`, `src/check_placebo_time.py`, `src/check_sensitivity.py` | Checks 1 to 3 |
| `src/check_placebo.py` | Placebo across places; runs only with 6 or more comparison places |
| `tests/make_fake_trends.py`, `tests/check_known_truth.py` | Invented data with a planted lift per phase, and the check that it is found |
| `outputs/real/` | Results and figures from the real data |
| `memo/MEMO_template.md`, `src/fill_memo.py` | Memo template and the script that fills in its numbers |

## Data

Google Trends values are a sample of searches, scaled from 0 to 100 within each download, and rounded to whole numbers. Each place was downloaded on its own, so each is scaled to its own highest week. Two downloads of the same query can differ slightly; `data_raw/DOWNLOAD_LOG.md` records when these were made. Source: [trends.google.com](https://trends.google.com).
