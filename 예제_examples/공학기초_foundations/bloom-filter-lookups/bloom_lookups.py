"""Compare exact key checks with Bloom-gated checks on synthetic SST keys."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from hashlib import blake2b
from math import expm1, log1p


class BloomFilter:
    def __init__(self, size_bits: int, probes: int) -> None:
        if size_bits < 1 or not 1 <= probes < 2**64:
            raise ValueError("size_bits and probes must be positive and probe IDs must fit")
        self.size_bits = size_bits
        self.probes = probes
        self._bits = bytearray((size_bits + 7) // 8)

    def _positions(self, key: bytes) -> Iterator[int]:
        for probe in range(self.probes):
            digest = blake2b(key, digest_size=8, person=probe.to_bytes(8, "big")).digest()
            yield int.from_bytes(digest, "big") % self.size_bits

    def add(self, key: bytes) -> None:
        for position in self._positions(key):
            byte, bit = divmod(position, 8)
            self._bits[byte] |= 1 << bit

    def maybe_contains(self, key: bytes) -> bool:
        for position in self._positions(key):
            byte, bit = divmod(position, 8)
            if not (self._bits[byte] & (1 << bit)):
                return False
        return True

    @property
    def bit_array_bytes(self) -> int:
        return len(self._bits)

    @property
    def set_bits(self) -> int:
        return sum(byte.bit_count() for byte in self._bits)


def approximate_fp_rate(size_bits: int, probes: int, keys: int) -> float:
    if size_bits < 1 or probes < 1 or keys < 0:
        raise ValueError("positive size_bits/probes and nonnegative keys required")
    if keys == 0:
        return 0.0
    if size_bits == 1:
        return 1.0
    expected_fill = -expm1(probes * keys * log1p(-1 / size_bits))
    return expected_fill**probes


@dataclass(frozen=True)
class LookupStats:
    true_positive: int
    false_positive: int
    true_negative: int
    false_negative: int

    @property
    def exact_probes_after_filter(self) -> int:
        return self.true_positive + self.false_positive

    @property
    def baseline_probes(self) -> int:
        return sum(
            (self.true_positive, self.false_positive, self.true_negative, self.false_negative)
        )

    @property
    def measured_fp_rate(self) -> float | None:
        nonmembers = self.false_positive + self.true_negative
        return self.false_positive / nonmembers if nonmembers else None


def compare(
    table_keys: set[bytes], queries: Iterable[bytes], bloom: BloomFilter
) -> LookupStats:
    tp = fp = tn = fn = 0
    for key in queries:
        maybe = bloom.maybe_contains(key)
        present = key in table_keys  # Exact oracle also checks every rejected query.
        if present:
            tp += maybe
            fn += not maybe
        else:
            fp += maybe
            tn += not maybe
    return LookupStats(tp, fp, tn, fn)


def synthetic_key(number: int) -> bytes:
    return f"log/{number:06d}".encode("ascii")


def main() -> None:
    planned_keys = 2048
    misses = [synthetic_key(2 * index + 1) for index in range(20_000)]
    hits = [synthetic_key(2 * index) for index in range(0, planned_keys, 4)]
    print("m_bits k keys bytes   fill       FP       FPR(model) FPR(observed) exact_checks FN")
    for bits_per_planned_key, probes, count in (
        (4, 3, 2048),
        (8, 6, 2048),
        (10, 7, 2048),
        (16, 11, 2048),
        (10, 7, 4096),
    ):
        size_bits = planned_keys * bits_per_planned_key
        bloom = BloomFilter(size_bits, probes)
        inserted = [synthetic_key(2 * index) for index in range(count)]
        for key in inserted:
            bloom.add(key)
        exact_keys = set(inserted)
        if not all(bloom.maybe_contains(key) for key in inserted):
            raise AssertionError("an inserted key was rejected")
        result = compare(exact_keys, (*misses, *hits), bloom)
        expected_fp = approximate_fp_rate(size_bits, probes, count)
        print(
            f"{size_bits:6} {probes:2} {count:4} {bloom.bit_array_bytes:5} "
            f"{bloom.set_bits / size_bits:7.2%} {result.false_positive:5d} "
            f"{expected_fp:10.3%} {result.measured_fp_rate:12.3%} "
            f"{result.exact_probes_after_filter:7d}/{result.baseline_probes:<7d} "
            f"{result.false_negative:2d}"
        )


if __name__ == "__main__":
    main()
