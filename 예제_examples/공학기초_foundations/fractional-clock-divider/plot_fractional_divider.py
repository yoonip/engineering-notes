"""Draw the clock edge model and the UART bit-boundary comparison."""

from fractions import Fraction
from itertools import accumulate
from pathlib import Path

import matplotlib.pyplot as plt

from fractional_divider import (
    FractionalDivider,
    OVERSAMPLE,
    UART_SCALE,
    bit_edges,
    uart_example,
)


def main() -> None:
    periods = FractionalDivider(2, 3, 8).periods(8)
    emitted = [0, *accumulate(periods)]
    ideal = [float(Fraction(19, 8) * n) for n in range(9)]

    fig, (clock_ax, uart_ax) = plt.subplots(2, 1, figsize=(9.2, 5.5), layout="constrained")
    fig.suptitle("Fractional division: interval variation and accumulated error",
                 x=0.03, ha="left", weight="bold", fontsize=14)

    clock_ax.eventplot(list(range(20)), lineoffsets=0, linelengths=0.23, colors="#94a3b8")
    clock_ax.eventplot(emitted, lineoffsets=1, linelengths=0.35, colors="#155e75", linewidths=2.5)
    clock_ax.eventplot(ideal, lineoffsets=2, linelengths=0.35, colors="#b45309", linewidths=2)
    for start, end, period in zip(emitted, emitted[1:], periods):
        clock_ax.text((start + end) / 2, 1.30, str(period), ha="center", va="bottom",
                      color="#155e75", fontsize=9)
    clock_ax.set_yticks((0, 1, 2), ("Source", "Emitted tick", "Ideal 2 + 3/8"))
    clock_ax.set_xticks(range(0, 20, 2))
    clock_ax.set(xlim=(-0.5, 19.4), ylim=(-0.45, 2.48), xlabel="Time (source-clock cycles)")

    requested, integer, fractional = uart_example()
    count = 10
    whole = bit_edges(FractionalDivider(*integer, 1), OVERSAMPLE, count)
    fixed = bit_edges(FractionalDivider(*fractional, UART_SCALE), OVERSAMPLE, count)
    sample = list(range(count + 1))
    ideal_edges = [n * OVERSAMPLE * requested for n in sample]
    for edges, label, color, marker in (
        (whole, "Integer divisor 26", "#9a3412", "^"),
        (fixed, "Fractional divisor 26 + 3/64", "#155e75", "o"),
    ):
        error = [float(edge - ideal) for edge, ideal in zip(edges, ideal_edges)]
        uart_ax.plot(sample, error, marker=marker, linewidth=2, markersize=4.5, color=color,
                     label=label)
    uart_ax.axhline(0, color="#475569", linewidth=1, linestyle="dashed")
    uart_ax.set_xticks(sample)
    uart_ax.set(xlabel="UART bit boundary (aligned at bit 0)",
                ylabel="Error from target\n(source-clock cycles)")
    uart_ax.set_title("48 MHz source, target 115,200 baud", loc="left", fontsize=11)
    uart_ax.legend(loc="lower left", frameon=False)
    for axis in (clock_ax, uart_ax):
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="x", color="#e2e8f0", linewidth=0.7)
        axis.set_axisbelow(True)

    output = Path(__file__).with_name("fractional-divider-timing.png")
    fig.savefig(output, dpi=160)
    plt.close(fig)
    print(output.name)


if __name__ == "__main__":
    main()
