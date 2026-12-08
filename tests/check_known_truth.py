"""Known-truth test: on invented data with a planted lift, does the pipeline find it?

tests/make_fake_trends.py planted a New York lift of known size in each phase. A
phase passes when the estimate is close to the planted value. This proves the code,
not the real-world result.

Usage:  python tests/check_known_truth.py   (after the pipeline ran on data_fake/)
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# A phase passes when the estimate is within this share of the planted lift. Across ten
# generator seeds the largest miss was 10%, so 15% leaves room for noise but still
# catches a broken pipeline.
TOLERANCE = 0.15


def main():
    source = json.loads((ROOT / "data_interim/source.json").read_text())["data_source"]
    if source != "invented":
        sys.exit("The last run used real data. Run it on the invented data first: bash run_all.sh invented")
    truth = json.loads((ROOT / "data_fake/truth.json").read_text())["avg_lift_by_phase"]
    phases = json.loads((ROOT / "outputs/invented/results_model.json").read_text())["phases"]

    n_fail, n_inside = 0, 0
    print(f"{'Phase':<34} {'planted':>8} {'estimate':>9} {'miss':>6}  result  interval holds it?")
    for p in phases:
        planted, est = truth[p["name"]], p["avg_weekly_lift"]
        miss = abs(est["mean"] - planted) / abs(planted)
        ok = miss <= TOLERANCE
        inside = est["low"] <= planted <= est["high"]
        n_fail += not ok
        n_inside += inside
        print(f"{p['name']:<34} {planted:8.1f} {est['mean']:9.1f} {miss:6.1%}  {'PASS' if ok else 'FAIL':<6}  "
              f"{'yes' if inside else 'no'} ({est['low']:.1f} to {est['high']:.1f})")
    print(f"{len(phases) - n_fail} of {len(phases)} phases PASS (estimate within {TOLERANCE:.0%} of the planted lift). "
          f"{n_inside} of {len(phases)} intervals hold the planted value.")
    print("The intervals are too narrow when New York moves on its own; the placebo and leave-one-out ranges "
          "show the size of the error.")
    if n_fail:
        sys.exit("A phase is FAIL. Tell Claude the step number and paste this output.")


if __name__ == "__main__":
    main()
