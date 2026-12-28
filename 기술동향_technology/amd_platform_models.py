#!/usr/bin/env python3
"""Educational arithmetic and in-memory queue models; no device access."""
import math
import random
import struct
import unittest
from collections import deque


def gen6_raw_gbs(lanes):
    if lanes <= 0:
        raise ValueError('positive lane count required')
    return 64 * lanes / 8


def interleave(offset, ways, granularity):
    if offset < 0 or ways < 1 or granularity < 1:
        raise ValueError('invalid illustrative address mapping')
    stripe, within = divmod(offset, granularity)
    return stripe % ways, stripe // ways * granularity + within


def mixed_latency(remote_fraction, local_ns, remote_ns):
    if not 0 <= remote_fraction <= 1 or min(local_ns, remote_ns) < 0:
        raise ValueError('invalid latency inputs')
    return (1-remote_fraction)*local_ns + remote_fraction*remote_ns


def packed_bytes(count, bits, block=32, scale_bytes=1):
    if count < 0 or min(bits, block) < 1 or scale_bytes < 0:
        raise ValueError('invalid packing inputs')
    blocks, tail = divmod(count, block)
    return blocks*((block*bits+7)//8+scale_bytes) + ((tail*bits+7)//8+scale_bytes if tail else 0)


def e2m1_round(value, scale=1.0):
    """Illustrative nearest finite value; ties choose smaller magnitude, NOT OCP RNE."""
    if not math.isfinite(value) or not math.isfinite(scale) or scale <= 0:
        raise ValueError('finite values and positive scale required')
    levels = (0., .5, 1., 1.5, 2., 3., 4., 6.)
    nearest = min(levels, key=lambda q: abs(q-abs(value)/scale))
    return math.copysign(nearest*scale, value)


def bf16_finite_rne(value):
    """Round finite FP32 to BF16 then return FP32 representation; reject overflow."""
    if not math.isfinite(value):
        raise ValueError('finite FP32 required')
    raw = struct.unpack('>I', struct.pack('>f', value))[0]
    rounded = (raw + 0x7fff + ((raw >> 16) & 1)) & 0xffff0000
    if rounded & 0x7f800000 == 0x7f800000:
        raise OverflowError('result is not finite')
    return struct.unpack('>f', struct.pack('>I', rounded))[0]


def nested_walk_reads(guest_levels, nested_levels):
    if min(guest_levels, nested_levels) < 1:
        raise ValueError('positive levels required')
    return guest_levels*(nested_levels+1)+nested_levels


class Ring:
    """Single-threaded in-memory FIFO, not hardware/driver descriptor layout."""
    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError('positive capacity required')
        self.items = [None]*capacity
        self.p = self.c = 0

    def __len__(self):
        return self.p-self.c

    def push(self, item):
        if len(self) == len(self.items):
            raise BufferError('full')
        self.items[self.p % len(self.items)] = item
        self.p += 1

    def pop(self):
        if not len(self):
            raise BufferError('empty')
        i = self.c % len(self.items)
        item = self.items[i]
        self.items[i] = None
        self.c += 1
        return item


class Models(unittest.TestCase):
    def test_gen6(self):
        self.assertEqual([gen6_raw_gbs(n) for n in (4,8,16,96)], [32,64,128,768])
        self.assertAlmostEqual(gen6_raw_gbs(8)*.9*.8,46.08)
        self.assertEqual(64e9*500e-9,32000)

    def test_interleave(self):
        self.assertEqual([interleave(x,2,256) for x in (0,255,256,511,512,767)],
                         [(0,0),(0,255),(1,0),(1,255),(0,256),(0,511)])
        seen = {interleave(x,4,64) for x in range(4096)}
        self.assertEqual(len(seen),4096)

    def test_tier(self):
        self.assertAlmostEqual(mixed_latency(.2,100,250),130)
        self.assertEqual(mixed_latency(0,100,250),100)

    def test_link_energy(self):
        self.assertAlmostEqual(64*32e9*.5e-12,1.024)
        self.assertEqual(64*32e9/8,256e9)

    def test_ate(self):
        self.assertEqual(12*gen6_raw_gbs(4),384)
        self.assertAlmostEqual(12/35*3600,1234.2857142857142)

    def test_queue_math(self):
        self.assertAlmostEqual(2e6*10e-6,20)
        self.assertAlmostEqual(64/2e6*1e6,32)
        self.assertEqual(4096*2e6,8.192e9)

    def test_ring_limits(self):
        r = Ring(2)
        with self.assertRaises(BufferError): r.pop()
        r.push(1); r.push(2)
        with self.assertRaises(BufferError): r.push(3)
        self.assertEqual(r.pop(),1)
        r.push(3)
        self.assertEqual([r.pop(),r.pop()],[2,3])
        self.assertEqual(len(r),0)

    def test_ring_random(self):
        rng = random.Random(42)
        r = Ring(8); ref = deque()
        for i in range(10000):
            if not ref or (len(ref)<8 and rng.random()<.5):
                r.push(i); ref.append(i)
            else:
                self.assertEqual(r.pop(),ref.popleft())
            self.assertEqual(len(r),len(ref))
        while ref:
            self.assertEqual(r.pop(),ref.popleft())
        self.assertEqual(len(r),0)

    def test_packing(self):
        self.assertEqual(packed_bytes(32,4),17)
        self.assertEqual(packed_bytes(32,8),33)
        self.assertEqual(packed_bytes(7_000_000_000,4),3_718_750_000)
        self.assertEqual(packed_bytes(33,4),19)

    def test_e2m1(self):
        self.assertEqual([e2m1_round(x) for x in (0,.3,1,2.2,5.5)], [0,.5,1,2,6])
        self.assertEqual(e2m1_round(-9),-6)
        self.assertEqual(e2m1_round(1.25),1)
        self.assertEqual(e2m1_round(8,2),8)
        ref = [0,.3,1,2.2,5.5]
        q = [e2m1_round(x) for x in ref]
        self.assertAlmostEqual(sum(q)-sum(ref),.5)

    def test_bf16(self):
        self.assertEqual(bf16_finite_rne(1+2**-8),1)
        self.assertEqual(bf16_finite_rne(1+3*2**-8),1+2*2**-7)
        self.assertEqual(bf16_finite_rne(-1),-1)
        self.assertEqual(bf16_finite_rne(0),0)

    def test_nested_walk(self):
        self.assertEqual(nested_walk_reads(4,4),24)
        self.assertEqual(nested_walk_reads(4,4)+1,25)

    def test_cpu_metrics(self):
        self.assertEqual(2.4e9/1.2e9,2)
        self.assertEqual(2e7/4e8,.05)
        self.assertAlmostEqual(2e7/2.4e9*1000,8.333333333333334)
        self.assertEqual(128*4096,512*1024)

    def test_speculative(self):
        self.assertAlmostEqual(10/(19/3),30/19)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError): gen6_raw_gbs(0)
        with self.assertRaises(ValueError): interleave(-1,2,256)
        with self.assertRaises(ValueError): packed_bytes(3,0)
        with self.assertRaises(ValueError): e2m1_round(float('nan'))
        with self.assertRaises(ValueError): Ring(0)


if __name__ == '__main__':
    print('Educational models only; no AMD hardware access', flush=True)
    unittest.main(verbosity=2)
