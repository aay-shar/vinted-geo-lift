"""Check 1, pre-period holdout: can the model predict weeks it has not seen?

We fit on all pre-launch weeks except the last few, then predict those weeks.
Nothing happened in them, so the gap between actual and predicted is pure model
error. If the intervals cover the actual values and the average gap is small next
to the lift, the model's own error cannot explain the lift.

Usage:  python src/check_holdout.py
Writes: outputs/<data source>/results_holdout.json
        outputs/<data source>/figures/03_holdout.png
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from sc_model import counterfactual_draws, fit_synthetic_control, interval, load_config, load_panel, output_dir

BLUE, GREY = "#257de0", "#7a7a7a"


def main():
    cfg = load_config()
    out, source = output_dir()
    n_hold = cfg["checks"]["holdout_weeks"]
    panel, is_post = load_panel(cfg, holdout_weeks=n_hold)
    treated = cfg["treated_metro"]
    controls = [m for m in panel.columns if m != treated]

    pre = panel[~is_post]
    train, test = pre.iloc[:-n_hold], pre.iloc[-n_hold:]
    _, w_draws, sigma_draws = fit_synthetic_control(
        train[treated].to_numpy(), train[controls].to_numpy(), controls, cfg)
    cf = counterfactual_draws(test[controls].to_numpy(), w_draws, sigma_draws, cfg["model"]["seed"])
    actual = test[treated].to_numpy()

    width = cfg["model"]["interval"]
    low, high = np.quantile(cf, [(1 - width) / 2, (1 + width) / 2], axis=0)
    gap = actual - cf  # should be centred on zero: nothing happened in these weeks
    results = {
        "data_source": source,
        "holdout_weeks": n_hold,
        "holdout_start": str(test.index[0].date()),
        "weeks_inside_interval": int(((actual >= low) & (actual <= high)).sum()),
        "avg_gap": interval(gap.mean(axis=1), width),
        "mean_abs_error": round(float(np.mean(np.abs(actual - cf.mean(axis=0)))), 2),
    }
    (out / "results_holdout.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    a = results["avg_gap"]
    print(f"\n{results['weeks_inside_interval']} of {n_hold} held-back weeks fall inside the "
          f"{int(width * 100)}% interval. Average gap {a['mean']:.1f} index points "
          f"(interval {a['low']:.1f} to {a['high']:.1f}). Compare its size with the lift.")

    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(pre.index, pre[treated], color=BLUE, lw=2, label=f"Actual {treated}")
    ax.fill_between(test.index, low, high, color=GREY, alpha=0.3, lw=0, label=f"Prediction ({int(width * 100)}% interval)")
    ax.plot(test.index, cf.mean(axis=0), color=GREY, ls="--", lw=1.5)
    ax.axvline(test.index[0], color="black", lw=1, ls=":")
    ax.set_ylabel("Search interest\n(100 = average training week)")
    title = f"Holdout check: the last {n_hold} pre-launch weeks were not used in the fit"
    ax.set_title(("INVENTED DATA. " if source == "invented" else "") + title, loc="left", fontsize=11)
    ax.legend(frameon=False, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "figures" / "03_holdout.png", dpi=150)


if __name__ == "__main__":
    main()
