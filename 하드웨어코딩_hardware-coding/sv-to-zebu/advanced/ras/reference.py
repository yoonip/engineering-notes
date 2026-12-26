"""Independent column-based ECC oracle and a complete location-mask census."""
from itertools import combinations
from math import comb
from pathlib import Path


def encode(data):
    """Construct parity from the XOR of occupied data positions."""
    pos = (n for n in range(1, 72) if n & (n - 1))
    s = body = 0
    for bit, index in enumerate(pos):
        if (data >> bit) & 1:
            s ^= index
            body |= 1 << (index - 1)
    for j in range(7):
        if (s >> j) & 1:
            body |= 1 << ((1 << j) - 1)
    return body | ((bin(body).count("1") & 1) << 71)


def census(weight):
    # The overall parity bit is represented by column 0.
    clean = candidate = reject = 0
    for mask in combinations(range(72), weight):
        s = 0
        for column in mask:
            s ^= column
        if weight % 2:
            if s <= 71:
                candidate += 1
            else:
                reject += 1
        elif s:
            reject += 1
        else:
            clean += 1
    assert clean + candidate + reject == comb(72, weight)
    print(f"MASKS weight={weight} silent={clean} ce={candidate} ue={reject}")
    return clean, candidate, reject


if __name__ == "__main__":
    samples = [0, (1 << 64) - 1, 0x0123456789ABCDEF, 0x5A5AA5A5F00F6996]
    samples.extend(1 << i for i in range(64))
    out = Path("build/ecc_vectors.hex")
    out.parent.mkdir(exist_ok=True)
    out.write_text("".join(f"{x:016x}{encode(x):018x}\n" for x in samples), encoding="ascii")
    counts = [census(w) for w in range(1, 5)]
    assert counts[0] == (0, 72, 0) and counts[1] == (0, 0, 2556)
    # Removing any of four bits from an undetected weight-4 mask produces
    # a triple that will be miscorrected to that same other codeword.
    assert counts[2][1] == 4 * counts[3][0] > 0
