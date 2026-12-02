"""Measure normalized two-tone distortion from coherently sampled data."""

import math

SAMPLE_RATE = 1024
POINTS = 1024
F1 = 51
F2 = 57
LOWER = 2 * F1 - F2
UPPER = 2 * F2 - F1
GAIN = 2.0
CUBIC = 1.0


def capture(amplitude1, amplitude2, *, cubic=CUBIC):
    """Apply a memoryless nonlinearity to one second of two coherent tones."""
    output = []
    for index in range(POINTS):
        angle = math.tau * index / SAMPLE_RATE
        x = amplitude1 * math.cos(F1 * angle) + amplitude2 * math.cos(F2 * angle)
        output.append(GAIN * x - cubic * x**3)
    return output


def tone(samples, bin_index):
    """Return the complex peak-amplitude coefficient of a positive DFT bin."""
    count = len(samples)
    if not 0 < 2 * bin_index < count:
        raise ValueError("choose a bin above DC and below Nyquist")
    angle = math.tau * bin_index / count
    real = math.fsum(value * math.cos(angle * index) for index, value in enumerate(samples))
    imag = -math.fsum(value * math.sin(angle * index) for index, value in enumerate(samples))
    return 2 * complex(real, imag) / count


def db(amplitude):
    """Report dB relative to a peak amplitude of one at the same impedance."""
    return 20 * math.log10(abs(amplitude))


def levels(amplitude):
    samples = capture(amplitude, amplitude)
    return db(tone(samples, F1)), db(tone(samples, LOWER))


def intercept_estimate(amplitude):
    fundamental, product = levels(amplitude)
    half_separation = (fundamental - product) / 2
    return db(amplitude) + half_separation, fundamental + half_separation


def main():
    samples = capture(0.10, 0.10)
    print("A=0.10, equal tones, signed peak coefficients:")
    for index in (LOWER, F1, F2, UPPER):
        print(f"  {index:2d} Hz: {tone(samples, index).real:+.6f}")

    low_input = 0.01
    high_input = 0.02
    low_fund, low_im3 = levels(low_input)
    high_fund, high_im3 = levels(high_input)
    input_gain = db(high_input) - db(low_input)
    print(f"Weak input increase={input_gain:.3f} dB per tone")
    print(f"  fundamental increase={high_fund - low_fund:.3f} dB")
    print(f"  IM3 increase={high_im3 - low_im3:.3f} dB")
    for amplitude in (0.02, 0.32):
        fundamental, product = levels(amplitude)
        iip3, oip3 = intercept_estimate(amplitude)
        compression = fundamental - db(GAIN * amplitude)
        print(f"A={amplitude:.2f}: IM3={product - fundamental:.3f} dBc, "
              f"gain error={compression:.3f} dB, IIP3={iip3:.3f} dB, OIP3={oip3:.3f} dB")
    x_ip3 = math.sqrt(4 * GAIN / (3 * CUBIC))
    print(f"Weak-signal reference: IIP3={db(x_ip3):.3f} dB, "
          f"OIP3={db(GAIN * x_ip3):.3f} dB")


if __name__ == "__main__":
    main()
