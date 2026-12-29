#!/usr/bin/env python3
"""Educational system models and local correctness tests, not AMD measurements."""
import hashlib
import math
import random
import tempfile
import unittest
from pathlib import Path


def ring_allreduce(ranks, size_bytes, bandwidth_Bps, alpha_s):
    if ranks < 2 or size_bytes < 0 or bandwidth_Bps <= 0 or alpha_s < 0:
        raise ValueError('invalid ring parameters')
    sent = 2 * (ranks - 1) / ranks * size_bytes
    return sent, 2 * (ranks - 1) * alpha_s + sent / bandwidth_Bps


def allreduce_sum(vectors):
    """Integer reference semantics, not a distributed transport implementation."""
    if not vectors or any(len(v) != len(vectors[0]) for v in vectors):
        raise ValueError('equal-size nonempty rank list required')
    return tuple(map(sum, zip(*vectors)))


def shard_reassemble(values, ranks):
    if ranks < 1:
        raise ValueError('positive rank count required')
    shards = [values[i*len(values)//ranks:(i+1)*len(values)//ranks]
              for i in range(ranks)]
    return shards, [item for shard in shards for item in shard]


def pipeline_efficiency(microbatches, stages):
    if min(microbatches, stages) < 1:
        raise ValueError('positive sizes required')
    return microbatches / (microbatches + stages - 1)


def counter_increment(values, resets=()):
    """Reset indices must be independently confirmed; otherwise reject decreases."""
    if not values or any(v < 0 for v in values):
        raise ValueError('nonnegative counter samples required')
    resets = set(resets)
    if not resets <= set(range(1, len(values))):
        raise ValueError('invalid reset index')
    total = 0
    for i, (old, new) in enumerate(zip(values, values[1:]), 1):
        if i in resets:
            total += new  # Observed post-reset increments only, from zero.
        elif new < old:
            raise ValueError('unexplained counter discontinuity')
        else:
            total += new - old
    return total


def energy_joules(times, watts):
    if len(times) != len(watts) or len(times) < 2:
        raise ValueError('matching time and power samples required')
    if not all(math.isfinite(x) for x in [*times, *watts]):
        raise ValueError('finite samples required')
    if any(w < 0 for w in watts) or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('nonnegative power and strictly increasing time required')
    return sum((b-a)*(x+y)/2 for a,b,x,y in zip(times,times[1:],watts,watts[1:]))


def acceptance(required):
    """Only required, independently assessed gates; unsupported is not PASS."""
    if not required or any(x not in ('PASS', 'FAIL', 'HOLD', 'N/A') for x in required):
        raise ValueError('invalid gate list')
    if 'FAIL' in required:
        return 'FAIL'
    if any(x != 'PASS' for x in required):
        return 'HOLD'
    return 'PASS'


def setup_slack(period, launch, capture, tcq, data, setup, uncertainty):
    return capture + period - setup - uncertainty - (launch + tcq + data)


def hold_slack(launch, capture, tcq, data, hold, uncertainty):
    return launch + tcq + data - (capture + hold + uncertainty)


def slack_summary(slacks):
    """Illustrative list, not the Vivado endpoint/group reporting convention."""
    if not slacks or not all(math.isfinite(s) for s in slacks):
        raise ValueError('finite slack samples required')
    negative = [s for s in slacks if s < 0]
    return min(slacks), sum(negative), len(negative)


def stream_reference(payloads, ready):
    """Always-valid source holds an entire beat until the sink accepts it."""
    i = 0
    accepted, trace = [], []
    for is_ready in ready:
        valid = i < len(payloads)
        beat = payloads[i] if valid else None
        trace.append((valid, bool(is_ready), beat))
        if valid and is_ready:
            accepted.append(beat)
            i += 1
    return accepted, trace


def ptp_estimate(t1, t2, t3, t4):
    forward, reverse = t2-t1, t4-t3
    return (forward-reverse)/2, (forward+reverse)/2


def psnr(reference, output, peak=1.0):
    if not reference or len(reference) != len(output) or peak <= 0:
        raise ValueError('invalid image comparison')
    mse = sum((a-b)**2 for a,b in zip(reference, output))/len(reference)
    return mse, math.inf if mse == 0 else 10*math.log10(peak**2/mse)


def display_rate(intervals_ms):
    if not intervals_ms or any(t <= 0 for t in intervals_ms):
        raise ValueError('positive intervals required')
    return 1000*len(intervals_ms)/sum(intervals_ms)


class Models(unittest.TestCase):
    def test_ring(self):
        sent, t = ring_allreduce(8, 1e9, 100e9, 2e-6)
        self.assertEqual(sent, 1.75e9)
        self.assertAlmostEqual(t, .017528)

    def test_reduce_reference(self):
        self.assertEqual(allreduce_sum([[1,2],[3,4],[5,6]]), (9,12))
        with self.assertRaises(ValueError): allreduce_sum([[1],[2,3]])

    def test_sharding(self):
        for n in range(33):
            for r in range(1,9):
                original = list(range(n))
                shards, reconstructed = shard_reassemble(original, r)
                self.assertEqual(len(shards), r)
                self.assertEqual(reconstructed, original)
                self.assertLessEqual(max(map(len,shards))-min(map(len,shards)), 1)

    def test_training_memory_and_batch(self):
        self.assertEqual(8*4*16, 512)
        self.assertEqual(7e9*16/8, 14e9)
        self.assertAlmostEqual(112e9/20e9, 5.6)

    def test_pipeline(self):
        self.assertAlmostEqual(pipeline_efficiency(8,4), 8/11)
        self.assertAlmostEqual(pipeline_efficiency(32,4), 32/35)

    def test_collective_bandwidth(self):
        self.assertAlmostEqual(1e9/.02/1e9*2*7/8, 87.5)

    def test_babel_and_transfer(self):
        self.assertAlmostEqual(12*1e6/100e-6/1e9, 120)
        self.assertAlmostEqual(1/1000+1/64+1/32, .047875)

    def test_counter_reset(self):
        self.assertEqual(counter_increment([4,7,9,1,3], {3}), 8)
        self.assertEqual(counter_increment([4,7,9]), 5)
        with self.assertRaises(ValueError): counter_increment([9,1])

    def test_energy(self):
        self.assertEqual(energy_joules([0,1,2],[100,140,120]), 250)
        with self.assertRaises(ValueError): energy_joules([0,0],[1,2])

    def test_acceptance(self):
        self.assertEqual(acceptance(['PASS','PASS']), 'PASS')
        self.assertEqual(acceptance(['PASS','N/A']), 'HOLD')
        self.assertEqual(acceptance(['PASS','HOLD']), 'HOLD')
        self.assertEqual(acceptance(['HOLD','FAIL']), 'FAIL')
        with self.assertRaises(ValueError): acceptance([])

    def test_setup_hold(self):
        self.assertAlmostEqual(setup_slack(10,.4,.7,.8,8.1,.3,.2), .9)
        self.assertAlmostEqual(hold_slack(.4,.7,.15,.12,.1,.05), -.18)

    def test_slack_summary(self):
        worst, negsum, count = slack_summary([.8,.4,-.2,-.6])
        self.assertAlmostEqual(worst,-.6)
        self.assertAlmostEqual(negsum,-.8)
        self.assertEqual(count,2)

    def test_stream_backpressure(self):
        rng = random.Random(42)
        for trial in range(100):
            # 128 beats per trial, with a packet-end sideband every 16 beats.
            payload = [(trial*128+i, i%16==15) for i in range(128)]
            ready = [rng.random() < .6 for _ in range(256)] + [True]*128
            accepted, trace = stream_reference(payload, ready)
            self.assertEqual(accepted,payload)
            for (v,r,b),(nv,nr,nb) in zip(trace,trace[1:]):
                if v and not r:
                    self.assertTrue(nv)
                    self.assertEqual(b,nb)

    def test_stream_not_complete(self):
        accepted,_ = stream_reference([(1,False),(2,True)], [False,True])
        self.assertEqual(accepted,[(1,False)])

    def test_fpga_bandwidth(self):
        self.assertEqual(512/8*250e6/1e9,16)
        self.assertAlmostEqual(16*.8,12.8)
        self.assertEqual(800/8,100)

    def test_storage_metrics(self):
        self.assertEqual(500000*4096,2048000000)
        self.assertAlmostEqual(500000*100e-6,50)

    def test_local_file_roundtrip(self):
        data = random.Random(20261229).randbytes(65536)
        expected = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/'owned_test_data.bin'
            p.write_bytes(data)
            result = p.read_bytes()
            self.assertEqual(result,data)
            self.assertEqual(hashlib.sha256(result).hexdigest(),expected)
            # Synthetic in-memory change only; do not corrupt an actual device.
            altered = bytes([result[0]^1])+result[1:]
            self.assertNotEqual(hashlib.sha256(altered).hexdigest(),expected)

    def test_ptp(self):
        self.assertEqual(ptp_estimate(0,60,100,140),(10,50))
        self.assertEqual(ptp_estimate(0,70,100,130),(20,50))

    def test_tsn_budget(self):
        self.assertAlmostEqual(1500*8/1e9*1e6,12)
        self.assertEqual(1e9*100e-6/8,12500)
        self.assertAlmostEqual(5-sum([.2,.7,.5,1.2,.8]),1.6)

    def test_render_scaling(self):
        self.assertEqual(3840*2160/(1920*1080),4)
        self.assertAlmostEqual(18/(4+2+2.5+2+2),1.44)
        self.assertAlmostEqual(20/(12+4),1.25)

    def test_image_metric(self):
        mse,p = psnr([0,1,0,1],[.1,.9,.2,.8])
        self.assertAlmostEqual(mse,.025)
        self.assertAlmostEqual(p,16.0205999133)
        self.assertEqual(psnr([1],[1]),(0,math.inf))

    def test_frame_pacing(self):
        self.assertAlmostEqual(display_rate([8,8,8,24]),1000/12)
        self.assertEqual(display_rate([8,8,8,24]),display_rate([12]*4))
        self.assertNotEqual(max([8,8,8,24]),max([12]*4))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError): ring_allreduce(1,1,1,0)
        with self.assertRaises(ValueError): pipeline_efficiency(0,4)
        with self.assertRaises(ValueError): psnr([],[])
        with self.assertRaises(ValueError): display_rate([0])


if __name__ == '__main__':
    print('Educational models only; no AMD hardware execution', flush=True)
    unittest.main(verbosity=2)
