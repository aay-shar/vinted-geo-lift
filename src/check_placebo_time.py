"""Check 2, placebo in time: how big a "lift" does the method find when nothing happened?

We pick pretend launch dates inside the clean period. For each one we fit the same
model on the clean weeks before it and measure the average "lift" over the next
8 weeks. Nothing happened at those dates, so these lifts show what the method
produces by chance. Each phase's real lift should be clearly larger than all of them.

Usage:  python src/check_placebo_time.py      (run src/fit_model.py first)
Writes: outputs/<data source>/results_placebo_time.json
        outputs/<data source>/figures/04_placebo_time.png
"""

import json
import logging

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from sc_model import (counterfactual_draws, diagnostics, fit_synthetic_control, load_config, load_panel,
                      output_dir, rebase)

BLUE, GREY = "#257de0", "#9a9a9a"


def main():
    logging.getLogger("pymc").setLevel(logging.WARNING)  # one line per date instead of sampler logs
    cfg = load_config()
    out, source = output_dir()
    checks = cfg["checks"]
    k = checks["placebo_window_weeks"]
    model = json.loads((out / "results_model.json").read_text())

    panel, weeks = load_panel(cfg)
    treated = cfg["treated_metro"]
    controls = [m for m in panel.columns if m != treated]
    is_fit = weeks["is_fit"].to_numpy()
    fit_before = np.cumsum(is_fit) - is_fit  # clean, unmasked weeks before each week

    # Pretend dates: every few weeks, once there is enough history. A date is skipped when
    # its k weeks are not all clean and unmasked, so no window touches the mask or a phase.
    first = int(np.argmax(fit_before >= checks["placebo_time_min_history"]))
    n_clean = int(weeks["is_clean"].sum())  # the clean period is the first n_clean weeks
    lifts, fit_diagnostics = {}, []
    for t0 in range(first, n_clean, checks["placebo_time_step_weeks"]):
        date = str(weeks.index[t0].date())
        window = np.arange(t0, t0 + k)
        if window[-1] >= n_clean or not is_fit[window].all():
            print(f"pretend launch {date}: skipped, its {k} weeks are not all clean and unmasked")
            continue
        # Same care as the holdout: the index base and the fit use only weeks before the date.
        before = is_fit & (np.arange(len(weeks)) < t0)
        indexed = rebase(panel, before)
        idata, w_draws, sigma_draws = fit_synthetic_control(
            indexed[treated].to_numpy()[before], indexed[controls].to_numpy()[before], controls, cfg,
            progressbar=False)
        fit_diagnostics.append(diagnostics(idata))
        cf = counterfactual_draws(indexed[controls].to_numpy()[window], w_draws, sigma_draws, cfg["model"]["seed"])
        lifts[date] = round(float((indexed[treated].to_numpy()[window] - cf).mean()), 2)
        print(f"pretend launch {date}: average lift over {k} weeks = {lifts[date]}")

    low, high = min(lifts.values()), max(lifts.values())
    print(f"\n{len(lifts)} pretend dates; their lifts run from {low:.1f} to {high:.1f}.")
    comparison = []
    print(f"{'Phase':<34} {'average lift':>12}   pretend dates at least as large in size")
    for p in model["phases"]:
        real = p["avg_weekly_lift"]["mean"]
        # Compare sizes on both sides, so a negative lift is judged the same way.
        n_as_large = sum(abs(v) >= abs(real) for v in lifts.values())
        comparison.append({"phase": p["name"], "avg_weekly_lift": round(real, 2),
                           "n_placebos_as_large_in_size": n_as_large})
        print(f"{p['name']:<34} {real:12.1f}   {n_as_large} of {len(lifts)}")

    results = {
        "data_source": source,
        "window_weeks": k,
        "placebo_lifts": lifts,
        "n_dates": len(lifts),
        "placebo_range": [low, high],
        "phases": comparison,
        "max_r_hat": max(d["max_r_hat"] for d in fit_diagnostics),
        "divergences": sum(d["divergences"] for d in fit_diagnostics),
    }
    (out / "results_placebo_time.json").write_text(json.dumps(results, indent=2) + "\n")
    print(f"Sampler, all {len(lifts)} fits: largest R-hat {results['max_r_hat']}, divergences {results['divergences']}")

    names = list(lifts) + [p["phase"] for p in comparison]
    values = list(lifts.values()) + [p["avg_weekly_lift"] for p in comparison]
    fig, ax = plt.subplots(figsize=(9, 0.35 * len(names) + 1.2))
    ax.barh(names, values, color=[GREY] * len(lifts) + [BLUE] * len(comparison), height=0.6)
    ax.axvline(0, color="black", lw=0.8)
    ax.invert_yaxis()
    ax.set_xlabel(f"Average weekly lift (index points): grey = next {k} weeks after a pretend date, blue = real phases")
    title = "Placebo in time: pretend launch dates in the clean period"
    ax.set_title(("INVENTED DATA. " if source == "invented" else "") + title, loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "figures" / "04_placebo_time.png", dpi=150)


if __name__ == "__main__":
    main()
