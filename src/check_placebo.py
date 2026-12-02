"""Check 2, placebo in space: does New York stand out from metros that had no campaign?

We pretend, one at a time, that each comparison metro was the launch city, and run
the same model with the other comparison metros as its pool. New York is left out
of every pool. If New York's lift is larger than almost all of these placebo lifts,
it is unlikely to be the noise that any metro shows.

Usage:  python src/check_placebo.py      (run src/fit_model.py first)
Writes: outputs/<data source>/results_placebo.json
        outputs/<data source>/figures/04_placebo.png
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
    logging.getLogger("pymc").setLevel(logging.WARNING)  # one line per metro instead of sampler logs
    cfg = load_config()
    out, source = output_dir()
    k = cfg["checks"]["placebo_window_weeks"]
    model = json.loads((out / "results_model.json").read_text())
    treated = cfg["treated_metro"]
    ny_lift = model["windows"][str(k)]["avg_weekly_lift"]["mean"]

    panel, is_post = load_panel(cfg)
    controls = [m for m in panel.columns if m != treated]
    first_k = np.flatnonzero(is_post)[:k]

    lifts = {}
    for i, metro in enumerate(controls, start=1):
        pool = [m for m in controls if m != metro]
        y, X = panel[metro].to_numpy(), panel[pool].to_numpy()
        _, w_draws, sigma_draws = fit_synthetic_control(y[~is_post], X[~is_post], pool, cfg, progressbar=False)
        cf = counterfactual_draws(X[first_k], w_draws, sigma_draws, cfg["model"]["seed"])
        lifts[metro] = round(float((y[first_k] - cf).mean()), 2)
        print(f"[{i}/{len(controls)}] {metro}: average lift over {k} weeks = {lifts[metro]}")

    n_as_large = sum(v >= ny_lift for v in lifts.values())
    rank = 1 + n_as_large  # 1 means New York has the largest lift of all
    results = {
        "data_source": source,
        "window_weeks": k,
        "treated_lift": round(ny_lift, 2),
        "placebo_lifts": dict(sorted(lifts.items(), key=lambda kv: -kv[1])),
        "treated_rank": rank,
        "n_units": len(lifts) + 1,
        "share_placebos_as_large": round(n_as_large / len(lifts), 3),
    }
    (out / "results_placebo.json").write_text(json.dumps(results, indent=2) + "\n")
    print(f"\n{treated}: lift {ny_lift:.1f}, rank {rank} of {len(lifts) + 1}. "
          f"{n_as_large} of {len(lifts)} placebo metros have a lift at least as large.")

    names = [treated] + list(lifts)
    values = [ny_lift] + list(lifts.values())
    order = np.argsort(values)
    fig, ax = plt.subplots(figsize=(9, 0.35 * len(names) + 1.2))
    ax.barh([names[i] for i in order], [values[i] for i in order],
            color=[BLUE if names[i] == treated else GREY for i in order], height=0.6)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel(f"Average weekly lift, first {k} weeks after launch (index points)")
    title = "Placebo check: each metro as the pretend launch city"
    ax.set_title(("INVENTED DATA. " if source == "invented" else "") + title, loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "figures" / "04_placebo.png", dpi=150)


if __name__ == "__main__":
    main()
