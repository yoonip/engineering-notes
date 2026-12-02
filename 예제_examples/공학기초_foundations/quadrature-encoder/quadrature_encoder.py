"""Decode sampled A/B states and make lost transitions visible."""

import math
from dataclasses import dataclass


# Previous state is the row, newly observed state is the column, in binary AB order.
# None marks a diagonal jump: both input bits changed between samples.
TRANSITIONS = (
    (0, -1, 1, None),
    (1, 0, None, -1),
    (-1, None, 0, 1),
    (None, 1, -1, 0),
)


@dataclass(frozen=True)
class Counts:
    x1_a: int
    x2_a: int
    x4: int
    invalid: int
    repeated: int


class QuadratureDecoder:
    """Count signed edges using A-leading-B as positive."""

    def __init__(self):
        self.previous = None
        self.x1_a = self.x2_a = self.x4 = 0
        self.invalid = self.repeated = 0

    def sample(self, state: int) -> Counts:
        if not isinstance(state, int) or not 0 <= state <= 3:
            raise ValueError("AB must be encoded as an integer from 0 through 3")
        previous = self.previous
        # A bad transition changes no count. The observed state becomes the next reference.
        self.previous = state
        if previous is not None:
            self._count_transition(previous, state)
        return Counts(self.x1_a, self.x2_a, self.x4, self.invalid, self.repeated)

    def _count_transition(self, previous: int, state: int) -> None:
        direction = TRANSITIONS[previous][state]
        if direction is None:
            self.invalid += 1
            return
        if direction == 0:
            self.repeated += 1
            return

        self.x4 += direction
        if (previous ^ state) & 0b10:
            self.x2_a += direction
            a_high = bool(state & 0b10)
            if (direction == 1 and a_high) or (direction == -1 and not a_high):
                self.x1_a += direction


def trace_counts(states):
    decoder = QuadratureDecoder()
    return [decoder.sample(state) for state in states]


def forward_fixture() -> tuple[int, ...]:
    """Twelve ideal positive edges after the initial sample."""
    return (0b00, 0b10, 0b11, 0b01) * 3 + (0b00,)


def signed_counter_delta(previous: int, current: int, bits: int) -> int:
    """Decode a wrapping counter only when the true net change is below half its range."""
    if not isinstance(bits, int) or bits < 2:
        raise ValueError("counter width must be an integer of at least two bits")
    modulus = 1 << bits
    if not 0 <= previous < modulus or not 0 <= current < modulus:
        raise ValueError("counter values must fit in the requested unsigned width")
    half = modulus // 2
    delta = (current - previous) % modulus
    if delta == half:
        raise ValueError("half-range counter change has ambiguous direction")
    return delta - modulus if delta > half else delta


def rpm(delta: int, counts_per_revolution: int, seconds: float) -> float:
    if counts_per_revolution <= 0 or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("counts per turn and the finite time window must be positive")
    return 60 * delta / (counts_per_revolution * seconds)


def demo() -> None:
    ideal = forward_fixture()
    for interval in range(1, 5):
        states = ideal[::interval]
        final = trace_counts(states)[-1]
        print(
            f"interval={interval} sampled={' '.join(f'{s:02b}' for s in states)} "
            f"x1={final.x1_a:+d} x2={final.x2_a:+d} x4={final.x4:+d} "
            f"invalid={final.invalid} repeats={final.repeated}"
        )

    bounce = trace_counts((0b00, 0b10, 0b00, 0b10, 0b11, 0b01, 0b00))
    print(f"bounce x4={[item.x4 for item in bounce]} invalid={bounce[-1].invalid}")
    delta = signed_counter_delta(65534, 1, 16)
    print(f"16-bit wrap 65534 -> 1: delta={delta:+d}; "
          f"256 steps in 10 ms at 4096 counts/turn: {rpm(256, 4096, 0.01):.1f} rpm")


if __name__ == "__main__":
    demo()
