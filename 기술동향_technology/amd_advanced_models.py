#!/usr/bin/env python3
"""Educational mathematical models, not measurements or AMD internal designs."""
import math
import unittest


def occupancy(max_waves, threads, wave_size, lds_total, lds_per_block):
    if min(max_waves, threads, wave_size, lds_total, lds_per_block) <= 0:
        raise ValueError('positive resource parameters required')
    waves = math.ceil(threads / wave_size)
    blocks = min(max_waves // waves, lds_total // lds_per_block)
    return blocks * waves / max_waves


def gemm_intensity(m, n, k, element_bytes=4):
    return 2 * m * n * k / (element_bytes * (m*k + k*n + m*n))


def pipeline_time(chunks, stages):
    if chunks < 1 or not stages or any(s <= 0 for s in stages):
        raise ValueError('invalid pipeline')
    return sum(stages) + (chunks-1)*max(stages)


def kv_bytes(layers, tokens, heads, dim, element_bytes, sequences=1):
    return layers*tokens*heads*dim*2*element_bytes*sequences


def dram_bandwidth(mts, channels, width_bytes):
    return mts*channels*width_bytes/1000


def mixed_bandwidth(local_fraction, local_bw, remote_bw):
    if not 0 <= local_fraction <= 1 or min(local_bw, remote_bw) <= 0:
        raise ValueError('invalid traffic mixture')
    return 1/(local_fraction/local_bw+(1-local_fraction)/remote_bw)


def arrhenius(ea_ev, use_k, stress_k):
    if ea_ev < 0 or min(use_k, stress_k) <= 0:
        raise ValueError('invalid physical parameters')
    return math.exp(ea_ev/8.617333262e-5*(1/use_k-1/stress_k))


def zero_poisson_upper(exposure, confidence=.95):
    if exposure <= 0 or not 0 < confidence < 1:
        raise ValueError('invalid exposure or confidence')
    return -math.log1p(-confidence)/exposure


def zero_binomial_upper(n, confidence=.95):
    if n < 1 or not 0 < confidence < 1:
        raise ValueError('invalid sample size or confidence')
    return -math.expm1(math.log1p(-confidence)/n)


def nearest_rank(values, q):
    if not values or not 0 < q <= 1:
        raise ValueError('invalid values or quantile')
    return sorted(values)[math.ceil(q*len(values))-1]


def hls_min_ii(recurrence_latency, distance, operations, capacity):
    if min(distance, capacity) <= 0 or min(recurrence_latency, operations) < 0:
        raise ValueError('invalid HLS resource parameters')
    return max(1, math.ceil(recurrence_latency/distance), math.ceil(operations/capacity))


class Models(unittest.TestCase):
    def test_occupancy(self):
        for lds, expected in [(8, 1), (16, 1), (24, .5), (40, .25)]:
            self.assertAlmostEqual(occupancy(16, 256, 64, 64, lds), expected)

    def test_gemm(self):
        self.assertAlmostEqual(gemm_intensity(1024, 1024, 1024), 1024/6)

    def test_pipeline(self):
        self.assertEqual(pipeline_time(10, [2,3,1]), 33)
        with self.assertRaises(ValueError):
            pipeline_time(0, [2,3,1])

    def test_kv(self):
        self.assertEqual(kv_bytes(32,8192,8,128,2), 2**30)
        self.assertEqual(kv_bytes(32,8192,8,128,2,16), 16*2**30)

    def test_dram(self):
        self.assertAlmostEqual(dram_bandwidth(6400,8,8),409.6)
        self.assertAlmostEqual(.6*15+.1*30+.3*45,25.5)
        self.assertAlmostEqual(mixed_bandwidth(.8,100,50),250/3)

    def test_arrhenius(self):
        self.assertTrue(77 < arrhenius(.7,328.15,398.15) < 78)
        self.assertEqual(arrhenius(.7,328.15,328.15),1)

    def test_ber_fit(self):
        self.assertAlmostEqual(zero_poisson_upper(6.25e9*60)*1e12,7.98861939614)
        self.assertAlmostEqual(zero_poisson_upper(1e6)*1e9,2995.73227355)

    def test_binomial(self):
        self.assertAlmostEqual(zero_binomial_upper(1000),.0029912495451)
        with self.assertRaises(ValueError):
            zero_binomial_upper(0)

    def test_quantile(self):
        self.assertEqual(nearest_rank(list(range(1,101)),.99),99)
        self.assertEqual(nearest_rank([10,1,2],1),10)

    def test_manufacturing(self):
        self.assertAlmostEqual(1000*.95*.98*.97,903.07)
        self.assertAlmostEqual(3/100000*1e6,30)

    def test_ila_and_hls(self):
        self.assertAlmostEqual(4096/100e6*1e6,40.96)
        self.assertEqual(hls_min_ii(3,1,5,2),3)
        self.assertEqual(hls_min_ii(0,1,0,1),1)

    def test_energy_and_doe(self):
        self.assertAlmostEqual(130*.7,91)
        self.assertEqual((70-100)-(110-100),-40)


if __name__ == '__main__':
    print('Analytical models only; no hardware execution', flush=True)
    print(f'Arrhenius example AF: {arrhenius(.7,328.15,398.15):.4f}', flush=True)
    print(f'Zero-failure FIT bound: {zero_poisson_upper(1e6)*1e9:.4f}', flush=True)
    print(f'Ideal pipeline: {pipeline_time(10,[2,3,1])} ms', flush=True)
    print(f'KV cache: {kv_bytes(32,8192,8,128,2)/2**30:.1f} GiB', flush=True)
    unittest.main(verbosity=2)
