"""Fit the synthetic control for New York and write the lift per phase.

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
                      load_config, load_panel, output_dir, phase_names)

BLUE, GREY = "#257de0", "#7a7a7a"


def main():
    cfg = load_config()
    out, source = output_dir()
    panel, weeks = load_panel(cfg)
    treated = cfg["treated_metro"]
    controls = [m for m in panel.columns if m != treated]
    y, X = panel[treated].to_numpy(), panel[controls].to_numpy()
    fit = weeks["is_fit"].to_numpy()
    print(f"{treated} against {len(controls)} comparison places ({', '.join(controls)}); "
          f"{fit.sum()} clean weeks to learn from, {weeks['is_masked'].sum()} masked.")

    # Fit on the clean, unmasked weeks only. Later weeks never inform the weights.
    idata, w_draws, sigma_draws = fit_synthetic_control(y[fit], X[fit], controls, cfg)
    cf = counterfactual_draws(X, w_draws, sigma_draws, cfg["model"]["seed"])
    lift = y - cf  # draws x weeks

    width = cfg["model"]["interval"]
    lo, hi = (1 - width) / 2, (1 + width) / 2
    weekly = pd.DataFrame({
        "week": panel.index.date,
        "phase": weeks["phase"].fillna("clean period").to_numpy(),
        "is_masked": weeks["is_masked"].to_numpy(),
        "actual": y,
        "counterfactual": cf.mean(axis=0),
        "counterfactual_low": np.quantile(cf, lo, axis=0),
        "counterfactual_high": np.quantile(cf, hi, axis=0),
        "lift": lift.mean(axis=0),
        "lift_low": np.quantile(lift, lo, axis=0),
        "lift_high": np.quantile(lift, hi, axis=0),
    })
    weekly.to_csv(out / "weekly_lift.csv", index=False, float_format="%.2f")

    phases = []
    for name in phase_names(weeks):
        rows = (weeks["phase"] == name).to_numpy()
        avg = lift[:, rows].mean(axis=1)  # average weekly lift in this phase, one value per draw
        phases.append({
            "name": name,
            "first_week": str(panel.index[rows][0].date()),
            "last_week": str(panel.index[rows][-1].date()),
            "n_weeks": int(rows.sum()),
            "avg_weekly_lift": interval(avg, width),
            "prob_lift_above_zero": float((avg > 0).mean()),
            # With these two a reader can say "New York was x times what the mix predicts".
            "avg_actual_index": round(float(y[rows].mean()), 1),
            "avg_counterfactual_index": round(float(cf[:, rows].mean()), 1),
        })

    fit_error = y[fit] - cf[:, fit].mean(axis=0)
    weights = dict(zip(controls, w_draws.mean(axis=0).round(3).tolist()))
    results = {
        "data_source": source,
        "units": "index points; 100 = the treated place's average clean, unmasked week",
        "launch_date": cfg["launch_date"],
        "treated_metro": treated,
        "n_controls": len(controls),
        "clean_period": {"first_week": str(panel.index[0].date()),
                         "last_week": str(panel.index[weeks["is_clean"].to_numpy()][-1].date()),
                         "n_weeks_fitted": int(fit.sum()),
                         "n_weeks_masked": int(weeks["is_masked"].sum())},
        "interval_width": width,
        "fit_rmse": round(float(np.sqrt(np.mean(fit_error ** 2))), 2),
        "weights": dict(sorted(weights.items(), key=lambda kv: -kv[1])),
        "diagnostics": diagnostics(idata),
        "phases": phases,
    }
    (out / "results_model.json").write_text(json.dumps(results, indent=2) + "\n")

    print(f"\nDiagnostics: {results['diagnostics']}")
    print(f"{'Phase':<34} {'weeks':>5}  {'average lift [interval]':<26} {'P(>0)':>6}  actual / mix")
    for p in phases:
        a = p["avg_weekly_lift"]
        print(f"{p['name']:<34} {p['n_weeks']:>5}  {a['mean']:6.1f} [{a['low']:6.1f} to {a['high']:6.1f}]   "
              f"{p['prob_lift_above_zero']:6.2f}  {p['avg_actual_index']:.0f} / {p['avg_counterfactual_index']:.0f}")

    plot(weekly, weeks, cfg, treated, out / "figures" / "02_actual_vs_counterfactual.png", source)
    print(f"Saved results to {out.relative_to(out.parents[1])}/")


def shade_and_mark(ax, weeks, cfg):
    """Grey band over masked weeks, a dashed line at each phase start, a dotted line at launch."""
    masked = weeks.index[weeks["is_masked"].to_numpy()]
    if len(masked):
        ax.axvspan(masked[0], masked[-1] + pd.Timedelta(days=6), color=GREY, alpha=0.15, lw=0)
    for p in cfg["phases"]:
        ax.axvline(pd.Timestamp(p["start"]), color=GREY, lw=0.8, ls="--")
    ax.axvline(pd.Timestamp(cfg["launch_date"]), color="black", lw=1, ls=":")


def plot(weekly, weeks, cfg, treated, path, source):
    w = weekly.assign(week=pd.to_datetime(weekly["week"]))
    pct = int(cfg["model"]["interval"] * 100)
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True,
                                      gridspec_kw={"height_ratios": [3, 2]})
    top.fill_between(w["week"], w["counterfactual_low"], w["counterfactual_high"], color=GREY, alpha=0.25, lw=0)
    top.plot(w["week"], w["counterfactual"], color=GREY, lw=1.5, ls="--", label=f"Synthetic {treated} ({pct}% interval)")
    top.plot(w["week"], w["actual"], color=BLUE, lw=2, label=f"Actual {treated}")
    top.set_ylabel("Search interest\n(100 = average clean week)")
    top.legend(frameon=False, loc="upper left")
    bottom.fill_between(w["week"], w["lift_low"], w["lift_high"], color=BLUE, alpha=0.2, lw=0)
    bottom.plot(w["week"], w["lift"], color=BLUE, lw=1.5)
    bottom.axhline(0, color="black", lw=0.8)
    bottom.set_ylabel("Actual minus synthetic")
    for ax in (top, bottom):
        shade_and_mark(ax, weeks, cfg)
        ax.spines[["top", "right"]].set_visible(False)
    # Number the phases at the top, so the dashed lines can be matched to the results table.
    for i, p in enumerate(cfg["phases"], start=1):
        top.annotate(str(i), (pd.Timestamp(p["start"]), 1.0), xycoords=("data", "axes fraction"),
                     xytext=(3, -12), textcoords="offset points", fontsize=9, color=GREY)
    title = (f"{treated} and its synthetic control, fitted on the clean weeks before phase 1\n"
             "Grey band: masked weeks. Dashed lines: phase starts 1 to 4. Dotted line: launch date")
    if source == "invented":
        title = "INVENTED DATA. " + title
    top.set_title(title, loc="left", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


if __name__ == "__main__":
    main()
