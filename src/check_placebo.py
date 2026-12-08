"""Extra check, placebo in space: does New York stand out from places that had no campaign?

We pretend, one at a time, that each comparison place was the launch city, and run
the same model with the other comparison places as its pool. New York is left out
of every pool. If New York's lift is larger than almost all of these placebo lifts,
it is unlikely to be the noise that any place shows.

With only a few comparison places this says little: each placebo has an even
smaller pool, and rank 1 of 4 is no evidence. So the script runs only when at
least placebo_space_min_places (config.toml) places remain, and skips otherwise.

Usage:  python src/check_placebo.py      (run src/fit_model.py first)
Writes: outputs/<data source>/results_placebo.json
        outputs/<data source>/figures/05_placebo_space.png
"""

import json
import logging

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from sc_model import counterfactual_draws, fit_synthetic_control, load_config, load_panel, output_dir

BLUE, GREY = "#257de0", "#9a9a9a"


def main():
    logging.getLogger("pymc").setLevel(logging.WARNING)  # one line per place instead of sampler logs
    cfg = load_config()
    out, source = output_dir()
    model = json.loads((out / "results_model.json").read_text())
    treated = cfg["treated_metro"]
    # New York's average weekly lift over every week after the clean period (all phases).
    phases = model["phases"]
    ny_lift = sum(p["avg_weekly_lift"]["mean"] * p["n_weeks"] for p in phases) / sum(p["n_weeks"] for p in phases)

    panel, weeks = load_panel(cfg)
    controls = [m for m in panel.columns if m != treated]
    if len(controls) < cfg["checks"]["placebo_space_min_places"]:
        # Remove an old result, so the memo never reports a check that did not run this time.
        (out / "results_placebo.json").unlink(missing_ok=True)
        print(f"Placebo in space skipped: {len(controls)} comparison places, it needs at least "
              f"{cfg['checks']['placebo_space_min_places']} to say anything.")
        return
    fit = weeks["is_fit"].to_numpy()
    after = ~weeks["is_clean"].to_numpy()  # every week in a phase

    lifts = {}
    for i, metro in enumerate(controls, start=1):
        pool = [m for m in controls if m != metro]
        y, X = panel[metro].to_numpy(), panel[pool].to_numpy()
        _, w_draws, sigma_draws = fit_synthetic_control(y[fit], X[fit], pool, cfg, progressbar=False)
        cf = counterfactual_draws(X[after], w_draws, sigma_draws, cfg["model"]["seed"])
        lifts[metro] = round(float((y[after] - cf).mean()), 2)
        print(f"[{i}/{len(controls)}] {metro}: average lift over all phase weeks = {lifts[metro]}")

    n_as_large = sum(v >= ny_lift for v in lifts.values())
    rank = 1 + n_as_large  # 1 means New York has the largest lift of all
    results = {
        "data_source": source,
        "treated_lift": round(ny_lift, 2),
        "placebo_lifts": dict(sorted(lifts.items(), key=lambda kv: -kv[1])),
        "treated_rank": rank,
        "n_units": len(lifts) + 1,
        "share_placebos_as_large": round(n_as_large / len(lifts), 3),
    }
    (out / "results_placebo.json").write_text(json.dumps(results, indent=2) + "\n")
    print(f"\n{treated}: lift {ny_lift:.1f}, rank {rank} of {len(lifts) + 1}. "
          f"{n_as_large} of {len(lifts)} placebo places have a lift at least as large.")

    names = [treated] + list(lifts)
    values = [ny_lift] + list(lifts.values())
    order = np.argsort(values)
    fig, ax = plt.subplots(figsize=(9, 0.35 * len(names) + 1.2))
    ax.barh([names[i] for i in order], [values[i] for i in order],
            color=[BLUE if names[i] == treated else GREY for i in order], height=0.6)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("Average weekly lift over all phase weeks (index points)")
    title = "Placebo in space: each place as the pretend launch city"
    ax.set_title(("INVENTED DATA. " if source == "invented" else "") + title, loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "figures" / "05_placebo_space.png", dpi=150)


if __name__ == "__main__":
    main()
