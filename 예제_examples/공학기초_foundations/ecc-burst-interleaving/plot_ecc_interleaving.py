"""Render the modeled bit placement and the worst occupancy over all start cells."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from ecc_interleaving import CODEWORD_BITS, PAYLOAD, burst, placement


COLORS = ("#ccdff7", "#cef0db", "#f7e3b8", "#e8d5f4")


def draw_placement(ax, label: str, interleaved: bool) -> None:
    shown = 20
    for index, (word, bit) in enumerate(placement(4, interleaved=interleaved)[:shown]):
        flipped = 11 <= index <= 14
        ax.add_patch(Rectangle((index, 0), 0.92, 0.69, facecolor=COLORS[word],
                               edgecolor="#ae2431" if flipped else "#a6abb1",
                               linewidth=2.2 if flipped else 0.65))
        ax.text(index + 0.46, 0.35, f"{'ABCD'[word]}{bit}", ha="center", va="center", fontsize=9)
        ax.text(index + 0.46, -0.20, str(index), ha="center", va="center", fontsize=8, color="#334155")
    ax.text(shown + 0.15, 0.35, "…", va="center", fontsize=14)
    ax.plot([11, 14.92], [0.88, 0.88], color="#ae2431", linewidth=1.8)
    ax.text(12.96, 1.02, "Four flipped cells", color="#ae2431",
            ha="center", va="center", fontsize=9)
    ax.set_title(label, loc="left", fontsize=11, fontweight="semibold")
    ax.set_xlim(-0.12, 21.1)
    ax.set_ylim(-0.38, 1.14)
    ax.set_axis_off()


def main() -> None:
    fig = plt.figure(figsize=(11.6, 6.1), layout="constrained")
    grid = fig.add_gridspec(3, 1, height_ratios=(0.9, 0.9, 2.25))
    fig.suptitle("One physical burst, two SECDED placements", fontsize=16, fontweight="semibold")
    draw_placement(fig.add_subplot(grid[0]), "Consecutive codewords", False)
    draw_placement(fig.add_subplot(grid[1]), "Four-way bit interleaving", True)

    ax = fig.add_subplot(grid[2])
    widths = list(range(1, 14))
    for label, flag, color in (("Consecutive", False, "#ad3543"), ("Interleaved", True, "#245287")):
        maximums = [max(max(burst(PAYLOAD, start, width, interleaved=flag).flips)
                        for start in range(CODEWORD_BITS * len(PAYLOAD) - width + 1))
                    for width in widths]
        ax.plot(widths, maximums, "o-", label=label, color=color, linewidth=2, markersize=4.5)
    ax.axhspan(0, 1, facecolor="#dcefe8", zorder=0)
    ax.axhspan(1, 2, facecolor="#fbedd3", zorder=0)
    ax.text(8.7, 0.47, "Correctable per codeword", color="#1d5340", fontsize=9, va="center")
    ax.text(8.7, 1.49, "Two flips detected", color="#725016", fontsize=9, va="center")
    ax.set(xlim=(0.8, 13.2), ylim=(0, 13.6), xticks=widths,
           yticks=(0, 1, 2, 4, 6, 8, 10, 12),
           xlabel="Number of consecutive flipped cells",
           ylabel="Worst flips in one codeword")
    ax.grid(axis="y", color="#dbe2ea", linewidth=0.6)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left")
    fig.savefig(Path(__file__).with_name("ecc-burst-interleaving.png"), dpi=175, facecolor="white")


if __name__ == "__main__":
    main()
