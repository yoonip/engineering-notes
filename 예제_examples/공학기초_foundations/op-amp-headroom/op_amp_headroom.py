"""Check illustrative DC input and output limits without modeling saturation."""

from argparse import ArgumentParser
from dataclasses import dataclass
from math import isclose


REFERENCE_V = 2.5
INPUT_ENDPOINTS_V = (0.7, 4.3)
INPUT_OHMS = 100_000
FEEDBACK_OHMS = 100_000
GAIN_MAGNITUDE = FEEDBACK_OHMS / INPUT_OHMS


@dataclass(frozen=True)
class VoltageRange:
    low_v: float
    high_v: float

    def margin_v(self, required: "VoltageRange") -> float:
        return min(required.low_v - self.low_v, self.high_v - required.high_v)


INPUT_CM = VoltageRange(0.20, 3.50)


@dataclass(frozen=True)
class Load:
    ohms: float
    output_limits: VoltageRange


LOADS = {
    "light": Load(10_000, VoltageRange(0.15, 4.70)),
    "heavy": Load(1_000, VoltageRange(0.85, 4.10)),
}


@dataclass(frozen=True)
class Candidate:
    input_v: float
    common_mode_v: float
    output_v: float
    output_current_a: float


def evaluate_endpoint(input_v: float, load: Load, inverting: bool) -> Candidate:
    if inverting:
        common_mode_v = REFERENCE_V
        output_v = REFERENCE_V - GAIN_MAGNITUDE * (input_v - REFERENCE_V)
        feedback_current_a = (output_v - common_mode_v) / FEEDBACK_OHMS
    else:
        common_mode_v = input_v
        output_v = input_v
        feedback_current_a = 0.0
    load_current_a = (output_v - REFERENCE_V) / load.ohms
    return Candidate(input_v, common_mode_v, output_v, load_current_a + feedback_current_a)


@dataclass(frozen=True)
class Review:
    endpoints: tuple[Candidate, Candidate]
    input_margin_v: float
    output_margin_v: float

    @property
    def decision(self) -> str:
        if self.input_margin_v < 0 and self.output_margin_v < 0:
            return "INPUT_AND_OUTPUT_LIMITS"
        if self.input_margin_v < 0:
            return "INPUT_COMMON_MODE_LIMIT"
        if self.output_margin_v < 0:
            return "OUTPUT_SWING_LIMIT"
        return "DC_RANGES_MET"


def check(inverting: bool, load: Load) -> Review:
    first = evaluate_endpoint(INPUT_ENDPOINTS_V[0], load, inverting)
    last = evaluate_endpoint(INPUT_ENDPOINTS_V[1], load, inverting)
    common_mode = VoltageRange(*sorted((first.common_mode_v, last.common_mode_v)))
    output = VoltageRange(*sorted((first.output_v, last.output_v)))
    return Review((first, last), INPUT_CM.margin_v(common_mode), load.output_limits.margin_v(output))


def verify() -> None:
    cases = (
        (False, "light", -0.80, 0.40, "INPUT_COMMON_MODE_LIMIT"),
        (True, "light", 1.00, 0.40, "DC_RANGES_MET"),
        (False, "heavy", -0.80, -0.20, "INPUT_AND_OUTPUT_LIMITS"),
        (True, "heavy", 1.00, -0.20, "OUTPUT_SWING_LIMIT"),
    )
    for inverting, name, input_margin, output_margin, decision in cases:
        result = check(inverting, LOADS[name])
        if result.decision != decision:
            raise AssertionError((result, decision))
        if not isclose(result.input_margin_v, input_margin, abs_tol=1e-12):
            raise AssertionError(result)
        if not isclose(result.output_margin_v, output_margin, abs_tol=1e-12):
            raise AssertionError(result)

    inverse = check(True, LOADS["light"]).endpoints
    for reading, expected_output, expected_current in zip(inverse, (4.3, 0.7), (198e-6, -198e-6)):
        if not isclose(reading.output_v, expected_output, abs_tol=1e-12):
            raise AssertionError(reading)
        if not isclose(reading.output_current_a, expected_current, abs_tol=1e-12):
            raise AssertionError(reading)
        # An ideal inverting input draws zero current, so the resistor branch currents cancel.
        current_in_node = (reading.input_v - 2.5) / 100_000
        current_from_output = (reading.output_v - 2.5) / 100_000
        if not isclose(current_in_node + current_from_output, 0.0, abs_tol=1e-15):
            raise AssertionError(reading)

    at_edge = INPUT_CM.margin_v(VoltageRange(0.20, 3.50))
    outside = INPUT_CM.margin_v(VoltageRange(0.20, 3.51))
    if at_edge != 0 or not isclose(outside, -0.01, abs_tol=1e-12):
        raise AssertionError((at_edge, outside))
    print("PASS 4 combinations, resistor current balance, and range boundaries")


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="check expected results")
    args = parser.parse_args()

    for name, load in LOADS.items():
        for mode, inverting in (("buffer", False), ("inverting", True)):
            review = check(inverting, load)
            first, last = review.endpoints
            print(
                f"{name}/{mode}: Vout={first.output_v:.2f}->{last.output_v:.2f} V, "
                f"cm_margin={review.input_margin_v:+.2f} V, "
                f"out_margin={review.output_margin_v:+.2f} V, "
                f"Iout={first.output_current_a * 1000:+.3f}->{last.output_current_a * 1000:+.3f} mA "
                f"-> {review.decision}"
            )
    if args.verify:
        verify()


if __name__ == "__main__":
    main()
