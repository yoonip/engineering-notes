"""Public-spec arithmetic and synthetic engineering models; NOT Apple hardware tests.
Run: python apple_2026_models.py ; python apple_2026_models.py --test
Decimal GB/GB/s, binary GiB only where explicitly stated.
"""
import argparse
import math
import unittest


def bandwidth_gbs(rate_mts, width_bits, efficiency=1.0):
    if rate_mts <= 0 or width_bits <= 0 or not 0 < efficiency <= 1:
        raise ValueError('positive rate/width and efficiency in (0,1] required')
    return rate_mts * width_bits / 8000 * efficiency


def buffer_bytes(producer_gbs, stall_us):
    if min(producer_gbs, stall_us) < 0:
        raise ValueError('negative input')
    return math.ceil(producer_gbs * stall_us * 1000)


def roofline_tflops(peak_tflops, bw_gbs, intensity):
    if min(peak_tflops, bw_gbs, intensity) < 0:
        raise ValueError('negative input')
    return min(peak_tflops, bw_gbs * intensity / 1000)


def weights_gb(parameters_b, bits):
    if min(parameters_b, bits) <= 0:
        raise ValueError('positive inputs required')
    return parameters_b * bits / 8


def kv_gib(layers, heads_kv, head_dim, bytes_per_element, tokens, batch=1):
    if min(layers, heads_kv, head_dim, bytes_per_element, tokens, batch) <= 0:
        raise ValueError('positive inputs required')
    return 2 * layers * heads_kv * head_dim * bytes_per_element * tokens * batch / 2**30


def decode_upper_tps(bw_gbs, weight_gb, efficiency=1.0):
    if bw_gbs <= 0 or weight_gb <= 0 or not 0 < efficiency <= 1:
        raise ValueError('invalid bandwidth, size or efficiency')
    return bw_gbs * efficiency / weight_gb


def speedup(serial_fraction, workers, normalized_overhead=0.0):
    if not 0 <= serial_fraction <= 1 or workers < 1 or normalized_overhead < 0:
        raise ValueError('invalid Amdahl model parameters')
    return 1 / (serial_fraction + (1-serial_fraction)/workers + normalized_overhead)


def toy_yield(die_yield, dies, package_yield):
    if not 0 <= die_yield <= 1 or not 0 <= package_yield <= 1 or dies < 1:
        raise ValueError('invalid yield model parameters')
    return die_yield**dies * package_yield


def thermal_rise(power_w, r_k_w, c_j_k, seconds):
    if power_w < 0 or min(r_k_w, c_j_k) <= 0 or seconds < 0:
        raise ValueError('invalid thermal model parameters')
    return -power_w * r_k_w * math.expm1(-seconds/(r_k_w*c_j_k))


def zero_failure_upper(n, confidence=0.95):
    if n < 1 or not 0 < confidence < 1:
        raise ValueError('invalid sample size or confidence')
    return -math.expm1(math.log1p(-confidence)/n)


def cpk(mean, sigma, lsl, usl):
    if sigma <= 0 or lsl >= usl:
        raise ValueError('invalid process capability parameters')
    return min(usl-mean, mean-lsl)/(3*sigma)


class ModelTests(unittest.TestCase):
    def test_bandwidth(self):
        self.assertAlmostEqual(bandwidth_gbs(8533, 32), 34.132)
        self.assertAlmostEqual(bandwidth_gbs(8533, 32, .65), 22.1858)

    def test_buffer(self):
        self.assertEqual(buffer_bytes(2, 200), 400000)

    def test_roofline(self):
        self.assertAlmostEqual(roofline_tflops(10, 170, 2), .34)
        self.assertEqual(roofline_tflops(5, 170, 50), 5)

    def test_weights(self):
        self.assertEqual(weights_gb(70, 4), 35)
        self.assertEqual(weights_gb(200, 4), 100)

    def test_kv(self):
        self.assertEqual(kv_gib(32, 8, 128, 2, 32768), 4)
        self.assertEqual(kv_gib(32, 8, 128, 2, 32768, 2), 8)

    def test_decode(self):
        self.assertAlmostEqual(decode_upper_tps(1200, 35, .6), 20.5714285714)
        self.assertEqual(decode_upper_tps(170, 4), 42.5)

    def test_speedup(self):
        self.assertAlmostEqual(speedup(.05, 4), 1/.2875)
        self.assertLess(speedup(.05, 4, .1), speedup(.05, 4))

    def test_yield(self):
        self.assertAlmostEqual(toy_yield(.95, 4, .98), .798216125)

    def test_thermal(self):
        self.assertEqual(thermal_rise(3, 8, 10, 0), 0)
        self.assertAlmostEqual(thermal_rise(3, 8, 10, 60), 12.6632027342)
        self.assertAlmostEqual(thermal_rise(3, 8, 10, 1e6), 24)

    def test_stats(self):
        self.assertAlmostEqual(zero_failure_upper(100), .0295130496)
        self.assertLess(zero_failure_upper(10000), zero_failure_upper(100))
        self.assertAlmostEqual(cpk(10, .1, 9.5, 10.5), 5/3)

    def test_invalid(self):
        for f, args in [(bandwidth_gbs,(0,32)), (kv_gib,(1,1,1,1,0)),
                        (decode_upper_tps,(100,0)), (speedup,(1.1,4)),
                        (thermal_rise,(1,0,1,1)), (zero_failure_upper,(0,))]:
            with self.subTest(f=f.__name__):
                with self.assertRaises(ValueError):
                    f(*args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test', action='store_true')
    args = parser.parse_args()
    if args.test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ModelTests)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    print('MODELED VALUES ONLY; not device benchmarks')
    print(f'Toy LPDDR bandwidth: {bandwidth_gbs(8533,32):.3f} GB/s')
    print(f'Toy stall buffer: {buffer_bytes(2,200)} bytes')
    print(f'Roofline bandwidth term (170 GB/s, intensity 2): {roofline_tflops(10,170,2):.2f} TFLOP/s')
    print(f'70B INT4 weight lower bound: {weights_gb(70,4):.1f} GB')
    print(f'KV example: {kv_gib(32,8,128,2,32768):.2f} GiB')
    print(f'Conditional decode bound: {decode_upper_tps(1200,35,.6):.2f} tok/s')
    print(f'Toy four-way speedup with overhead: {speedup(.05,4,.1):.2f}x')
    print(f'Toy independent package yield: {toy_yield(.95,4,.98):.4%}')
    print(f'Toy temperature rise at 60 s: {thermal_rise(3,8,10,60):.2f} K')
    print(f'Zero failures / 10000 trials: upper bound {zero_failure_upper(10000):.5%}')
    print(f'Toy Cpk: {cpk(10,.1,9.5,10.5):.2f}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
