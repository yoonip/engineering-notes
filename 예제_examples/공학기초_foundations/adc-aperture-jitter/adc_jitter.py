"""Host model for sampling-time error. Voltages are normalized to a peak of one."""

import math
import random
from collections.abc import Iterable
from dataclasses import dataclass


SAMPLE_RATE_HZ = 256_000_000
SAMPLE_COUNT = 32_768
JITTER_S = 200e-15


def rms(values: Iterable[float]) -> float:
    values = tuple(values)
    return math.sqrt(math.fsum(value * value for value in values) / len(values))


def jitter_snr_db(input_hz: float, rms_seconds: float) -> float:
    if not (math.isfinite(input_hz) and input_hz > 0
            and math.isfinite(rms_seconds) and rms_seconds >= 0):
        raise ValueError("input frequency must be positive and RMS jitter nonnegative")
    if rms_seconds == 0:
        return math.inf
    return -20 * math.log10(math.tau * input_hz * rms_seconds)


def combine_snr_db(*snrs: float) -> float:
    """Combine independent error powers with the same signal reference."""
    relative_power = math.fsum(10 ** (-snr / 10) for snr in snrs)
    return -10 * math.log10(relative_power) if relative_power else math.inf


def flat_ssb_to_jitter(
    carrier_hz: float, level_dbc_per_hz: float, low_hz: float, high_hz: float
) -> float:
    """Convert a constant single-sideband phase-noise band to RMS time jitter."""
    if not (math.isfinite(carrier_hz) and carrier_hz > 0
            and math.isfinite(level_dbc_per_hz)
            and 0 <= low_hz < high_hz < math.inf):
        raise ValueError("invalid clock frequency, phase noise or offset interval")
    one_side_power = 10 ** (level_dbc_per_hz / 10) * (high_hz - low_hz)
    return math.sqrt(2 * one_side_power) / (math.tau * carrier_hz)


def standard_noise(count: int, seed: int = 1729) -> tuple[float, ...]:
    """Generate deterministic timing errors with zero mean and unit RMS."""
    if count < 2:
        raise ValueError("at least two timing values are needed")
    generator = random.Random(seed)
    draws = [generator.gauss(0, 1) for _ in range(count)]
    mean = math.fsum(draws) / count
    centered = [draw - mean for draw in draws]
    magnitude = rms(centered)
    return tuple(value / magnitude for value in centered)


@dataclass(frozen=True)
class ToneResult:
    input_hz: float
    signal_rms: float
    timing_rms_s: float
    exact_error_rms: float
    linear_error_rms: float

    @property
    def exact_snr_db(self) -> float:
        if self.exact_error_rms == 0:
            return math.inf
        return 20 * math.log10(self.signal_rms / self.exact_error_rms)


def evaluate_tone(
    sample_rate_hz: float, tone_bin: int, timing_s: Iterable[float]
) -> ToneResult:
    """Compare exact shifted-sine errors to a first-order approximation."""
    delays = tuple(timing_s)
    count = len(delays)
    if not (math.isfinite(sample_rate_hz) and sample_rate_hz > 0
            and isinstance(tone_bin, int) and 0 < tone_bin < count / 2):
        raise ValueError("the coherent tone must be strictly between DC and Nyquist")
    if not all(map(math.isfinite, delays)):
        raise ValueError("timing errors must be finite")

    input_hz = sample_rate_hz * tone_bin / count
    omega = math.tau * input_hz
    nominal, exact, linear = [], [], []
    for index, delay in enumerate(delays):
        phase = math.tau * ((tone_bin * index) % count) / count
        shift = omega * delay
        nominal.append(math.sin(phase))
        exact.append(2 * math.cos(phase + shift / 2) * math.sin(shift / 2))
        linear.append(math.cos(phase) * shift)
    return ToneResult(input_hz, rms(nominal), rms(delays), rms(exact), rms(linear))


def examples() -> tuple[ToneResult, ToneResult]:
    timing = tuple(JITTER_S * value for value in standard_noise(SAMPLE_COUNT))
    return (evaluate_tone(SAMPLE_RATE_HZ, 128, timing),
            evaluate_tone(SAMPLE_RATE_HZ, 10240, timing))


def main() -> None:
    for result in examples():
        limit = jitter_snr_db(result.input_hz, result.timing_rms_s)
        print(f"{result.input_hz / 1e6:g} MHz: timing RMS={result.timing_rms_s * 1e15:.1f} fs; "
              f"error RMS={result.exact_error_rms * 1e6:.3f} uV at 1 V peak; "
              f"theory={limit:.3f} dB, simulated={result.exact_snr_db:.3f} dB, "
              f"with 80 dB baseline={combine_snr_db(80, limit):.3f} dB")
    for high_hz in (1e6, 10e6):
        seconds = flat_ssb_to_jitter(100e6, -150, 1e3, high_hz)
        print(f"-150 dBc/Hz, 100 MHz clock, 1 kHz to {high_hz / 1e6:g} MHz: "
              f"{seconds * 1e15:.2f} fs")


if __name__ == "__main__":
    main()
