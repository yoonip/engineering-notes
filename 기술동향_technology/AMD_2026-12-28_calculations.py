#!/usr/bin/env python3
"""Analytical calculations only; no AMD GPU or hardware measurement."""
import math


def roofline(peak_tflops, bandwidth_tbps, intensity):
    return min(peak_tflops, bandwidth_tbps * intensity)


def ring_seconds(ranks, message_bytes, bandwidth_bytes_s, hop_seconds):
    if ranks < 2 or bandwidth_bytes_s <= 0:
        raise ValueError('invalid rank count or bandwidth')
    return 2 * (ranks - 1) * hop_seconds + 2 * (ranks - 1) / ranks * message_bytes / bandwidth_bytes_s


def ber_upper_zero(bits, confidence=0.95):
    if bits <= 0 or not 0 < confidence < 1:
        raise ValueError('invalid bits or confidence')
    return -math.log1p(-confidence) / bits


def main():
    hpl = 220.79 / 323.90
    capacity = 72 * 432 / 1000
    bandwidth = 72 * 23.3 / 1000
    fp4 = 72 * 40.3 / 1000
    fp8 = 72 * 20.1 / 1000
    ring = ring_seconds(8, 1e9, 50e9, 2e-6)
    print(f'Lux HPL registered efficiency: {hpl:.4%}')
    print(f'Helios 72 MI455X: {capacity:.3f} TB, {bandwidth:.4f} PB/s, FP4 {fp4:.4f} EFLOPS, FP8 {fp8:.4f} EFLOPS')
    for name, peak, bw in [('MI355X', 5000, 8), ('MI455X', 20100, 23.3)]:
        print(f'{name} FP8 ridge: {peak / bw:.2f} FLOP/byte')
        for intensity in (10, 100, 500, 1000):
            print(f'  AI={intensity}: {roofline(peak, bw, intensity):.2f} TFLOP/s upper bound')
    print(f'Ring illustration: {ring * 1000:.3f} ms')
    print(f'Zero-error BER upper bound at 3e12 bits: {ber_upper_zero(3e12):.3e}')
    print(f'DDR5 16 channels: {16 * 8 * 8000 / 1000:.1f} GB/s; MRDIMM: {16 * 8 * 12800 / 1000:.1f} GB/s')
    assert math.isclose(hpl, 0.6816610064834826)
    assert math.isclose(capacity, 31.104)
    assert math.isclose(bandwidth, 1.6776)
    assert math.isclose(fp4, 2.9016)
    assert math.isclose(fp8, 1.4472)
    assert math.isclose(ring, 0.035028)
    assert ber_upper_zero(3e12) < 1e-12
    assert roofline(20100, 23.3, 100) == 2330
    print('PASS: analytical calculation assertions (NOT hardware validation)')


if __name__ == '__main__':
    main()
