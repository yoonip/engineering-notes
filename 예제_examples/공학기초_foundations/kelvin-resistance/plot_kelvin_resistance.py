"""Draw the fixture and the resistance returned by signed-current reversal."""

from dataclasses import replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from kelvin_resistance import Fixture, Tap, reverse


def draw_fixture(axis):
    axis.set_title("A. Where the voltmeter reads", loc="left", weight="bold")
    axis.plot(range(6), [0] * 6, color="#35475b", lw=1.5, zorder=1)
    for left, label in enumerate(("45 mΩ", "1 mΩ", "8 mΩ DUT", "1 mΩ", "55 mΩ")):
        axis.add_patch(Rectangle((left + 0.16, -0.145), 0.68, 0.29,
                                 edgecolor="#35475b", facecolor="white", zorder=2))
        axis.text(left + 0.5, 0, label, ha="center", va="center", fontsize=10, zorder=3)
    axis.scatter(range(6), [0] * 6, s=22, color="#35475b", zorder=3)
    axis.plot([2, 2, 3, 3], [0, 0.68, 0.68, 0], color="#9a531e", ls="--", lw=1.4)
    axis.text(2.5, 0.84, "Optional 24 mΩ bypass", ha="center", color="#884322", fontsize=10)
    axis.text(0, 0.24, "Force HI", ha="center", fontsize=10)
    axis.text(5, 0.24, "Force LO", ha="center", fontsize=10)
    for start, end, height, label, color in (
        (2, 3, -0.38, "Element taps", "#236057"),
        (1, 4, -0.85, "Outer pad taps", "#7e4425"),
        (0, 5, -1.32, "Two-wire terminals", "#3f5571"),
    ):
        axis.plot([start, start, end, end], [height + 0.13, height, height, height + 0.13],
                  color=color, lw=1.55)
        axis.text(2.5, height - 0.05, label, ha="center", va="top", color=color, fontsize=10)
    axis.set(xlim=(-0.4, 5.4), ylim=(-1.75, 1.15))
    axis.axis("off")


def draw_results(axis, fixture):
    axis.set_title("B. What remains after current reversal", loc="left", weight="bold")
    configurations = (fixture, replace(fixture, bypass_mohm=24))
    for offset, tap, label, color in (
        (-0.19, Tap.PCB_PADS, "Outer pad taps", "#b16434"),
        (+0.19, Tap.ELEMENT, "Element taps", "#2b726b"),
    ):
        values = []
        for network in configurations:
            plus = network.read(tap, 100, 60)
            minus = network.read(tap, -100, 60)
            values.append(float(reverse(plus, minus)[0]))
        series = axis.bar([offset, 1 + offset], values, width=0.34,
                          color=color, label=label, zorder=3)
        axis.bar_label(series, fmt="%.1f", padding=3, fontsize=10)
    axis.axhline(8, color="#454e58", lw=1.15, ls="--", zorder=2)
    axis.text(1.71, 8.25, "8 mΩ element", color="#414f60", ha="right", fontsize=9)
    axis.set(xlim=(-0.63, 1.77), ylim=(0, 11.7), ylabel="Indicated resistance (mΩ)")
    axis.set_xticks([0, 1], ["Isolated element", "With parallel bypass"])
    axis.grid(axis="y", color="#d8dee6", alpha=0.8)
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(loc="upper right", frameon=False)


def main():
    fig, (fixture_plot, resistance_plot) = plt.subplots(
        2, figsize=(8.8, 5.8), layout="constrained", gridspec_kw={"height_ratios": [1, 1.2]}
    )
    fig.patch.set_facecolor("#f8fafc")
    draw_fixture(fixture_plot)
    draw_results(resistance_plot, Fixture())
    fig.savefig(Path(__file__).with_name("kelvin-sense-points.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
