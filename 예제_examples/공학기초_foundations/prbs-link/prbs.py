"""Offline PRBS7 generation and aligned comparison for synthetic captures."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import expm1, log

PRBS7_PERIOD = 127
MIN_TRAINING_BITS = 16


def prbs7(count: int, seed: int = 0x7F) -> tuple[int, ...]:
    """Return bits in serial emission order, using the documented left shift."""
    if type(seed) is not int or not 1 <= seed <= 0x7F:
        raise ValueError("seed must be a nonzero seven-bit integer")
    if type(count) is not int or count < 0:
        raise ValueError("bit count must be a nonnegative integer")

    state = seed
    bits = []
    for _ in range(count):
        bits.append((state >> 6) & 1)  # 이동 전 가장 높은 비트 s6을 내보냅니다.
        feedback = ((state >> 6) ^ (state >> 5)) & 1  # 두 탭의 XOR을 구합니다.
        state = ((state << 1) & 0x7F) | feedback  # s0에 피드백을 채웁니다.
    return tuple(bits)


def exact_training_phase(training: Sequence[int], seed: int = 0x7F) -> int | None:
    """Find the first bit's phase in a separate, assumed-clean training segment."""
    if len(training) < MIN_TRAINING_BITS:
        raise ValueError("need at least 16 training bits")
    if any(bit not in (0, 1) for bit in training):
        raise ValueError("training stream must contain only bits")

    cycle = prbs7(PRBS7_PERIOD, seed)
    matches = [
        phase
        for phase in range(PRBS7_PERIOD)
        if all(bit == cycle[(phase + index) % PRBS7_PERIOD]
               for index, bit in enumerate(training))
    ]
    return matches[0] if len(matches) == 1 else None


@dataclass(frozen=True)
class LinkComparison:
    compared_bits: int
    error_bits: int
    excluded_slots: int

    @property
    def ber(self) -> float | None:
        """Return None when no valid comparison took place."""
        if self.compared_bits == 0:
            return None
        return self.error_bits / self.compared_bits


def compare(
    received: Sequence[int], valid: Sequence[bool], phase: int | None, seed: int = 0x7F
) -> LinkComparison:
    """Compare one contiguous segment; masked slots still occupy a bit position."""
    if len(received) != len(valid):
        raise ValueError("capture and validity mask must have equal lengths")
    if any(bit not in (0, 1) for bit in received):
        raise ValueError("capture must contain only bits")
    if any(type(flag) is not bool for flag in valid):
        raise ValueError("validity mask must contain bool values")
    if phase is not None and (type(phase) is not int or not 0 <= phase < PRBS7_PERIOD):
        raise ValueError("phase must be None or an integer in 0..126")

    cycle = prbs7(PRBS7_PERIOD, seed)
    if phase is None:  # 위상을 확인하지 못한 구간에서는 비트 비교를 하지 않습니다.
        return LinkComparison(0, 0, len(received))

    compared = 0
    errors = 0
    for index, bit in enumerate(received):
        if valid[index]:
            compared += 1
            expected = cycle[(phase + index) % PRBS7_PERIOD]
            errors += int(bit != expected)
    return LinkComparison(compared, errors, len(received) - compared)


def zero_error_upper_bound(compared_bits: int, alpha: float = 0.05) -> float:
    """One-sided binomial upper bound for zero errors in independent trials."""
    if type(compared_bits) is not int or compared_bits <= 0:
        raise ValueError("need at least one compared bit")
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between zero and one")
    return -expm1(log(alpha) / compared_bits)
