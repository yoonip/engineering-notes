"""Plot the computed spectrum and the small-signal IP3 extrapolation."""

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import two_tone_im3 as im3


def main():
    fig, (spectrum, transfer) = plt.subplots(
        1, 2, figsize=(11.7, 5), layout="constrained"
    )
    fig.patch.set_facecolor("#f8fafc")
    signal_color = "#17466d"
    product_color = "#a34415"
    frequency_bins = [im3.LOWER, im3.F1, im3.F2, im3.UPPER]
    samples = im3.capture(0.1, 0.1)
    fundamental = im3.db(im3.tone(samples, im3.F1))
    for frequency in frequency_bins:
        level = round(im3.db(im3.tone(samples, frequency)) - fundamental, 1) + 0.0
        color = signal_color if frequency in (im3.F1, im3.F2) else product_color
        spectrum.vlines(frequency, -65, level, color=color, linewidth=2.8)
        spectrum.scatter(frequency, level, color=color, s=26, zorder=3)
        spectrum.text(frequency, level + (3.8 if level < -1 else 2.6),
                      f"{level:.1f} dBc", color=color, ha="center", fontsize=9)
    spectrum.set(title="a   Nearby spectrum at A = 0.10",
                 xlabel="Frequency (Hz)", ylabel="Relative to one output fundamental (dBc)",
                 xticks=frequency_bins, xlim=(40, 68), ylim=(-65, 9))
    spectrum.set_axisbelow(True)
    spectrum.grid(color="#e2e8f0")

    amplitudes = [10 ** ((-38 + n * 0.65) / 20) for n in range(45)] + [0.32]
    in_levels = [im3.db(amplitude) for amplitude in amplitudes]
    measured = [im3.levels(amplitude) for amplitude in amplitudes]
    fundamental_levels, product_levels = zip(*measured)
    linear_gain = im3.db(im3.GAIN)
    cubic_gain = im3.db(3 * im3.CUBIC / 4)
    iip3 = im3.db(math.sqrt(4 * im3.GAIN / (3 * im3.CUBIC)))
    oip3 = iip3 + linear_gain
    extrapolate = (-38, iip3)
    transfer.plot(extrapolate, [value + linear_gain for value in extrapolate],
                  color=signal_color, linestyle="--", linewidth=1.2)
    transfer.plot(extrapolate, [3 * value + cubic_gain for value in extrapolate],
                  color=product_color, linestyle="--", linewidth=1.2)
    transfer.plot(in_levels, fundamental_levels, color=signal_color, linewidth=2.6,
                  label="Computed fundamental")
    transfer.plot(in_levels, product_levels, color=product_color, linewidth=2.6,
                  label="Computed IM3")
    transfer.scatter(iip3, oip3, color="#111827", s=33, zorder=4)
    transfer.annotate("IP3 from dashed extensions",
                      (iip3, oip3), xytext=(-22, 10),
                      arrowprops={"arrowstyle": "->", "color": "#374151"},
                      fontsize=9, color="#111827")
    transfer.scatter(in_levels[-1], fundamental_levels[-1], color=signal_color, s=26, zorder=4)
    transfer.annotate("1.06 dB gain drop", (in_levels[-1], fundamental_levels[-1]),
                      xytext=(-34, 0), arrowprops={"arrowstyle": "->", "color": signal_color},
                      color=signal_color, fontsize=9)
    transfer.set(title="b   Small-signal lines and compression",
                 xlabel="Input level per tone (normalized dB)",
                 ylabel="Output level per tone or product (normalized dB)",
                 xlim=(-40, 7), ylim=(-123, 17))
    transfer.legend(loc="lower right", frameon=True, framealpha=0.96, fontsize=9)
    transfer.set_axisbelow(True)
    transfer.grid(color="#e2e8f0")
    fig.savefig(Path(__file__).with_name("two-tone-im3-and-ip3.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
