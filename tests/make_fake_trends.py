"""Write invented Google Trends exports with a planted New York lift.

One file per metro, as if each metro was downloaded on its own. Like a Trends
download, each file is scaled so its own highest week is 100, then rounded to
whole numbers, with "<1" for small non zero values. The files copy the layout of
a classic export: a category line, an empty line, a header row, one row per week.
Nothing here comes from Google.

Usage:  python tests/make_fake_trends.py
Output: data_fake/trends/<metro>.csv (13 files), data_fake/truth.json
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data_fake"
SEED = 7

TREATED = "New York NY"
CONTROLS = ["Chicago IL", "Houston TX", "Atlanta GA", "Phoenix AZ", "Los Angeles CA",
            "Dallas-Ft. Worth TX", "Seattle-Tacoma WA", "Denver CO", "Miami-Ft. Lauderdale FL",
            "Detroit MI", "Minneapolis-St. Paul MN"]
# A metro with very few searches: mostly 0 and "<1", so the model must leave it out.
SPARSE = "Small Town XX"

# Planted lift, in index points (100 = New York's average pre-launch week).
LIFT_BY_WEEK = [60] * 4 + [40] * 4 + [25] * 4  # weeks 1-12 after launch
LIFT_AFTER = 15                                 # every later week


def main():
    rng = np.random.default_rng(SEED)
    # Same range as the real download: 1 Jan 2024 to 16 May 2026. Trends weeks start on Sunday.
    weeks = pd.date_range("2023-12-31", "2026-05-10", freq="W-SUN")
    launch = pd.Timestamp("2026-01-23")
    is_post = (weeks + pd.Timedelta(days=6)) >= launch
    n = len(weeks)
    t = np.arange(n)

    # National interest: flat with a little seasonality before launch, then rising
    # to about three times the old level. The rise hits every metro, as the real
    # national rollout did, so a simple before/after comparison would be wrong.
    national = 1 + 0.08 * np.sin(2 * np.pi * t / 52)
    k = np.cumsum(is_post)
    national = national * (1 + 2.0 * (1 - np.exp(-k / 8)))

    index = {}
    for m in CONTROLS:
        own = 1 + 0.10 * np.sin(2 * np.pi * (t + rng.integers(0, 52)) / 52)
        series = national * own * np.exp(rng.normal(0, 0.05, n))
        index[m] = 100 * series / series[~is_post].mean()

    # New York without the launch: a weighted mix of the comparison metros plus noise.
    true_w = rng.dirichlet(np.ones(len(CONTROLS)) * 0.5)
    ny_cf = sum(w * index[m] for w, m in zip(true_w, CONTROLS)) + rng.normal(0, 3, n)
    ny_cf = 100 * ny_cf / ny_cf[~is_post].mean()
    lift = np.zeros(n)
    post_pos = np.flatnonzero(is_post)
    for i, pos in enumerate(post_pos):
        lift[pos] = LIFT_BY_WEEK[i] if i < len(LIFT_BY_WEEK) else LIFT_AFTER
    index[TREATED] = ny_cf + lift

    # The sparse metro: a handful of searches a week and one local news spike, so its
    # normal weeks round to 0 or "<1" once the spike week is scaled to 100.
    counts = rng.poisson(1.5 * national).astype(float)
    counts[post_pos[5]] = 400
    index[SPARSE] = counts

    trends = OUT / "trends"
    trends.mkdir(parents=True, exist_ok=True)
    for m in [TREATED] + CONTROLS + [SPARSE]:
        # Each download is a fresh sample, so values carry a little noise of their own.
        values = index[m] * np.exp(rng.normal(0, 0.03, n))
        scaled = 100 * values / values.max()  # each file is scaled to its own highest week
        lines = ["Category: All categories", "", f"Week,vinted: ({m})"]
        lines += [f"{w:%Y-%m-%d},{to_trends_text(v)}" for w, v in zip(weeks, scaled)]
        (trends / f"{slug(m)}.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # The marker file tells the pipeline that this folder holds invented data.
    (trends / "INVENTED_DATA.txt").write_text("These files are invented. Do not report them.\n")

    windows = {str(w): float(np.mean(lift[post_pos[:w]])) for w in (4, 8, 12)}
    truth = {
        "note": "INVENTED DATA. Planted lift in index points (100 = New York's average pre-launch week).",
        "avg_lift_by_window": windows,
        "true_weights": {m: round(float(w), 3) for m, w in zip(CONTROLS, true_w)},
    }
    (OUT / "truth.json").write_text(json.dumps(truth, indent=2) + "\n")
    print(f"Wrote {len(CONTROLS) + 2} invented files with {n} weeks each to {trends.relative_to(ROOT)}/")
    print("Planted average lift by window (index points):", windows)


def to_trends_text(v):
    """Format a value the way the Trends export does: whole numbers, '<1' below one."""
    if v == 0:
        return "0"
    if v < 0.5:
        return "<1"
    return str(math.floor(v + 0.5))


def slug(metro):
    """'New York NY' -> 'new_york_ny', for file names."""
    return "_".join("".join(c if c.isalnum() else " " for c in metro.lower()).split())


if __name__ == "__main__":
    main()
