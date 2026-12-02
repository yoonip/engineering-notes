"""A second-order notch filter and a reproducible block-state comparison."""

import argparse
import cmath
from dataclasses import dataclass
import math
from pathlib import Path


FS = 1000
NOTCH_HZ = 60
SIGNAL_HZ = 12
BLOCK = 128
ZERO_STATE = (0.0, 0.0, 0.0, 0.0)


@dataclass(frozen=True)
class Coefficients:
    b0: float
    b1: float
    b2: float
    a1: float
    a2: float


def design_notch(fs, notch_hz, radius):
    if not math.isfinite(fs) or not 0 < notch_hz < fs / 2 or not 0 < radius < 1:
        raise ValueError("expected finite sample rate, interior notch, and 0 < radius < 1")
    cosine = math.cos(math.tau * notch_hz / fs)
    dc_numerator = 2 - 2 * cosine
    if dc_numerator == 0:
        raise ValueError("the notch is too close to DC for these floating-point coefficients")
    a1, a2 = -2 * radius * cosine, radius * radius
    gain = (1 + a1 + a2) / dc_numerator
    return Coefficients(gain, -2 * cosine * gain, gain, a1, a2)


def process_block(samples, c, state=ZERO_STATE):
    x1, x2, y1, y2 = state
    result = []
    for x0 in samples:
        y0 = c.b0 * x0 + c.b1 * x1 + c.b2 * x2 - c.a1 * y1 - c.a2 * y2
        result.append(y0)
        x1, x2, y1, y2 = x0, x1, y0, y1
    return result, (x1, x2, y1, y2)


def frequency_response(frequency, fs, c):
    z_inverse = cmath.exp(-1j * math.tau * frequency / fs)
    return ((c.b0 + c.b1 * z_inverse + c.b2 * z_inverse**2)
            / (1 + c.a1 * z_inverse + c.a2 * z_inverse**2))


def projected_amplitude(samples, frequency, fs):
    step = -1j * math.tau * frequency / fs
    projection = sum(x * cmath.exp(step * n) for n, x in enumerate(samples))
    return 2 * abs(projection) / len(samples)


def close(label, observed, expected, tol=1e-10):
    if abs(observed - expected) > tol:
        raise RuntimeError(f"{label}: expected {expected}, got {observed}")


def run_examples():
    broad = design_notch(FS, NOTCH_HZ, 0.95)
    narrow = design_notch(FS, NOTCH_HZ, 0.99)
    close("unity at DC", abs(frequency_response(0, FS, narrow)), 1)
    close("zero at 60 Hz", abs(frequency_response(60, FS, narrow)), 0)
    impulse, _ = process_block([1, 0, 0, 0], Coefficients(0.5, 0, 0, -0.5, 0))
    if impulse != [0.5, 0.25, 0.125, 0.0625]:
        raise RuntimeError(f"feedback sign or delay error: {impulse}")

    input_samples = [
        0.2 * math.sin(math.tau * SIGNAL_HZ * n / FS)
        + 0.06 * math.cos(math.tau * NOTCH_HZ * n / FS)
        for n in range(3 * FS)
    ]
    continuous, final_state = process_block(input_samples, narrow)
    carried, restarted = [], []
    state = ZERO_STATE
    for index in range(0, len(input_samples), BLOCK):
        block = input_samples[index:index + BLOCK]
        span, state = process_block(block, narrow, state)
        carried.extend(span)
        restarted.extend(process_block(block, narrow)[0])
    if carried != continuous or state != final_state:
        raise RuntimeError("carried block state did not match continuous execution")
    empty, unchanged_state = process_block([], narrow, final_state)
    if empty or unchanged_state != final_state:
        raise RuntimeError("an empty block modified state")
    restart_error = max(abs(a - b) for a, b in zip(continuous[FS:], restarted[FS:]))
    if restart_error < 0.020:
        raise RuntimeError("the restart-only fault is missing in the example")

    close("input amplitude at 60 Hz", projected_amplitude(input_samples[-FS:], 60, FS), 0.06)
    close("continuous output at 60 Hz", projected_amplitude(continuous[-FS:], 60, FS), 0, 1e-9)
    expected_signal = 0.2 * abs(frequency_response(SIGNAL_HZ, FS, narrow))
    close("continuous output at 12 Hz", projected_amplitude(continuous[-FS:], 12, FS),
          expected_signal, 1e-9)
    print(f"At 59 Hz, |H| (r=0.95 / r=0.99): "
          f"{abs(frequency_response(59, FS, broad)):.5f} / "
          f"{abs(frequency_response(59, FS, narrow)):.5f}")
    print(f"Last 1 s, 60 Hz amplitude continuous/reset blocks: "
          f"{projected_amplitude(continuous[-FS:], 60, FS):.6f} / "
          f"{projected_amplitude(restarted[-FS:], 60, FS):.6f} V")
    print(f"Maximum post-start block-reset error: {restart_error:.6f} V")
    print("PASS: DC gain, notch, feedback sign, state at every block and at an empty block")
    return broad, narrow, continuous, restarted


def write_plot(broad, narrow, continuous, restarted, destination):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.4, 3.95))
    fig.subplots_adjust(left=0.093, right=0.98, top=0.72, bottom=0.17, wspace=0.33)
    fig.text(0.091, 0.94, "A 60 Hz notch in a streamed signal", fontsize=16,
             fontweight="bold", color="#17384e")
    fig.text(0.093, 0.872, "Synthetic data · 1,000 samples/s · 128-sample blocks",
             color="#4b5f73")
    frequencies = [50 + i / 40 for i in range(801)]
    for coeffs, color, name in ((broad, "#925235", "r = 0.95"),
                                (narrow, "#165d98", "r = 0.99")):
        db = [20 * math.log10(max(abs(frequency_response(f, FS, coeffs)), 0.001))
              for f in frequencies]
        left.plot(frequencies, db, label=name, color=color, linewidth=1.6)
    left.set(xlabel="Frequency (Hz)", ylabel="Gain (dB)", ylim=(-61, 2))
    left.set_title("A  Notch width", loc="left", fontweight="bold")
    left.legend(loc="lower right", frameon=False)

    lo, hi = 1530, 1802
    right.plot(range(lo, hi), [1000 * (restarted[i] - continuous[i]) for i in range(lo, hi)],
               color="#925235", linewidth=1.4, label="State reset at each block")
    right.axhline(0, color="#165d98", lw=1.1, label="State carried across blocks")
    for edge in (1536, 1664, 1792):
        right.axvline(edge, color="#677483", lw=0.85, linestyle=":")
    right.set(xlim=(lo, hi - 1), xlabel="Time after start (ms)", ylabel="Error (mV)")
    right.set_title("B  Difference from continuous execution", loc="left", fontweight="bold")
    right.legend(loc="upper center", bbox_to_anchor=(0.5, -0.19), frameon=False,
                 ncol=2, fontsize=7.2)
    for axis in (left, right):
        axis.grid(color="#e0e7ee", linewidth=0.65)
        axis.set_axisbelow(True)
        axis.spines[["right", "top"]].set_visible(False)
    fig.savefig(destination, dpi=155, facecolor="white")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", type=Path, help="save the plot (requires Matplotlib)")
    args = parser.parse_args()
    cases = run_examples()
    if args.plot is not None:
        write_plot(*cases, args.plot)


if __name__ == "__main__":
    main()
