"""Write invented Google Trends exports with a planted New York lift.

The invented data has the shape of the real downloads: a long flat period; a
nationwide spike in July and August 2025 that is larger in the states than in New
York; New York rising from October 2025; a national step-up of about 2 times from
the week of 2 Nov 2025; growth in spring 2026. One file per place, each scaled so
its own highest week is 100, rounded like Trends, with "<1" for small values.
Nothing here comes from Google.

Usage:  python tests/make_fake_trends.py
Output: data_fake/trends/<place>.csv (7 files), data_fake/truth.json
"""

import json
import math
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data_fake"
SEED = 7

TREATED = "New York NY"
CONTROLS = ["California", "Texas", "Florida"]  # states with enough searches, as in the real data
SPARSE = ["Georgia", "Michigan", "Arizona"]     # mostly 0 and "<1": the model must leave them out

# Planted New York lift, in index points (100 = New York's average clean week), by week start.
PLANTED = {
    "2025-10-05": [40, 80, 120, 150, 200, 220],                    # early rise
    "2025-11-16": [300, 300, 320, 300, 150, 100, 120, 150, 250],   # test, with a drop in its second half
    "2026-01-18": [500, 480, 400, 350, 350, 300, 300, 300],        # launch weeks
    "2026-03-15": [250, 240, 230, 220, 210, 200, 190, 180, 170],   # after the launch weeks
}
SPIKE_STATES = [2.5, 4.0, 7.0, 3.0, 1.8]   # weeks of 13 Jul to 10 Aug 2025, states
SPIKE_NY = [1.5, 2.0, 3.0, 1.6, 1.3]       # the same weeks, New York: a smaller reaction


def main():
    rng = np.random.default_rng(SEED)
    cfg = tomllib.load(open(ROOT / "config.toml", "rb"))
    weeks = pd.date_range("2023-12-31", "2026-05-10", freq="W-SUN")  # Trends weeks start on Sunday
    n = len(weeks)
    t = np.arange(n)
    at = {str(w.date()): i for i, w in enumerate(weeks)}

    # Movement every place shares: mild seasonality, a step-up to 2 times from the week
    # of 2 Nov 2025, and growth from March 2026 to about 2 times by May.
    national = 1 + 0.05 * np.sin(2 * np.pi * t / 52)
    step = np.ones(n)
    step[at["2025-11-02"]] = 1.5
    step[at["2025-11-02"] + 1:] = 2.0
    growth = np.clip(1 + (t - at["2026-03-01"]) / 10, 1, 2)
    shared = national * step * growth
    spike_states, spike_ny = np.ones(n), np.ones(n)
    spike_states[at["2025-07-13"]:at["2025-07-13"] + 5] = SPIKE_STATES
    spike_ny[at["2025-07-13"]:at["2025-07-13"] + 5] = SPIKE_NY

    level, shape = {}, {}
    for m in CONTROLS:
        shape[m] = (1 + 0.08 * np.sin(2 * np.pi * (t + rng.integers(0, 52)) / 52)) * np.exp(rng.normal(0, 0.05, n))
        level[m] = shared * spike_states * shape[m]

    # New York without any lift. 70% is a weighted mix of the states; 30% is New York's own
    # component, a slow 37-week wave that no state has. So New York is NOT an exact mix of the
    # states, as in real data. (Before 8 Dec it was an exact mix, which flattered the model.)
    true_w = rng.dirichlet(np.ones(len(CONTROLS)))
    mix = sum(w * shape[m] for w, m in zip(true_w, CONTROLS))
    own = 1 + 0.10 * np.sin(2 * np.pi * t / 37 + rng.uniform(0, 2 * np.pi))
    ny_nolift = shared * (0.7 * mix + 0.3 * own) * np.exp(rng.normal(0, 0.03, n))

    # The planted lift is in index points of New York's average clean, unmasked week.
    lift = np.zeros(n)
    for start, values in PLANTED.items():
        lift[at[start]:at[start] + len(values)] = values
    masked = np.zeros(n, dtype=bool)
    for m in cfg.get("masked", []):
        masked |= (weeks >= m["start"]) & (weeks <= m["end"])
    fit_weeks = (t < at[cfg["phases"][0]["start"]]) & ~masked
    base = ny_nolift[fit_weeks].mean()
    level[TREATED] = (ny_nolift + lift * base / 100) * spike_ny

    # The sparse states: a handful of searches a week and one news spike each, so their
    # normal weeks round to 0 or "<1" once the spike week is scaled to 100.
    for i, m in enumerate(SPARSE):
        counts = rng.poisson(1.5 * shared * spike_states).astype(float)
        counts[at["2026-02-01"] + 2 * i] = 400
        level[m] = counts

    trends = OUT / "trends"
    trends.mkdir(parents=True, exist_ok=True)
    for m in [TREATED] + CONTROLS + SPARSE:
        # Each download is a fresh sample, so values carry a little noise of their own.
        values = level[m] * np.exp(rng.normal(0, 0.03, n))
        scaled = 100 * values / values.max()  # each file is scaled to its own highest week
        lines = ["Category: All categories", "", f"Week,vinted: ({m})"]
        lines += [f"{w:%Y-%m-%d},{to_trends_text(v)}" for w, v in zip(weeks, scaled)]
        (trends / f"{slug(m)}.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # The marker file tells the pipeline that this folder holds invented data.
    (trends / "INVENTED_DATA.txt").write_text("These files are invented. Do not report them.\n")

    # The truth per phase, for the phases in config.toml: the average planted lift.
    starts = [at[p["start"]] for p in cfg["phases"]] + [n]
    by_phase = {p["name"]: float(lift[a:b].mean()) for p, a, b in zip(cfg["phases"], starts, starts[1:])}
    truth = {
        "note": "INVENTED DATA. Planted lift in index points (100 = New York's average clean week).",
        "avg_lift_by_phase": by_phase,
        "true_weights_of_the_70_percent_mix": {m: round(float(w), 3) for m, w in zip(CONTROLS, true_w)},
    }
    (OUT / "truth.json").write_text(json.dumps(truth, indent=2) + "\n")
    print(f"Wrote {len(CONTROLS) + len(SPARSE) + 1} invented files with {n} weeks each to {trends.relative_to(ROOT)}/")
    print("Planted average lift by phase (index points):")
    for name, value in by_phase.items():
        print(f"  {name}: {value:.1f}")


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
