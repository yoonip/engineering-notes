"""Compare summation orders and accuracy against the exact input floats."""

import math
from fractions import Fraction


LARGE = float(2**54)
SMALL = (LARGE, 1.0, -LARGE)
CHUNKS = (LARGE, 1.0, -LARGE, 1.0, 3.0, 0.125, -0.125, 2.0)


def left_sum(values):
    total = 0.0
    for value in values:
        total += value
    return total


def pairwise_sum(values):
    current = list(values)
    if not current:
        return 0.0
    while len(current) > 1:
        next_level = [
            current[index] + current[index + 1] for index in range(0, len(current) - 1, 2)
        ]
        if len(current) % 2:
            next_level.append(current[-1])
        current = next_level
    return current[0]


def kahan_sum(values):
    total = 0.0
    lost = 0.0
    for value in values:
        corrected = value - lost
        updated = total + corrected
        lost = (updated - total) - corrected
        total = updated
    return total


def neumaier_sum(values):
    total = 0.0
    correction = 0.0
    for value in values:
        updated = total + value
        if abs(total) >= abs(value):
            correction += (total - updated) + value
        else:
            correction += (value - updated) + total
        total = updated
    return total + correction


def exact_binary_sum(values):
    """Sum already rounded floats as rational numbers without rounding the total."""
    return sum((Fraction.from_float(value) for value in values), Fraction(0))


def chunk_sums(values, chunk_size, accumulate=left_sum, combine=left_sum):
    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    partials = [
        accumulate(values[start:start + chunk_size])
        for start in range(0, len(values), chunk_size)
    ]
    return partials, combine(partials)


def show_case(label, values):
    reference = exact_binary_sum(values)
    print(f"{label} (n={len(values)}, rounded reference={float(reference):.17g})")
    for method in (left_sum, pairwise_sum, kahan_sum, neumaier_sum, sum, math.fsum):
        actual = method(values)
        error = abs(Fraction.from_float(actual) - reference)
        print(f"  {method.__name__:<15s} value={actual:.17g}  abs_error={float(error):.4e}")


def main():
    show_case("cancellation", SMALL)
    show_case("before cancellation", (LARGE, -LARGE, 1.0))
    show_case("exact quarter fractions", (0.25, 1.5, -2.0, 0.125) * 1024)
    positive = (0.1,) * 10_000
    show_case("positive decimal inputs", positive)
    exact_binary = exact_binary_sum(positive)
    print(f"  binary sum - exact decimal sum = {float(exact_binary - 1000):.4e}")
    print(f"chunk merge (exact reference={exact_binary_sum(CHUNKS)}):")
    for width in (1, 2, 4, 8):
        partials, total = chunk_sums(CHUNKS, width)
        print(f"  chunk={width}, partials={partials!r}, total={total:g}")
    _, accurate_partials = chunk_sums(CHUNKS, 2, math.fsum, math.fsum)
    print(f"  fsum on chunks, then fsum on scalars: {accurate_partials:g}")
    print(f"  fsum on original inputs: {math.fsum(CHUNKS):g}")


if __name__ == "__main__":
    main()
