"""
Pooled vs split packing stations: formula and simulation side by side.

Run:  python run_analysis.py
Writes charts to images/ and tables to results/.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.queueing import pooled_wait, split_wait, utilization
from src.simulation import run

HERE = Path(__file__).parent
IMG = HERE / "images"
RES = HERE / "results"
IMG.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Scenario (all times in minutes)
# ---------------------------------------------------------------------------
ARRIVAL_RATE = 5.0   # parcels per minute coming off picking
SERVICE_RATE = 3.0   # parcels per minute ONE packer can handle (20 s each)
N_STATIONS = 2
CVA = 0.0            # batch release: parcels arrive at a fixed interval
CVP_VALUES = np.round(np.arange(0, 2.01, 0.25), 2)

POOLED, SPLIT = "#257de0", "#f47230"  # categorical slots 1-2 (CVD-validated)

plt.rcParams.update({
    "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#9c9c9c", "axes.grid": True, "grid.color": "#e6e6e6",
    "grid.linewidth": 0.8, "axes.axisbelow": True,
})


def sweep_variability():
    rows = []
    for cvp in CVP_VALUES:
        sim_p, sim_s = run(ARRIVAL_RATE, SERVICE_RATE, N_STATIONS, CVA, cvp)
        rows.append({
            "cv_packing": cvp,
            "formula_pooled_min": pooled_wait(ARRIVAL_RATE, SERVICE_RATE, N_STATIONS, CVA, cvp),
            "formula_split_min": split_wait(ARRIVAL_RATE, SERVICE_RATE, N_STATIONS, CVA, cvp),
            "sim_pooled_min": sim_p.mean_wait,
            "sim_split_min": sim_s.mean_wait,
            "sim_pooled_p95_min": sim_p.p95_wait,
            "sim_split_p95_min": sim_s.p95_wait,
            "pooled_started_out_of_order_pct": 100 * sim_p.started_out_of_order_share,
            "split_started_out_of_order_pct": 100 * sim_s.started_out_of_order_share,
            "pooled_finished_out_of_order_pct": 100 * sim_p.finished_out_of_order_share,
            "split_finished_out_of_order_pct": 100 * sim_s.finished_out_of_order_share,
        })
    return pd.DataFrame(rows)


def sweep_utilization(cvp=1.0):
    rows = []
    for rate in np.linspace(3.0, 5.7, 10):
        u = utilization(rate, SERVICE_RATE, N_STATIONS)
        sim_p, sim_s = run(rate, SERVICE_RATE, N_STATIONS, CVA, cvp)
        rows.append({
            "arrival_rate": rate, "utilization_pct": 100 * u,
            "formula_pooled_min": pooled_wait(rate, SERVICE_RATE, N_STATIONS, CVA, cvp),
            "formula_split_min": split_wait(rate, SERVICE_RATE, N_STATIONS, CVA, cvp),
            "sim_pooled_min": sim_p.mean_wait, "sim_split_min": sim_s.mean_wait,
        })
    return pd.DataFrame(rows)


def plot_pair(df, x, xlabel, title, path, xfmt=None):
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
    for key, color, label in [("pooled", POOLED, "Pooled: 1 line, 2 stations"),
                              ("split", SPLIT, "Split: 2 lines, 1 station each")]:
        ax.plot(df[x], df[f"formula_{key}_min"], color=color, lw=2, label=f"{label}: formula")
        ax.plot(df[x], df[f"sim_{key}_min"], "o", ms=8, color=color, mec="white", mew=2,
                label=f"{label}: simulation")
        last = df.iloc[-1]
        ax.annotate(key, (last[x], last[f"formula_{key}_min"]), xytext=(6, 0),
                    textcoords="offset points", va="center", color="#333333")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Average wait in queue (minutes)")
    ax.set_title(title, loc="left", fontsize=12)
    if xfmt:
        ax.xaxis.set_major_formatter(xfmt)
    ax.legend(frameon=False, fontsize=9)
    ax.text(0, -0.2, "Simulated: 200,000 synthetic parcels per point. Packing times are gamma-distributed.",
            transform=ax.transAxes, fontsize=8, color="#6b6b6b")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    var = sweep_variability()
    util = sweep_utilization()
    var.round(4).to_csv(RES / "variability_sweep.csv", index=False)
    util.round(4).to_csv(RES / "utilization_sweep.csv", index=False)

    u = utilization(ARRIVAL_RATE, SERVICE_RATE, N_STATIONS)
    plot_pair(var, "cv_packing",
              "Variability of packing time (CV: 0 = every parcel takes exactly 20 s)",
              f"Same packers, same capacity: splitting the line about doubles the wait ({u:.0%} busy)",
              IMG / "wait_vs_variability.png")
    plot_pair(util, "utilization_pct", "Utilization of the packers (%)",
              "Waits climb sharply past ~80% utilization, faster for the split layout (CV = 1)",
              IMG / "wait_vs_utilization.png",
              xfmt=plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))

    row = var[var.cv_packing == 1.0].iloc[0]
    print("Scenario: 5 parcels/min, 2 packers at 3 parcels/min each, regular arrivals, CVp = 1")
    print(f"  Average wait  pooled {row.sim_pooled_min:.2f} min | split {row.sim_split_min:.2f} min")
    print(f"  95th pct wait pooled {row.sim_pooled_p95_min:.2f} min | split {row.sim_split_p95_min:.2f} min")
    print(f"  Started out of order  pooled {row.pooled_started_out_of_order_pct:.1f}% | split {row.split_started_out_of_order_pct:.1f}%")
    print(f"  Finished out of order pooled {row.pooled_finished_out_of_order_pct:.1f}% | split {row.split_finished_out_of_order_pct:.1f}%")
    print(f"Charts in {IMG}, tables in {RES}")


if __name__ == "__main__":
    main()
