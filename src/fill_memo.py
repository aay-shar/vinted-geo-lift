"""Put the numbers from the results files into the memo template.

Only numbers are filled in. Every [YOUR WORDS] line stays for you to write.
Invented data never produces MEMO.md: it goes to outputs/invented/MEMO_DRY_RUN.md
with a warning at the top.

Usage:  python src/fill_memo.py            (MEMO.md must not exist yet)
        python src/fill_memo.py --force    (overwrite MEMO.md, losing your words)
"""

import argparse
import json
import re
import sys

from sc_model import ROOT, load_config, output_dir


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="overwrite an existing MEMO.md")
    args = parser.parse_args()

    cfg = load_config()
    out, source = output_dir()
    model = json.loads((out / "results_model.json").read_text())
    holdout = json.loads((out / "results_holdout.json").read_text())
    placebo = json.loads((out / "results_placebo.json").read_text())

    def est(d):
        return f"{d['mean']:.1f} [{d['low']:.1f} to {d['high']:.1f}]"

    values = {
        "launch_date": model["launch_date"],
        "first_post_week": model["first_post_week"],
        "treated_metro": model["treated_metro"],
        "n_controls": str(model["n_controls"]),
        "n_pre_weeks": str(model["n_pre_weeks"]),
        "interval_pct": str(int(model["interval_width"] * 100)),
        "top_weights": ", ".join(f"{m} {w:.2f}" for m, w in list(model["weights"].items())[:3]),
        "holdout_inside": f"{holdout['weeks_inside_interval']} of {holdout['holdout_weeks']}",
        "holdout_gap": est(holdout["avg_gap"]),
        "placebo_rank": f"{placebo['treated_rank']} of {placebo['n_units']}",
        "max_r_hat": str(model["diagnostics"]["max_r_hat"]),
        "divergences": str(model["diagnostics"]["divergences"]),
        "pre_launch_rmse": str(model["pre_launch_rmse"]),
    }
    for k in cfg["windows"]:
        w = model["windows"].get(str(k))
        values[f"avg_{k}"] = est(w["avg_weekly_lift"]) if w else "not enough weeks yet"
        values[f"cum_{k}"] = est(w["cumulative_lift"]) if w else "not enough weeks yet"
        values[f"p_{k}"] = f"{w['prob_lift_above_zero']:.2f}" if w else "not enough weeks yet"

    if source == "invented":
        target = out / "MEMO_DRY_RUN.md"
        values["chart"] = "figures/02_actual_vs_counterfactual.png"
        banner = "> INVENTED DATA. DRY RUN ONLY. None of these numbers are real.\n\n"
    else:
        target = ROOT / "MEMO.md"
        values["chart"] = "outputs/real/figures/02_actual_vs_counterfactual.png"
        banner = ""
        if target.exists() and not args.force:
            sys.exit("MEMO.md exists and may hold your words. Use --force to overwrite it.")

    template = (ROOT / "memo/MEMO_template.md").read_text()
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], template)
    target.write_text(banner + text)
    print(f"Wrote {target.relative_to(ROOT)}. Lines left for you to write: {text.count('[YOUR WORDS')}")


if __name__ == "__main__":
    main()
