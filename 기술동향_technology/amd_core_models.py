#!/usr/bin/env python3
"""Educational analytical models. NOT AMD RTL or hardware measurements."""
import itertools
import math
import unittest


def amat(l1, miss1, l2, miss2, memory):
    return l1 + miss1 * (l2 + miss2 * memory)


def pcie_gbps(gen, lanes):
    """Decimal GB/s, one direction, encoding only; Gen6 intentionally excluded."""
    rates = {1: 2.5, 2: 5, 3: 8, 4: 16, 5: 32}
    if gen not in rates or lanes <= 0:
        raise ValueError('unsupported generation or lane count')
    efficiency = 8/10 if gen <= 2 else 128/130
    return rates[gen] * lanes * efficiency / 8


def dma_seconds(size_bytes, setup_seconds, bandwidth_bytes_s):
    if size_bytes < 0 or setup_seconds < 0 or bandwidth_bytes_s <= 0:
        raise ValueError('invalid transfer parameters')
    return setup_seconds + size_bytes / bandwidth_bytes_s


def jitter_snr_db(freq_hz, jitter_seconds):
    return -20 * math.log10(2 * math.pi * freq_hz * jitter_seconds)


def ethernet_pps(bits_s, frame_bytes):
    return bits_s / (8 * (frame_bytes + 20))


def availability(mtbf, mttr):
    return mtbf / (mtbf + mttr)


def encode_secded(n):
    """Extended Hamming(8,4); positions 1,2,4 parity, 8 overall parity."""
    if not 0 <= n < 16:
        raise ValueError('expected 4-bit data')
    b = [0] * 9
    for i, p in enumerate((3, 5, 6, 7)):
        b[p] = (n >> i) & 1
    for p in (1, 2, 4):
        b[p] = sum(b[j] for j in range(1, 8) if j & p) % 2
    b[8] = sum(b[1:8]) % 2
    return sum(b[p] << (p-1) for p in range(1, 9))


def decode_secded(code):
    """Return (status, data); double-error case deliberately returns no data."""
    if not 0 <= code < 256:
        raise ValueError('expected 8-bit codeword')
    b = [0] + [(code >> i) & 1 for i in range(8)]
    syndrome = sum(p for p in (1, 2, 4)
                   if sum(b[j] for j in range(1, 8) if j & p) % 2)
    overall = sum(b[1:9]) % 2
    if syndrome and not overall:
        return 'detected_double', None
    status = 'clean'
    if overall:
        b[syndrome or 8] ^= 1
        status = 'corrected_single'
    data = sum(b[p] << i for i, p in enumerate((3, 5, 6, 7)))
    return status, data


class ModelTests(unittest.TestCase):
    def test_amat(self):
        self.assertAlmostEqual(amat(1, .05, 4, .2, 80), 2)

    def test_pcie(self):
        for gen, lanes, expected in ((1, 2, .5), (2, 2, 1), (3, 4, 256/65),
                                     (4, 4, 512/65), (5, 16, 4096/65)):
            self.assertAlmostEqual(pcie_gbps(gen, lanes), expected)
        with self.assertRaises(ValueError):
            pcie_gbps(6, 16)

    def test_dma(self):
        self.assertAlmostEqual(dma_seconds(4096, 20e-6, .7e9), 25.851428571e-6)

    def test_network(self):
        self.assertAlmostEqual(ethernet_pps(400e9, 64), 595238095.2380953)
        self.assertAlmostEqual(400e9 / 8 * 10e-6, 500000)

    def test_jitter(self):
        self.assertAlmostEqual(jitter_snr_db(100e6, 1e-12), 64.0364026328)

    def test_availability(self):
        self.assertAlmostEqual(availability(1000, 4), .99601593625498)

    def test_clean(self):
        for n in range(16):
            self.assertEqual(decode_secded(encode_secded(n)), ('clean', n))

    def test_single(self):
        for n, bit in itertools.product(range(16), range(8)):
            self.assertEqual(decode_secded(encode_secded(n) ^ (1 << bit)),
                             ('corrected_single', n))

    def test_double(self):
        for n, (a, b) in itertools.product(range(16), itertools.combinations(range(8), 2)):
            self.assertEqual(decode_secded(encode_secded(n) ^ (1 << a) ^ (1 << b)),
                             ('detected_double', None))


if __name__ == '__main__':
    print('Educational models only; no physical hardware claims', flush=True)
    print('AMAT (ns):', amat(1, .05, 4, .2, 80), flush=True)
    print('Gen2 x2 (GB/s):', pcie_gbps(2, 2), flush=True)
    print('400G min frame (Mpps):', ethernet_pps(400e9, 64) / 1e6, flush=True)
    print('Availability (%):', 100 * availability(1000, 4), flush=True)
    print('ECC cases: 16 clean, 128 single-bit, 448 double-bit', flush=True)
    unittest.main(verbosity=2)
