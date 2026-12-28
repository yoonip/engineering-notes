#!/usr/bin/env python3
"""Synthetic arithmetic models; no NVIDIA hardware or SDK required."""
import math
import unittest


def frame_budget_ms(fps):
    if fps <= 0:
        raise ValueError('positive fps required')
    return 1000 / fps


def raw_video_gbps(width, height, fps, bits_per_pixel, cameras=1):
    if min(width, height, fps, bits_per_pixel, cameras) <= 0:
        raise ValueError('positive video parameters required')
    return width * height * fps * bits_per_pixel * cameras / 1e9


def mip_chain_bytes(width, height, bytes_per_texel):
    if min(width, height, bytes_per_texel) <= 0:
        raise ValueError('positive texture parameters required')
    total = 0
    while True:
        total += width * height * bytes_per_texel
        if width == height == 1:
            return total
        width, height = max(1, width // 2), max(1, height // 2)


def deadline_miss_rate(latencies_ms, deadline_ms):
    if not latencies_ms or deadline_ms <= 0 or min(latencies_ms) < 0:
        raise ValueError('invalid latency inputs')
    return sum(t > deadline_ms for t in latencies_ms) / len(latencies_ms)


def optical_pj_per_bit(watts, rate_gbps):
    if watts < 0 or rate_gbps <= 0:
        raise ValueError('invalid power/rate')
    return 1000 * watts / rate_gbps


def statevector_gib(qubits, complex_bytes=16):
    if qubits < 0 or complex_bytes <= 0:
        raise ValueError('invalid state vector parameters')
    return (2 ** qubits) * complex_bytes / 2**30


def repetition_logical_error(p):
    if not 0 <= p <= 1:
        raise ValueError('invalid error probability')
    return 3*p*p*(1-p) + p**3


def rmse(predicted, observed):
    if not predicted or len(predicted) != len(observed):
        raise ValueError('equal nonempty samples required')
    return math.sqrt(sum((a-b)**2 for a,b in zip(predicted, observed)) / len(observed))


def brier_score(probabilities, events):
    if not probabilities or len(probabilities) != len(events) or any(not 0 <= p <= 1 for p in probabilities) or any(e not in (0, 1) for e in events):
        raise ValueError('invalid binary forecast samples')
    return sum((p-e)**2 for p,e in zip(probabilities, events)) / len(events)


class Models(unittest.TestCase):
    def test_frame_budget(self):
        self.assertAlmostEqual(frame_budget_ms(120), 8.3333333333)

    def test_video(self):
        self.assertAlmostEqual(raw_video_gbps(1920,1080,60,12,8), 11.943936)

    def test_mip(self):
        self.assertEqual(mip_chain_bytes(4,4,4), 84)
        self.assertEqual(mip_chain_bytes(1,1,4), 4)

    def test_deadline(self):
        self.assertEqual(deadline_miss_rate([9,10,11,12],10), .5)

    def test_optical_energy(self):
        self.assertEqual(optical_pj_per_bit(8,800), 10)

    def test_statevector(self):
        self.assertEqual(statevector_gib(30),16)

    def test_repetition(self):
        self.assertAlmostEqual(repetition_logical_error(.01), .000298)

    def test_rmse(self):
        self.assertAlmostEqual(rmse([1,2,3],[0,2,4]), math.sqrt(2/3))

    def test_brier(self):
        self.assertAlmostEqual(brier_score([.9,.1],[1,0]), .01)

    def test_invalid(self):
        for fn,args in [(frame_budget_ms,(0,)), (raw_video_gbps,(0,1,1,1)), (mip_chain_bytes,(0,1,4)), (deadline_miss_rate,([],10)), (optical_pj_per_bit,(8,0)), (statevector_gib,(-1,)), (repetition_logical_error,(2,)), (rmse,([1],[])), (brier_score,([1.2],[1]))]:
            with self.assertRaises(ValueError):
                fn(*args)


def main():
    print('SYNTHETIC MODELS -- NOT PRODUCT MEASUREMENTS')
    for fps in (60,120,240):
        print(f'{fps} fps frame budget: {frame_budget_ms(fps):.3f} ms')
    print(f'4K RGBA8 full mip chain: {mip_chain_bytes(3840,2160,4)/2**20:.3f} MiB')
    print(f'8 x 1080p60 12-bit raw video: {raw_video_gbps(1920,1080,60,12,8):.6f} Gb/s')
    print(f'Deadline misses, synthetic [9,10,11,12] ms / 10 ms: {deadline_miss_rate([9,10,11,12],10):.1%}')
    print(f'Hypothetical 8 W / 800 Gb/s: {optical_pj_per_bit(8,800):.3f} pJ/bit')
    for n in (25,30,35,40):
        print(f'{n} qubits complex128 statevector: {statevector_gib(n):.3f} GiB')
    print(f'3-bit classical repetition error, independent p=.01: {repetition_logical_error(.01):.6f}')
    print(f'Synthetic forecast RMSE: {rmse([1,2,3],[0,2,4]):.6f}')
    print(f'Synthetic binary forecast Brier: {brier_score([.9,.1],[1,0]):.6f}')
    return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Models)).wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
