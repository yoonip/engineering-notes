#!/usr/bin/env python3
"""Deterministic, CPU-only models. No GPU, network or radio device access."""
import math
import random
import unittest


def sectors(addresses, element_bytes=4, sector_bytes=32):
    if element_bytes <= 0 or sector_bytes <= 0 or any(a < 0 for a in addresses):
        raise ValueError('invalid address geometry')
    return len({s for a in addresses for s in range(a // sector_bytes, (a + element_bytes - 1) // sector_bytes + 1)})


def resident_blocks(threads, regs_per_thread, shared_bytes, max_threads, max_regs, max_shared, max_blocks):
    if min(threads, regs_per_thread, shared_bytes, max_threads, max_regs, max_shared, max_blocks) <= 0:
        raise ValueError('positive resources required')
    return min(max_blocks, max_threads // threads, max_regs // (threads * regs_per_thread), max_shared // shared_bytes)


def migration_ms(unique_pages, page_bytes, bandwidth_gbs, serial_fault_us=0):
    if min(unique_pages, page_bytes, serial_fault_us) < 0 or bandwidth_gbs <= 0:
        raise ValueError('invalid migration parameters')
    return unique_pages * page_bytes / (bandwidth_gbs * 1e9) * 1000 + unique_pages * serial_fault_us / 1000


def port_sum_tbps(ports, gbps):
    if min(ports, gbps) <= 0:
        raise ValueError('positive count and rate required')
    return ports * gbps / 8000


def intervals_union_ms(intervals):
    if any(a > b for a, b in intervals):
        raise ValueError('reversed interval')
    total = 0.0
    end = None
    for a, b in sorted(intervals):
        if end is None or a >= end:
            total += b - a
            end = b
        elif b > end:
            total += b - end
            end = b
    return total


def batch_waits(arrivals_ms, max_batch, max_wait_ms):
    """Ideal grouping only: no server occupancy or execution time."""
    if sorted(arrivals_ms) != arrivals_ms or max_batch < 1 or max_wait_ms < 0:
        raise ValueError('invalid arrivals or policy')
    batches = []
    i = 0
    while i < len(arrivals_ms):
        deadline = arrivals_ms[i] + max_wait_ms
        j = i + 1
        while j < len(arrivals_ms) and j - i < max_batch and arrivals_ms[j] <= deadline:
            j += 1
        dispatch = arrivals_ms[j - 1] if j - i == max_batch else deadline
        batches.append([dispatch - a for a in arrivals_ms[i:j]])
        i = j
    return batches


def pipeline_ms(stage_ms, batches):
    if not stage_ms or min(stage_ms) <= 0 or batches < 1:
        raise ValueError('invalid pipeline')
    return sum(stage_ms) + (batches - 1) * max(stage_ms)


def payload_mib(width, height, channels, bytes_per_channel, batch):
    if min(width, height, channels, bytes_per_channel, batch) <= 0:
        raise ValueError('positive geometry required')
    return width * height * channels * bytes_per_channel * batch / 2**20


def slot_ms(mu):
    if not isinstance(mu, int) or mu < 0:
        raise ValueError('nonnegative integer numerology required')
    return 1 / 2**mu


def qpsk_ber(ebn0_db, symbols=20000, seed=28):
    """Synthetic unit-energy QPSK, ideal AWGN, no actual radio or PHY SDK."""
    if symbols < 1:
        raise ValueError('positive count required')
    rng = random.Random(seed)
    sigma = math.sqrt(1 / (4 * 10**(ebn0_db / 10)))
    errors = 0
    for _ in range(symbols * 2):
        bit = rng.randrange(2)
        x = (1 if bit == 0 else -1) / math.sqrt(2)
        errors += (x + rng.gauss(0, sigma) < 0) != bool(bit)
    return errors / (2 * symbols)


class Tests(unittest.TestCase):
    def test_coalesced(self): self.assertEqual(sectors([i*4 for i in range(32)]), 4)
    def test_strided(self): self.assertEqual(sectors([i*32 for i in range(32)]), 32)
    def test_crossing(self): self.assertEqual(sectors([30]), 2)
    def test_resources(self): self.assertEqual(resident_blocks(256,64,32768,2048,65536,163840,32), 4)
    def test_migration(self): self.assertAlmostEqual(migration_ms(1024,4096,16,2), 2.310144)
    def test_ports(self): self.assertEqual(port_sum_tbps(144,800), 14.4)
    def test_intervals(self): self.assertEqual(intervals_union_ms([(0,4),(2,7),(8,9)]), 8)
    def test_batch_full(self): self.assertEqual(batch_waits([0,1,2,3],4,5), [[3,2,1,0]])
    def test_batch_timeout(self): self.assertEqual(batch_waits([0,10],4,3), [[3],[3]])
    def test_pipeline(self): self.assertEqual(pipeline_ms([4,6,8],10), 90)
    def test_payload(self): self.assertAlmostEqual(payload_mib(224,224,3,4,64), 36.75)
    def test_slot(self): self.assertEqual(slot_ms(2), .25)
    def test_qpsk(self): self.assertGreater(qpsk_ber(0), qpsk_ber(6))
    def test_invalid(self):
        with self.assertRaises(ValueError): batch_waits([2,1],4,5)
        with self.assertRaises(ValueError): slot_ms(-1)
        with self.assertRaises(ValueError): intervals_union_ms([(2,1)])


def main():
    print('CPU-ONLY SYNTHETIC ENGINEERING MODELS')
    print('32-lane 4B contiguous / 32B stride sectors:', sectors([i*4 for i in range(32)]), sectors([i*32 for i in range(32)]))
    print('Simplified resident blocks:', resident_blocks(256,64,32768,2048,65536,163840,32))
    print(f'1024 x 4 KiB migration model: {migration_ms(1024,4096,16,2):.6f} ms')
    print(f'144 x 800 Gb/s one-direction sum: {port_sum_tbps(144,800):.3f} TB/s')
    print(f'Interval union: {intervals_union_ms([(0,4),(2,7),(8,9)]):.1f} ms')
    print('Ideal batch waits:', batch_waits([0,1,2,3,10],4,5))
    print(f'10 batches, 4/6/8 ms stages: {pipeline_ms([4,6,8],10)} ms')
    print(f'64 x 224x224 RGB FP32 payload: {payload_mib(224,224,3,4,64):.2f} MiB')
    print(f'Normal-CP nominal slot at mu=2: {slot_ms(2):.3f} ms')
    for snr in (0,3,6):
        print(f'Synthetic QPSK AWGN Eb/N0={snr} dB, BER={qpsk_ber(snr):.6f}')
    return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
