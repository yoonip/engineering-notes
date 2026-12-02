"""Draw model transfer and noise gain for three photodiode TIA cases."""

from math import log10
from pathlib import Path

import matplotlib.pyplot as plt

from photodiode_tia import AC_CASES


STYLES = (
    ("close_sensor", "30 pF input, 3.3 pF feedback", "#24629a", "-"),
    ("added_cable", "130 pF input, 3.3 pF feedback", "#bc493b", "--"),
    ("cable_compensated", "130 pF input, 6.8 pF feedback", "#2c785e", "-."),
)


def main() -> None:
    figure, (signal, noise) = plt.subplots(1, 2, figsize=(10.2, 4.25), layout="constrained")
    frequency_hz = [10 ** (3 + index * 0.01) for index in range(401)]
    frequency_khz = [frequency / 1000 for frequency in frequency_hz]
    for name, label, color, style in STYLES:
        case = AC_CASES[name]
        signal_db = [20 * log10(case.signal_gain_ratio(frequency)) for frequency in frequency_hz]
        noise_db = [20 * log10(case.noise_gain(frequency)) for frequency in frequency_hz]
        signal.semilogx(frequency_khz, signal_db, color=color, linestyle=style, linewidth=2)
        noise.semilogx(
            frequency_khz, noise_db, label=label, color=color, linestyle=style, linewidth=2
        )

    for axis in (signal, noise):
        axis.set_xlim(10, 9000)
        axis.set_xlabel("Frequency (kHz)")
        axis.grid(color="#d9e0e5", linewidth=0.75)
        axis.spines[["top", "right"]].set_visible(False)

    signal.set_title("Current-to-voltage response", loc="left")
    signal.set_ylabel("Relative to DC transimpedance (dB)")
    signal.set_ylim(-31, 5)
    signal.axhline(-3, color="#666f7c", linestyle=":", linewidth=1)
    signal.text(12.0, -5, "−3 dB reference", color="#48505c")

    noise.set_title("Noise gain of feedback network", loc="left")
    noise.set_ylabel("Noise gain (dB)")
    noise.set_ylim(-1, 36)
    noise.legend(loc="upper left", frameon=False, fontsize=9)

    figure.suptitle("Photodiode TIA · Synthetic small-signal model", fontsize=15)
    figure.savefig(Path(__file__).with_name("photodiode-tia-frequency.png"), dpi=160)
    plt.close(figure)


if __name__ == "__main__":
    main()
