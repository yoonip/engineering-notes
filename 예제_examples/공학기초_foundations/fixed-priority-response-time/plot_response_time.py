"""Draw synchronous schedules directly from the dispatch trace."""

from itertools import groupby
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from response_time import DEADLINE, HIGHER, TARGET_EXECUTION, TARGET_PERIOD, simulate


NAMES = ("H1", "H2", "L-lock", "Target")
COLORS = dict(zip(NAMES, ("#234a76", "#5084a1", "#9b4c24", "#227866")))


def main() -> None:
    fig, ax = plt.subplots(figsize=(10.2, 3.3), layout="constrained")
    fig.set_facecolor("#f3f7f9")
    ax.set_facecolor("#fbfcfe")
    for y, blocking in enumerate((2, 1, 0)):
        trace = simulate(TARGET_EXECUTION, blocking, HIGHER, (0, 0), TARGET_PERIOD)
        for running, rows in groupby(trace, key=lambda row: row.running):
            section = list(rows)
            left = section[0].time
            width = len(section)
            ax.barh(y, width, left=left, height=0.48, color=COLORS[running],
                    edgecolor="white", linewidth=0.8, zorder=3)
            label = "Lock" if running == "L-lock" else running
            ax.text(left + width / 2, y, label, color="white", ha="center", va="center",
                    fontsize=8, zorder=4)
        finish = trace[-1].time + 1
        ax.text(finish + 0.16, y, f"Finish {finish}", va="center", fontsize=9,
                color="#923621" if finish > DEADLINE else "#224a42")
    ax.axvline(DEADLINE, ls="--", color="#a0442a", linewidth=1.6, zorder=5)
    ax.text(DEADLINE - 0.13, -0.44, "Deadline 12", ha="right", va="center",
            color="#923621", fontsize=9)
    ax.set(xlim=(0, TARGET_PERIOD + 0.25), xlabel="Time from target release (model ticks)",
           xticks=range(TARGET_PERIOD + 1),
           yticks=(0, 1, 2),
           yticklabels=("B = 2", "B = 1", "B = 0"),
           title="CPU dispatch with simultaneous release")
    ax.set_ylim(2.55, -0.63)
    ax.set_axisbelow(True)
    ax.grid(axis="x", alpha=0.25)
    ax.tick_params(axis="y", length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    handles = [Patch(facecolor=COLORS[name], label=label) for name, label in zip(
        NAMES, ("Higher task 1", "Higher task 2", "Lock owner", "Target task")
    )]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.25),
              ncols=4, frameon=False, fontsize=8)
    fig.savefig(Path(__file__).with_name("fixed-priority-response-time.png"),
                dpi=170, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    main()
