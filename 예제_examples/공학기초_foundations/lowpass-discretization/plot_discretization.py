"""Draw frequency-response curves and simulated step samples."""

from math import atan, expm1, log10, pi
from pathlib import Path

import matplotlib

from lowpass_discretization import LowPassState, designs

matplotlib.use("Agg")
from matplotlib import pyplot as plt


def main() -> None:
    sample_hz, cutoff_hz = 1000.0, 300.0
    filters = designs(sample_hz, cutoff_hz)
    colors = {"ZOH": "#196047", "Tustin": "#995015", "Prewarped Tustin": "#245cab"}
    figure, (frequency_plot, step_plot) = plt.subplots(
        2, 1, figsize=(9.5, 7.5), layout="constrained"
    )
    frequencies = [n * sample_hz / 1000 for n in range(501)]
    analog_db = [-10 * log10(1 + (hz / cutoff_hz) ** 2) for hz in frequencies]
    frequency_plot.plot(frequencies, analog_db, color="#374151", ls="--", label="Analog RC")
    for label, design in filters.items():
        gain_db = [20 * log10(max(abs(design.response(hz)), 1e-15)) for hz in frequencies]
        frequency_plot.plot(frequencies, gain_db, color=colors[label], label=label)

    half_power = 10 * log10(0.5)
    ordinary_corner = sample_hz * atan(pi * (cutoff_hz / sample_hz)) / pi
    frequency_plot.axhline(half_power, color="#818792", lw=1, ls=":")
    frequency_plot.axvline(cutoff_hz, color="#818792", lw=1, ls=":")
    frequency_plot.scatter(
        [ordinary_corner, cutoff_hz],
        [half_power, half_power],
        c=[colors["Tustin"], colors["Prewarped Tustin"]],
        zorder=3,
    )
    frequency_plot.annotate(
        f"{ordinary_corner:.1f} Hz", (ordinary_corner, half_power), xytext=(-60, -20),
        textcoords="offset points", color=colors["Tustin"]
    )
    frequency_plot.annotate(
        "300 Hz", (cutoff_hz, half_power), xytext=(7, 9),
        textcoords="offset points", color=colors["Prewarped Tustin"]
    )
    frequency_plot.set(title="Frequency response at 1 kHz sampling",
                       xlabel="Frequency (Hz)", ylabel="Gain (dB)", xlim=(0, 500), ylim=(-22, 1))
    frequency_plot.legend(loc="lower left", ncols=2)

    time_ms = [n / 100 for n in range(501)]
    analog_step = [-expm1(-2 * pi * cutoff_hz * ms / 1000) for ms in time_ms]
    step_plot.plot(time_ms, analog_step, color="#374151", ls="--")
    indices = list(range(6))
    for (label, design), marker in zip(filters.items(), ("o", "s", "^")):
        state = LowPassState(design)
        outputs = [state.update(1.0) for _ in indices]
        step_plot.plot(indices, outputs, marker=marker, color=colors[label], lw=1.2, mfc="white")
    step_plot.axhline(1, color="#818792", lw=1, ls=":")
    step_plot.set(title="Unit step applied at t = 0",
                  xlabel="Time (ms), one sample per millisecond", ylabel="Output",
                  xlim=(-0.1, 5.1), ylim=(-0.05, 1.15), xticks=indices)
    for axis in (frequency_plot, step_plot):
        axis.grid(True, alpha=0.22)
    output = Path(__file__).with_name("lowpass-frequency-warping.png")
    figure.savefig(output, dpi=150, metadata={"Software": "Matplotlib"})
    plt.close(figure)


if __name__ == "__main__":
    main()
