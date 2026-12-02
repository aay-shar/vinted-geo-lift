"""Fit the synthetic control for New York and write the lift estimates.

Usage:  python src/fit_model.py
Writes: outputs/<data source>/results_model.json
        outputs/<data source>/weekly_lift.csv
        outputs/<data source>/figures/02_actual_vs_counterfactual.png
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from sc_model import (counterfactual_draws, diagnostics, fit_synthetic_control, interval,
                      load_config, load_panel, output_dir)

BLUE, GREY = "#257de0", "#7a7a7a"


def main():
    cfg = load_config()
    out, source = output_dir()
    panel, is_post = load_panel(cfg)
    treated = cfg["treated_metro"]
    controls = [m for m in panel.columns if m != treated]
    y, X = panel[treated].to_numpy(), panel[controls].to_numpy()
    print(f"{treated} against {len(controls)} comparison metros; "
          f"{(~is_post).sum()} weeks before launch, {is_post.sum()} after.")

    # Fit on pre-launch weeks only. The post-launch weeks never inform the weights.
    idata, w_draws, sigma_draws = fit_synthetic_control(y[~is_post], X[~is_post], controls, cfg)
    cf = counterfactual_draws(X, w_draws, sigma_draws, cfg["model"]["seed"])
    lift = y - cf  # draws x weeks

    width = cfg["model"]["interval"]
    lo, hi = (1 - width) / 2, (1 + width) / 2
    weekly = pd.DataFrame({
        "week": panel.index.date,
        "post_launch": is_post,
        "actual": y,
        "counterfactual": cf.mean(axis=0),
        "counterfactual_low": np.quantile(cf, lo, axis=0),
        "counterfactual_high": np.quantile(cf, hi, axis=0),
        "lift": lift.mean(axis=0),
        "lift_low": np.quantile(lift, lo, axis=0),
        "lift_high": np.quantile(lift, hi, axis=0),
    })
    weekly.to_csv(out / "weekly_lift.csv", index=False, float_format="%.2f")

    post_lift = lift[:, is_post]
    windows = {}
    for k in cfg["windows"]:
        if post_lift.shape[1] < k:
            print(f"Only {post_lift.shape[1]} weeks after launch; skipping the {k}-week window.")
            continue
        avg = post_lift[:, :k].mean(axis=1)  # average weekly lift, one value per draw
        windows[str(k)] = {
            "avg_weekly_lift": interval(avg, width),
            "cumulative_lift": interval(post_lift[:, :k].sum(axis=1), width),
            "prob_lift_above_zero": float((avg > 0).mean()),
        }

    pre_error = y[~is_post] - cf[:, ~is_post].mean(axis=0)
    weights = dict(zip(controls, w_draws.mean(axis=0).round(3).tolist()))
    results = {
        "data_source": source,
        "units": "index points; 100 = the treated metro's average pre-launch week",
        "launch_date": cfg["launch_date"],
        "first_post_week": str(panel.index[is_post][0].date()),
        "treated_metro": treated,
        "n_controls": len(controls),
        "n_pre_weeks": int((~is_post).sum()),
        "n_post_weeks": int(is_post.sum()),
        "interval_width": width,
        "pre_launch_rmse": round(float(np.sqrt(np.mean(pre_error ** 2))), 2),
        "weights": dict(sorted(weights.items(), key=lambda kv: -kv[1])),
        "diagnostics": diagnostics(idata),
        "windows": windows,
    }
    (out / "results_model.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({"diagnostics": results["diagnostics"], "windows": windows}, indent=2))

    plot(weekly, cfg, treated, out / "figures" / "02_actual_vs_counterfactual.png", source)
    print(f"Saved results to {out.relative_to(out.parents[1])}/")


def plot(weekly, cfg, treated, path, source):
    w = weekly.assign(week=pd.to_datetime(weekly["week"]))
    launch = pd.Timestamp(cfg["launch_date"])
    pct = int(cfg["model"]["interval"] * 100)
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True,
                                      gridspec_kw={"height_ratios": [3, 2]})
    top.fill_between(w["week"], w["counterfactual_low"], w["counterfactual_high"], color=GREY, alpha=0.25, lw=0)
    top.plot(w["week"], w["counterfactual"], color=GREY, lw=1.5, ls="--", label=f"Synthetic {treated} ({pct}% interval)")
    top.plot(w["week"], w["actual"], color=BLUE, lw=2, label=f"Actual {treated}")
    top.set_ylabel("Search interest\n(100 = average pre-launch week)")
    top.legend(frameon=False, loc="upper left")
    bottom.fill_between(w["week"], w["lift_low"], w["lift_high"], color=BLUE, alpha=0.2, lw=0)
    bottom.plot(w["week"], w["lift"], color=BLUE, lw=1.5)
    bottom.axhline(0, color="black", lw=0.8)
    bottom.set_ylabel("Actual minus synthetic")
    for ax in (top, bottom):
        ax.axvline(launch, color="black", lw=1, ls=":")
        ax.spines[["top", "right"]].set_visible(False)
    title = f"{treated}: actual search interest and its synthetic control"
    if source == "invented":
        title = "INVENTED DATA. " + title
    top.set_title(title, loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


if __name__ == "__main__":
    main()
