"""One-sided noise PSD and Welch averaging on synthetic voltage samples."""

import argparse
from pathlib import Path

import numpy as np


FS = 2048.0
COUNT = 16_384
SEGMENT = 256
OVERLAP = 128
SIGMA_V = 0.020


def periodogram_density(samples, sample_rate, window):
    x = np.asarray(samples, dtype=float)
    weights = np.asarray(window, dtype=float)
    if x.ndim != 1 or len(x) < 2 or x.shape != weights.shape:
        raise ValueError("expected matching 1D samples and window with at least two points")
    if not np.isfinite(sample_rate) or sample_rate <= 0:
        raise ValueError("sample_rate must be positive and finite")
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(weights)):
        raise ValueError("samples and weights must be finite")
    window_energy = np.sum(weights ** 2)
    if window_energy == 0:
        raise ValueError("window energy must be positive")

    transform = np.fft.rfft(x * weights)
    density = np.abs(transform) ** 2 / (sample_rate * window_energy)
    density[1: -1 if len(x) % 2 == 0 else None] *= 2
    return np.fft.rfftfreq(len(x), d=1 / sample_rate), density


def periodic_hann(length):
    return 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(length) / length)


def welch_density(samples, sample_rate, length, overlap):
    if not 2 <= length <= len(samples) or not 0 <= overlap < length:
        raise ValueError("expected a usable segment length and 0 <= overlap < length")
    window = periodic_hann(length)
    step = length - overlap
    segments = []
    for offset in range(0, len(samples) - length + 1, step):
        frequencies, density = periodogram_density(
            samples[offset:offset + length], sample_rate, window
        )
        segments.append(density)
    return frequencies, np.mean(segments, axis=0), len(segments)


def band_mean_square(frequency, density, low, high):
    mask = (frequency >= low) & (frequency < high)
    return float(np.sum(density[mask]) * (frequency[1] - frequency[0]))


def checks():
    n = np.arange(256)
    signal = 0.10 + 0.20 * np.cos(2 * np.pi * 32 * n / 256) + 0.05 * (-1.0) ** n
    f, box = periodogram_density(signal, FS, np.ones(len(n)))
    delta_f = f[1] - f[0]
    np.testing.assert_allclose(
        box[[0, 32, -1]] * delta_f, [0.01, 0.02, 0.0025], atol=1e-14
    )
    np.testing.assert_allclose(np.sum(box) * delta_f, 0.0325, atol=1e-14)
    np.testing.assert_allclose(band_mean_square(f, box, 256, 264), 0.02, atol=1e-14)

    w = periodic_hann(len(n))
    _, tapered = periodogram_density(signal, FS, w)
    time_reference = np.sum((w * signal) ** 2) / np.sum(w ** 2)
    np.testing.assert_allclose(np.sum(tapered) * delta_f, time_reference, atol=1e-14)
    _, one_segment, segment_count = welch_density(signal, FS, len(signal), 0)
    np.testing.assert_equal(segment_count, 1)
    np.testing.assert_allclose(one_segment, tapered, atol=1e-14)

    # The highest rfft bin is paired, rather than Nyquist, for odd lengths.
    n = np.arange(255)
    signal = 0.2 * np.cos(2 * np.pi * 127 * n / 255)
    f_odd, psd_odd = periodogram_density(signal, FS, np.ones(len(n)))
    np.testing.assert_allclose(psd_odd[-1] * (f_odd[1] - f_odd[0]), 0.02, atol=1e-14)
    print("PASS: DC, interior, Nyquist, odd length, band, and weighted Parseval checks")


def write_plot(full_f, full, welch_f, averaged, t, noise, destination):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    tones = noise + 0.12 * np.cos(2 * np.pi * 244 * t) + 0.12 * np.cos(2 * np.pi * 248 * t)
    full_tone_f, full_tone = periodogram_density(tones, FS, periodic_hann(len(tones)))
    short_tone_f, short_tone, _ = welch_density(tones, FS, SEGMENT, OVERLAP)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.7, 4.0))
    fig.subplots_adjust(left=0.092, right=0.978, top=0.72, bottom=0.19, wspace=0.32)
    fig.text(0.091, 0.941, "Noise density and the cost of averaging", fontsize=16,
             fontweight="bold", color="#19344b")
    fig.text(0.093, 0.875, "One synthetic record · 2,048 samples/s · periodic Hann windows",
             color="#4f6576")

    full_color, welch_color = "#7d899b", "#175d96"
    left.semilogy(full_f, full, color=full_color, linewidth=0.7, alpha=0.78, label="Full record")
    left.semilogy(welch_f, averaged, color=welch_color, linewidth=1.7, label="Welch average")
    left.axhline(2 * SIGMA_V ** 2 / FS, color="#9c5131", ls="--", lw=1.05, label="White-noise model")
    left.axvspan(100, 300, color="#4c8c9c", alpha=0.10)
    left.set(xlim=(80, 320), ylim=(1e-9, 5e-6), ylabel="PSD (V²/Hz)", xlabel="Frequency (Hz)")
    left.set_title("A  Broadband floor", loc="left", fontweight="bold")
    left.legend(frameon=False, fontsize=8, loc="lower right")

    right.semilogy(full_tone_f, full_tone, color=full_color, linewidth=1.1, label="Full record")
    right.semilogy(short_tone_f, short_tone, color=welch_color, linewidth=1.55, marker="o",
                   markersize=3.1, label="Welch average")
    right.set(xlim=(222, 270), ylim=(1e-7, 0.10), ylabel="PSD (V²/Hz)", xlabel="Frequency (Hz)")
    right.set_title("B  Two tones 4 Hz apart", loc="left", fontweight="bold")
    for f in (244, 248):
        right.axvline(f, color="#a45538", linestyle=":", lw=1.05)
    right.legend(frameon=False, fontsize=8, loc="upper right")
    for axis in (left, right):
        axis.spines[["right", "top"]].set_visible(False)
        axis.grid(color="#e2e9ef")
        axis.set_axisbelow(True)
    fig.savefig(destination, dpi=155, facecolor="white")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", type=Path, help="save the synthetic figure (requires Matplotlib)")
    options = parser.parse_args()
    checks()

    noise = np.random.default_rng(301).normal(0, SIGMA_V, COUNT)
    t = np.arange(COUNT) / FS
    full_f, full = periodogram_density(noise, FS, periodic_hann(COUNT))
    welch_f, averaged, segments = welch_density(noise, FS, SEGMENT, OVERLAP)
    band_low, band_high = 100, 300
    theoretical = SIGMA_V * np.sqrt(2 * (band_high - band_low) / FS)
    full_rms = np.sqrt(band_mean_square(full_f, full, band_low, band_high))
    welch_rms = np.sqrt(band_mean_square(welch_f, averaged, band_low, band_high))
    noise_floor = averaged[(welch_f >= band_low) & (welch_f < band_high)]
    full_floor = full[(full_f >= band_low) & (full_f < band_high)]
    relative_spread = np.std(noise_floor) / np.mean(noise_floor)
    full_spread = np.std(full_floor) / np.mean(full_floor)
    np.testing.assert_equal(segments, 127)
    np.testing.assert_allclose([full_rms, welch_rms], theoretical, rtol=0.08)
    if not relative_spread < 0.25 < full_spread:
        raise RuntimeError("incorrect broadband floor spread for the seeded example")
    print(f"Band {band_low}–{band_high} Hz RMS, model/full/Welch: "
          f"{theoretical * 1e3:.3f}/{full_rms * 1e3:.3f}/{welch_rms * 1e3:.3f} mV")
    print(f"Bins full/Welch: {full_f[1]:.3f}/{welch_f[1]:.3f} Hz; segments: {segments}")
    print(f"Relative spread in band full/Welch: {full_spread:.3f}/{relative_spread:.3f}")
    if options.plot:
        write_plot(full_f, full, welch_f, averaged, t, noise, options.plot)


if __name__ == "__main__":
    main()
