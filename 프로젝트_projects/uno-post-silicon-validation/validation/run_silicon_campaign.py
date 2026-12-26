#!/usr/bin/env python3
"""
10-Stage Automated Post-Silicon Validation & Characterization Campaign on Live ATmega328P (COM4).

Executes every measurement directly on physical silicon over the framed CRC-16-CCITT binary protocol:
  Stage 01: Silicon Identity, Fuse/Lock Bitfield Audit, Factory Signature Row & Live Optiboot Dump
  Stage 02: Non-Destructive On-Chip BIST (4,096-Bit March C- + Fault Injection + ALU Golden Sig)
  Stage 03: Single-Cycle (62.5 ns) 2-FF GPIO Synchronizer & ICP1 Hardware vs ISR Contention Jitter
  Stage 04: 18-Pin Physical Pad Stuck-At & High-Z Parasitic RC Pull-Up Rise-Time Fingerprinting
  Stage 05: Dual-Clock Domain Characterization (16 MHz Ceramic Resonator vs 128 kHz WDT RC, Allan Dev)
  Stage 06: 2D Hardware Shmoo Plot #1 — SAR ADC Clock Overclocking x Pre-Discharged Bandgap Settling
  Stage 07: Hardware Bathtub Curve #2 — Bidirectional UART UBRR0 Baud-Skew Eye Margining
  Stage 08: Dynamic Workload Rail & Thermal Telemetry (Idle Sleep vs Active ALU/Flash/ADC Torture)
  Stage 09: Live Watchdog Deadlock Fault-Injection, .noinit Blackbox Recovery & avr-addr2line Decode
  Stage 10: Native C++17/20 1,000-Transaction High-Rate SLT Burn-In Regression
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import subprocess
import struct
import sys
import time
from pathlib import Path
import serial

PSV_SOF0 = 0xA5
PSV_SOF1 = 0x5A
PSV_RSP_FLAG = 0x80
PSV_CMD_ERROR = 0xFF

PSV_CMD_PING            = 0x01
PSV_CMD_SILICON_ID      = 0x02
PSV_CMD_BIST_EXEC       = 0x03
PSV_CMD_SYNC_LATENCY    = 0x04
PSV_CMD_PIN_SCAN        = 0x05
PSV_CMD_CLK_WDT_TRIM    = 0x06
PSV_CMD_ADC_SHMOO_PT    = 0x07
PSV_CMD_TELEMETRY       = 0x08
PSV_CMD_UART_MARGIN     = 0x09
PSV_CMD_MEM_READ        = 0x0A
PSV_CMD_MEM_WRITE       = 0x0B
PSV_CMD_CRASH_DUMP_READ = 0x0C
PSV_CMD_INJECT_FAULT    = 0x0D
PSV_CMD_WORKLOAD_STRESS = 0x0E
PSV_CMD_DFS_SWEEP       = 0x0F
PSV_CMD_SLEEP_PROF      = 0x10
PSV_CMD_NVM_CHAR        = 0x11
PSV_CMD_ACOMP_CROSS     = 0x12
PSV_CMD_BUS_LOOP        = 0x13
PSV_CMD_PWM_CAPTURE     = 0x14


def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return crc


def host_reference_alu_signature() -> int:
    acc = 0x243F6A88
    for i in range(1, 257):
        x = (i * 0x9E37) & 0xFFFFFFFF
        sh = i & 7
        rot = ((x << sh) | (x >> (32 - sh))) & 0xFFFFFFFF
        acc = (acc ^ rot) & 0xFFFFFFFF
        acc = (acc * 1664525 + 1013904223) & 0xFFFFFFFF
    return acc


def host_reference_dfs_glitch_sig(flash_first_512b: bytes) -> int:
    acc = 0x243F6A88
    for i in range(1, 513):
        fb = flash_first_512b[i & 0x01FF]
        x = (((i * 0x9E37) & 0xFFFFFFFF) ^ fb) & 0xFFFFFFFF
        acc = (((acc ^ x) * 1664525) + 1013904223) & 0xFFFFFFFF
    return acc


class UnoSiliconClient:
    def __init__(self, port: str, baud: int = 115200) -> None:
        self.port = port
        self.baud = baud
        self.ser = serial.Serial(port=port, baudrate=baud, timeout=0.05)
        self.rx_buf = bytearray()
        self.seq = 1
        time.sleep(2.2)  # Allow DTR auto-reset + Optiboot entry settle
        self.ser.reset_input_buffer()
        for _ in range(4):
            try:
                self.transact(PSV_CMD_PING, timeout_s=0.6)
                break
            except TimeoutError:
                time.sleep(0.3)
                self.ser.reset_input_buffer()
                self.rx_buf.clear()

    def close(self) -> None:
        if self.ser and self.ser.is_open:
            self.ser.close()

    def transact(self, cmd: int, payload: bytes = b"", timeout_s: float = 3.5) -> bytes:
        seq = self.seq & 0xFF
        self.seq += 1
        body = bytes([seq, cmd, len(payload)]) + payload
        pkt = bytes([PSV_SOF0, PSV_SOF1]) + body + struct.pack("<H", crc16_ccitt(body))
        self.ser.write(pkt)
        self.ser.flush()

        deadline = time.monotonic() + timeout_s
        buf = self.rx_buf
        while time.monotonic() < deadline:
            chunk = self.ser.read(self.ser.in_waiting or 1)
            if chunk:
                buf.extend(chunk)
            if buf:
                while True:
                    idx = buf.find(bytes([PSV_SOF0, PSV_SOF1]))
                    if idx < 0:
                        if len(buf) >= 1 and buf[-1] == PSV_SOF0:
                            buf[:] = buf[-1:]
                        else:
                            buf.clear()
                        break
                    if idx > 0:
                        del buf[:idx]
                    if len(buf) < 7:
                        break
                    plen = buf[4]
                    if plen > 192:
                        del buf[:2]
                        continue
                    if len(buf) < 7 + plen:
                        break
                    frame = bytes(buf[: 7 + plen])
                    del buf[: 7 + plen]
                    rx_crc = struct.unpack("<H", frame[-2:])[0]
                    if rx_crc != crc16_ccitt(frame[2:-2]):
                        continue
                    if frame[2] != seq:
                        continue
                    if frame[3] == PSV_CMD_ERROR:
                        raise RuntimeError(f"MCU NACK on cmd 0x{cmd:02X}: payload={frame[5:-2].hex()}")
                    if frame[3] != (cmd | PSV_RSP_FLAG):
                        raise RuntimeError(f"Unexpected rsp cmd 0x{frame[3]:02X} for 0x{cmd:02X}")
                    return frame[5:-2]
        raise TimeoutError(f"Timeout waiting for cmd 0x{cmd:02X} (seq={seq})")


def compute_allan_deviation(freqs_hz: list[float], tau0_s: float) -> list[dict]:
    """Compute overlapping Allan deviation sigma_y(m * tau0) for m = 1, 2, 4, 8, 16, 32, 64."""
    n = len(freqs_hz)
    mean_f = sum(freqs_hz) / n
    y = [(f - mean_f) / mean_f for f in freqs_hz]  # Fractional frequency fluctuations
    results = []
    m = 1
    while 2 * m <= n:
        # Average fractional frequency over cluster size m
        y_bar = []
        cur_sum = sum(y[:m])
        y_bar.append(cur_sum / m)
        for k in range(1, n - m + 1):
            cur_sum += y[k + m - 1] - y[k - 1]
            y_bar.append(cur_sum / m)
        # Overlapping Allan variance: 1 / (2 * (N - 2m + 1)) * sum((y_bar[i+m] - y_bar[i])^2)
        diffs = [(y_bar[i + m] - y_bar[i]) ** 2 for i in range(len(y_bar) - m)]
        if diffs:
            avar = sum(diffs) / (2.0 * len(diffs))
            adev = math.sqrt(avar)
            results.append({
                "m_windows": m,
                "tau_sec": round(m * tau0_s, 5),
                "allan_dev_frac": adev,
                "allan_dev_ppm": round(adev * 1e6, 3),
            })
        m *= 2
    return results


def run_campaign(port: str, proj_root: Path, addr2line_bin: str, slt_exe: Path) -> dict:
    ev_dir = proj_root / "evidence"
    ev_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, object] = {
        "campaign_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "target_board": "Arduino Uno Rev3 (VID_2341&PID_0043, ATmega328P + ATmega16U2)",
        "port": port,
        "f_cpu_hz": 16_000_000,
    }

    cli = UnoSiliconClient(port=port)
    try:
        # --- STAGE 01: Silicon Identity, Fuse/Lock & Live Optiboot Extraction ---
        print("[Stage 01/10] Silicon Identity, Fuse/Lock Audit & Live Optiboot Extraction...")
        ping_raw = cli.transact(PSV_CMD_PING)
        proto_v, mcusr_raw, opti_r2, boot_cnt, up_ticks, rx_ok, rx_crc_e = struct.unpack("<HBBIIHH", ping_raw)

        sid_raw = cli.transact(PSV_CMD_SILICON_ID)
        sig0, sig1, sig2, lfuse, hfuse, efuse, lockb, osccal, opti_crc = struct.unpack_from("<8BH", sid_raw, 0)
        sig_row = sid_raw[10:42]

        # Read 512B live Application Vector/.init0 Flash [0x0000..0x01FF] AND probe 0x7E00 BLB1 firewall
        app_vec_img = bytearray()
        for off in range(0, 512, 64):
            app_vec_img.extend(cli.transact(PSV_CMD_MEM_READ, struct.pack("<BHB", 1, off, 64)))
        optiboot_probe = cli.transact(PSV_CMD_MEM_READ, struct.pack("<BHB", 1, 0x7E00, 64))
        (ev_dir / "optiboot_app_lpm_readback_64b.bin").write_bytes(bytes(optiboot_probe))
        blb1_bits = (lockb >> 4) & 0x03
        blb1_lpm_blocked = (blb1_bits in (0b10, 0b00)) and (bytes(optiboot_probe[:16]) == bytes(range(16)))

        bod_map = {0b111: "Disabled", 0b110: "1.8V", 0b101: "2.7V", 0b100: "4.3V"}
        bod_level = bod_map.get(efuse & 0x07, f"0b{efuse & 0x07:03b}")
        bootsz_words = {0b11: 256, 0b10: 512, 0b01: 1024, 0b00: 2048}[(hfuse >> 1) & 0x03]

        stage01 = {
            "device_signature_hex": f"0x{sig0:02X}{sig1:02X}{sig2:02X}",
            "device_name": "ATmega328P" if (sig0, sig1, sig2) == (0x1E, 0x95, 0x0F) else "UNKNOWN",
            "protocol_version": f"0x{proto_v:04X}",
            "initial_mcusr_raw": f"0x{mcusr_raw:02X}",
            "initial_optiboot_r2": f"0x{opti_r2:02X}",
            "fuses": {
                "low_hex": f"0x{lfuse:02X}",
                "high_hex": f"0x{hfuse:02X}",
                "ext_hex": f"0x{efuse:02X}",
                "lock_hex": f"0x{lockb:02X}",
                "ckdiv8_unprogrammed": bool(lfuse & 0x80),
                "cksel_sut": f"CKSEL=0x{lfuse & 0x0F:X}, SUT=0x{(lfuse >> 4) & 0x03:X}",
                "spien_enabled": not bool(hfuse & 0x20),
                "bootrst_enabled": not bool(hfuse & 0x01),
                "bootsz_words": bootsz_words,
                "bootsz_bytes": bootsz_words * 2,
                "bod_threshold": bod_level,
            },
            "osccal_factory_hex": f"0x{osccal:02X}",
            "osccal_factory_dec": osccal,
            "optiboot": {
                "base_byte_addr": "0x7E00",
                "size_bytes": 512,
                "blb1_bits": f"0b{blb1_bits:02b}",
                "blb1_app_lpm_firewall_verified": blb1_lpm_blocked,
                "app_vec_512b_crc16_mcu": f"0x{opti_crc:04X}",
                "app_vec_512b_crc16_host": f"0x{crc16_ccitt(bytes(app_vec_img)):04X}",
                "crc16_match": opti_crc == crc16_ccitt(bytes(app_vec_img)),
                "sha256": hashlib.sha256(bytes(app_vec_img)).hexdigest(),
            },
            "signature_row_32B_hex": sig_row.hex(),
            "lot_wafer_serial_bytes_0e_17_hex": sig_row[0x0E:0x18].hex(),
        }
        (ev_dir / "stage01_silicon_identity.json").write_text(json.dumps(stage01, indent=2) + "\n", encoding="utf-8")
        summary["stage01_silicon_identity"] = stage01

        # --- STAGE 02: Non-Destructive On-Chip BIST (10 iterations) ---
        print("[Stage 02/10] 4,096-Bit March C- SRAM BIST + Fault Injection + ALU Golden Signature...")
        expected_alu = host_reference_alu_signature()
        bist_runs = []
        for it in range(10):
            braw = cli.transact(PSV_CMD_BIST_EXEC)
            sbytes, mpass, fpass, faddr, alusig, fcrc, ecrc, bcyc4, shdr, _ = struct.unpack("<HBBHI5H", braw)
            bist_runs.append({
                "iter": it,
                "sram_bytes": sbytes,
                "march_pass": mpass,
                "fault_inject_pass": fpass,
                "alu_sig_hex": f"0x{alusig:08X}",
                "alu_match": (alusig == expected_alu),
                "flash_4k_crc16": f"0x{fcrc:04X}",
                "eeprom_256b_crc16": f"0x{ecrc:04X}",
                "duration_us": bcyc4 * 4,
                "stack_headroom_bytes": shdr,
            })
        stage02 = {
            "iterations": 10,
            "sram_arena_bytes": bist_runs[0]["sram_bytes"],
            "sram_arena_bits": bist_runs[0]["sram_bytes"] * 8,
            "all_march_c_minus_passed": all(r["march_pass"] == 1 for r in bist_runs),
            "all_fault_injections_caught": all(r["fault_inject_pass"] == 1 for r in bist_runs),
            "alu_golden_expected_hex": f"0x{expected_alu:08X}",
            "alu_golden_observed_hex": bist_runs[0]["alu_sig_hex"],
            "all_alu_signatures_matched": all(r["alu_match"] for r in bist_runs),
            "flash_4k_crc16_consistent": len({r["flash_4k_crc16"] for r in bist_runs}) == 1,
            "eeprom_256b_crc16_consistent": len({r["eeprom_256b_crc16"] for r in bist_runs}) == 1,
            "mean_bist_duration_us": round(sum(r["duration_us"] for r in bist_runs) / len(bist_runs), 1),
            "min_stack_headroom_bytes": min(r["stack_headroom_bytes"] for r in bist_runs),
            "runs": bist_runs,
        }
        (ev_dir / "stage02_bist.json").write_text(json.dumps(stage02, indent=2) + "\n", encoding="utf-8")
        summary["stage02_bist"] = {k: v for k, v in stage02.items() if k != "runs"}

        # --- STAGE 03: Single-Cycle 2-FF GPIO Synchronizer & ICP1 Hardware vs ISR Jitter ---
        print("[Stage 03/10] Single-Cycle (62.5 ns) 2-FF Synchronizer & ICP1 IRQ Contention Profiling...")
        stage03_modes = {}
        sync_pipeline = None
        for mode_id, mode_name in ((0, "quiet_deterministic"), (1, "timer0_irq_contention")):
            batches = []
            total_n = 0
            edge_min, edge_max = 0xFFFF, 0
            isr_min, isr_max = 0xFFFF, 0
            isr_sum, isr_sq = 0, 0
            for b_idx in range(20):
                raw = cli.transact(PSV_CMD_SYNC_LATENCY, struct.pack("<BB", 50, mode_id))
                p0, p1, p2, p3, nrun, emin, emax, imin, imax, isum, isq = struct.unpack("<4B5H2I", raw)
                if sync_pipeline is None:
                    sync_pipeline = {"t0_cycles": p0, "t1_cycles": p1, "t2_cycles": p2, "t3_cycles": p3}
                total_n += nrun
                edge_min = min(edge_min, emin)
                edge_max = max(edge_max, emax)
                isr_min = min(isr_min, imin)
                isr_max = max(isr_max, imax)
                isr_sum += isum
                isr_sq += isq
                batches.append({
                    "batch": b_idx,
                    "samples": nrun,
                    "icp_edge_min_cyc": emin,
                    "icp_edge_max_cyc": emax,
                    "isr_min_cyc": imin,
                    "isr_max_cyc": imax,
                    "isr_mean_cyc": round(isum / max(1, nrun), 3),
                })
            mean_cyc = isr_sum / total_n
            var_cyc = max(0.0, (isr_sq / total_n) - (mean_cyc * mean_cyc))
            std_cyc = math.sqrt(var_cyc)
            stage03_modes[mode_name] = {
                "total_captures": total_n,
                "hw_icp1_edge_min_cycles": edge_min,
                "hw_icp1_edge_max_cycles": edge_max,
                "hw_icp1_edge_span_cycles": edge_max - edge_min,
                "sw_isr_entry_min_cycles": isr_min,
                "sw_isr_entry_max_cycles": isr_max,
                "sw_isr_entry_span_cycles": isr_max - isr_min,
                "sw_isr_entry_mean_cycles": round(mean_cyc, 3),
                "sw_isr_entry_stddev_cycles": round(std_cyc, 3),
                "sw_isr_entry_min_ns": round(isr_min * 62.5, 1),
                "sw_isr_entry_max_ns": round(isr_max * 62.5, 1),
                "sw_isr_entry_mean_ns": round(mean_cyc * 62.5, 1),
                "sw_isr_entry_stddev_ns": round(std_cyc * 62.5, 1),
                "batches": batches,
            }
        stage03 = {
            "clock_period_ns": 62.5,
            "gpio_2ff_synchronizer_pipeline_pb0": sync_pipeline,
            "modes": stage03_modes,
        }
        (ev_dir / "stage03_sync_and_icp1_jitter.json").write_text(json.dumps(stage03, indent=2) + "\n", encoding="utf-8")
        summary["stage03_sync_and_icp1"] = {
            "gpio_2ff_synchronizer_pb0": sync_pipeline,
            "quiet": {k: v for k, v in stage03_modes["quiet_deterministic"].items() if k != "batches"},
            "contention": {k: v for k, v in stage03_modes["timer0_irq_contention"].items() if k != "batches"},
        }

        # --- STAGE 04: 18-Pin Physical Pad Stuck-At & Parasitic RC Rise-Time Scan ---
        print("[Stage 04/10] 18-Pin Physical Pad Health & Parasitic RC Pull-Up Rise-Time Scan...")
        port_letters = {0: "PB", 1: "PC", 2: "PD"}
        uno_labels = {
            "PB0": "D8 (ICP1)", "PB1": "D9 (OC1A)", "PB2": "D10 (SS)", "PB3": "D11 (MOSI)",
            "PB4": "D12 (MISO)", "PB5": "D13 (LED/LMV358)",
            "PC0": "A0", "PC1": "A1", "PC2": "A2", "PC3": "A3", "PC4": "A4 (SDA)", "PC5": "A5 (SCL)",
            "PD2": "D2 (INT0)", "PD3": "D3 (INT1)", "PD4": "D4", "PD5": "D5", "PD6": "D6", "PD7": "D7",
        }
        pin_acc: dict[str, list[tuple[int, int]]] = {}
        for _ in range(16):
            praw = cli.transact(PSV_CMD_PIN_SCAN)
            for off in range(0, len(praw), 4):
                pid, bidx, flg, rcyc = struct.unpack_from("<4B", praw, off)
                pname = f"{port_letters[pid]}{bidx}"
                pin_acc.setdefault(pname, []).append((flg, rcyc))

        pin_table = []
        for pname, obs in pin_acc.items():
            flgs = [o[0] for o in obs]
            rcycs = [o[1] for o in obs]
            mean_rc = sum(rcycs) / len(rcycs)
            pin_table.append({
                "mcu_pin": pname,
                "uno_header": uno_labels.get(pname, pname),
                "pullup_high_ok": all(bool(f & 0x01) for f in flgs),
                "drive_low_ok": all(bool(f & 0x02) for f in flgs),
                "stuck_low": any(bool(f & 0x04) for f in flgs),
                "stuck_high": any(bool(f & 0x08) for f in flgs),
                "rc_rise_min_cycles": min(rcycs),
                "rc_rise_max_cycles": max(rcycs),
                "rc_rise_mean_cycles": round(mean_rc, 2),
                "rc_rise_mean_ns": round(mean_rc * 62.5, 1),
            })
        stage04 = {
            "pins_scanned": len(pin_table),
            "trials_per_pin": 16,
            "healthy_unloaded_pins": sum(1 for p in pin_table if p["pullup_high_ok"] and p["drive_low_ok"]),
            "pins": pin_table,
        }
        (ev_dir / "stage04_pin_scan.json").write_text(json.dumps(stage04, indent=2) + "\n", encoding="utf-8")
        summary["stage04_pin_scan"] = {k: v for k, v in stage04.items() if k != "pins"}

        # --- STAGE 05: Dual-Clock Domain Characterization (240 windows = 491,520 WDT RC cycles) ---
        print("[Stage 05/10] Dual-Clock Metrology (16 MHz Ceramic Resonator vs 128 kHz WDT RC, 240 Windows)...")
        wdt_cycles_cpu: list[int] = []
        for _ in range(4):
            wraw = cli.transact(PSV_CMD_CLK_WDT_TRIM, bytes([60]), timeout_s=5.0)
            wcap, _, w_per_win, _, min_cyc, _ = struct.unpack_from("<BBHIII", wraw, 0)
            offsets = struct.unpack_from(f"<{wcap}H", wraw, 16)
            for off_u16 in offsets:
                wdt_cycles_cpu.append(int(min_cyc) + int(off_u16))

        wdt_freqs_hz = [(2048.0 * 16_000_000.0) / c for c in wdt_cycles_cpu]
        wdt_periods_ms = [(c / 16_000.0) for c in wdt_cycles_cpu]
        mean_cycles = sum(wdt_cycles_cpu) / len(wdt_cycles_cpu)
        mean_freq_hz = sum(wdt_freqs_hz) / len(wdt_freqs_hz)
        std_cycles = math.sqrt(sum((c - mean_cycles) ** 2 for c in wdt_cycles_cpu) / len(wdt_cycles_cpu))
        std_freq_hz = math.sqrt(sum((f - mean_freq_hz) ** 2 for f in wdt_freqs_hz) / len(wdt_freqs_hz))
        tau0_s = mean_cycles / 16_000_000.0
        allan = compute_allan_deviation(wdt_freqs_hz, tau0_s)

        with (ev_dir / "stage05_wdt_dual_clock.csv").open("w", newline="", encoding="utf-8") as fcsv:
            wr = csv.writer(fcsv)
            wr.writerow(["window_idx", "cpu_cycles_per_2048_wdt", "window_period_ms", "wdt_freq_hz"])
            for idx, (cyc, pms, fhz) in enumerate(zip(wdt_cycles_cpu, wdt_periods_ms, wdt_freqs_hz)):
                wr.writerow([idx, cyc, f"{pms:.5f}", f"{fhz:.2f}"])

        stage05 = {
            "windows_captured": len(wdt_cycles_cpu),
            "wdt_cycles_per_window": 2048,
            "nominal_wdt_freq_hz": 128000.0,
            "measured_wdt_freq_mean_hz": round(mean_freq_hz, 2),
            "measured_wdt_freq_stddev_hz": round(std_freq_hz, 2),
            "nominal_deviation_percent": round(((mean_freq_hz - 128000.0) / 128000.0) * 100.0, 3),
            "cpu_cycles_per_window_mean": round(mean_cycles, 2),
            "cpu_cycles_per_window_min": min(wdt_cycles_cpu),
            "cpu_cycles_per_window_max": max(wdt_cycles_cpu),
            "cpu_cycles_per_window_pk2pk": max(wdt_cycles_cpu) - min(wdt_cycles_cpu),
            "period_jitter_rms_us": round(std_cycles * 0.0625, 3),
            "period_jitter_rms_ppm": round((std_cycles / mean_cycles) * 1e6, 1),
            "allan_deviation": allan,
        }
        (ev_dir / "stage05_wdt_dual_clock.json").write_text(json.dumps(stage05, indent=2) + "\n", encoding="utf-8")
        summary["stage05_dual_clock"] = stage05

        # --- STAGE 06: 2D SAR ADC Shmoo Plot (7 SAR Clocks x 9 Settling Delays x 32 Samples) ---
        print("[Stage 06/10] 2D Silicon Shmoo Plot #1 — SAR ADC Clock Overclocking x Bandgap S/H Settling...")
        adps_list = [
            (7, 128, 125.0),
            (6, 64,  250.0),
            (5, 32,  500.0),
            (4, 16, 1000.0),
            (3, 8,  2000.0),
            (2, 4,  4000.0),
            (1, 2,  8000.0),
        ]
        settle_grid_us = [0, 5, 10, 20, 35, 55, 80, 130, 240]

        # Golden baseline at (125 kHz, 240 us, pre_discharge=1, 64 samples)
        ref_raw = cli.transact(PSV_CMD_ADC_SHMOO_PT, struct.pack("<BHB B", 7, 240, 64, 1))
        _, ref_n, _, _, _, ref_sum, _ = struct.unpack("<BBHHHII", ref_raw)
        golden_code = ref_sum / ref_n

        shmoo_rows = []
        pass_pts, marg_pts, fail_pts = 0, 0, 0
        for adps_code, div_factor, f_adc_khz in adps_list:
            for settle_us in settle_grid_us:
                sraw = cli.transact(PSV_CMD_ADC_SHMOO_PT, struct.pack("<BHBB", adps_code, settle_us, 32, 1))
                _, nsmp, _, cmin, cmax, csum, csq = struct.unpack("<BBHHHII", sraw)
                cmean = csum / nsmp
                cvar = max(0.0, (csq / nsmp) - (cmean * cmean))
                cstd = math.sqrt(cvar)
                err_lsb = cmean - golden_code
                abs_err = abs(err_lsb)

                if abs_err <= 2.0 and cstd <= 1.5 and (cmax - cmin) <= 5:
                    verdict = "PASS"
                    pass_pts += 1
                elif abs_err <= 8.0 and cstd <= 4.0:
                    verdict = "MARGINAL"
                    marg_pts += 1
                else:
                    verdict = "FAIL"
                    fail_pts += 1

                shmoo_rows.append({
                    "adps_code": adps_code,
                    "divider": div_factor,
                    "f_adc_khz": f_adc_khz,
                    "settle_us": settle_us,
                    "samples": nsmp,
                    "mean_code": round(cmean, 3),
                    "stddev_lsb": round(cstd, 3),
                    "min_code": cmin,
                    "max_code": cmax,
                    "span_lsb": cmax - cmin,
                    "error_vs_golden_lsb": round(err_lsb, 3),
                    "verdict": verdict,
                })

        with (ev_dir / "stage06_adc_2d_shmoo.csv").open("w", newline="", encoding="utf-8") as fcsv:
            wr = csv.DictWriter(fcsv, fieldnames=list(shmoo_rows[0].keys()))
            wr.writeheader()
            wr.writerows(shmoo_rows)

        stage06 = {
            "golden_reference_125khz_240us_lsb": round(golden_code, 3),
            "golden_implied_vcc_mv": round((1100.0 * 1024.0) / golden_code, 1),
            "grid_points": len(shmoo_rows),
            "total_conversions": len(shmoo_rows) * 32 + 64,
            "pass_points": pass_pts,
            "marginal_points": marg_pts,
            "fail_points": fail_pts,
            "grid": shmoo_rows,
        }
        (ev_dir / "stage06_adc_2d_shmoo.json").write_text(json.dumps(stage06, indent=2) + "\n", encoding="utf-8")
        summary["stage06_adc_shmoo"] = {k: v for k, v in stage06.items() if k != "grid"}

        # --- STAGE 07: Bidirectional UART UBRR0 Baud-Skew Bathtub Curve ---
        print("[Stage 07/10] Hardware Bathtub Curve #2 — Bidirectional UART UBRR0 Baud-Skew Eye Margining...")
        uart_points = [
            # U2X0=1 sweep around nominal UBRR0=16 (117,647 bps vs 115,200 bps)
            (1, 13), (1, 14), (1, 15), (1, 16), (1, 17), (1, 18), (1, 19), (1, 20),
            # U2X0=0 sweep around UBRR0=8 (111,111 bps vs 115,200 bps)
            (0, 6), (0, 7), (0, 8), (0, 9), (0, 10),
        ]
        uart_rows = []
        burst_n = 16
        for u2x, ubrr in uart_points:
            div_mult = 8.0 if u2x == 1 else 16.0
            actual_baud = 16_000_000.0 / (div_mult * (ubrr + 1))
            skew_pct = ((actual_baud - 115200.0) / 115200.0) * 100.0

            for pat_id, pat_name in ((0, "0x55_nyquist"), (2, "prbs8")):
                # Arm skewed burst (MCU sends ACK at 115200, waits 3ms, switches baud, sends 16 TX probes, listens 32ms)
                ack = cli.transact(PSV_CMD_UART_MARGIN, struct.pack("<BHBB", u2x, ubrr, burst_n, pat_id))
                assert ack == b"\xAC"

                # Wait 62 ms while non-blockingly harvesting MCU Phase-A skewed TX burst bytes (including any buffered post-ACK bytes)
                t_send_rx = time.monotonic() + 0.062
                tx_raw = bytearray(cli.rx_buf)
                cli.rx_buf.clear()
                while time.monotonic() < t_send_rx:
                    avail = cli.ser.in_waiting
                    if avail > 0:
                        tx_raw.extend(cli.ser.read(avail))
                    else:
                        time.sleep(0.002)

                # Transmit 16 8-byte RX margin probes [A5, 5A, idx, 3C, C3, pat, crcL, crcH] dead-center in MCU Phase-B window
                host_probes = bytearray()
                for k in range(burst_n):
                    pbody = bytes([k, 0x3C, 0xC3, (0x55 if pat_id == 0 else (k * 37) & 0xFF)])
                    host_probes.extend(bytes([0xA5, 0x5A]) + pbody + struct.pack("<H", crc16_ccitt(pbody)))
                cli.ser.write(host_probes)
                cli.ser.flush()

                # Harvest remaining TX bytes and wait for MCU Timer1 unconditional failsafe recovery (~135 ms total)
                t_restore = t_send_rx + 0.095
                while time.monotonic() < t_restore:
                    avail = cli.ser.in_waiting
                    if avail > 0:
                        tx_raw.extend(cli.ser.read(avail))
                    else:
                        time.sleep(0.003)
                extra = cli.ser.read(512)
                if extra:
                    tx_raw.extend(extra)
                cli.ser.reset_input_buffer()
                cli.rx_buf.clear()

                # Parse valid 12-byte MCU->Host TX probe frames [0x55, 0xAA, idx, pat0..6, crcL, crcH]
                tx_valid = 0
                scan = 0
                while scan + 12 <= len(tx_raw):
                    if tx_raw[scan] == 0x55 and tx_raw[scan + 1] == 0xAA:
                        pkt12 = bytes(tx_raw[scan : scan + 12])
                        if struct.unpack("<H", pkt12[10:12])[0] == crc16_ccitt(pkt12[2:10]):
                            tx_valid += 1
                            scan += 12
                            continue
                    scan += 1

                # Query MCU's cached RX margin counters at restored 115,200 bps
                rx_stat = cli.transact(PSV_CMD_UART_MARGIN, b"")
                rx_valid, rx_fe0, rx_dor0, rx_bytes = struct.unpack("<4B", rx_stat)

                uart_rows.append({
                    "u2x0": u2x,
                    "ubrr0": ubrr,
                    "pattern": pat_name,
                    "mcu_baud_hz": round(actual_baud, 1),
                    "baud_skew_percent": round(skew_pct, 2),
                    "burst_frames": burst_n,
                    "mcu_to_host_tx_valid": tx_valid,
                    "mcu_to_host_tx_yield_pct": round(100.0 * tx_valid / burst_n, 1),
                    "host_to_mcu_rx_valid": rx_valid,
                    "host_to_mcu_rx_yield_pct": round(100.0 * min(rx_valid, burst_n) / burst_n, 1),
                    "mcu_hw_fe0_framing_errors": rx_fe0,
                    "mcu_hw_dor0_overruns": rx_dor0,
                    "mcu_rx_bytes_sampled": rx_bytes,
                })

        with (ev_dir / "stage07_uart_baud_bathtub.csv").open("w", newline="", encoding="utf-8") as fcsv:
            wr = csv.DictWriter(fcsv, fieldnames=list(uart_rows[0].keys()))
            wr.writeheader()
            wr.writerows(uart_rows)

        stage07 = {
            "host_baud_hz": 115200,
            "points_tested": len(uart_rows),
            "clean_100pct_bidirectional_configs": [
                f"U2X0={r['u2x0']},UBRR0={r['ubrr0']} ({r['baud_skew_percent']:+.2f}%)"
                for r in uart_rows
                if r["pattern"] == "prbs8" and r["mcu_to_host_tx_yield_pct"] == 100.0 and r["host_to_mcu_rx_yield_pct"] == 100.0
            ],
            "rows": uart_rows,
        }
        (ev_dir / "stage07_uart_baud_bathtub.json").write_text(json.dumps(stage07, indent=2) + "\n", encoding="utf-8")
        summary["stage07_uart_bathtub"] = {k: v for k, v in stage07.items() if k != "rows"}

        # --- STAGE 08: Dynamic Workload Rail & Thermal Telemetry ---
        print("[Stage 08/10] Dynamic Workload Stress (Idle Sleep vs Active ALU+Flash+ADC Torture)...")
        stress_trace = []
        t0_stress = time.monotonic()
        for step_idx in range(24):
            mode = 0 if step_idx < 10 else 1  # First 10 x 200ms = 2.0s Idle Sleep, next 14 x 200ms = 2.8s Torture
            wraw = cli.transact(PSV_CMD_WORKLOAD_STRESS, struct.pack("<BH", mode, 200), timeout_s=3.0)
            bg_raw, vcc_mv, temp_raw, uerr, fe0, dor0, crc_e, upt, ops = struct.unpack("<7HII", wraw)
            stress_trace.append({
                "step": step_idx,
                "elapsed_s": round(time.monotonic() - t0_stress, 3),
                "mode": "IDLE_SLEEP" if mode == 0 else "ACTIVE_TORTURE",
                "adc_bg_raw": bg_raw,
                "vcc_mv": vcc_mv,
                "adc_temp_raw_lsb": temp_raw,
                "ops_completed": ops,
            })

        idle_vcc = [r["vcc_mv"] for r in stress_trace if r["mode"] == "IDLE_SLEEP"]
        tort_vcc = [r["vcc_mv"] for r in stress_trace if r["mode"] == "ACTIVE_TORTURE"]
        idle_tmp = [r["adc_temp_raw_lsb"] for r in stress_trace if r["mode"] == "IDLE_SLEEP"]
        tort_tmp = [r["adc_temp_raw_lsb"] for r in stress_trace if r["mode"] == "ACTIVE_TORTURE"]

        with (ev_dir / "stage08_workload_telemetry.csv").open("w", newline="", encoding="utf-8") as fcsv:
            wr = csv.DictWriter(fcsv, fieldnames=list(stress_trace[0].keys()))
            wr.writeheader()
            wr.writerows(stress_trace)

        stage08 = {
            "steps": len(stress_trace),
            "idle_vcc_mean_mv": round(sum(idle_vcc) / len(idle_vcc), 1),
            "torture_vcc_mean_mv": round(sum(tort_vcc) / len(tort_vcc), 1),
            "vcc_delta_mv": round((sum(tort_vcc) / len(tort_vcc)) - (sum(idle_vcc) / len(idle_vcc)), 1),
            "idle_temp_adc8_mean_lsb": round(sum(idle_tmp) / len(idle_tmp), 2),
            "torture_temp_adc8_mean_lsb": round(sum(tort_tmp) / len(tort_tmp), 2),
            "torture_ops_per_200ms_mean": round(
                sum(r["ops_completed"] for r in stress_trace if r["mode"] == "ACTIVE_TORTURE") / len(tort_vcc), 1
            ),
        }
        (ev_dir / "stage08_workload_telemetry.json").write_text(json.dumps(stage08, indent=2) + "\n", encoding="utf-8")
        summary["stage08_workload_telemetry"] = stage08

        # --- STAGE 11: Dynamic Frequency Scaling (CLKPR /1../64) & 512-Switch Glitch Torture ---
        print("[Stage 11/16] Dynamic Frequency Scaling (CLKPR /1../64) & 512-Switch Clock-Mux Glitch Torture...")
        dfs_raw = cli.transact(PSV_CMD_DFS_SWEEP, timeout_s=6.0)
        dfs_vals = struct.unpack("<7IIBB", dfs_raw)
        dfs_t1 = list(dfs_vals[:7])
        dfs_sig, dfs_sram_err, dfs_gears_n = dfs_vals[7], dfs_vals[8], dfs_vals[9]
        exp_dfs_sig = host_reference_dfs_glitch_sig(bytes(app_vec_img))

        gear_rows = []
        for g_idx, cyc in enumerate(dfs_t1):
            div = 1 << g_idx
            f_mhz = 16.0 / div
            ratio_vs_g0 = dfs_t1[0] / cyc if cyc > 0 else 0.0
            gear_rows.append({
                "clkps_code": g_idx,
                "divider": div,
                "f_cpu_mhz": f_mhz,
                "measured_t1_cycles": cyc,
                "expected_t1_cycles": round(dfs_t1[0] / div, 1),
                "measured_divider_ratio": round(ratio_vs_g0, 4),
            })
        stage11 = {
            "gears_tested": dfs_gears_n,
            "clock_switches_in_torture": 512,
            "sram_mismatches": dfs_sram_err,
            "glitch_torture_sig_observed_hex": f"0x{dfs_sig:08X}",
            "glitch_torture_sig_expected_hex": f"0x{exp_dfs_sig:08X}",
            "glitch_sig_matches_golden": (dfs_sig == exp_dfs_sig),
            "gears": gear_rows,
        }
        (ev_dir / "stage11_dfs_clkpr.json").write_text(json.dumps(stage11, indent=2) + "\n", encoding="utf-8")
        summary["stage11_dfs_clkpr"] = stage11

        # --- STAGE 12: C-State Sleep Power Domains & Resonator Cold-Start SUT Freeze ---
        print("[Stage 12/16] Silicon Sleep Power Domains (Idle vs Standby vs Power-Down 16K-CK SUT Wakeup)...")
        slp_raw = cli.transact(PSV_CMD_SLEEP_PROF, timeout_s=5.0)
        iw1, iw2, sw1, sw2, pw1, pw2, cbytes, cerrs = struct.unpack("<6IBB", slp_raw)
        inferred_sut = int(sw2) - int(pw2)
        stage12 = {
            "idle": {"sleep_win_t1_cycles": iw1, "post_wake_win_t1_cycles": iw2, "clk_io_active": (iw1 > 200000)},
            "standby": {"sleep_win_t1_cycles": sw1, "post_wake_win_t1_cycles": sw2, "clk_io_gated": (sw1 < 200)},
            "power_down": {"sleep_win_t1_cycles": pw1, "post_wake_win_t1_cycles": pw2, "resonator_stopped": (pw1 < 200)},
            "inferred_powerdown_sut_startup_cycles": inferred_sut,
            "inferred_powerdown_sut_startup_us": round(inferred_sut * 0.0625, 2),
            "datasheet_lfuse_0xff_sut_cycles": 16384,
            "canary_sram_bytes": cbytes,
            "canary_sram_errors": cerrs,
        }
        (ev_dir / "stage12_sleep_power_domains.json").write_text(json.dumps(stage12, indent=2) + "\n", encoding="utf-8")
        summary["stage12_sleep_power_domains"] = stage12

        # --- STAGE 13: Split Floating-Gate NVM Charge-Pump Physics & OSCCAL 8 MHz RC Trim ---
        print("[Stage 13/16] Split Floating-Gate EEPROM Charge-Pump & OSCCAL 8 MHz RC Triangulation...")
        nvm_raw = cli.transact(PSV_CMD_NVM_CHAR, timeout_s=5.0)
        (
            er_cyc, wr_cyc, at_cyc, er_lo_cyc, er_hi_cyc,
            f_osc, er_rb, wr_a5_rb, and_5a_rb, rest_ok, _
        ) = struct.unpack("<5I6B", nvm_raw)
        stage13 = {
            "scratch_eeprom_addr": "0x03FF",
            "original_byte_restored": bool(rest_ok),
            "factory_osccal_hex": f"0x{f_osc:02X}",
            "erase_only_cpu_cycles": er_cyc,
            "erase_only_ms": round(er_cyc / 16000.0, 4),
            "write_only_cpu_cycles": wr_cyc,
            "write_only_ms": round(wr_cyc / 16000.0, 4),
            "atomic_erase_write_cpu_cycles": at_cyc,
            "atomic_erase_write_ms": round(at_cyc / 16000.0, 4),
            "erase_plus_write_sum_ms": round((er_cyc + wr_cyc) / 16000.0, 4),
            "erase_osccal_minus24_cycles": er_lo_cyc,
            "erase_osccal_minus24_ms": round(er_lo_cyc / 16000.0, 4),
            "erase_osccal_plus24_cycles": er_hi_cyc,
            "erase_osccal_plus24_ms": round(er_hi_cyc / 16000.0, 4),
            "inferred_nvm_rc_freq_hz": round((14336.0 * 16_000_000.0) / er_cyc, 1),
            "floating_gate_physics": {
                "after_erase_hex": f"0x{er_rb:02X}",
                "after_write_only_a5_hex": f"0x{wr_a5_rb:02X}",
                "after_unerased_write_only_5a_hex": f"0x{and_5a_rb:02X}",
                "unidirectional_bit_and_proven": (er_rb == 0xFF and wr_a5_rb == 0xA5 and and_5a_rb == 0x00),
            },
        }
        (ev_dir / "stage13_nvm_eeprom_physics.json").write_text(json.dumps(stage13, indent=2) + "\n", encoding="utf-8")
        summary["stage13_nvm_eeprom_physics"] = stage13

        # --- STAGE 14: Internal ACME Analog-Mux -> Analog Comparator vs 1.1V Bandgap ---
        print("[Stage 14/16] Internal Analog Comparator Crossbar (ACME) 62.5 ns Step Propagation...")
        ac_raw = cli.transact(PSV_CMD_ACOMP_CROSS)
        ac_vals = struct.unpack("<BBHHBB6B", ac_raw)
        m0v, m5v, tr_0to5, tr_5to0, tpd_05, tpd_50 = ac_vals[:6]
        pu_1v1 = list(ac_vals[6:12])
        stage14 = {
            "channels_tested": 6,
            "aco_0v_high_mask_hex": f"0x{m0v:02X}",
            "aco_5v_low_mask_hex": f"0x{m5v:02X}",
            "all_6_mux_channels_valid": (m0v == 0x3F and m5v == 0x3F),
            "step_0to5v_plus3v9_overdrive_trace_bin": f"{tr_0to5:016b}",
            "step_5to0v_minus1v1_overdrive_trace_bin": f"{tr_5to0:016b}",
            "tpd_0to5v_cycles": tpd_05,
            "tpd_0to5v_ns": round(tpd_05 * 62.5, 1),
            "tpd_5to0v_cycles": tpd_50,
            "tpd_5to0v_ns": round(tpd_50 * 62.5, 1),
            "pullup_to_1v1_bandgap_cycles_pc0_pc5": pu_1v1,
        }
        (ev_dir / "stage14_analog_comparator_crossbar.json").write_text(json.dumps(stage14, indent=2) + "\n", encoding="utf-8")
        summary["stage14_analog_comparator_crossbar"] = stage14

        # --- STAGE 15: Hardware SPI (8 MHz..125 kHz + WCOL) & TWI/I2C (100/400 kHz + Stuck SDA) ---
        print("[Stage 15/16] Hardware SPI (8 MHz..125 kHz + WCOL) & TWI/I2C (100/400 kHz FSM + Stuck SDA)...")
        bus_raw = cli.transact(PSV_CMD_BUS_LOOP)
        bus_vals = struct.unpack("<7H8B2H", bus_raw)
        spi_cycs = list(bus_vals[:7])
        (
            wcol_ok, twi_st, twi_rep, twi_n100, twi_n400,
            twi_idle, twi_stuck, _, twi_c100, twi_c400
        ) = bus_vals[7:]
        spi_divs = [2, 4, 8, 16, 32, 64, 128]
        spi_rows = [
            {
                "divider": d,
                "sck_khz": 16000.0 / d,
                "measured_cpu_cycles": c,
                "measured_us": round(c * 0.0625, 3),
                "theoretical_8bit_shift_cycles": 8 * d,
            }
            for d, c in zip(spi_divs, spi_cycs)
        ]
        stage15 = {
            "spi_gears": spi_rows,
            "spi_wcol_write_collision_fault_caught": bool(wcol_ok),
            "twi_i2c": {
                "start_100k_twsr_hex": f"0x{twi_st:02X}",
                "rep_start_100k_twsr_hex": f"0x{twi_rep:02X}",
                "sla_nack_100k_twsr_hex": f"0x{twi_n100:02X}",
                "sla_nack_400k_twsr_hex": f"0x{twi_n400:02X}",
                "sla_9clk_100k_cycles": twi_c100,
                "sla_9clk_100k_us": round(twi_c100 * 0.0625, 2),
                "sla_9clk_400k_cycles": twi_c400,
                "sla_9clk_400k_us": round(twi_c400 * 0.0625, 2),
                "speedup_400k_vs_100k": round(twi_c100 / max(1, twi_c400), 2),
                "bus_idle_high_after_stop": bool(twi_idle),
                "sda_stuck_low_fault_caught": bool(twi_stuck),
                "fsm_all_states_valid": (
                    twi_st == 0x08 and twi_rep == 0x10 and twi_n100 == 0x20 and twi_n400 == 0x20 and bool(twi_idle)
                ),
            },
        }
        (ev_dir / "stage15_spi_twi_bus_engines.json").write_text(json.dumps(stage15, indent=2) + "\n", encoding="utf-8")
        summary["stage15_spi_twi_bus_engines"] = stage15

        # --- STAGE 16: Timer2 OC2A Fast-PWM ET-DSO + INT0 Edge Matrix + Extended SRAM BIST ---
        print("[Stage 16/16] Coherent ET-DSO PWM Waveform Reconstruction, INT0 Edge Matrix & Checkerboard BIST...")
        pwm_raw = cli.transact(PSV_CMD_PWM_CAPTURE)
        pwm_vals = struct.unpack("<H5HBBH", pwm_raw)
        tot_s = pwm_vals[0]
        hi_s = list(pwm_vals[1:6])
        int0_mask, sram_ext_mask = pwm_vals[6], pwm_vals[7]
        ocr_setpoints = [31, 63, 127, 191, 223]
        pwm_pts = []
        for ocr_v, hc in zip(ocr_setpoints, hi_s):
            exp_duty = ((ocr_v + 1) / 256.0) * 100.0
            meas_duty = (hc / tot_s) * 100.0
            pwm_pts.append({
                "ocr2a": ocr_v,
                "expected_high_samples": (ocr_v + 1) * 8,
                "measured_high_samples": hc,
                "expected_duty_pct": round(exp_duty, 3),
                "measured_duty_pct": round(meas_duty, 3),
                "duty_error_pct": round(meas_duty - exp_duty, 3),
            })
        stage16 = {
            "etdso_total_samples": tot_s,
            "etdso_strobe_cycles": 37,
            "pwm_period_cycles": 2048,
            "pwm_etdso_points": pwm_pts,
            "int0_edge_matrix_mask_hex": f"0x{int0_mask:02X}",
            "int0_all_5_edge_checks_pass": (int0_mask == 0x1F),
            "sram_extended_bist_mask_hex": f"0x{sram_ext_mask:02X}",
            "sram_checkerboard_walk_disturb_pass": (sram_ext_mask == 0x0F),
        }
        (ev_dir / "stage16_pwm_etdso_int0_sram.json").write_text(json.dumps(stage16, indent=2) + "\n", encoding="utf-8")
        summary["stage16_pwm_etdso_int0_sram"] = stage16

        # --- STAGE 09: Hardware Watchdog Deadlock Fault-Injection & Post-Mortem Forensics ---
        print("[Stage 09/10] Live Hardware Watchdog Deadlock Fault-Injection & .noinit Post-Mortem Recovery...")
        # 1. Clear blackbox trap fields and snapshot pre-fault boot_count
        bb_pre_raw = cli.transact(PSV_CMD_CRASH_DUMP_READ, bytes([1]))
        pre_magic, pre_boots = struct.unpack_from("<II", bb_pre_raw, 0)

        # 2. Inject CPU deadlock fault (fault_tag = 0x5A); keep COM4 open so DTR does NOT toggle EXTRF!
        f_ack = cli.transact(PSV_CMD_INJECT_FAULT, bytes([1, 0x5A]))
        assert f_ack == bytes([0xD1, 0x5A]), f"Unexpected fault ACK: {f_ack.hex()}"

        # 3. Wait 450 ms for Stage-1 WDT_vect (64 ms) + Stage-2 Silicon Reset (64 ms) + Optiboot fast WDRF boot
        time.sleep(0.45)
        cli.ser.reset_input_buffer()

        # 4. Poll PING & read recovered .noinit Post-Mortem Blackbox!
        ping_post = cli.transact(PSV_CMD_PING)
        _, post_mcusr_raw, post_opti_r2, post_boots, _, _, _ = struct.unpack("<HBBIIHH", ping_post)
        bb_post_raw = cli.transact(PSV_CMD_CRASH_DUMP_READ, bytes([0]))
        (
            bb_magic, bb_boots, bb_traps, bb_pc_word, bb_sp,
            bb_sreg, bb_last_cmd, bb_ftag, bb_mcusr, bb_t1, bb_crc
        ) = struct.unpack("<IIHHHBBBB IH".replace(" ", ""), bb_post_raw)

        bb_calc_crc = crc16_ccitt(bb_post_raw[:-2])
        interrupted_pc_byte = bb_pc_word * 2

        # 5. Automatic ELF DWARF symbolication via avr-addr2line!
        elf_path = proj_root / "build" / "uno_psv_fw.elf"
        a2l_proc = subprocess.run(
            [addr2line_bin, "-e", str(elf_path), "-f", "-p", "-s", f"0x{interrupted_pc_byte:04x}"],
            capture_output=True, text=True, check=True
        )
        symbolicated = a2l_proc.stdout.strip()

        stage09 = {
            "pre_fault_boot_count": pre_boots,
            "post_fault_boot_count": bb_boots,
            "boot_count_incremented": (bb_boots == pre_boots + 1),
            "blackbox_magic_hex": f"0x{bb_magic:08X}",
            "blackbox_crc16_valid": (bb_crc == bb_calc_crc),
            "wdt_stage1_trap_count": bb_traps,
            "injected_fault_tag_hex": f"0x{bb_ftag:02X}",
            "last_cmd_opcode_hex": f"0x{bb_last_cmd:02X}",
            "post_reset_mcusr_raw_hex": f"0x{post_mcusr_raw:02X}",
            "post_reset_optiboot_r2_hex": f"0x{post_opti_r2:02X}",
            "merged_reset_flags_hex": f"0x{bb_mcusr:02X}",
            "wdrf_watchdog_reset_confirmed": bool(bb_mcusr & (1 << 3)),
            "interrupted_pc_word_hex": f"0x{bb_pc_word:04X}",
            "interrupted_pc_byte_hex": f"0x{interrupted_pc_byte:04X}",
            "interrupted_sp_hex": f"0x{bb_sp:04X}",
            "interrupted_sreg_hex": f"0x{bb_sreg:02X}",
            "avr_addr2line_symbolication": symbolicated,
            "symbol_matches_deadlock_target": ("psv_fault_deadlock_target" in symbolicated),
        }
        (ev_dir / "stage09_watchdog_postmortem.json").write_text(json.dumps(stage09, indent=2) + "\n", encoding="utf-8")
        summary["stage09_watchdog_postmortem"] = stage09

    finally:
        cli.close()

    # --- STAGE 10: Native C++17/20 1,000-Transaction High-Rate SLT Burn-In ---
    print("[Stage 10/10] Native C++17/20 1,000-Transaction High-Rate SLT Burn-In Regression...")
    slt_csv = ev_dir / "stage10_cpp_slt_1000tx.csv"
    slt_json = ev_dir / "stage10_cpp_slt_summary.json"
    slt_proc = subprocess.run(
        [
            str(slt_exe),
            "--port", port,
            "--no-reset",
            "--runs", "1000",
            "--csv", str(slt_csv),
            "--json", str(slt_json),
        ],
        capture_output=True, text=True, check=True
    )
    stage10 = json.loads(slt_json.read_text(encoding="utf-8"))
    summary["stage10_cpp_slt_1000tx"] = stage10

    # --- Pre-Silicon Behavioral Digital Twin <-> Live Silicon Correlation ---
    from silicon_digital_twin import compute_digital_twin_correlation
    twin = compute_digital_twin_correlation(ev_dir)
    summary["digital_twin_correlation"] = twin

    (ev_dir / "campaign_master_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("[DONE] All 16 live silicon validation stages + Digital Twin correlation completed cleanly!")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="Run 10-Stage Live Post-Silicon Validation Campaign on ATmega328P")
    ap.add_argument("--port", default="COM4")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--addr2line", default="avr-addr2line")
    ap.add_argument("--slt-exe", type=Path, default=None)
    args = ap.parse_args()

    slt_exe = args.slt_exe or (args.root / "build" / "uno_slt_engine.exe")
    res = run_campaign(args.port, args.root, args.addr2line, slt_exe)
    print(json.dumps({
        "sig": res["stage01_silicon_identity"]["device_signature_hex"],
        "bist_march": res["stage02_bist"]["all_march_c_minus_passed"],
        "wdt_freq_hz": res["stage05_dual_clock"]["measured_wdt_freq_mean_hz"],
        "adc_shmoo_pass_pts": res["stage06_adc_shmoo"]["pass_points"],
        "wdt_crash_symbol": res["stage09_watchdog_postmortem"]["avr_addr2line_symbolication"],
        "cpp_slt_yield_pct": res["stage10_cpp_slt_1000tx"]["yield_percent"],
    }, indent=2))


if __name__ == "__main__":
    main()
