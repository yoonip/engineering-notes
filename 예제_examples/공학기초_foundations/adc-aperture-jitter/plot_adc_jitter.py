"""Draw sample-time voltage error and the SNR budget for the host model."""

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from adc_jitter import JITTER_S, combine_snr_db, examples, jitter_snr_db


def main() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3), layout="constrained")
    fig.patch.set_facecolor("#f8fafc")
    fig.suptitle("ADC aperture jitter: voltage error and SNR", weight="bold", fontsize=16)
    slope, budget = axes

    phase_deg = list(range(361))
    for trial, color in zip((1e6, 80e6), ("#267567", "#96395b")):
        shift = math.tau * trial * JITTER_S
        errors_uv = [2e6 * math.cos(math.radians(phase) + shift / 2) * math.sin(shift / 2)
                     for phase in phase_deg]
        slope.plot(phase_deg, errors_uv, color=color, linewidth=2.2,
                   label=f"{trial / 1e6:g} MHz")
    slope.set(title="Same +200 fs shift at different phases",
              xlabel="Nominal sine phase (degrees)", ylabel="Voltage error (µV, 1 V peak)",
              xticks=[0, 90, 180, 270, 360])
    slope.axhline(0, color="#9aadb4", linewidth=0.9)
    slope.legend(loc="lower left", frameon=False)

    frequencies_mhz = [10 ** (-0.3 + count * 0.012) for count in range(200)]
    predicted_db = [jitter_snr_db(frequency * 1e6, JITTER_S) for frequency in frequencies_mhz]
    budget.semilogx(frequencies_mhz, predicted_db, color="#267567", linewidth=2.2,
                  label="200 fs jitter only")
    budget.semilogx(frequencies_mhz, [combine_snr_db(80, snr) for snr in predicted_db],
                  color="#314d72", linewidth=2.1, linestyle="--", label="With 80 dB noise baseline")
    for index, result in enumerate(examples()):
        budget.scatter(result.input_hz / 1e6, result.exact_snr_db, color="#96395b", s=37,
                       zorder=4, label="Simulated, jitter only" if index == 0 else None)
    budget.set(title="Higher input frequencies lower the limit", xlabel="Input sine (MHz)",
               ylabel="SNR (dB)", ylim=(70, 129), xlim=(0.5, 128))
    budget.legend(loc="upper right", frameon=False)
    for axis in axes:
        axis.grid(axis="y", color="#dde6ed")
        axis.spines[["right", "top"]].set_visible(False)
    fig.savefig(Path(__file__).with_name("adc-jitter-snr.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
