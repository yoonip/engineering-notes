"""Streaming CIC decimation and a synthetic two-tone folding comparison."""

from collections import deque
from math import cos, hypot, log10, pi, sin


INPUT_RATE_HZ = 3_072_000
RATE = 64
STAGES = 3
OUTPUT_RATE_HZ = INPUT_RATE_HZ // RATE


class CicDecimator:
    def __init__(self, rate: int, stages: int, delay: int = 1):
        if rate < 2 or stages < 1 or delay < 1:
            raise ValueError("expected rate >= 2, stages >= 1 and delay >= 1")
        self.rate = rate
        self.phase = 0
        self.integrators = [0] * stages
        self.histories = [deque([0] * delay) for _ in range(stages)]

    def process(self, samples):
        output = []
        for value in samples:
            for stage in range(len(self.integrators)):
                self.integrators[stage] += value
                value = self.integrators[stage]
            self.phase += 1
            if self.phase != self.rate:
                continue
            self.phase = 0
            for history in self.histories:
                history.append(value)
                value -= history.popleft()
            output.append(value)
        return output


def normalized_gain(f_hz: float, input_rate_hz: float, rate: int, stages: int, delay=1):
    if not 0 <= f_hz <= input_rate_hz / 2 or input_rate_hz <= 0:
        raise ValueError("frequency must be within the input Nyquist range")
    if rate < 2 or stages < 1 or delay < 1:
        raise ValueError("expected rate >= 2, stages >= 1 and delay >= 1")
    if f_hz == 0:
        return 1.0
    angle = pi * f_hz / input_rate_hz
    taps = rate * delay
    return abs(sin(taps * angle) / (taps * sin(angle))) ** stages


def compensation_strength(target_hz=10_000):
    if not 0 < target_hz < OUTPUT_RATE_HZ / 2:
        raise ValueError("target must lie strictly within the output band")
    gain = normalized_gain(target_hz, INPUT_RATE_HZ, RATE, STAGES)
    omega = 2 * pi * target_hz / OUTPUT_RATE_HZ
    return (1 / gain - 1) / (2 * (1 - cos(omega)))


def three_tap_compensation(samples, strength):
    """Apply taps (-strength, 1 + 2*strength, -strength) with zero history."""
    old = older = 0
    output = []
    for value in samples:
        output.append(-strength * value + (1 + 2 * strength) * old - strength * older)
        older, old = old, value
    return output


def amplitude_at(samples, sample_rate_hz, tone_hz):
    angles = [2 * pi * tone_hz * n / sample_rate_hz for n in range(len(samples))]
    in_phase = sum(value * cos(angle) for value, angle in zip(samples, angles))
    quadrature = sum(value * sin(angle) for value, angle in zip(samples, angles))
    return 2 * hypot(in_phase, quadrature) / len(samples)


def tone_experiment(input_tone_hz, observed_hz, *, compensate=False):
    amplitude = 32_760
    warmup, measured = 4, 192
    source = [
        round(amplitude * cos(2 * pi * input_tone_hz * n / INPUT_RATE_HZ))
        for n in range((warmup + measured) * RATE)
    ]
    output = CicDecimator(RATE, STAGES).process(source)
    scaled = [value / (amplitude * RATE ** STAGES) for value in output]
    if compensate:
        scaled = three_tap_compensation(scaled, compensation_strength())
    return amplitude_at(scaled[warmup:], OUTPUT_RATE_HZ, observed_hz)


def main():
    print(f"sample rate: {INPUT_RATE_HZ} -> {OUTPUT_RATE_HZ} Hz; gain={RATE ** STAGES}")
    for frequency in (5_000, 10_000, 20_000, 43_000, 48_000):
        gain = normalized_gain(frequency, INPUT_RATE_HZ, RATE, STAGES)
        decibels = "-inf" if frequency == 48_000 else f"{20 * log10(gain):.2f}"
        print(f"{frequency:5} Hz: {decibels} dB")
    print(f"5000 Hz stays at 5000 Hz: amplitude={tone_experiment(5000, 5000):.7f}")
    print(f"43000 Hz folds to 5000 Hz: amplitude={tone_experiment(43000, 5000):.7f}")
    print(f"three-tap compensation strength: {compensation_strength():.6f}")
    for frequency in (10_000, 20_000):
        gain = tone_experiment(frequency, frequency, compensate=True)
        print(f"compensated {frequency} Hz: {20 * log10(gain):.2f} dB")


if __name__ == "__main__":
    main()
