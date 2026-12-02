"""Numerical experiments for DFT leakage and periodic Hann windowing."""

import argparse
import cmath
import math
from pathlib import Path


FS = 8192
N = 256
ALIGNED_HZ = 1024
OFF_GRID_HZ = 1040
WEAK_HZ = 1344
WEAK_AMPLITUDE = 0.02


def samples_for(*tones):
    return [
        sum(amplitude * math.cos(math.tau * frequency * index / FS)
            for frequency, amplitude in tones)
        for index in range(N)
    ]


def amplitude_spectrum(samples, weights, nfft=None):
    """Return peak amplitudes on the one-sided DFT grid for real input."""
    if not samples or len(samples) != len(weights):
        raise ValueError("samples and weights must have matching nonzero lengths")
    if nfft is None:
        nfft = len(samples)
    if nfft < len(samples):
        raise ValueError("nfft must be at least the observed sample count")
    weighted = [sample * weight for sample, weight in zip(samples, weights)]
    gain_sum = math.fsum(weights)
    if gain_sum <= 0:
        raise ValueError("the amplitude normalization requires a positive window sum")

    amplitudes = []
    for k in range(nfft // 2 + 1):
        phase = -1j * math.tau * k / nfft
        coefficient = sum(value * cmath.exp(phase * n) for n, value in enumerate(weighted))
        scale = 1 if k == 0 or 2 * k == nfft else 2
        amplitudes.append(scale * abs(coefficient) / gain_sum)
    return amplitudes


def noise_bandwidth_bins(weights):
    return len(weights) * math.fsum(w * w for w in weights) / math.fsum(weights) ** 2


def windows():
    return {
        "Rectangular": [1.0] * N,
        "Periodic Hann": [0.5 - 0.5 * math.cos(math.tau * n / N) for n in range(N)],
    }


def check_close(name, actual, expected, tolerance=1e-10):
    if not math.isclose(actual, expected, rel_tol=0, abs_tol=tolerance):
        raise SystemExit(f"{name}: expected {expected:.9g}, got {actual:.9g}")


def verify(weights_by_name):
    aligned = samples_for((ALIGNED_HZ, 1.0))
    off_grid = samples_for((OFF_GRID_HZ, 1.0))
    weak = samples_for((WEAK_HZ, WEAK_AMPLITUDE))
    two_tones = [a + b for a, b in zip(off_grid, weak)]
    nyquist = [0.4 * (-1) ** n for n in range(N)]
    aligned_bin = ALIGNED_HZ * N // FS
    weak_bin = WEAK_HZ * N // FS

    print("Window          CG       ENBW/bin  On-grid   Off-grid peak  Strong only @1344  Mixed @1344")
    for name, weights in weights_by_name.items():
        aligned_amp = amplitude_spectrum(aligned, weights)
        off_amp = amplitude_spectrum(off_grid, weights)
        mixed_amp = amplitude_spectrum(two_tones, weights)
        weak_amp = amplitude_spectrum(weak, weights)
        gain = math.fsum(weights) / N
        enbw = noise_bandwidth_bins(weights)
        coherent = aligned_amp[aligned_bin]
        peak = max(off_amp)
        print(f"{name:14}  {gain:.3f}    {enbw:.3f}     {coherent:.4f}    "
              f"{peak:.6f}       {off_amp[weak_bin]:.6f}           {mixed_amp[weak_bin]:.6f}")
        check_close(name + " coherent amplitude", coherent, 1.0)
        check_close(name + " weak alone", weak_amp[weak_bin], WEAK_AMPLITUDE)
        check_close(name + " constant amplitude", amplitude_spectrum([0.3] * N, weights)[0], 0.3)
        check_close(name + " Nyquist amplitude", amplitude_spectrum(nyquist, weights)[-1], 0.4)
        if name == "Rectangular":
            check_close("rectangular coherent gain", gain, 1.0)
            check_close("rectangular ENBW", enbw, 1.0)
            check_close("rectangular coherent adjacent bin", aligned_amp[aligned_bin + 1], 0.0)
            if not 0.63 < peak < 0.65 or not off_amp[weak_bin] > WEAK_AMPLITUDE:
                raise SystemExit("rectangular sidelobe did not match the teaching example")
        else:
            check_close("Hann coherent gain", gain, 0.5)
            check_close("Hann ENBW", enbw, 1.5)
            check_close("Hann coherent adjacent bin", aligned_amp[aligned_bin + 1], 0.5)
            if not 0.84 < peak < 0.86 or not off_amp[weak_bin] < WEAK_AMPLITUDE / 20:
                raise SystemExit("Hann sidelobe did not match the teaching example")

        padded = amplitude_spectrum(off_grid, weights, nfft=2 * N)
        delta = max(abs(a - b) for a, b in zip(off_amp, padded[::2]))
        check_close(name + " unchanged common bins after padding", delta, 0.0)
        check_close(name + " grid at the actual off-grid tone", padded[65], 1.0)
    print("PASS: coherent gain, ENBW, DC and Nyquist scaling, leakage, and zero-padding checks")


def draw(weights_by_name, destination):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    color = {"Rectangular": "#8f431f", "Periodic Hann": "#175d96"}
    aligned = samples_for((ALIGNED_HZ, 1.0))
    off_grid = samples_for((OFF_GRID_HZ, 1.0))
    combined = samples_for((OFF_GRID_HZ, 1.0), (WEAK_HZ, WEAK_AMPLITUDE))
    freq = [k * FS / N for k in range(N // 2 + 1)]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, axes = plt.subplots(1, 3, figsize=(11.9, 3.65))
    fig.subplots_adjust(left=0.073, right=0.989, top=0.72, bottom=0.22, wspace=0.31)
    fig.text(0.072, 0.94, "How the window changes a spectrum", fontsize=16,
             fontweight="bold", color="#18344a")
    fig.text(0.073, 0.878, "256 illustrative samples · 8,192 Hz sample rate · 32 Hz per bin",
             color="#4f6576")
    for ax, (data, label) in zip(axes[:2], (
        (aligned, "A  Tone on a bin"),
        (off_grid, "B  Tone between bins"),
    )):
        for name, weights in weights_by_name.items():
            values = amplitude_spectrum(data, weights)
            ax.plot(freq, values, color=color[name], lw=1.4, marker="o", ms=3.2, label=name)
        ax.set_title(label, loc="left", fontweight="bold")
        ax.set_xlim(880, 1200)
        ax.set_xticks([896, 960, 1024, 1088, 1152])
        ax.set_ylim(-0.035, 1.08)
    axes[0].set_ylabel("One-sided amplitude (V peak)")
    zoom = axes[2]
    for name, weights in weights_by_name.items():
        strong_only = amplitude_spectrum(off_grid, weights)
        mixed = amplitude_spectrum(combined, weights)
        zoom.plot(freq, mixed, color=color[name], lw=1.5, marker="o", ms=3.2)
        zoom.plot(freq, strong_only, color=color[name], lw=1.2, linestyle="--")
    zoom.axvline(WEAK_HZ, color="#637580", linewidth=0.9, linestyle=":")
    zoom.set_title("C  Weak tone at 1,344 Hz", loc="left", fontweight="bold")
    zoom.set_xlim(1240, 1445)
    zoom.set_xticks([1248, 1344, 1440])
    zoom.set_ylim(-0.002, 0.061)
    for axis in axes:
        axis.grid(color="#e2e9ef", linewidth=0.7)
        axis.set_axisbelow(True)
        axis.set_xlabel("DFT frequency (Hz)")
        axis.spines[["top", "right"]].set_visible(False)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower left", bbox_to_anchor=(0.067, 0.008),
               frameon=False, ncol=2)
    fig.text(0.601, 0.037, "Panel C: dashed = strong tone only · solid = both tones", color="#4f6576")
    fig.savefig(destination, dpi=145, facecolor="white")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", type=Path, help="save the figure to this file (requires Matplotlib)")
    args = parser.parse_args()
    weights = windows()
    verify(weights)
    if args.plot is not None:
        draw(weights, args.plot)


if __name__ == "__main__":
    main()
