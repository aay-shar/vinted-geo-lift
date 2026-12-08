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

from sc_model import ROOT, output_dir


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="overwrite an existing MEMO.md")
    args = parser.parse_args()

    out, source = output_dir()
    model = json.loads((out / "results_model.json").read_text())
    holdout = json.loads((out / "results_holdout.json").read_text())
    placebo_time = json.loads((out / "results_placebo_time.json").read_text())
    sensitivity = json.loads((out / "results_sensitivity.json").read_text())
    # The placebo in space runs only with enough comparison places; it deletes its file when skipped.
    space_file = out / "results_placebo.json"
    placebo_space = json.loads(space_file.read_text()) if space_file.exists() else None

    def est(d):
        return f"{d['mean']:.1f} [{d['low']:.1f} to {d['high']:.1f}]"

    phase_rows = [f"| {p['name']} | {p['first_week']} to {p['last_week']} | {p['n_weeks']} | "
                  f"{est(p['avg_weekly_lift'])} | {p['prob_lift_above_zero']:.2f} | "
                  f"{p['avg_actual_index']:.0f} / {p['avg_counterfactual_index']:.0f} |" for p in model["phases"]]
    ranges = sensitivity.get("range_by_phase")
    clean = model["clean_period"]
    values = {
        "launch_date": model["launch_date"],
        "treated_metro": model["treated_metro"],
        "phase_table": "\n".join(phase_rows),
        "first_phase_start": model["phases"][0]["first_week"],
        "interval_pct": str(int(model["interval_width"] * 100)),
        "n_controls": str(model["n_controls"]),
        "controls_list": ", ".join(model["weights"]),
        "n_fit_weeks": str(clean["n_weeks_fitted"]),
        "clean_first_week": clean["first_week"],
        "clean_last_week": clean["last_week"],
        "n_masked_weeks": str(clean["n_weeks_masked"]),
        "top_weights": ", ".join(f"{m} {w:.2f}" for m, w in model["weights"].items()),
        "holdout_inside": f"{holdout['weeks_inside_interval']} of {holdout['holdout_weeks']}",
        "holdout_gap": est(holdout["avg_gap"]),
        "placebo_time_dates": str(placebo_time["n_dates"]),
        "placebo_time_range": f"{placebo_time['placebo_range'][0]:.1f} to {placebo_time['placebo_range'][1]:.1f}",
        "placebo_space": (f" In a placebo across places, {model['treated_metro']} ranks {placebo_space['treated_rank']} "
                          f"of {placebo_space['n_units']}." if placebo_space else ""),
        "loo_ranges": ("; ".join(f"{name}: {lo:.1f} to {hi:.1f}" for name, (lo, hi) in ranges.items())
                       if ranges else "[not run: fewer than three comparison places]"),
        "mask_included": ("; ".join(f"{name}: {v:.1f}" for name, v in sensitivity["masked_included"].items())
                          if "masked_included" in sensitivity else "[not run: no masked weeks]"),
        "known_truth": known_truth_line(),
        "max_r_hat": str(model["diagnostics"]["max_r_hat"]),
        "divergences": str(model["diagnostics"]["divergences"]),
        "fit_rmse": str(model["fit_rmse"]),
    }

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


def known_truth_line():
    """The dry run's code check, from the invented files on this machine."""
    truth_file, est_file = ROOT / "data_fake/truth.json", ROOT / "outputs/invented/results_model.json"
    if not (truth_file.exists() and est_file.exists()):
        return ("[no invented results on this machine: run bash run_all.sh invented, then fill again, "
                "or write the line from step B10]")
    truth = json.loads(truth_file.read_text())["avg_lift_by_phase"]
    phases = json.loads(est_file.read_text())["phases"]
    misses = [abs(p["avg_weekly_lift"]["mean"] - truth[p["name"]]) / abs(truth[p["name"]]) for p in phases]
    inside = sum(p["avg_weekly_lift"]["low"] <= truth[p["name"]] <= p["avg_weekly_lift"]["high"] for p in phases)
    return (f"the estimate was within {max(misses):.0%} of the planted lift in every phase (largest miss); "
            f"{inside} of {len(phases)} intervals held it")


if __name__ == "__main__":
    main()
