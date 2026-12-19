"""All-nine-algorithm summary chart (Person 5, uses Ahmed's output folder).

Four separate panels - never one shared axis for seconds, nodes and minutes.
Input: the rows of results/tables/all_algorithms_comparison.csv.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {"UNINFORMED": "#64748b", "INFORMED": "#2563eb", "LOCAL": "#ea580c"}


def _num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def draw_all_algorithms_summary(rows, out_dir="results/graphs", filename="all_algorithms_summary.png"):
    labels = [r["algorithm"] if r["variant"] in ("-", "") or r["category"] == "LOCAL"
              else f"{r['algorithm']} {r['variant']}" for r in rows]
    labels = [l.replace("SIMULATED ANNEALING", "SA").replace("HILL CLIMBING", "HC")
               .replace("GENETIC ALGORITHM", "GA").replace("GREEDY", "Greedy") for l in labels]
    colors = [COLORS[r["category"]] for r in rows]

    fig, axes = plt.subplots(2, 2, figsize=(17, 11))
    panels = [
        ("Trip cost (exact minutes, lower is better)", "cost_minutes_exact", "minutes", False),
        ("Runtime (seconds, log scale)", "execution_time_s", "seconds", True),
        ("Memory proxy (graph search: peak frontier nodes; local search: peak candidates held)",
         "memory_proxy", "count", False),
        ("Search effort (graph: nodes expanded; local: objective evaluations)", None, "count", True),
    ]
    for ax, (title, key, unit, log) in zip(axes.flat, panels):
        if key is None:
            values = [_num(r["nodes_expanded"]) if r["category"] != "LOCAL" else _num(r["evaluations"])
                      for r in rows]
        else:
            values = [_num(r[key]) for r in rows]
        xs = [i for i, v in enumerate(values) if v is not None]
        ys = [values[i] for i in xs]
        bars = ax.bar(xs, ys, color=[colors[i] for i in xs], edgecolor="black")
        for i, b in zip(xs, bars):
            if rows[i]["category"] == "LOCAL":
                b.set_hatch("//")
        if key == "cost_minutes_exact":     # best-worst whiskers for the stochastic methods
            for i in xs:
                r = rows[i]
                lo, hi = _num(r["best_cost_minutes"]), _num(r["worst_cost_minutes"])
                if lo is not None and hi is not None:
                    ax.plot([i, i], [lo, hi], color="black", linewidth=2)
                    ax.scatter([i, i], [lo, hi], color="black", s=18, zorder=3)
        for i, v in zip(xs, ys):
            ax.text(i, v, f"{v:.3g}", ha="center", va="bottom", fontsize=8)
        if log:
            ax.set_yscale("log")
        if key == "cost_minutes_exact":      # zoom: all trips are 120-140 min, a 0-based axis hides the gaps
            ax.set_ylim(min(ys) - 10, max(ys) + 6)
            ax.set_ylabel("minutes (axis does not start at 0)")
        ax.set_title(title, fontsize=10, fontweight="bold")
        if key != "cost_minutes_exact":
            ax.set_ylabel(unit)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
        ax.grid(axis="y", alpha=0.3)

    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in COLORS.values()]
    fig.legend(handles, ["Uninformed (Phase I)", "Informed (Greedy / A*)",
                         "Local search (mean of all seeds; hatched; whiskers = best..worst)"],
               loc="lower center", ncol=3, fontsize=10)
    fig.suptitle("All nine algorithms - AI Theme Park Trip Optimizer (Phase II)",
                 fontsize=15, fontweight="bold")
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / filename, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out / filename
