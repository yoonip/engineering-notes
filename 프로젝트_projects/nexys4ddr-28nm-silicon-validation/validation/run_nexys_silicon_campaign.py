#!/usr/bin/env python3
"""
10-Stage Full-Chip 28nm Artix-7 (XC7A100T) Sub-Cycle Physical Silicon, DDR2-400 78ps Eye/Rowhammer,
Custom JTAG BSCANE2, ISO-26262 ICAPE2/FRAME_ECCE2/TMR SEU, & 5-Chip Board SLT Campaign Runner.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import struct
import subprocess
import time
from pathlib import Path
from typing import Any

import serial

from silicon_28nm_digital_twin import (
    IDELAYE2_TAP_PS,
    MMCM_FINE_PS_STEP_PS,
    build_28nm_digital_twin_correlation,
)

NX_SOF0 = 0xA5
NX_SOF1 = 0x5A
OP_PING = 0x01
OP_READ32 = 0x02
OP_WRITE32 = 0x03
OP_BURST_READ32 = 0x04


def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return crc


def xadc_raw_to_temp_c(raw16: int) -> float:
    return (raw16 * 503.975 / 65536.0) - 273.15


def xadc_raw_to_volts(raw16: int) -> float:
    return raw16 * 3.0 / 65536.0


def adt7420_raw_to_temp_c(raw16: int) -> float:
    signed = raw16 - 65536 if (raw16 & 0x8000) else raw16
    return signed / 128.0


class NexysSiliconClient:
    def __init__(self, port: str, baud: int = 921600) -> None:
        self.port = port
        self.ser = serial.Serial(port=port, baudrate=baud, timeout=0.25)
        self.ser.reset_input_buffer()
        self.ser.reset_output_buffer()
        self.seq = 0
        self.rx_buf = bytearray()

    def close(self) -> None:
        if self.ser and self.ser.is_open:
            self.ser.close()

    def transact(self, op: int, payload: bytes = b"", timeout_s: float = 0.5) -> bytes:
        self.seq = (self.seq + 1) & 0xFF
        hdr = bytes([self.seq, op, len(payload)]) + payload
        crc = crc16_ccitt(hdr)
        frame = bytes([NX_SOF0, NX_SOF1]) + hdr + struct.pack("<H", crc)
        self.ser.write(frame)

        deadline = time.perf_counter() + timeout_s
        while time.perf_counter() < deadline:
            waiting = self.ser.in_waiting
            chunk = self.ser.read(waiting if waiting > 0 else 1)
            if chunk:
                self.rx_buf.extend(chunk)
            while len(self.rx_buf) >= 7:
                if self.rx_buf[0] != NX_SOF0:
                    del self.rx_buf[0]
                    continue
                if self.rx_buf[1] != NX_SOF1:
                    del self.rx_buf[0]
                    continue
                rlen = self.rx_buf[4]
                if rlen > 196:
                    del self.rx_buf[:2]
                    continue
                total = 7 + rlen
                if len(self.rx_buf) < total:
                    break
                pkt = bytes(self.rx_buf[:total])
                del self.rx_buf[:total]
                rseq, rop = pkt[2], pkt[3]
                rpl = pkt[5 : 5 + rlen]
                wcrc = struct.unpack("<H", pkt[5 + rlen : 7 + rlen])[0]
                if wcrc != crc16_ccitt(pkt[2 : 5 + rlen]):
                    raise RuntimeError(f"CRC mismatch on op 0x{op:02X}")
                if rop == 0xFF:
                    raise RuntimeError(f"Device returned error frame: {rpl.hex()}")
                if rseq == self.seq and rop == (op | 0x80):
                    return rpl
        raise TimeoutError(f"Timeout waiting for response to op 0x{op:02X} seq={self.seq}")

    def ping(self) -> dict[str, int]:
        pl = self.transact(OP_PING)
        magic, uptime, rx_ok, crc_err = struct.unpack("<IIHH", pl)
        return {"magic": magic, "uptime_cycles": uptime, "rx_ok": rx_ok, "crc_err": crc_err}

    def read32(self, addr: int) -> int:
        pl = self.transact(OP_READ32, struct.pack("<H", addr))
        _, val = struct.unpack("<HI", pl)
        return val

    def write32(self, addr: int, val: int) -> int:
        pl = self.transact(OP_WRITE32, struct.pack("<HI", addr, val & 0xFFFFFFFF))
        _, rb = struct.unpack("<HI", pl)
        return rb

    def burst_read32(self, base_addr: int, count: int, fixed: bool = False) -> list[int]:
        pl = self.transact(OP_BURST_READ32, struct.pack("<HBB", base_addr, count, 1 if fixed else 0))
        return list(struct.unpack(f"<{count}I", pl))

    def wait_bit31(self, addr: int, timeout_s: float = 1.0) -> int:
        deadline = time.perf_counter() + timeout_s
        while time.perf_counter() < deadline:
            v = self.read32(addr)
            if v & 0x80000000:
                return v
            time.sleep(0.001)
        raise TimeoutError(f"Timeout polling done bit31 at MMIO 0x{addr:04X}")

    def trigger_and_wait_bit31(self, addr: int, cmd_val: int, per_try_s: float = 0.05, retries: int = 8) -> int:
        for _ in range(retries):
            self.write32(addr, cmd_val)
            try:
                return self.wait_bit31(addr, timeout_s=per_try_s)
            except TimeoutError:
                continue
        raise TimeoutError(f"Timeout after {retries} trigger attempts at MMIO 0x{addr:04X}")

    def goto_ps_step(self, step: int) -> int:
        u16_step = step & 0xFFFF
        self.write32(0x0100, (1 << 16) | u16_step)
        deadline = time.perf_counter() + 0.5
        while time.perf_counter() < deadline:
            v = self.read32(0x0100)
            if not (v & (1 << 16)):
                cur = v & 0xFFFF
                return cur - 65536 if (cur & 0x8000) else cur
            time.sleep(0.0005)
        raise TimeoutError(f"Timeout moving MMCM Fine-PS to {step}")

    def read_xadc(self) -> dict[str, float]:
        r18, r1c, r20 = self.burst_read32(0x0018, 3)
        t_raw = r18 & 0xFFFF
        vint_raw = (r18 >> 16) & 0xFFFF
        vaux_raw = r1c & 0xFFFF
        vbram_raw = (r1c >> 16) & 0xFFFF
        vmin_raw = r20 & 0xFFFF
        vmax_raw = (r20 >> 16) & 0xFFFF
        return {
            "temp_c": xadc_raw_to_temp_c(t_raw),
            "vccint_mv": xadc_raw_to_volts(vint_raw) * 1000.0,
            "vccaux_mv": xadc_raw_to_volts(vaux_raw) * 1000.0,
            "vccbram_mv": xadc_raw_to_volts(vbram_raw) * 1000.0,
            "vccint_min_mv": xadc_raw_to_volts(vmin_raw) * 1000.0,
            "vccint_max_mv": xadc_raw_to_volts(vmax_raw) * 1000.0,
        }


def run_campaign(port: str, root: Path) -> dict[str, Any]:
    ev_dir = root / "evidence"
    ev_dir.mkdir(parents=True, exist_ok=True)

    jtag_ev_path = ev_dir / "jtag_bscan_live_audit.json"
    jtag_ev = json.loads(jtag_ev_path.read_text(encoding="utf-8")) if jtag_ev_path.exists() else {}

    vivado_ev_path = ev_dir / "vivado_physical_implementation.json"
    vivado_ev = json.loads(vivado_ev_path.read_text(encoding="utf-8")) if vivado_ev_path.exists() else {}

    summary: dict[str, Any] = {}
    client = NexysSiliconClient(port, 921600)

    try:
        # =====================================================================
        # STAGE 01: Die Identity (DNA_PORT), JTAG BSCANE2 Coherence & XADC Rails
        # =====================================================================
        print("[Stage 01/10] 28nm Wafer DNA_PORT, JTAG BSCANE2 Dual-Master Coherence & XADC Rails...")
        client.write32(0x002C, 0x0001)
        ping_info = client.ping()
        magic, ver, uptime, status, dna_lo, dna_hi = client.burst_read32(0x0000, 6)
        scratch_from_jtag = client.read32(0x0028)
        fabric_dna_57b = ((dna_hi & 0x01FFFFFF) << 32) | dna_lo
        jtag_dna_str = jtag_ev.get("jtag_efuse_dna_hex", "0x0")
        jtag_dna_int = int(jtag_dna_str, 16)
        # Xilinx JTAG EFUSE.FUSE_DNA shifts 64-bit LSB-first whereas in-fabric DNA_PORT shifts 57-bit MSB-first!
        bitrev64_jtag_57b = int(f"{jtag_dna_int:064b}"[::-1], 2) & ((1 << 57) - 1)
        dna_match = (fabric_dna_57b == bitrev64_jtag_57b) and (fabric_dna_57b != 0)
        xadc0 = client.read_xadc()

        s1 = {
            "arch_magic_hex": f"0x{magic:08X}",
            "arch_version_hex": f"0x{ver:08X}",
            "sys_status_hex": f"0x{status:08X}",
            "mmcm_locked": bool(status & (1 << 15)),
            "dna_done": bool(status & (1 << 16)),
            "idelayctrl_rdy": bool(status & (1 << 17)),
            "ddr2_init_done": bool(status & (1 << 18)),
            "qspi_probe_done": bool(status & (1 << 19)),
            "fabric_dna_57b_hex": f"0x{fabric_dna_57b:015X}",
            "jtag_bitrev64_57b_hex": f"0x{bitrev64_jtag_57b:015X}",
            "jtag_efuse_dna_hex": jtag_dna_str,
            "dna_cross_check_match": dna_match,
            "jtag_bscan_scratch_coherence_hex": f"0x{scratch_from_jtag:08X}",
            "jtag_bscan_coherence_pass": (scratch_from_jtag == 0x55AA7100),
            "xadc_baseline": xadc0,
            "ping": ping_info,
        }
        (ev_dir / "stage01_die_identity_and_jtag.json").write_text(json.dumps(s1, indent=2), encoding="utf-8")
        summary["stage01_die_identity_and_jtag"] = s1

        # =====================================================================
        # STAGE 02: 128-Tap CARRY4 Picosecond TDC In-Situ Calibration & Droop Shift
        # =====================================================================
        print("[Stage 02/10] 128-Tap CARRY4 Picosecond TDC Self-Calibration (14.881 ps MMCM Fine-PS)...")
        client.write32(0x002C, 0x0003)
        client.write32(0x0104, 0x00)  # Power-Virus OFF
        # Fine single-step (14.881 ps!) scan across [-52..+20] covering the entire 128-tap CARRY4 propagation ramp
        tdc_pts = []
        for step in range(-52, 21, 1):
            cur = client.goto_ps_step(step)
            client.write32(0x0200, 0x80000000)
            st = client.wait_bit31(0x0200)
            raw_w = client.burst_read32(0x0204, 4)
            ones_sum64 = st & 0xFFFF
            edge_tap = (st >> 16) & 0xFF
            bitmap_hex = f"0x{raw_w[3]:08X}{raw_w[2]:08X}{raw_w[1]:08X}{raw_w[0]:08X}"
            tdc_pts.append({
                "ps_step": cur,
                "phase_shift_ps": round(cur * MMCM_FINE_PS_STEP_PS, 3),
                "mean_ones_taps": round(ones_sum64 / 64.0, 3),
                "leading_edge_tap": edge_tap,
                "raw_128b_hex": bitmap_hex,
            })

        # Find mid-chain tap (~64 taps) to monitor live CARRY4 delay pushout under 0..8 Power-Virus banks!
        mid_pt = min(tdc_pts, key=lambda p: abs(p["mean_ones_taps"] - 64.0))
        client.goto_ps_step(mid_pt["ps_step"])
        tdc_droop_load = []
        for banks in range(0, 9):
            mask = (1 << banks) - 1
            client.write32(0x0104, mask)
            time.sleep(0.015)
            acc_taps = 0.0
            for _ in range(8):
                client.write32(0x0200, 0x80000000)
                st = client.wait_bit31(0x0200)
                acc_taps += (st & 0xFFFF) / 64.0
            xr = client.read_xadc()
            tdc_droop_load.append({
                "active_banks": banks,
                "pv_mask_hex": f"0x{mask:02X}",
                "mean_propagated_taps": round(acc_taps / 8.0, 4),
                "vccint_mv": round(xr["vccint_mv"], 2),
                "die_temp_c": round(xr["temp_c"], 2),
            })
        client.write32(0x0104, 0x00)
        client.goto_ps_step(0)

        with (ev_dir / "stage02_tdc_calibration.csv").open("w", newline="", encoding="utf-8") as cf:
            w = csv.DictWriter(cf, fieldnames=["ps_step", "phase_shift_ps", "mean_ones_taps", "leading_edge_tap", "raw_128b_hex"])
            w.writeheader()
            w.writerows(tdc_pts)

        s2 = {
            "mid_chain_anchor_step": mid_pt["ps_step"],
            "sweep_points": tdc_pts,
            "power_virus_tdc_droop_response": tdc_droop_load,
        }
        (ev_dir / "stage02_tdc_calibration.json").write_text(json.dumps(s2, indent=2), encoding="utf-8")
        summary["stage02_tdc_in_situ_calibration"] = s2

        # =====================================================================
        # STAGE 03: 2D Sub-Cycle Phase (14.881 ps) x di/dt Power-Virus Timing Shmoo
        # =====================================================================
        print("[Stage 03/10] 2D Sub-Cycle Timing Shmoo (14.881 ps MMCM Phase x 8-Bank Power-Virus Droop)...")
        client.write32(0x002C, 0x0007)
        client.write32(0x0104, 0x00)

        # First locate setup-violation cliff (BER > 1.5e-4, i.e. > 2 errors / 16,384 trials) across Cones 0..3
        cone_cliffs: dict[int, int] = {}
        for cone in range(4):
            cliff_step = -120
            for step in range(36, -120, -2):
                client.goto_ps_step(step)
                client.write32(0x0108, 0x80000000 | (cone << 24) | 16384)
                st = client.wait_bit31(0x0108)
                errs = st & 0x00FFFFFF
                if errs > 2:
                    cliff_step = step
                    break
            cone_cliffs[cone] = cliff_step

        # Sweep Cone 1 across its full setup-margin transition (+24 down to -30 in 2-step = 29.76 ps grid)
        # capturing Green (BER <= 1.5e-4), Amber (tail setup errors), and Red (hard setup collapse > 1% BER)!
        target_cone = 1
        shmoo_steps = list(range(24, -31, -2))

        shmoo_rows = []
        cliff_by_banks: dict[int, float] = {}
        vcc_quiet_mv = client.read_xadc()["vccint_mv"]
        client.write32(0x0020, 1)  # Reset campaign min/max droop catchers

        for banks in range(0, 9):
            mask = (1 << banks) - 1
            client.write32(0x0104, mask)
            time.sleep(0.020)
            xr = client.read_xadc()
            first_fail_ps = None
            for step in shmoo_steps:
                cur = client.goto_ps_step(step)
                client.write32(0x0108, 0x80000000 | (target_cone << 24) | 65536)
                st = client.wait_bit31(0x0108)
                errs = st & 0x00FFFFFF
                xor_bits = client.read32(0x010C)
                eff_period_ps = 5000.0 + (cur * MMCM_FINE_PS_STEP_PS)
                eff_fmax_mhz = 1_000_000.0 / eff_period_ps if eff_period_ps > 500.0 else 0.0
                if errs > 10 and first_fail_ps is None:
                    first_fail_ps = eff_period_ps
                shmoo_rows.append({
                    "active_banks": banks,
                    "pv_mask_hex": f"0x{mask:02X}",
                    "ps_step": cur,
                    "phase_shift_ps": round(cur * MMCM_FINE_PS_STEP_PS, 2),
                    "effective_period_ps": round(eff_period_ps, 2),
                    "effective_fmax_mhz": round(eff_fmax_mhz, 2),
                    "timing_errors": errs,
                    "ber": round(errs / 65536.0, 6),
                    "failing_xor_hex": f"0x{xor_bits:08X}",
                    "vccint_mv": round(xr["vccint_mv"], 2),
                    "die_temp_c": round(xr["temp_c"], 2),
                })
            cliff_by_banks[banks] = first_fail_ps if first_fail_ps is not None else (5000.0 + shmoo_end * MMCM_FINE_PS_STEP_PS)

        xr_after_pv = client.read_xadc()
        client.write32(0x0104, 0x00)
        client.goto_ps_step(0)

        with (ev_dir / "stage03_phase_droop_2d_shmoo.csv").open("w", newline="", encoding="utf-8") as cf:
            w = csv.DictWriter(cf, fieldnames=list(shmoo_rows[0].keys()))
            w.writeheader()
            w.writerows(shmoo_rows)

        quiet_cliff_ps = cliff_by_banks[0]
        loaded_cliff_ps = cliff_by_banks[8]
        s3 = {
            "cone_rough_cliff_steps": cone_cliffs,
            "vccint_quiet_mv": round(vcc_quiet_mv, 2),
            "vccint_full_virus_min_mv": round(xr_after_pv["vccint_min_mv"], 2),
            "quiet_critical_path_delay_ns": round(quiet_cliff_ps / 1000.0, 4),
            "loaded_critical_path_delay_ns": round(loaded_cliff_ps / 1000.0, 4),
            "cliff_shift_full_virus_ps": round(loaded_cliff_ps - quiet_cliff_ps, 2),
            "cliff_period_ps_by_banks": {str(k): round(v, 2) for k, v in cliff_by_banks.items()},
            "grid_points_tested": len(shmoo_rows),
            "total_200mhz_cycles_tested": len(shmoo_rows) * 65536,
        }
        (ev_dir / "stage03_phase_droop_2d_shmoo.json").write_text(json.dumps(s3, indent=2), encoding="utf-8")
        summary["stage03_phase_droop_2d_shmoo"] = s3

        # =====================================================================
        # STAGE 04: 5-Region Intra-Die Spatial RO Gradient & XADC/ADT7420 Thermal Transient
        # =====================================================================
        print("[Stage 04/10] 5-Region Intra-Die Spatial Ring-Oscillator Mesh & Dual-Sensor Thermal Transient...")
        client.write32(0x002C, 0x000F)
        client.write32(0x0104, 0x00)
        time.sleep(0.15)

        viv_ros = {r["ro_index"]: r for r in vivado_ev.get("spatial_ring_oscillators", [])}
        ro_quiet = []
        for r_idx in range(5):
            samples = []
            for _ in range(4):
                client.write32(0x0214, 0x80000000 | r_idx)
                client.wait_bit31(0x0214)
                edges = client.read32(0x0218)
                samples.append(edges * 100.0 / 1e6)  # 10 ms window -> MHz
            ro_quiet.append(sum(samples) / len(samples))

        adt_q_reg = client.read32(0x0610)
        ta_quiet_c = adt7420_raw_to_temp_c(adt_q_reg & 0xFFFF)
        tj_quiet_c = client.read_xadc()["temp_c"]

        # Turn ON all 8 Power-Virus banks for 2.5 seconds while recording thermal step response, then measure loaded ROs!
        thermal_trace = []
        t0 = time.perf_counter()
        client.write32(0x0104, 0xFF)
        for step_idx in range(25):
            xr = client.read_xadc()
            ta_c = adt7420_raw_to_temp_c(client.read32(0x0610) & 0xFFFF)
            thermal_trace.append({
                "elapsed_s": round(time.perf_counter() - t0, 3),
                "phase": "POWER_VIRUS_ON",
                "xadc_tj_c": round(xr["temp_c"], 3),
                "adt7420_ta_c": round(ta_c, 3),
                "vccint_mv": round(xr["vccint_mv"], 2),
            })
            time.sleep(0.08)

        ro_loaded = []
        for r_idx in range(5):
            samples = []
            for _ in range(4):
                client.write32(0x0214, 0x80000000 | r_idx)
                client.wait_bit31(0x0214)
                edges = client.read32(0x0218)
                samples.append(edges * 100.0 / 1e6)
            ro_loaded.append(sum(samples) / len(samples))

        tj_loaded_c = client.read_xadc()["temp_c"]
        ta_loaded_c = adt7420_raw_to_temp_c(client.read32(0x0610) & 0xFFFF)

        # Cool-down phase (1.2 s)
        client.write32(0x0104, 0x00)
        for step_idx in range(15):
            xr = client.read_xadc()
            ta_c = adt7420_raw_to_temp_c(client.read32(0x0610) & 0xFFFF)
            thermal_trace.append({
                "elapsed_s": round(time.perf_counter() - t0, 3),
                "phase": "COOL_DOWN",
                "xadc_tj_c": round(xr["temp_c"], 3),
                "adt7420_ta_c": round(ta_c, 3),
                "vccint_mv": round(xr["vccint_mv"], 2),
            })
            time.sleep(0.08)

        regions_info = []
        for r_idx in range(5):
            vr = viv_ros.get(r_idx, {})
            q_mhz = ro_quiet[r_idx]
            l_mhz = ro_loaded[r_idx]
            regions_info.append({
                "ro_index": r_idx,
                "clock_region": vr.get("clock_region", f"REGION_{r_idx}"),
                "anchor_slice": vr.get("anchor_slice", "SLICE"),
                "quiet_freq_mhz": round(q_mhz, 4),
                "loaded_freq_mhz": round(l_mhz, 4),
                "droop_thermal_slowdown_pct": round(100.0 * (l_mhz - q_mhz) / q_mhz, 4) if q_mhz > 0 else 0.0,
            })

        with (ev_dir / "stage04_thermal_transient.csv").open("w", newline="", encoding="utf-8") as cf:
            w = csv.DictWriter(cf, fieldnames=["elapsed_s", "phase", "xadc_tj_c", "adt7420_ta_c", "vccint_mv"])
            w.writeheader()
            w.writerows(thermal_trace)

        s4 = {
            "regions": regions_info,
            "tj_quiet_c": round(tj_quiet_c, 3),
            "ta_quiet_c": round(ta_quiet_c, 3),
            "tj_loaded_c": round(tj_loaded_c, 3),
            "ta_loaded_c": round(ta_loaded_c, 3),
            "tj_minus_ta_quiet_c": round(tj_quiet_c - ta_quiet_c, 3),
            "tj_minus_ta_loaded_c": round(tj_loaded_c - ta_loaded_c, 3),
        }
        (ev_dir / "stage04_spatial_ro_and_thermal.json").write_text(json.dumps(s4, indent=2), encoding="utf-8")
        summary["stage04_spatial_ro_and_thermal"] = s4

        # =====================================================================
        # STAGE 05: 28nm FDRE Flip-Flop Setup/Hold Metastability Window Scan
        # =====================================================================
        print("[Stage 05/10] 28nm FDRE Flip-Flop Setup/Hold Metastability Window Scan (14.881 ps Steps)...")
        client.write32(0x002C, 0x001F)
        # Coarse scan across full 200 MHz period (-168..+168 steps = 5,000 ps) to find exact FDRE data-edge crossing
        coarse_edge_step = 0
        prev_p1 = None
        for step in range(-160, 165, 4):
            client.goto_ps_step(step)
            client.write32(0x021C, 0x80000000 | 50_000)
            client.wait_bit31(0x021C)
            ones = client.read32(0x0220) & 0x00FFFFFF
            p1 = ones / 50_000.0
            if prev_p1 is not None and abs(p1 - prev_p1) > 0.20:
                coarse_edge_step = step - 2
                break
            prev_p1 = p1

        # High-resolution single-step (14.881 ps!) scan +/- 20 steps around exact FDRE setup/hold transition!
        meta_pts = []
        win_cycles = 500_000
        for step in range(coarse_edge_step - 20, coarse_edge_step + 21):
            cur = client.goto_ps_step(step)
            client.write32(0x021C, 0x80000000 | win_cycles)
            st = client.wait_bit31(0x021C)
            disagree = st & 0x00FFFFFF
            ones = client.read32(0x0220) & 0x00FFFFFF
            meta_pts.append({
                "ps_step": cur,
                "phase_shift_ps": round(cur * MMCM_FINE_PS_STEP_PS, 3),
                "prob_one": round(ones / float(win_cycles), 6),
                "disagree_events": disagree,
            })
        client.goto_ps_step(0)

        with (ev_dir / "stage05_fdre_metastability.csv").open("w", newline="", encoding="utf-8") as cf:
            w = csv.DictWriter(cf, fieldnames=["ps_step", "phase_shift_ps", "prob_one", "disagree_events"])
            w.writeheader()
            w.writerows(meta_pts)

        s5 = {
            "coarse_edge_center_step": coarse_edge_step,
            "window_cycles_per_step": win_cycles,
            "peak_disagreement_events": max(p["disagree_events"] for p in meta_pts),
            "sweep_points": meta_pts,
        }
        (ev_dir / "stage05_fdre_metastability.json").write_text(json.dumps(s5, indent=2), encoding="utf-8")
        summary["stage05_fdre_metastability"] = s5

        # =====================================================================
        # STAGE 06: Direct-Silicon DDR2-400 (78.125 ps IDELAYE2) 16-Lane Data-Eye
        # =====================================================================
        print("[Stage 06/10] External DDR2-400 (400 MT/s) 16-Lane x 78.125 ps IDELAYE2 Read Data-Eye...")
        client.write32(0x002C, 0x003F)

        # Find which coarse 2.50-ns UI slots contain the open read burst eye (scan ui_sel 0..7 at tap=12)
        ui_probe = []
        for ui in range(8):
            client.write32(0x0400, (ui << 8) | (1 << 7) | 12)
            client.write32(0x0404, (0xA55A << 16) | 16)
            client.write32(0x0408, 0x80000000 | (0 << 24) | 64)
            client.wait_bit31(0x0408)
            errs = client.read32(0x040C)
            ui_probe.append((ui, errs))

        best_ui = min(ui_probe, key=lambda x: x[1])[0]
        ui_start = max(0, min(5, best_ui - 1))
        ui_span = [ui_start, ui_start + 1, ui_start + 2]  # 3 full UIs = 96 taps x 78.125 ps = 7,500 ps!

        # Note on IDELAYE2 propagation direction: increasing IDELAYE2 tap delays the incoming DQ waveform
        # relative to fixed clk_200m IDDR capture! Within one UI `u`, increasing tap 0->31 delays DQ by 0..2422 ps,
        # which seamlessly transitions into UI `u+1` (or `u-1` depending on arrival direction). Let's record exact
        # (ui_sel, tap) and sort/align cleanly!
        eye_rows = []
        bursts_per_pt = 128  # 128 bursts x 4 words = 512 bits tested per DQ pin (8,192 bits total per tap!)
        bits_per_lane = bursts_per_pt * 4

        for ui in ui_span:
            for tap in range(32):
                client.write32(0x0400, (ui << 8) | (1 << 7) | tap)
                client.write32(0x0404, (0xA55A << 16) | 32)
                client.write32(0x0408, 0x80000000 | (0 << 24) | bursts_per_pt)
                client.wait_bit31(0x0408)
                tot_err = client.read32(0x040C)
                packed_lanes = client.burst_read32(0x0420, 8)
                lane_errs = []
                for pw in packed_lanes:
                    lane_errs.append(pw & 0xFFFF)
                    lane_errs.append((pw >> 16) & 0xFFFF)
                # Delaying DQ by +tap*78.125ps moves DQ later into higher rx_hist latency -> equivalent capture time shifts by -tap*78.125ps relative to UI!
                # Equivalently, sampling offset t_sample_ps = ui * 2500.0 - tap * IDELAYE2_TAP_PS
                rel_delay_ps = (ui - ui_start) * 2500.0 + (31 - tap) * IDELAYE2_TAP_PS
                row_d: dict[str, Any] = {
                    "ui_sel": ui,
                    "idelay_tap": tap,
                    "composite_delay_ps": round(rel_delay_ps, 3),
                    "total_bit_errors": tot_err,
                }
                for ln in range(16):
                    row_d[f"dq{ln}_err"] = lane_errs[ln]
                eye_rows.append(row_d)

        eye_rows.sort(key=lambda r: r["composite_delay_ps"])

        with (ev_dir / "stage06_ddr2_16lane_eye.csv").open("w", newline="", encoding="utf-8") as cf:
            w = csv.DictWriter(cf, fieldnames=list(eye_rows[0].keys()))
            w.writeheader()
            w.writerows(eye_rows)

        # Compute longest zero-error contiguous eye opening for each of the 16 DQ lanes!
        per_lane_metrics = []
        best_global_pt = min(eye_rows, key=lambda r: r["total_bit_errors"])

        for ln in range(16):
            best_run_len = 0
            best_run_start = 0
            cur_len = 0
            cur_start = 0
            for idx, r in enumerate(eye_rows):
                if r[f"dq{ln}_err"] == 0:
                    if cur_len == 0:
                        cur_start = idx
                    cur_len += 1
                    if cur_len > best_run_len:
                        best_run_len = cur_len
                        best_run_start = cur_start
                else:
                    cur_len = 0
            width_ps = best_run_len * IDELAYE2_TAP_PS
            if best_run_len > 0:
                left_ps = eye_rows[best_run_start]["composite_delay_ps"]
                right_ps = eye_rows[best_run_start + best_run_len - 1]["composite_delay_ps"]
                center_ps = 0.5 * (left_ps + right_ps)
            else:
                left_ps = right_ps = center_ps = best_global_pt["composite_delay_ps"]
            per_lane_metrics.append({
                "dq_lane": ln,
                "byte_group": ln // 8,
                "zero_ber_taps": best_run_len,
                "open_eye_width_ps": round(width_ps, 2),
                "eye_left_ps": round(left_ps, 2),
                "eye_right_ps": round(right_ps, 2),
                "eye_center_ps": round(center_ps, 2),
            })

        b0_centers = [m["eye_center_ps"] for m in per_lane_metrics[:8]]
        b1_centers = [m["eye_center_ps"] for m in per_lane_metrics[8:]]
        b0_vs_b1_skew = (sum(b1_centers) / 8.0) - (sum(b0_centers) / 8.0)

        # Lock PHY to optimal center point for Stage 07 Retention & Rowhammer!
        opt_ui = best_global_pt["ui_sel"]
        opt_tap = best_global_pt["idelay_tap"]
        client.write32(0x0400, (opt_ui << 8) | (1 << 7) | opt_tap)

        s6 = {
            "ui_coarse_probe": [{"ui_sel": u, "errors": e} for u, e in ui_probe],
            "optimal_phy_setting": {
                "ui_sel": opt_ui,
                "idelay_tap": opt_tap,
                "min_total_errors": best_global_pt["total_bit_errors"],
            },
            "bits_tested_per_lane_per_tap": bits_per_lane,
            "byte0_vs_byte1_skew_ps": round(b0_vs_b1_skew, 2),
            "per_lane_metrics": per_lane_metrics,
        }
        (ev_dir / "stage06_ddr2_16lane_read_eye.json").write_text(json.dumps(s6, indent=2), encoding="utf-8")
        summary["stage06_ddr2_16lane_read_eye"] = s6

        # =====================================================================
        # STAGE 07: Raw DDR2 Retention Decay (Refresh Off) & ACT-PRE Rowhammer
        # =====================================================================
        print("[Stage 07/10] DDR2 Capacitor Charge-Leakage Retention & 14M ACT-PRE/s Rowhammer Audit...")
        client.write32(0x002C, 0x007F)
        retention_results = []
        # Test progressive unrefreshed hold intervals across 8 victim rows (131,072 DRAM bitcells!)
        for hold_ms in [10, 64, 250, 1000, 2500, 5000]:
            # Re-enable refresh while writing fresh 0xFFFF charge into 8 rows (rows 100..107)
            client.write32(0x0400, (opt_ui << 8) | (1 << 7) | opt_tap)
            for r_off in range(8):
                client.write32(0x0404, (0xFFFF << 16) | (1 << 13) | (100 + r_off))
                client.write32(0x0408, 0x80000000 | (1 << 24) | 256)
                client.wait_bit31(0x0408)
            # Suspend AUTO REFRESH for exact `hold_ms`!
            client.write32(0x0400, (1 << 15) | (opt_ui << 8) | opt_tap)
            ref_before = client.read32(0x0418)
            time.sleep(hold_ms / 1000.0)
            ref_after = client.read32(0x0418)
            # Read back all 8 victim rows (131,072 bits) before re-enabling refresh
            leaked_bits = 0
            for r_off in range(8):
                client.write32(0x0404, (0xFFFF << 16) | (1 << 13) | (100 + r_off))
                client.write32(0x0408, 0x80000000 | (2 << 24) | 256)
                client.wait_bit31(0x0408)
                leaked_bits += client.read32(0x040C)
            # Restore refresh
            client.write32(0x0400, (opt_ui << 8) | opt_tap)
            retention_results.append({
                "hold_time_ms": hold_ms,
                "tested_dram_bits": 8 * 16384,
                "auto_refreshes_during_hold": ref_after - ref_before,
                "charge_leakage_bit_flips": leaked_bits,
                "bit_error_rate": round(leaked_bits / float(8 * 16384), 8),
            })

        # Double-Sided Raw ACT-PRE Rowhammer Sweep (Victim Row 512, Aggressors 511 & 513)
        hammer_results = []
        for h_pairs in [0, 50_000, 250_000, 1_000_000]:
            client.write32(0x0400, (opt_ui << 8) | opt_tap)
            # Initialize aggressor rows 511 & 513 to 0x0000 and victim row 512 to 0xFFFF!
            for r_init, pat in [(511, 0x0000), (513, 0x0000), (512, 0xFFFF)]:
                client.write32(0x0404, (pat << 16) | (2 << 13) | r_init)
                client.write32(0x0408, 0x80000000 | (1 << 24) | 256)
                client.wait_bit31(0x0408)
            # Suspend refresh during hammer burst
            client.write32(0x0400, (1 << 15) | (opt_ui << 8) | opt_tap)
            t_h0 = time.perf_counter()
            if h_pairs > 0:
                client.write32(0x0404, (0xFFFF << 16) | (2 << 13) | 512)
                client.write32(0x0408, 0x80000000 | (3 << 24) | min(h_pairs, 0xFFFFFF))
                client.wait_bit31(0x0408, timeout_s=3.0)
            else:
                time.sleep(0.064)
            dt_ms = (time.perf_counter() - t_h0) * 1000.0
            client.write32(0x0404, (0xFFFF << 16) | (2 << 13) | 512)
            client.write32(0x0408, 0x80000000 | (2 << 24) | 256)
            client.wait_bit31(0x0408)
            flips = client.read32(0x040C)
            client.write32(0x0400, (opt_ui << 8) | opt_tap)
            hammer_results.append({
                "aggressor_hammer_pairs": h_pairs,
                "total_act_commands": h_pairs * 2,
                "window_duration_ms": round(dt_ms, 2),
                "victim_row_bit_flips": flips,
            })

        s7 = {
            "retention_sweep": retention_results,
            "double_sided_rowhammer": hammer_results,
        }
        (ev_dir / "stage07_ddr2_retention_rowhammer.json").write_text(json.dumps(s7, indent=2), encoding="utf-8")
        summary["stage07_ddr2_retention_rowhammer"] = s7

        # =====================================================================
        # STAGE 08: ISO-26262 ICAPE2 + FRAME_ECCE2 Config Audit & TMR SEU/MBU
        # =====================================================================
        print("[Stage 08/10] ISO-26262 In-Fabric ICAPE2 + FRAME_ECCE2 Readback & TMR SEU/MBU Injection...")
        client.write32(0x002C, 0x00FF)

        # Mode 0: Read IDCODE & STAT via internal ICAPE2
        client.trigger_and_wait_bit31(0x0500, 0x80000000 | 0)
        icap_idcode = client.read32(0x0508)
        icap_stat = client.read32(0x050C)

        # Mode 1: Write & Verify two distinct patterns into Configuration WBSTAR via ICAPE2
        wbstar_checks = []
        for pat in [0x00A55A00, 0x013579BD]:
            client.write32(0x0504, pat)
            client.trigger_and_wait_bit31(0x0500, 0x80000000 | 1)
            rb = client.read32(0x0510)
            wbstar_checks.append({"wrote": f"0x{pat:08X}", "readback": f"0x{rb:08X}", "match": (rb & 0x1FFFFFFF) == (pat & 0x1FFFFFFF)})

        # Mode 2: Execute 10 live FDRO Configuration SRAM Frame 0 passes through FRAME_ECCE2!
        for _ in range(10):
            client.trigger_and_wait_bit31(0x0500, 0x80000000 | 2)
        frame_word = client.read32(0x0514)
        fecc_st = client.read32(0x0518)
        fecc_far = client.read32(0x051C)

        # TMR Single-Lane SEU Campaign (90 injections rotating across Lane A, Lane B, Lane C!)
        client.write32(0x0520, 1 << 8)  # Clear stats
        golden_preserved_all = True
        for k in range(90):
            lane = 1 << (k % 3)
            client.write32(0x0524, 0x00010001 << (k % 15))
            client.write32(0x0520, 0x80000000 | lane)
            st = client.read32(0x0520)
            if not (st & 0x80000000):
                golden_preserved_all = False
        seu_healed = client.read32(0x0528)
        heal_cyc = client.read32(0x0520) & 0xFFFF

        # TMR Dual-Lane Uncorrectable MBU Campaign (15 dual-lane faults -> must trigger 15 MBU alarms!)
        for k in range(15):
            client.write32(0x0524, 0xDEAD0001 ^ k)
            client.write32(0x0520, 0x80000000 | 0x3)  # Lanes A & B simultaneously corrupted
        mbu_alarms = client.read32(0x052C)

        # Read 8 recent 64-bit hardware trace events from On-Chip Trace Logic Analyzer BRAM
        trace_hdr = client.read32(0x0800)
        trace_total = (trace_hdr >> 16) & 0xFFFF
        trace_samples = []
        for idx in range(min(8, max(1, trace_total))):
            client.write32(0x0800, idx)
            lo = client.read32(0x0804)
            hi = client.read32(0x0808)
            trace_samples.append(f"0x{hi:08X}{lo:08X}")

        s8 = {
            "icap_idcode_hex": f"0x{icap_idcode:08X}",
            "icap_idcode_valid": ((icap_idcode & 0x0FFFFFFF) == 0x03631093),
            "icap_stat_hex": f"0x{icap_stat:08X}",
            "icap_wbstar_roundtrips": wbstar_checks,
            "icap_fdro_sample_word_hex": f"0x{frame_word:08X}",
            "fecc_syndrome_valid_count": fecc_st & 0xFFFF,
            "fecc_last_syndrome_hex": f"0x{(fecc_st >> 16) & 0x1FFF:04X}",
            "fecc_crc_error": bool(fecc_st & (1 << 31)),
            "fecc_ecc_error": bool(fecc_st & (1 << 30)),
            "fecc_last_far_hex": f"0x{fecc_far:08X}",
            "tmr_1lane_seu_injected": 90,
            "tmr_1lane_seu_healed": seu_healed,
            "tmr_1lane_heal_ns": round(heal_cyc * 10.0, 1),
            "tmr_1lane_golden_preserved": golden_preserved_all and (seu_healed >= 90),
            "tmr_2lane_mbu_injected": 15,
            "tmr_2lane_mbu_alarms": mbu_alarms,
            "tmr_2lane_mbu_detected": (mbu_alarms >= 15),
            "onchip_trace_la_total_events": trace_total,
            "onchip_trace_la_first8_64b": trace_samples,
        }
        (ev_dir / "stage08_icap_ecc_and_tmr_seu.json").write_text(json.dumps(s8, indent=2), encoding="utf-8")
        summary["stage08_icap_ecc_and_tmr_seu"] = s8

        # =====================================================================
        # STAGE 09: Zero-Wire On-Board 5-Chip Peripheral SLT
        # =====================================================================
        print("[Stage 09/10] Zero-Wire On-Board 5-Chip SLT (100M RMII PHY, ADT7420, ADXL362 ST, PDM, QSPI)...")
        client.write32(0x002C, 0x03FF)

        # 1. LAN8720A MDIO Scan (find responding PHY address 0..3, default strap on Nexys 4 DDR is addr 1)
        phy_addr = 1
        phy_id1 = 0xFFFF
        phy_id2 = 0xFFFF
        for pa in [1, 0, 2, 3]:
            client.write32(0x0600, 0x80000000 | (pa << 21) | (2 << 16))
            id1 = client.wait_bit31(0x0600) & 0xFFFF
            if id1 != 0xFFFF and id1 != 0x0000:
                phy_addr = pa
                phy_id1 = id1
                client.write32(0x0600, 0x80000000 | (pa << 21) | (3 << 16))
                phy_id2 = client.wait_bit31(0x0600) & 0xFFFF
                break

        # Enable LAN8720A Internal 100BASE-TX Full-Duplex Digital/MII Loopback (BMCR Reg 0 = 0x6100)
        client.write32(0x0600, 0xC0000000 | (phy_addr << 21) | (0 << 16) | 0x6100)
        client.wait_bit31(0x0600)
        time.sleep(0.010)

        # Burst A: 1,000 Valid IEEE 802.3 100-Mbps RMII PRBS Ethernet Frames
        client.write32(0x0604, 0x80000000 | (0 << 24) | 1000)
        st_eth_ok = client.wait_bit31(0x0604, timeout_s=2.0)
        cnts_ok = client.read32(0x0608)
        res_ok = client.read32(0x060C)

        # Burst B: 100 Intentional 1-Bit FCS Fault-Injected 100-Mbps RMII Frames (Negative Control!)
        client.write32(0x0604, 0x80000000 | (1 << 24) | 100)
        client.wait_bit31(0x0604, timeout_s=2.0)
        cnts_bad = client.read32(0x0608)
        res_bad = client.read32(0x060C)

        # 2. ADT7420 16-Bit I2C Thermal Sensor
        adt_reg = client.read32(0x0610)
        adt_id = (adt_reg >> 16) & 0xFF
        adt_temp_c = adt7420_raw_to_temp_c(adt_reg & 0xFFFF)

        # 3. ADXL362 SPI 3-Axis MEMS Accelerometer: Normal Gravity vs Electrostatic Self-Test Deflection!
        client.write32(0x0614, 0x0)  # Self-Test OFF
        time.sleep(0.060)
        adxl_ids = client.read32(0x0614)
        xy0 = client.read32(0x0618)
        z0_reg = client.read32(0x061C)
        x0 = struct.unpack("<h", struct.pack("<H", xy0 & 0xFFFF))[0]
        y0 = struct.unpack("<h", struct.pack("<H", (xy0 >> 16) & 0xFFFF))[0]
        z0 = struct.unpack("<h", struct.pack("<H", z0_reg & 0xFFFF))[0]

        client.write32(0x0614, 0x1)  # Self-Test ON (electrostatic force deflects MEMS silicon proof-mass!)
        time.sleep(0.080)
        xy1 = client.read32(0x0618)
        z1_reg = client.read32(0x061C)
        x1 = struct.unpack("<h", struct.pack("<H", xy1 & 0xFFFF))[0]
        y1 = struct.unpack("<h", struct.pack("<H", (xy1 >> 16) & 0xFFFF))[0]
        z1 = struct.unpack("<h", struct.pack("<H", z1_reg & 0xFFFF))[0]
        client.write32(0x0614, 0x0)  # Restore normal mode

        # 4. ADMP421 2.5 MHz Sigma-Delta PDM Microphone + CIC3 DSP
        pdm_reg = client.read32(0x0620)
        pdm_p2p = client.read32(0x0624) & 0xFFFF
        pdm_pcm = struct.unpack("<h", struct.pack("<H", pdm_reg & 0xFFFF))[0]
        pdm_ones = (pdm_reg >> 16) & 0xFFFF

        # 5. S25FL128S QSPI NOR Flash via STARTUPE2
        client.write32(0x0628, 0x80000000)
        time.sleep(0.005)
        qspi_jedec = client.read32(0x0628)
        qspi_sfdp = client.read32(0x062C)

        client.write32(0x002C, 0x0000)  # Return LEDs/7-seg to live telemetry mode

        s9 = {
            "lan8720a_100m_rmii": {
                "mdio_phy_addr": phy_addr,
                "phy_id1_hex": f"0x{phy_id1:04X}",
                "phy_id2_hex": f"0x{phy_id2:04X}",
                "valid_burst_1000_tx": st_eth_ok & 0xFFFF,
                "valid_burst_1000_rx_ok": cnts_ok & 0xFFFF,
                "valid_burst_1000_fcs_err": (cnts_ok >> 16) & 0xFFFF,
                "valid_crc32_residue_hex": f"0x{res_ok:08X}",
                "fault_inj_100_rx_ok": cnts_bad & 0xFFFF,
                "fault_inj_100_fcs_err_caught": (cnts_bad >> 16) & 0xFFFF,
                "fault_inj_residue_hex": f"0x{res_bad:08X}",
            },
            "adt7420_i2c_thermal": {
                "device_id_hex": f"0x{adt_id:02X}",
                "pcb_ambient_temp_c": round(adt_temp_c, 4),
            },
            "adxl362_spi_mems": {
                "ids_packed_hex": f"0x{adxl_ids:08X}",
                "baseline_xyz_lsb": [x0, y0, z0],
                "electrostatic_selftest_xyz_lsb": [x1, y1, z1],
                "selftest_delta_xyz_lsb": [x1 - x0, y1 - y0, z1 - z0],
            },
            "admp421_pdm_cic3": {
                "ones_per_4096_bits": pdm_ones,
                "ones_density_pct": round(100.0 * pdm_ones / 4096.0, 3),
                "cic3_pcm16_sample": pdm_pcm,
                "cic3_acoustic_p2p_span": pdm_p2p,
            },
            "s25fl128s_qspi_startupe2": {
                "jedec_id_hex": f"0x{qspi_jedec:08X}",
                "sfdp_signature_hex": f"0x{qspi_sfdp:08X}",
                "sfdp_ascii_valid": ((qspi_jedec & 0x00FFFFFF) == 0x00182001) and ((qspi_sfdp & 0x00FFFFFF) == 0x00595251 or qspi_sfdp == 0x50444653),
            },
        }
        (ev_dir / "stage09_multichip_board_slt.json").write_text(json.dumps(s9, indent=2), encoding="utf-8")
        summary["stage09_multichip_board_slt"] = s9

    finally:
        client.close()

    # =========================================================================
    # STAGE 10: Native C++17 2,000-Tx SLT Burn-In & Linux 6.x Kernel Driver Live Test
    # =========================================================================
    print("[Stage 10/10] Native C++17 2,000-Tx SLT Burn-In & Linux 6.x Kernel Driver Live Verification...")
    slt_exe = root / "build" / "nexys_slt_engine.exe"
    kmod_exe = root / "build" / "test_nexys_kmod.exe"

    slt_csv = ev_dir / "stage10_cpp_slt_2000tx.csv"
    slt_json = ev_dir / "stage10_cpp_slt_summary.json"
    subprocess.run(
        [str(slt_exe), "--port", port, "--count", "2000", "--csv", str(slt_csv), "--json", str(slt_json)],
        check=True,
    )
    s10_slt = json.loads(slt_json.read_text(encoding="utf-8"))

    kmod_proc = subprocess.run(
        [str(kmod_exe), "--live-port", port],
        check=True,
        capture_output=True,
        text=True,
    )
    kmod_lines = [json.loads(line) for line in kmod_proc.stdout.strip().splitlines() if line.strip().startswith("{")]
    kmod_ev = {"offline_fuzz": kmod_lines[0], "live_hardware": kmod_lines[1]}
    (ev_dir / "linux_kmod_live_verification.json").write_text(json.dumps(kmod_ev, indent=2), encoding="utf-8")

    summary["stage10_cpp_slt_and_linux_kmod"] = {
        "cpp_slt_2000tx": s10_slt,
        "linux_kmod": kmod_ev,
    }

    # Build Pre-Silicon 28nm Physics Digital Twin Correlation
    twin = build_28nm_digital_twin_correlation(summary)
    (ev_dir / "digital_twin_28nm_correlation.json").write_text(json.dumps(twin, indent=2), encoding="utf-8")
    summary["digital_twin_28nm"] = twin
    summary["vivado_implementation"] = vivado_ev

    (ev_dir / "campaign_master_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("[DONE] All 10 live 28nm silicon validation stages + Digital Twin correlation completed!")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM5")
    args = ap.parse_args()
    root = Path(__file__).resolve().parent.parent
    res = run_campaign(args.port, root)
    print(json.dumps({
        "dna": res["stage01_die_identity_and_jtag"]["fabric_dna_57b_hex"],
        "jtag_coherence": res["stage01_die_identity_and_jtag"]["jtag_bscan_coherence_pass"],
        "tdc_ps_per_tap": res["digital_twin_28nm"]["carry4_tdc_physics"]["calibrated_ps_per_carry_tap"],
        "droop_cliff_pushout_ps": res["stage03_phase_droop_2d_shmoo"]["cliff_shift_full_virus_ps"],
        "ddr2_mean_eye_ps": res["digital_twin_28nm"]["ddr2_400_phy_eye_correlation"]["mean_16lane_open_eye_ps"],
        "eth_100m_rmii_ok": res["stage09_multichip_board_slt"]["lan8720a_100m_rmii"]["valid_burst_1000_rx_ok"],
        "slt_2000tx_yield_pct": res["stage10_cpp_slt_and_linux_kmod"]["cpp_slt_2000tx"]["yield_percent"],
    }, indent=2))


if __name__ == "__main__":
    main()
