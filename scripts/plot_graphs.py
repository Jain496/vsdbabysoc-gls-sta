#!/usr/bin/env python3
"""4 graphs: worst setup, worst hold, WNS, TNS vs corner - reference vs mine. Run from the project root."""
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ref = pd.read_csv("results/ref/summary.csv"); mine = pd.read_csv("results/mine/summary.csv")
FOCUS = "ss_100C_1v40"
plots = [("worst_setup", "Worst setup slack (ns)"), ("worst_hold", "Worst hold slack (ns)"),
         ("wns_setup", "Setup WNS (ns)"), ("tns_setup", "Setup TNS (ns)")]
for col, title in plots:
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(ref["corner"], ref[col], "o-", label="Reference (10 ns, no uncertainty)")
    ax.plot(mine["corner"], mine[col], "s--", label="Mine (13.50 ns, unc. 0.15/0.10)")
    if FOCUS in list(ref["corner"]):
        ax.axvline(list(ref["corner"]).index(FOCUS), color="grey", ls=":", label=f"focus: {FOCUS}")
    ax.axhline(0, color="k", lw=0.8)
    ax.set_title(f"{title} vs PVT corner"); ax.set_ylabel(title); ax.set_xlabel("Corner")
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right"); ax.grid(alpha=.3); ax.legend()
    fig.tight_layout(); fig.savefig(f"images/graphs/{col}.png", dpi=150); plt.close(fig)
print("Graphs saved in images/graphs/")
