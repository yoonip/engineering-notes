"""Draw the synthetic SPI boot waveforms used in the walkthrough."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from check_spi_boot import simulate


def draw_traces(axis, rows, lanes):
    times = [row.time_ns / 1000 for row in rows]
    levels = list(range(2 * (len(lanes) - 1), -1, -2))
    for level, (field, name, color) in zip(levels, lanes):
        axis.axhline(level, color="#e5ebf2", linewidth=0.7)
        values = [level + 0.8 * getattr(row, field) for row in rows]
        axis.step(times, values, where="post", color=color, linewidth=1.65)
    axis.set_yticks([level + 0.4 for level in levels], [name for _, name, _ in lanes])
    axis.set_ylim(-0.5, levels[0] + 1.35)
    axis.spines[["left", "right", "top"]].set_visible(False)
    axis.spines["bottom"].set_color("#c2cdd8")
    axis.tick_params(axis="y", length=0, pad=9)
    axis.tick_params(axis="x", color="#95a5b6")
    axis.grid(axis="x", color="#e4eaf0", linewidth=0.7)
    axis.set_axisbelow(True)


def main():
    normal = list(simulate())
    broken = list(simulate(break_return=True, marker_ns=None))
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(10.2, 5.3))
    fig.subplots_adjust(left=0.195, right=0.97, top=0.835, bottom=0.13, hspace=0.62)
    fig.text(0.045, 0.954, "From reset release to the first loader mark",
             fontsize=16, fontweight="bold", color="#16314a")
    fig.text(0.045, 0.912, "Synthetic logic-level capture · one SPI read in mode 0",
             fontsize=10, color="#536579")
    top.set_title("A   Normal boot checkpoint", loc="left", fontweight="bold")
    draw_traces(top, normal, (
        ("reset_n", "RESET_N", "#234f86"),
        ("cs_n", "FLASH CS_N", "#186e61"),
        ("loader", "LOADER", "#69408b"),
    ))
    top.set_xlim(-0.22, 14.0)
    top.set_xticks([0, 2, 4, 6, 8, 10, 12, 14])
    top.axvspan(1, 6.12, color="#deebf6", alpha=0.55, linewidth=0)
    top.axvspan(6.12, 11.24, color="#dcf0e9", alpha=0.55, linewidth=0)
    top.text(1.15, 3.23, "03 + address", color="#234f86", fontsize=9)
    top.text(6.28, 3.23, "first four data bytes", color="#186e61", fontsize=9)
    top.annotate("11.80 µs", xy=(11.8, 0.8), xytext=(12.16, 1.3), color="#69408b",
                 arrowprops={"arrowstyle": "-", "color": "#69408b"})

    bottom.set_title("B   Return-path disagreement · first data byte", loc="left", fontweight="bold")
    draw_traces(bottom, broken, (
        ("sclk", "SCLK", "#234f86"),
        ("miso_flash", "MISO at flash", "#186e61"),
        ("miso_soc", "MISO at SoC", "#a34630"),
    ))
    bottom.set_xlim(6.10, 7.42)
    bottom.set_xticks([6.12, 6.44, 6.76, 7.08, 7.40])
    for i, bit in enumerate("01000010"):
        clock_rise = 6.20 + i * 0.16
        bottom.axvline(clock_rise, color="#837791", alpha=0.55, linestyle=":", linewidth=0.8)
        bottom.text(clock_rise, 3.08, bit, ha="center", color="#186e61", fontsize=8)
    bottom.set_xlabel("Time from reset release (µs)", labelpad=5)
    fig.savefig(Path(__file__).with_name("synthetic-spi-boot.png"), dpi=150, facecolor="white")


if __name__ == "__main__":
    main()
