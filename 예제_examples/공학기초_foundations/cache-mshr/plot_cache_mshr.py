"""Plot response cycles and attempted cache lookups from the fixed workload."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from cache_mshr import fixture, simulate


def main() -> None:
    requests, memory, resident = fixture()
    fig, axes = plt.subplots(2, sharex=True, figsize=(8.6, 5.3), layout="constrained")
    fig.patch.set_facecolor("#f8fafc")
    rows = {request.tag: i for i, request in enumerate(requests)}
    response_color = "#154b65"
    outcomes = {
        "miss": ("s", "#315890"),
        "hit": ("D", "#287557"),
        "merge": ("^", "#287557"),
        "entry-full": ("x", "#a34b31"),
        "blocked": ("x", "#a34b31"),
    }
    modes = (("Blocking, one miss in flight", True, 1),
             ("Nonblocking, two miss entries", False, 2))
    for ax, (label, blocking, entries) in zip(axes, modes):
        result = simulate(requests, memory, resident, blocking=blocking, entries=entries)
        ax.set_title(label, loc="left", weight="bold")
        for request, response in ((q, next(r for r in result.responses if r.tag == q.tag))
                                  for q in requests):
            row = rows[request.tag]
            ax.hlines(row, request.issued_at, response.cycle, linewidth=2.1, color="#b9c7d5")
            ax.scatter(response.cycle, row, s=32, color=response_color, zorder=4)
        for lookup in result.lookups:
            marker, color = outcomes[lookup.result]
            ax.scatter(lookup.cycle, rows[lookup.tag], marker=marker, color=color, s=33, zorder=3)
        ax.set(yticks=list(rows.values()), yticklabels=list(rows), ylim=(4.5, -0.5))
        ax.grid(axis="x", color="#dce4eb", lw=0.65)
        ax.spines[["right", "top"]].set_visible(False)

    legend = [
        Line2D([], [], ls="none", marker=marker, color=color, label=label)
        for marker, color, label in [
            ("s", "#315890", "New fetch"), ("D", "#287557", "Hit"),
            ("^", "#287557", "Merge"), ("x", "#a34b31", "Stall"),
            ("o", response_color, "Response"),
        ]
    ]
    axes[0].legend(handles=legend, loc="upper right", ncols=3, fontsize=8)
    axes[1].set(xlabel="Model cycle", xticks=range(0, 21, 2), xlim=(-0.5, 20.8))
    fig.savefig(Path(__file__).with_name("cache-mshr-timeline.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
