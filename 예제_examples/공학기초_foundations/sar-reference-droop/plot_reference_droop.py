"""Draw a synthetic burst, its recovery, and modeled output codes."""

from pathlib import Path

import matplotlib.pyplot as plt

from reference_droop import BITS, INPUT_V, VREF_V, demo_cases, ideal_code


def draw() -> None:
    fig, (voltage, codes) = plt.subplots(2, 1, figsize=(10.5, 6), sharex=True,
                                        layout="constrained")
    fig.suptitle("SAR ADC reference pin under a 16-conversion burst", fontweight="bold")
    nominal_code = ideal_code(INPUT_V, VREF_V, BITS)
    palette = ("#195784", "#ac4a03", "#007f67")
    for color, (name, reference, period, samples) in zip(palette, demo_cases()[:3]):
        time_s, droop_v = [], []
        for n, sample in enumerate(samples):
            time_s.extend((sample.time_s, sample.time_s))
            droop_v.extend((sample.pre_droop_v, sample.peak_droop_v))
            interval = period if n < len(samples) - 1 else 50e-6
            for k in range(1, 101):
                elapsed = interval * k / 100
                time_s.append(sample.time_s + elapsed)
                droop_v.append(reference.recover(sample.peak_droop_v, elapsed))
        voltage.plot([t * 1e6 for t in time_s], [v * 1e6 for v in droop_v],
                     label=name, color=color, linewidth=1.8)
        codes.plot([s.time_s * 1e6 for s in samples], [s.code - nominal_code for s in samples],
                   color=color, marker="o", markersize=3.5, linestyle=":")

    half_lsb_uv = VREF_V / (1 << BITS) / 2 * 1e6
    voltage.axhline(half_lsb_uv, color="#5d6471", linestyle="--", linewidth=1,
                    label="nominal half-LSB voltage")
    voltage.set_ylabel("Reference droop (µV)")
    codes.set_ylabel("Output change (codes)")
    codes.set_xlabel("Time since first conversion (µs)")
    for axis in (voltage, codes):
        axis.axvspan(0, 30, color="#e0eaf2", alpha=0.45, zorder=0)
        axis.grid(alpha=0.22)
    voltage.legend(loc="upper right", frameon=True)
    codes.set_xlim(-0.5, 80)
    codes.set_yticks(range(7))
    fig.savefig(Path(__file__).with_name("sar-reference-burst.png"), dpi=150, facecolor="white")


if __name__ == "__main__":
    draw()
