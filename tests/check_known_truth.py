"""Check 3, known truth: on invented data with a planted lift, does the pipeline find it?

tests/make_fake_trends.py planted a lift of known size in New York. If the
credible interval of the estimate contains the planted value for every window,
the chain from raw files to estimate works. This proves the code, not the
real-world result.

Usage:  python tests/check_known_truth.py   (after the pipeline ran on data_fake/)
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = json.loads((ROOT / "data_interim/source.json").read_text())["data_source"]
    if source != "invented":
        sys.exit("The last run used real data. Run it on the invented data first: bash run_all.sh invented")
    truth = json.loads((ROOT / "data_fake/truth.json").read_text())["avg_lift_by_window"]
    model = json.loads((ROOT / "outputs/invented/results_model.json").read_text())["windows"]

    all_ok = True
    for k, planted in truth.items():
        est = model[k]["avg_weekly_lift"]
        ok = est["low"] <= planted <= est["high"]
        all_ok = all_ok and ok
        print(f"{k:>2} weeks: planted {planted:5.1f}, estimated {est['mean']:5.1f} "
              f"(interval {est['low']:.1f} to {est['high']:.1f})  {'PASS' if ok else 'FAIL'}")
    if not all_ok:
        sys.exit("At least one planted value is outside its interval. Tell Claude the step number and paste this output.")
    print("All planted values are inside their intervals.")


if __name__ == "__main__":
    main()
