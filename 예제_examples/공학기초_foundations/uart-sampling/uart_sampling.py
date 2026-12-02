"""Deterministic timing model for idealized asynchronous 8N1 and 8E1 UART."""

from dataclasses import dataclass
from fractions import Fraction as Q


@dataclass(frozen=True)
class Case:
    label: str
    value: int = 0x55
    ratio: Q = Q(1)
    edge_ticks: Q = Q(0)
    samples_per_bit: int = 16
    even_parity: bool = False
    following: int | None = 0x55
    flips: tuple[int, ...] = ()


@dataclass(frozen=True)
class Sample:
    label: str
    time: Q
    wire_cell: int
    value: int


@dataclass(frozen=True)
class Result:
    samples: tuple[Sample, ...]
    value: int
    valid_start: bool
    parity_error: bool
    framing_error: bool


def character_bits(value: int, even_parity: bool) -> tuple[int, ...]:
    if not 0 <= value < 256:
        raise ValueError("a byte must be in range 0..255")
    data = tuple((value >> i) & 1 for i in range(8))
    return (0, *data, *((sum(data) % 2,) if even_parity else ()), 1)


def wire(case: Case) -> tuple[int, ...]:
    cells = list(character_bits(case.value, case.even_parity))
    for index in case.flips:
        if not 1 <= index <= 8:
            raise ValueError("flips may affect only first-character data cells")
        cells[index] ^= 1
    if case.following is not None:
        cells.extend(character_bits(case.following, case.even_parity))
    return tuple(cells)


def receive(case: Case) -> Result:
    if case.ratio <= 0 or case.samples_per_bit not in (8, 16):
        raise ValueError("positive baud ratio and 8x or 16x clock required")
    if not 0 <= case.edge_ticks < 1:
        raise ValueError("edge quantization must be in [0, 1) receiver ticks")

    names = ("START", *(f"D{i}" for i in range(8)),
             *(("PARITY",) if case.even_parity else ()), "STOP")
    levels = wire(case)
    samples = []
    for index, name in enumerate(names):
        center_time = (index + Q(1, 2) + case.edge_ticks / case.samples_per_bit) / case.ratio
        wire_cell = center_time // 1
        level = levels[wire_cell] if 0 <= wire_cell < len(levels) else 1
        samples.append(Sample(name, center_time, wire_cell, level))

    data = tuple(sample.value for sample in samples[1:9])
    decoded = sum(bit << i for i, bit in enumerate(data))
    parity_error = case.even_parity and (sum(data) + samples[9].value) % 2 != 0
    return Result(tuple(samples), decoded, samples[0].value == 0,
                  parity_error, samples[-1].value == 0)


def stop_window_ratios(*, even_parity: bool = False, samples_per_bit: int = 16,
                       guard: Q = Q(0)) -> tuple[Q, Q]:
    """Stop-center ratio interval from earliest and limiting latest edge phase."""
    if samples_per_bit not in (8, 16) or not 0 <= guard < Q(1, 2):
        raise ValueError("require 8x or 16x clock and guard in [0, 1/2)")
    stop = 10 if even_parity else 9
    center = stop + Q(1, 2)
    return ((center + Q(1, samples_per_bit)) / (stop + 1 - guard),
            center / (stop + guard))


CASES = (
    Case("matched", edge_ticks=Q(15, 16)),
    Case("slow-early", ratio=Q(954, 1000)),
    Case("slow-late-next", ratio=Q(954, 1000), edge_ticks=Q(15, 16)),
    Case("slow-late-idle", ratio=Q(954, 1000), edge_ticks=Q(15, 16), following=None),
    Case("fast-last-zero", ratio=Q(106, 100)),
    Case("fast-quiet-corruption", value=0xA5, ratio=Q(107, 100)),
    Case("even-one-changed", value=0xA5, even_parity=True, flips=(2,)),
    Case("even-two-changed", value=0xA5, even_parity=True, flips=(2, 3)),
)


def main() -> None:
    for case in CASES:
        observed = receive(case)
        stop = observed.samples[-1]
        print(f"{case.label:22} sent=0x{case.value:02X} read=0x{observed.value:02X} "
              f"stop={float(stop.time):8.4f} TX bits level={stop.value} "
              f"FE={int(observed.framing_error)} PE={int(observed.parity_error)}")
    for even in (False, True):
        for guard in (Q(0), Q(1, 4)):
            low, high = stop_window_ratios(even_parity=even, guard=guard)
            print(f"8{'E' if even else 'N'}1 guard={str(guard):3} "
                  f"RX/TX baud ratio {float(low):.7f}..{float(high):.7f}")


if __name__ == "__main__":
    main()
