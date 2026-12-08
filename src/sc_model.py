"""Shared code for the Bayesian synthetic control: settings, data, the model, summaries.

A synthetic control builds a stand-in for New York out of other metros. Before
launch, we find the weighted mix of comparison metros that tracks New York's
search interest. After launch, the same mix shows what New York would probably
have looked like without the launch. The gap between the actual series and the
mix is the estimated lift.
"""

import json
import tomllib
from pathlib import Path

import arviz as az
import duckdb
import numpy as np
import pandas as pd
import pymc as pm

ROOT = Path(__file__).resolve().parents[1]


def load_config():
    with open(ROOT / "config.toml", "rb") as f:
        return tomllib.load(f)


def output_dir():
    """outputs/real or outputs/invented, so invented results never mix with real ones."""
    source = json.loads((ROOT / "data_interim/source.json").read_text())["data_source"]
    out = ROOT / "outputs" / source
    (out / "figures").mkdir(parents=True, exist_ok=True)
    return out, source


def load_panel(cfg):
    """Weekly index from dbt (trends_indexed): one column per place, 100 = its own average
    clean, unmasked week. Also returns a table with one row per week: phase (empty in
    the clean period), is_clean, is_masked and is_fit (clean and not masked: the weeks
    the model learns from)."""
    con = duckdb.connect(str(ROOT / "data_interim/vinted.duckdb"), read_only=True)
    long = con.sql("""
        select week, metro, interest_index, is_low, phase_order, phase, is_clean, is_masked
        from trends_indexed order by week, metro
    """).df()
    con.close()
    wide = long.pivot(index="week", columns="metro", values="interest_index")
    wide.index = pd.to_datetime(wide.index)
    low = long.pivot(index="week", columns="metro", values="is_low")
    weeks = long.groupby("week")[["phase_order", "phase", "is_clean", "is_masked"]].first()
    weeks.index = pd.to_datetime(weeks.index)
    weeks["is_fit"] = weeks["is_clean"] & ~weeks["is_masked"]

    treated = cfg["treated_metro"]
    if treated not in wide.columns:
        raise SystemExit(f"treated_metro '{treated}' is not in the panel. Metros found: {', '.join(wide.columns)}")
    low_share = low[weeks["is_fit"].to_numpy()].mean()
    if low_share[treated] > cfg["max_low_share"]:
        raise SystemExit(f"{treated} is 0 or <1 in {low_share[treated]:.0%} of clean weeks. "
                         "See the go / no-go step for the fallbacks.")
    sparse = [m for m in low_share.index if m != treated and low_share[m] > cfg["max_low_share"]]
    if sparse:
        print(f"Left out (mostly 0 or <1 in the clean weeks): {', '.join(sparse)}")
    wide = wide.drop(columns=sparse + [m for m in cfg["exclude_metros"] if m in wide.columns])
    return wide, weeks


def rebase(panel, base_rows):
    """Re-index so that 100 = each place's average over base_rows (a True/False per week).

    dbt's index uses every clean, unmasked week as its base. The checks must not let
    weeks they hold back into that base, so they rebase on their own training weeks.
    The index is the value times a constant, so dividing it by its own average over
    base_rows gives exactly 100 x value / that average."""
    return 100 * panel / panel[np.asarray(base_rows)].mean()


def phase_names(weeks):
    """Phase names in date order."""
    return weeks.dropna(subset=["phase"]).sort_values("phase_order")["phase"].unique().tolist()


def fit_synthetic_control(y_pre, X_pre, control_names, cfg, progressbar=True):
    """Bayesian synthetic control: y_pre ~ Normal(mix, sigma percent of mix), mix = X_pre @ w.
    Fitted on the training weeks only (normally the clean, unmasked weeks).

    w are the weights of the comparison metros. A Dirichlet prior keeps every weight
    between 0 and 1 and makes them sum to 1, so the stand-in is a true weighted
    average and never an extrapolation. With all Dirichlet parameters equal to 1,
    every such set of weights is equally likely before we see the data.
    """
    m = cfg["model"]
    with pm.Model(coords={"control": control_names}):
        w = pm.Dirichlet("w", a=np.ones(len(control_names)), dims="control")
        # Weekly noise as a percent of the level. Trends noise grows with the level, so a
        # week at 300 is allowed three times the noise of a week at 100.
        # HalfNormal(10) says: most likely under 10 percent, rarely above 25.
        sigma = pm.HalfNormal("sigma", sigma=10)
        mix = pm.math.dot(X_pre, w)
        pm.Normal("y", mu=mix, sigma=sigma * mix / 100, observed=y_pre)
        # target_accept 0.95 makes the sampler take smaller steps. Weights close to zero
        # are a tight corner for it, and smaller steps avoid divergences there.
        idata = pm.sample(draws=m["draws"], tune=m["tune"], chains=m["chains"], target_accept=0.95,
                          random_seed=m["seed"], progressbar=progressbar)
    w_draws = idata.posterior["w"].values.reshape(-1, len(control_names))
    sigma_draws = idata.posterior["sigma"].values.reshape(-1)
    return idata, w_draws, sigma_draws


def counterfactual_draws(X, w_draws, sigma_draws, seed):
    """Draws of what the treated series would have been: the weighted mix plus weekly noise
    of sigma percent. Returns an array of shape (draws, weeks)."""
    rng = np.random.default_rng(seed)
    mix = w_draws @ X.T
    return mix + rng.normal(0.0, 1.0, size=mix.shape) * sigma_draws[:, None] * mix / 100


def interval(draws, width):
    """Mean and equal-tailed credible interval of a 1-D array of draws."""
    low, high = np.quantile(draws, [(1 - width) / 2, (1 + width) / 2])
    return {"mean": float(np.mean(draws)), "low": float(low), "high": float(high)}


def diagnostics(idata):
    """Numbers that say whether the sampler worked. R-hat near 1.00 means the chains agree;
    a large effective sample size (ESS) means enough independent draws; divergences should be 0."""
    summary = az.summary(idata)
    return {
        "max_r_hat": round(float(summary["r_hat"].max()), 3),
        "min_ess_bulk": int(summary["ess_bulk"].min()),
        "divergences": int(idata.sample_stats["diverging"].values.sum()),
    }
