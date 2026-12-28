#!/usr/bin/env python3
"""Public-spec arithmetic and illustrative models; NOT hardware measurements."""
import math


def roofline_pflops(peak_pf, bw_tb_s, intensity):
    """Decimal SI units; intensity in FLOP/byte."""
    return min(peak_pf, bw_tb_s * intensity / 1000)


def kv_bytes(layers, heads, dim, tokens, element_bytes, batch=1):
    return 2 * layers * heads * dim * tokens * element_bytes * batch


def zero_error_ber(bits, confidence=0.95):
    if bits <= 0 or not 0 < confidence < 1:
        raise ValueError("positive bits and confidence between 0 and 1 required")
    return -math.log1p(-confidence) / bits


def radiator_area(power_w, temperature_k, emissivity, sink_k=0):
    if not (power_w >= 0 and temperature_k > sink_k >= 0 and 0 < emissivity <= 1):
        raise ValueError("invalid physical inputs")
    return power_w / (emissivity * 5.670374419e-8 * (temperature_k**4 - sink_k**4))


def main():
    print("EDUCATIONAL CALCULATIONS -- NO HARDWARE MEASUREMENTS")
    print(f"Rack HBM capacity: {72 * 288 / 1000:.3f} TB")
    print(f"Rack HBM endpoint bandwidth sum: {72 * 19.2:.1f} TB/s")
    print(f"BF16 ridge point: {4 * 1000 / 19.2:.2f} FLOP/B")
    for intensity in (10, 20, 50, 100, 200, 300):
        print(f"Roofline I={intensity:3}: {roofline_pflops(4, 19.2, intensity):.3f} PFLOPS")
    kv = kv_bytes(80, 8, 128, 32768, 2)
    print(f"Illustrative KV: {kv / 2**30:.1f} GiB/request; {16 * kv / 2**30:.1f} GiB/16 requests")
    ring_bytes = 2 * 71 / 72 * 1e9
    print(f"Ring all-reduce transfer-only time: {ring_bytes / 1e12 * 1000:.3f} ms")
    print(f"Agent GPU-only speedup: {100 / (45 / 2 + 40 + 15):.3f}x")
    print(f"Disaggregation minimum effective bandwidth: {2 * 2**30 / .09 / 1e9:.3f} GB/s")
    print(f"Disaggregation total at 10 GB/s: {210 + 2 * 2**30 / 1e10 * 1000:.3f} ms")
    print(f"Ideal radiator area (100 kW hypothetical): {radiator_area(100000, 350, .85):.2f} m^2")
    print(f"100 MW / 40k GPU equivalents: {100000 / 40000:.2f} kW/GPU-equivalent")
    print(f"Facility 100 MW at assumed PUE 1.15: {100 / 1.15:.2f} MW IT")
    rubin = 41414.2 / 100.89
    gb300 = 2210.4 / 60
    print(f"Published example TPS/kW: Rubin {rubin:.2f}, GB300 {gb300:.2f}; ratio {rubin / gb300:.3f}x")
    print(f"Published example TTFT P90 ratio: {4673.9 / 2305.1:.3f}x")
    print(f"Zero-error BER upper bound: {zero_error_ber(1e11 * 60):.3e}")
    print(f"Time for BER bound 1e-15 at hypothetical 100 Gb/s: {(-math.log(.05) / 1e-15 / 1e11 / 3600):.3f} h")
    assert math.isclose(roofline_pflops(4, 19.2, 100), 1.92)
    assert roofline_pflops(4, 19.2, 300) == 4
    assert kv == 10 * 2**30
    assert 11.0 < rubin / gb300 < 11.3
    assert 138 < radiator_area(100000, 350, .85) < 139
    assert 4.9e-13 < zero_error_ber(6e12) < 5.1e-13
    print("PASS: six arithmetic assertions (not device validation)")


if __name__ == "__main__":
    main()
