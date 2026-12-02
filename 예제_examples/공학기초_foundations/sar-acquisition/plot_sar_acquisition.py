"""Plot the one-pole settling example and the simulated scan trade-off."""

from pathlib import Path

import matplotlib.pyplot as plt

from sar_acquisition import HALF_LSB_V, INPUT_V, STRATEGIES, acquire, scan


CURVES = (
    ("short", "12.0 kΩ source", "#285b98"),
    ("lower_impedance", "4.7 kΩ source", "#1e7965"),
)

MARKERS = (
    ("short", "Short", "#d05c41", (8, 5)),
    ("longer_acquisition", "Longer tracking", "#285b98", (8, 7)),
    ("discard_first", "Discard first", "#8b54a8", (6, -15)),
    ("lower_impedance", "Lower impedance", "#1e7965", (-102, 6)),
)


def main() -> None:
    figure, (curves, tradeoff) = plt.subplots(1, 2, figsize=(10.2, 4.1), layout="constrained")
    a = INPUT_V["A"]
    b = INPUT_V["B"]
    time_points = [index / 100 for index in range(401)]
    for name, label, color in CURVES:
        tau_us = STRATEGIES[name].tau_us
        residuals = [(b - acquire(a, b, time, tau_us)) * 1000 for time in time_points]
        curves.semilogy(time_points, residuals, label=label, color=color, linewidth=2)

    for axis in (curves, tradeoff):
        axis.axhline(HALF_LSB_V * 1000, color="#5c6570", linestyle="--", linewidth=1)
        axis.set_yscale("log")
        axis.set_ylabel("Absolute settling error (mV)")
        axis.grid(color="#d9e0e5", linewidth=0.75)
        axis.spines[["right", "top"]].set_visible(False)

    curves.set_ylim(0.007, 6000)
    curves.set_xlim(0, 4)
    curves.set_title("A to B: error while tracking", loc="left")
    curves.set_xlabel("Time with sampling switch closed (µs)")
    curves.annotate("Half LSB", (0.2, 0.5), xytext=(0, 5), textcoords="offset points")
    curves.legend(frameon=False, loc="upper right")

    tradeoff.set_ylim(0.007, 40)
    tradeoff.set_xlim(73, 190)
    tradeoff.set_title("Error versus delivered sample rate", loc="left")
    tradeoff.set_xlabel("Retained samples per channel (kS/s)")
    for name, label, color, offset in MARKERS:
        strategy = STRATEGIES[name]
        kept = (reading for reading in scan(strategy) if reading.keep)
        point = (strategy.per_channel_sps / 1000, max(abs(r.error_v) for r in kept) * 1000)
        tradeoff.scatter(*point, color=color, s=46, zorder=3)
        tradeoff.annotate(label, point, xytext=offset, textcoords="offset points", color=color)
    tradeoff.annotate("Half LSB", (77, 0.5), xytext=(0, 5), textcoords="offset points")

    figure.suptitle("Two-channel SAR ADC · Synthetic one-pole model", fontsize=14)
    figure.savefig(Path(__file__).with_name("sar-acquisition-tradeoffs.png"), dpi=160)
    plt.close(figure)


if __name__ == "__main__":
    main()
