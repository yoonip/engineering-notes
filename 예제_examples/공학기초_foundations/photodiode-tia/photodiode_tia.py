"""Calculate illustrative photodiode TIA headroom and one-pole amplifier response."""

from argparse import ArgumentParser
from dataclasses import dataclass
from math import isclose, log10, pi, sqrt


BIAS_V = 2.5
OUTPUT_LIMIT_V = (0.20, 4.75)
RESPONSIVITY_A_PER_W = 0.50
DARK_A = 20e-9
RF_OHM = 100_000
UNITY_HZ = 10e6


@dataclass(frozen=True)
class AcCase:
    input_f: float
    feedback_f: float

    @property
    def natural_hz(self) -> float:
        return sqrt(UNITY_HZ / (2 * pi * RF_OHM * (self.input_f + self.feedback_f)))

    @property
    def damping(self) -> float:
        linear_term = RF_OHM * self.feedback_f + 1 / (2 * pi * UNITY_HZ)
        return pi * self.natural_hz * linear_term

    def noise_gain(self, hz: float) -> float:
        s = 2j * pi * hz
        return abs(
            (1 + s * RF_OHM * (self.input_f + self.feedback_f))
            / (1 + s * RF_OHM * self.feedback_f)
        )

    def signal_gain_ratio(self, hz: float) -> float:
        x = hz / self.natural_hz
        return 1 / abs(1 - x * x + 2j * self.damping * x)

    @property
    def cutoff_hz(self) -> float:
        linear = 4 * self.damping * self.damping - 2
        normalized_hz_squared = 2 / (sqrt(linear * linear + 4) + linear)
        return self.natural_hz * sqrt(normalized_hz_squared)

    @property
    def peak_db(self) -> float:
        if self.damping >= sqrt(0.5):
            return 0.0
        peak_hz = self.natural_hz * sqrt(1 - 2 * self.damping * self.damping)
        return 20 * log10(self.signal_gain_ratio(peak_hz))


AC_CASES = {
    "close_sensor": AcCase(30e-12, 3.3e-12),
    "added_cable": AcCase(130e-12, 3.3e-12),
    "cable_compensated": AcCase(130e-12, 6.8e-12),
}


def linear_output_v(optical_w: float) -> float:
    current_a = DARK_A + RESPONSIVITY_A_PER_W * optical_w
    return BIAS_V - current_a * RF_OHM


def maximum_optical_w() -> float:
    current_limit_a = (BIAS_V - OUTPUT_LIMIT_V[0]) / RF_OHM
    return (current_limit_a - DARK_A) / RESPONSIVITY_A_PER_W


def verify() -> None:
    for power_uw, expected_v in ((0, 2.498), (10, 1.998), (25, 1.248), (60, -0.502)):
        if not isclose(linear_output_v(power_uw * 1e-6), expected_v, abs_tol=1e-12):
            raise AssertionError((power_uw, expected_v))
    if not isclose(maximum_optical_w(), 45.96e-6):
        raise AssertionError("Expected a 45.96 uW linear boundary")
    if not isclose(linear_output_v(maximum_optical_w()), 0.20, abs_tol=1e-12):
        raise AssertionError("Expected the requested output to reach its lower limit")

    for case in AC_CASES.values():
        # Evaluate the feedback network and finite loop gain directly at an independent frequency.
        frequency_hz = 200_000
        s = 2j * pi * frequency_hz
        zf = 1 / (1 / RF_OHM + s * case.feedback_f)
        amplifier = (2 * pi * UNITY_HZ) / s
        noise_gain = 1 + zf * s * case.input_f
        transfer = -zf * amplifier / (amplifier + noise_gain)
        if not isclose(case.signal_gain_ratio(frequency_hz), abs(transfer) / RF_OHM):
            raise AssertionError(case)
        if not isclose(case.noise_gain(frequency_hz), abs(noise_gain)):
            raise AssertionError(case)
        if not isclose(case.signal_gain_ratio(case.cutoff_hz), sqrt(0.5)):
            raise AssertionError(case)

    added = AC_CASES["added_cable"]
    compensated = AC_CASES["cable_compensated"]
    if not added.peak_db > AC_CASES["close_sensor"].peak_db:
        raise AssertionError("Adding input capacitance should increase peaking in this case")
    if not compensated.peak_db < 0.1 < added.peak_db:
        raise AssertionError("Expected the third case to have much less peaking")
    if not compensated.cutoff_hz < added.cutoff_hz:
        raise AssertionError("Expected lower bandwidth with compensation in this example")
    print("PASS DC endpoints, headroom boundary, loop calculation, and -3 dB points")


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="check expected results")
    args = parser.parse_args()

    for power_uw in (0, 10, 25, 60):
        v = linear_output_v(power_uw * 1e-6)
        status = "in_range" if OUTPUT_LIMIT_V[0] <= v <= OUTPUT_LIMIT_V[1] else "out_of_range"
        print(f"Optical {power_uw:2d} uW: requested output {v:+.3f} V, {status}")
    print(f"Optical power at lower output limit: {maximum_optical_w() * 1e6:.2f} uW")

    for name, case in AC_CASES.items():
        print(
            f"{name}: damping={case.damping:.3f}, "
            f"peak={case.peak_db:.2f} dB, -3 dB={case.cutoff_hz / 1e3:.1f} kHz, "
            f"noise gain asymptote={1 + case.input_f / case.feedback_f:.2f}"
        )
    if args.verify:
        verify()


if __name__ == "__main__":
    main()
