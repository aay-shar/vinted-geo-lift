"""First look at the data: every place in one chart, and a table for the go / no-go call.

Usage:  python src/plot_raw.py
Reads:  data_interim/trends_long.csv (written by src/read_trends.py)
Writes: outputs/<data source>/figures/01_raw_series.png
"""

import json
import tomllib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files only; no window needed
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BLUE, GREY = "#257de0", "#9a9a9a"


def main():
    with open(ROOT / "config.toml", "rb") as f:
        cfg = tomllib.load(f)
    source = json.loads((ROOT / "data_interim/source.json").read_text())["data_source"]
    figdir = ROOT / "outputs" / source / "figures"
    figdir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(ROOT / "data_interim/trends_long.csv", dtype=str)
    df["week"] = pd.to_datetime(df["week"])
    df["low"] = df["value_text"].isin(["0", "<1"])
    # For the picture only, "<1" is drawn as 0.5. dbt does the same in stg_trends.
    df["value"] = pd.to_numeric(df["value_text"].replace("<1", "0.5"), errors="coerce")
    # The clean, unmasked weeks: before the first phase, and outside every masked range.
    # The go / no-go table and the model's low-share rule both use these weeks.
    first_phase = pd.Timestamp(cfg["phases"][0]["start"])
    df["masked"] = False
    for m in cfg.get("masked", []):
        df.loc[df["week"].between(pd.Timestamp(m["start"]), pd.Timestamp(m["end"])), "masked"] = True
    df["clean"] = (df["week"] < first_phase) & ~df["masked"]
    treated = cfg["treated_metro"]

    fig, ax = plt.subplots(figsize=(9, 4.5))
    for metro, s in df.groupby("metro"):
        if metro != treated:
            ax.plot(s["week"], s["value"], color=GREY, lw=1, alpha=0.7)
    s = df[df["metro"] == treated]
    ax.plot(s["week"], s["value"], color=BLUE, lw=2, label=treated)
    ax.plot([], [], color=GREY, lw=1, label="Comparison places")
    for m in cfg.get("masked", []):
        ax.axvspan(pd.Timestamp(m["start"]), pd.Timestamp(m["end"]), color=GREY, alpha=0.15, lw=0)
    for p in cfg["phases"]:
        ax.axvline(pd.Timestamp(p["start"]), color=GREY, lw=0.8, ls="--")
    ax.axvline(pd.Timestamp(cfg["launch_date"]), color="black", lw=1, ls=":")
    ax.set_ylabel("Trends value\n(each place: its highest week = 100)")
    ax.set_xlabel("Week (grey band: masked weeks; dashed: phase starts; dotted: launch date)")
    ax.legend(frameon=False, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = figdir / "01_raw_series.png"
    fig.savefig(out, dpi=150)
    print(f"Saved {out.relative_to(ROOT)}")

    # The go / no-go numbers: how often each place is 0 or "<1" in the clean weeks.
    clean = df[df["clean"]]
    table = clean.groupby("metro").agg(
        clean_weeks=("week", "nunique"),
        share_zero_or_below_one=("low", "mean"),
        median_value=("value", "median"),
    ).sort_values("share_zero_or_below_one")
    table["share_zero_or_below_one"] = table["share_zero_or_below_one"].round(2)
    print("\nClean, unmasked weeks, per place:")
    print(table.to_string())
    if treated in table.index:
        ny = table.loc[treated]
        print(f"\n{treated}: {ny['share_zero_or_below_one']:.0%} of clean weeks are 0 or <1, "
              f"median {ny['median_value']:.1f}.")
    else:
        print(f"\n{treated} is not in the map. Check the spelling against config.toml.")


if __name__ == "__main__":
    main()
