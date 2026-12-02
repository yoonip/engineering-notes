"""Plot the 4-bit full-slot timing fixture from the companion CSV."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from i2s_decode import read_capture


def main() -> None:
    fig, axs = plt.subplots(
        2, sharex=True, figsize=(8.4, 3.65), layout="constrained"
    )
    fig.patch.set_facecolor("#f9fafb")
    capture = read_capture(Path(__file__).with_name("four-bit-capture.csv"))
    edges = list(range(len(capture)))
    boundaries = [edge - 0.5 for edge in edges] + [edges[-1] + 0.5]
    for name, column, axis, color in zip(
        ("WS", "SD"), zip(*capture), axs, ("#14655f", "#203d78")
    ):
        axis.stairs(column, boundaries, baseline=None, color=color, linewidth=2.1)
        axis.scatter(edges, column, s=25, color=color, zorder=3)
        for edge in (1, 5, 9):
            axis.axvline(edge, color="#a94423", lw=1.2, ls="--", alpha=0.9)
        axis.set(ylim=(-0.35, 1.4), yticks=[0, 1])
        axis.set_ylabel(name, rotation=0, labelpad=17, weight="bold")
        axis.spines[["top", "right", "bottom"]].set_visible(False)
        axis.grid(axis="x", color="#e2e8ee", lw=0.7)

    axs[0].set_title("I²S: the word begins one BCLK after WS changes",
                     loc="left", weight="bold")
    axs[0].text(2.8, 0.24, "Left announced (WS = 0)", ha="center", color="#14655f")
    axs[0].text(6.9, 0.72, "Right announced (WS = 1)", ha="center", color="#14655f")
    for x, y, label, offset in (
        (2, 0, "Left MSB", 13),
        (5, 1, "Left LSB", -20),
        (6, 1, "Right MSB", -20),
        (9, 0, "Right LSB", 13),
    ):
        axs[1].annotate(label, (x, y), xytext=(0, offset), textcoords="offset points",
                        ha="center", fontsize=9, color="#183057")
    axs[1].set(xticks=edges, xlim=(-0.55, 9.55), xlabel="BCLK rising edge index")
    fig.savefig(Path(__file__).with_name("i2s-four-bit-timing.png"), dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    main()
