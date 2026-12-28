#!/usr/bin/env python3
"""Educational models, not measurements or NVFP4 bit-exact emulation."""
import math
import random
import statistics
import unittest

E2M1 = (-6, -4, -3, -2, -1.5, -1, -0.5, 0, 0.5, 1, 1.5, 2, 3, 4, 6)


def ideal_block_quantize(values, group):
    """Use real-valued scales; deliberately omit E4M3/FP32 encoding."""
    if group < 1:
        raise ValueError('group must be positive')
    result = []
    for start in range(0, len(values), group):
        block = values[start:start + group]
        scale = max(map(abs, block)) / 6 or 1
        result.extend(min(E2M1, key=lambda q: abs(q - x / scale)) * scale for x in block)
    return result


def mse(a, b):
    if len(a) != len(b) or not a:
        raise ValueError('nonempty equal-length vectors required')
    return statistics.mean((x - y)**2 for x, y in zip(a, b))


def packed_bytes(n, block=16):
    """4-bit elements, one byte/block and one 4-byte tensor scale."""
    return (n + 1) // 2 + (n + block - 1) // block + 4


def coolant_lpm(heat_kw, delta_k, cp_kj=4.18, density_kg_l=1.0):
    if min(delta_k, cp_kj, density_kg_l) <= 0 or heat_kw < 0:
        raise ValueError('invalid thermal model parameters')
    return 60 * heat_kw / (delta_k * cp_kj * density_kg_l)


def percentile_nearest(values, p):
    if not values or not 0 < p <= 1:
        raise ValueError('invalid percentile')
    return sorted(values)[math.ceil(p * len(values)) - 1]


def serial_queue(arrivals, service_ms):
    """Single-server FIFO; returns end-to-end time per request."""
    if len(arrivals) != len(service_ms) or sorted(arrivals) != arrivals or any(t < 0 for t in service_ms):
        raise ValueError('invalid queue inputs')
    available = 0.0
    latency = []
    for arrival, duration in zip(arrivals, service_ms):
        available = max(available, arrival) + duration
        latency.append(available - arrival)
    return latency


def zero_event_upper(n, confidence=0.95):
    """Exact one-sided binomial upper bound for zero events."""
    if n < 1 or not 0 < confidence < 1:
        raise ValueError('invalid sample count or confidence')
    return -math.expm1(math.log1p(-confidence) / n)


class ModelTests(unittest.TestCase):
    def test_zero_block(self):
        self.assertEqual(ideal_block_quantize([0] * 17, 16), [0] * 17)

    def test_small_values(self):
        self.assertEqual(ideal_block_quantize([-6, 0, 6], 3), [-6, 0, 6])

    def test_packing(self):
        self.assertEqual(packed_bytes(16), 13)
        self.assertEqual(packed_bytes(17), 15)

    def test_thermal(self):
        self.assertAlmostEqual(coolant_lpm(41.8, 10), 60)

    def test_queue(self):
        self.assertEqual(serial_queue([0, 2, 10], [5, 3, 1]), [5, 6, 1])

    def test_percentile(self):
        self.assertEqual(percentile_nearest([3, 1, 2], .9), 3)

    def test_probability(self):
        self.assertAlmostEqual(zero_event_upper(1), .95)
        self.assertLess(zero_event_upper(3000), .001)

    def test_reject_bad_inputs(self):
        with self.assertRaises(ValueError):
            coolant_lpm(227, 0)
        with self.assertRaises(ValueError):
            serial_queue([1, 0], [2, 3])


def main():
    rng = random.Random(20261228)
    values = [rng.uniform(-1, 1) for _ in range(64)]
    values[0] = 20.0
    print('SYNTHETIC MODELS ONLY -- NOT RUBIN HARDWARE RESULTS')
    for block in (16, 32, 64):
        print(f'Ideal scaling group {block}: MSE={mse(values, ideal_block_quantize(values, block)):.6f}')
    print(f'1B elements packed: {packed_bytes(10**9) / 1e9:.6f} GB')
    for delta in (5, 10, 15):
        print(f'227 kW hypothetical all-liquid load, delta {delta} K: {coolant_lpm(227, delta):.2f} L/min')
    print(f'3-rack SU: {3*72} GPUs, {3*227} kW rack TDP sum')
    print(f'27 racks: {27*72} GPUs, {27*227/1000:.3f} MW rack TDP sum')
    for interval in (12, 10, 8):
        latency = serial_queue([i*interval for i in range(100)], [10]*100)
        print(f'FIFO arrival interval {interval} ms: p50={percentile_nearest(latency,.5):.1f}, p99={percentile_nearest(latency,.99):.1f} ms')
    print(f'Zero events in 3000 independent trials: p upper={zero_event_upper(3000):.8f}')
    print(f'Zero events in 1M independent trials: p upper={zero_event_upper(10**6):.8g}')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ModelTests))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
