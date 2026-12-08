"""Check 3, sensitivity: does the result hang on one comparison place, or on the masked weeks?

(a) Leave one out: drop each comparison place in turn, refit, and compare the phase
    lifts. With only a few places, one of them can carry the whole mix; this shows it.
    Skipped below three places, because two refits of one place each say nothing.
(b) Mask included: refit with the masked weeks put back into the fit and the index
    base, and compare the phase lifts with the main run.

Usage:  python src/check_sensitivity.py      (run src/fit_model.py first)
Writes: outputs/<data source>/results_sensitivity.json
"""

import json
import logging

from sc_model import (counterfactual_draws, diagnostics, fit_synthetic_control, load_config, load_panel,
                      output_dir, phase_names, rebase)


def phase_lifts(panel, weeks, treated, controls, fit_rows, cfg):
    """Refit on fit_rows with these controls; return each phase's average weekly lift and the diagnostics."""
    indexed = rebase(panel, fit_rows)
    y, X = indexed[treated].to_numpy(), indexed[controls].to_numpy()
    idata, w_draws, sigma_draws = fit_synthetic_control(y[fit_rows], X[fit_rows], controls, cfg, progressbar=False)
    lift = y - counterfactual_draws(X, w_draws, sigma_draws, cfg["model"]["seed"])
    lifts = {name: round(float(lift[:, (weeks["phase"] == name).to_numpy()].mean()), 1)
             for name in phase_names(weeks)}
    return lifts, diagnostics(idata)


def main():
    logging.getLogger("pymc").setLevel(logging.WARNING)  # short output instead of sampler logs
    cfg = load_config()
    out, source = output_dir()
    model = json.loads((out / "results_model.json").read_text())
    main_lifts = {p["name"]: round(p["avg_weekly_lift"]["mean"], 1) for p in model["phases"]}

    panel, weeks = load_panel(cfg)
    treated = cfg["treated_metro"]
    controls = [m for m in panel.columns if m != treated]
    fit = weeks["is_fit"].to_numpy()
    names = phase_names(weeks)
    results = {"data_source": source, "main_run": main_lifts, "fits": []}

    print("Average weekly lift per phase (index points). Phases:")
    for i, n in enumerate(names, start=1):
        print(f"  {i}. {n}")
    print(f"{'Run':<36}" + "".join(f"{'Phase ' + str(i):>16}" for i in range(1, len(names) + 1)))
    print(f"{'Main run':<36}" + "".join(f"{main_lifts[n]:>16.1f}" for n in names))

    # (a) Leave one comparison place out in turn.
    if len(controls) < 3:
        print(f"Leave-one-out skipped: {len(controls)} comparison places, it needs at least 3.")
    else:
        results["leave_one_out"] = {}
        for left_out in controls:
            pool = [m for m in controls if m != left_out]
            lifts, diag = phase_lifts(panel, weeks, treated, pool, fit, cfg)
            results["leave_one_out"][left_out] = lifts
            results["fits"].append(diag)
            print(f"{'Without ' + left_out:<36}" + "".join(f"{lifts[n]:>16.1f}" for n in names))
        runs = list(results["leave_one_out"].values()) + [main_lifts]
        results["range_by_phase"] = {n: [min(r[n] for r in runs), max(r[n] for r in runs)] for n in names}
        print(f"{'Range, with leave-one-out':<36}"
              + "".join(f"{'%.1f to %.1f' % tuple(results['range_by_phase'][n]):>16}" for n in names))

    # (b) Put the masked weeks back into the fit and the index base.
    with_mask = weeks["is_clean"].to_numpy()
    if weeks["is_masked"].any():
        lifts, diag = phase_lifts(panel, weeks, treated, controls, with_mask, cfg)
        results["masked_included"] = lifts
        results["fits"].append(diag)
        print(f"{'Masked weeks included':<36}" + "".join(f"{lifts[n]:>16.1f}" for n in names))
    else:
        print("No masked weeks in config.toml, so there is nothing to put back.")

    results["max_r_hat"] = max([d["max_r_hat"] for d in results["fits"]], default=None)
    results["divergences"] = sum(d["divergences"] for d in results["fits"])
    (out / "results_sensitivity.json").write_text(json.dumps(results, indent=2) + "\n")
    print(f"Sampler, all {len(results['fits'])} refits: largest R-hat {results['max_r_hat']}, "
          f"divergences {results['divergences']}")


if __name__ == "__main__":
    main()
