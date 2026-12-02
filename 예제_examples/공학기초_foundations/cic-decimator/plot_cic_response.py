"""Plot the normalized CIC response and the simple passband compensation."""

from math import cos, log10, pi
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cic_decimator import (
    INPUT_RATE_HZ,
    OUTPUT_RATE_HZ,
    RATE,
    STAGES,
    compensation_strength,
    normalized_gain,
)


def db(gain):
    return 20 * log10(max(1e-6, gain))


def main():
    fig, (wide, zoom) = plt.subplots(2, figsize=(8.8, 5.8), layout="constrained")
    fig.patch.set_facecolor("#f8fafc")
    frequencies = range(0, 108_001, 50)
    grid = range(0, 24_001, 25)
    strength = compensation_strength()
    base = [normalized_gain(f, INPUT_RATE_HZ, RATE, STAGES) for f in grid]
    correction = [1 + 2 * strength * (1 - cos(2 * pi * f / OUTPUT_RATE_HZ)) for f in grid]

    def khz(values):
        return [f / 1000 for f in values]

    for axis in (wide, zoom):
        axis.set_facecolor("#ffffff")
        axis.grid(color="#e2e8f0", linewidth=0.8)
        axis.set_axisbelow(True)
        axis.spines[["right", "top"]].set_visible(False)
        axis.set_ylabel("Gain (dB)")

    wide.plot(khz(frequencies), [
        db(normalized_gain(f, INPUT_RATE_HZ, RATE, STAGES)) for f in frequencies
    ], color="#12556f", linewidth=2)
    wide.set(xlim=(0, 108), ylim=(-124, 4), xticks=[0, 12, 24, 36, 48, 60, 72, 84, 96, 108])
    wide.set_title("Input response before 64:1 decimation", loc="left", weight="bold")
    wide.axvspan(0, 24, color="#e2edf4", alpha=0.65, zorder=0)
    wide.axvline(48, color="#8a94a4", linewidth=1, linestyle=":")
    wide.axvline(96, color="#8a94a4", linewidth=1, linestyle=":")
    wide.scatter([43], [db(normalized_gain(43_000, INPUT_RATE_HZ, RATE, STAGES))],
                 color="#a63814", zorder=4)
    wide.annotate("43 kHz folds to 5 kHz", (43, -56.53), (8, -87),
                  fontsize=9, color="#a63814", arrowprops={"arrowstyle": "-", "color": "#a63814"})
    wide.set_xlabel("Input tone frequency (kHz)")

    zoom.plot(khz(grid), [db(value) for value in base],
              color="#12556f", linewidth=2, label="CIC only")
    zoom.plot(khz(grid), [db(value * gain) for value, gain in zip(base, correction)],
              color="#a63814", linewidth=2, linestyle="--", label="CIC + 3-tap FIR")
    zoom.scatter([10], [0], color="#a63814", zorder=4)
    zoom.set(xlim=(0, 24), ylim=(-13, 1), xticks=[0, 5, 10, 15, 20, 24])
    zoom.set_title("Baseband and the 10 kHz compensation target", loc="left", weight="bold")
    zoom.set_xlabel("Output tone frequency (kHz)")
    zoom.legend(loc="lower left")
    fig.savefig(Path(__file__).with_name("cic-decimator-response.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
