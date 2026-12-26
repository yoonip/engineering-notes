#!/usr/bin/env python3
"""
Zero-Dependency Offline Architectural, Numerical & Live-Evidence Audit for ATmega328P Post-Silicon Validation.
Run with Python 3.10+:
    python -B verify.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Authoritative Microchip ATmega328P Datasheet (DS40002061B, Section 36) Data-Space MMIO Map
EXPECTED_ATMEGA328P_MMIO: dict[str, int] = {
    "REG_PINB":   0x23,
    "REG_DDRB":   0x24,
    "REG_PORTB":  0x25,
    "REG_PINC":   0x26,
    "REG_DDRC":   0x27,
    "REG_PORTC":  0x28,
    "REG_PIND":   0x29,
    "REG_DDRD":   0x2A,
    "REG_PORTD":  0x2B,
    "REG_TIFR0":  0x35,
    "REG_TIFR1":  0x36,
    "REG_TIFR2":  0x37,
    "REG_PCIFR":  0x3B,
    "REG_EIFR":   0x3C,
    "REG_EIMSK":  0x3D,
    "REG_GPIOR0": 0x3E,
    "REG_EECR":   0x3F,
    "REG_EEDR":   0x40,
    "REG_EEARL":  0x41,
    "REG_EEARH":  0x42,
    "REG_EEAR":   0x41,
    "REG_GTCCR":  0x43,
    "REG_TCCR0A": 0x44,
    "REG_TCCR0B": 0x45,
    "REG_TCNT0":  0x46,
    "REG_OCR0A":  0x47,
    "REG_OCR0B":  0x48,
    "REG_GPIOR1": 0x4A,
    "REG_GPIOR2": 0x4B,
    "REG_SPCR":   0x4C,
    "REG_SPSR":   0x4D,
    "REG_SPDR":   0x4E,
    "REG_ACSR":   0x50,
    "REG_SMCR":   0x53,
    "REG_MCUSR":  0x54,
    "REG_MCUCR":  0x55,
    "REG_SPMCSR": 0x57,
    "REG_SPL":    0x5D,
    "REG_SPH":    0x5E,
    "REG_SP":     0x5D,
    "REG_SREG":   0x5F,
    "REG_WDTCSR": 0x60,
    "REG_CLKPR":  0x61,
    "REG_PRR":    0x64,
    "REG_OSCCAL": 0x66,
    "REG_PCICR":  0x68,
    "REG_EICRA":  0x69,
    "REG_PCMSK0": 0x6B,
    "REG_PCMSK1": 0x6C,
    "REG_PCMSK2": 0x6D,
    "REG_TIMSK0": 0x6E,
    "REG_TIMSK1": 0x6F,
    "REG_TIMSK2": 0x70,
    "REG_ADCL":   0x78,
    "REG_ADCH":   0x79,
    "REG_ADCW":   0x78,
    "REG_ADCSRA": 0x7A,
    "REG_ADCSRB": 0x7B,
    "REG_ADMUX":  0x7C,
    "REG_DIDR0":  0x7E,
    "REG_DIDR1":  0x7F,
    "REG_TCCR1A": 0x80,
    "REG_TCCR1B": 0x81,
    "REG_TCCR1C": 0x82,
    "REG_TCNT1L": 0x84,
    "REG_TCNT1H": 0x85,
    "REG_TCNT1":  0x84,
    "REG_ICR1L":  0x86,
    "REG_ICR1H":  0x87,
    "REG_ICR1":   0x86,
    "REG_OCR1A":  0x88,
    "REG_OCR1B":  0x8A,
    "REG_TCCR2A": 0xB0,
    "REG_TCCR2B": 0xB1,
    "REG_TCNT2":  0xB2,
    "REG_OCR2A":  0xB3,
    "REG_OCR2B":  0xB4,
    "REG_ASSR":   0xB6,
    "REG_TWBR":   0xB8,
    "REG_TWSR":   0xB9,
    "REG_TWAR":   0xBA,
    "REG_TWDR":   0xBB,
    "REG_TWCR":   0xBC,
    "REG_TWAMR":  0xBD,
    "REG_UCSR0A": 0xC0,
    "REG_UCSR0B": 0xC1,
    "REG_UCSR0C": 0xC2,
    "REG_UBRR0L": 0xC4,
    "REG_UBRR0H": 0xC5,
    "REG_UBRR0":  0xC4,
    "REG_UDR0":   0xC6,
}


def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return crc


def reference_alu_golden_sig() -> int:
    acc = 0x243F6A88
    for i in range(1, 257):
        x = (i * 0x9E37) & 0xFFFFFFFF
        sh = i & 7
        rot = ((x << sh) | (x >> (32 - sh))) & 0xFFFFFFFF
        acc = ((acc ^ rot) * 1664525 + 1013904223) & 0xFFFFFFFF
    return acc


def check_01_mmio_registers() -> dict[str, object]:
    hdr = (ROOT / "firmware" / "include" / "atmega328p_regs.h").read_text(encoding="utf-8")
    found = re.findall(r"#define\s+(REG_[A-Z0-9_]+)\s+PSV_MMIO(?:8|16)\((0x[0-9A-Fa-f]+)U?\)", hdr)
    assert len(found) == len(EXPECTED_ATMEGA328P_MMIO), (
        f"Expected {len(EXPECTED_ATMEGA328P_MMIO)} MMIO macros, found {len(found)}"
    )
    for name, addr_s in found:
        assert name in EXPECTED_ATMEGA328P_MMIO, f"Unexpected register {name}"
        val = int(addr_s, 16)
        assert val == EXPECTED_ATMEGA328P_MMIO[name], (
            f"{name} mismatch: got {hex(val)}, expected {hex(EXPECTED_ATMEGA328P_MMIO[name])}"
        )
    return {"mmio_registers_verified": len(found)}


def check_02_linker_and_init0() -> dict[str, object]:
    ld = (ROOT / "firmware" / "linker" / "atmega328p_psv.ld").read_text(encoding="utf-8")
    mk = (ROOT / "Makefile").read_text(encoding="utf-8")
    asm = (ROOT / "firmware" / "src" / "startup_capture.S").read_text(encoding="utf-8")

    assert re.search(r"text\s*\(rx\)\s*:\s*ORIGIN\s*=\s*0x000000,\s*LENGTH\s*=\s*0x7E00", ld), "App Flash must reserve Optiboot 0x7E00..0x7FFF"
    assert re.search(r"blackbox\s*\(rw!x\)\s*:\s*ORIGIN\s*=\s*0x800100,\s*LENGTH\s*=\s*0x0020", ld)
    assert re.search(r"data\s*\(rw!x\)\s*:\s*ORIGIN\s*=\s*0x800120,\s*LENGTH\s*=\s*0x07E0", ld)
    assert "PROVIDE(__stack = 0x08FF);" in ld
    assert "-Wl,-Tdata,0x800120" in mk, "Makefile must override avr-gcc specs -Tdata to prevent .bss overlap with .noinit_blackbox"

    # Verify .init0 captures Optiboot r2, clears MCUSR (0x34), and performs 2-cycle timed WDTCSR (0x60) disarm
    assert "sts     g_early_optiboot_r2, r2" in asm
    assert "in      r24, 0x34" in asm
    assert "out     0x34, r1" in asm
    wdt_seq = re.search(r"sts\s+0x60,\s*r24[^\n]*\n\s*sts\s+0x60,\s*r1", asm)
    assert wdt_seq, "Missing back-to-back 2-cycle STS 0x60 timed WDTCSR disarm in .init0"
    return {
        "flash_app_limit_bytes": 0x7E00,
        "blackbox_vma": "0x800100",
        "data_vma": "0x800120",
        "stack_top": "0x08FF",
    }


def check_03_crc16_and_exhaustive_bitflip() -> dict[str, object]:
    assert crc16_ccitt(b"123456789") == 0x29B1
    body = bytes([0x17, 0x02, 0x04, 0xDE, 0xAD, 0xBE, 0xEF])
    frame = bytes([0xA5, 0x5A]) + body + crc16_ccitt(body).to_bytes(2, "little")

    # Flip every single bit in body+CRC (9 bytes * 8 = 72 single-bit faults) and prove 100% rejection
    rejected = 0
    mut_target = frame[2:]
    for byte_i in range(len(mut_target)):
        for bit_i in range(8):
            corrupted = bytearray(mut_target)
            corrupted[byte_i] ^= (1 << bit_i)
            rx_crc = int.from_bytes(corrupted[-2:], "little")
            if rx_crc != crc16_ccitt(bytes(corrupted[:-2])):
                rejected += 1
    assert rejected == len(mut_target) * 8 == 72
    return {"crc16_std_vector": "0x29B1", "single_bit_faults_rejected": rejected}


def check_04_uart_baud_quantization() -> dict[str, object]:
    f_cpu = 16_000_000.0
    target = 115_200.0
    baud_u2x1 = f_cpu / (8.0 * (16 + 1))    # 117,647.06 bps (+2.124%)
    baud_u2x0 = f_cpu / (16.0 * (8 + 1))    # 111,111.11 bps (-3.549%)
    err_u2x1 = ((baud_u2x1 - target) / target) * 100.0
    err_u2x0 = ((baud_u2x0 - target) / target) * 100.0
    assert abs(err_u2x1) < abs(err_u2x0)
    assert round(err_u2x1, 3) == 2.124
    assert round(err_u2x0, 3) == -3.549
    return {"u2x1_ubrr16_err_pct": round(err_u2x1, 3), "u2x0_ubrr8_err_pct": round(err_u2x0, 3)}


def check_05_linux_kernel_driver_safety() -> dict[str, object]:
    kmod = (ROOT / "linux_kernel" / "drivers" / "misc" / "uno_psv_kmod.c").read_text(encoding="utf-8")
    uapi = (ROOT / "linux_kernel" / "include" / "uapi" / "linux" / "uno_psv.h").read_text(encoding="utf-8")

    ioctls = re.findall(r"#define\s+(UNO_PSV_IOC_[A-Z0-9_]+)\s+_IO(?:R|W|WR)\(UNO_PSV_IOC_MAGIC,\s*(0x[0-9A-Fa-f]+)", uapi)
    nrs = [int(nr, 16) for _, nr in ioctls]
    assert len(ioctls) == 9 and len(set(nrs)) == 9, "Duplicate or missing Linux UAPI ioctl numbers"
    assert "if (b > PSV_MAX_PAYLOAD)" in kmod, "Missing K_RX_LEN payload bounds check in kernel parser"
    assert "memset(&k_out, 0, sizeof(k_out));" in kmod, "Kernel ioctl structs must zero padding before copy_to_user"
    assert 'compatible = "uno-psv,atmega328p-dut"' in (ROOT / "linux_kernel" / "dts" / "uno-psv-serdev-overlay.dts").read_text(encoding="utf-8")
    return {"uapi_ioctls_verified": len(ioctls)}


def check_06_recorded_hardware_evidence() -> dict[str, object]:
    ev_master = ROOT / "evidence" / "campaign_master_summary.json"
    if not ev_master.exists():
        return {"hardware_evidence_present": False}

    m = json.loads(ev_master.read_text(encoding="utf-8"))
    s1 = m["stage01_silicon_identity"]
    s2 = m["stage02_bist"]
    s3 = m["stage03_sync_and_icp1"]
    s5 = m["stage05_dual_clock"]
    s6 = m["stage06_adc_shmoo"]
    s9 = m["stage09_watchdog_postmortem"]
    s10 = m["stage10_cpp_slt_1000tx"]

    assert s1["device_signature_hex"] == "0x1E950F"
    assert s1["optiboot"]["crc16_match"] is True
    assert s2["all_march_c_minus_passed"] is True
    assert s2["all_fault_injections_caught"] is True
    assert int(s2["alu_golden_observed_hex"], 16) == reference_alu_golden_sig()
    assert s3["gpio_2ff_synchronizer_pb0"]["t0_cycles"] == 0, "2-FF synchronizer must read 0 on t+0 cycle"
    assert s3["gpio_2ff_synchronizer_pb0"]["t2_cycles"] == 1
    assert 95_000.0 <= s5["measured_wdt_freq_mean_hz"] <= 140_000.0
    assert s6["grid_points"] == 63 and s6["pass_points"] > 0 and s6["fail_points"] > 0
    assert s9["boot_count_incremented"] is True
    assert s9["blackbox_crc16_valid"] is True
    assert s9["wdt_stage1_trap_count"] == 1
    assert s9["symbol_matches_deadlock_target"] is True
    assert s10["transactions_total"] == 1000 and s10["yield_percent"] == 100.0

    # Full-Die v2.0 Stages 11..16 + Pre-Silicon Digital Twin Correlation
    s11 = m["stage11_dfs_clkpr"]
    s12 = m["stage12_sleep_power_domains"]
    s13 = m["stage13_nvm_eeprom_physics"]
    s14 = m["stage14_analog_comparator_crossbar"]
    s15 = m["stage15_spi_twi_bus_engines"]
    s16 = m["stage16_pwm_etdso_int0_sram"]
    twin = m["digital_twin_correlation"]

    assert s11["gears_tested"] == 7 and s11["sram_mismatches"] == 0 and s11["glitch_sig_matches_golden"] is True
    assert s12["idle"]["clk_io_active"] is True and s12["standby"]["clk_io_gated"] is True
    assert s12["power_down"]["resonator_stopped"] is True and s12["canary_sram_errors"] == 0
    assert s13["original_byte_restored"] is True
    assert s13["floating_gate_physics"]["unidirectional_bit_and_proven"] is True
    assert s13["erase_osccal_minus24_cycles"] > s13["erase_osccal_plus24_cycles"]
    assert s14["all_6_mux_channels_valid"] is True and 1 <= s14["tpd_0to5v_cycles"] <= 15
    assert s15["spi_wcol_write_collision_fault_caught"] is True
    assert s15["twi_i2c"]["fsm_all_states_valid"] is True and s15["twi_i2c"]["sda_stuck_low_fault_caught"] is True
    assert s16["int0_all_5_edge_checks_pass"] is True and s16["sram_checkerboard_walk_disturb_pass"] is True
    assert twin["rtl_vs_silicon_correlation"]["etdso_pwm_5pt_max_abs_duty_error_pct"] < 1.0

    kmod_ev = json.loads((ROOT / "evidence" / "linux_kmod_verification.json").read_text(encoding="utf-8"))
    assert kmod_ev["ioctl_silicon_sig"] == "1E 95 0F"
    assert kmod_ev["ioctl_bist_march_pass"] == 1

    gdb_ev = json.loads((ROOT / "evidence" / "gdb_rsp_live_audit.json").read_text(encoding="utf-8"))
    assert gdb_ev["gpior1_rsp_poke_verify"]["pass"] is True
    assert gdb_ev["flash_vector_table_68B_match_elf"] is True

    return {
        "hardware_evidence_present": True,
        "silicon_sig": s1["device_signature_hex"],
        "wdt_freq_hz": s5["measured_wdt_freq_mean_hz"],
        "adc_shmoo_63pt": f"{s6['pass_points']}P/{s6['marginal_points']}M/{s6['fail_points']}F",
        "wdt_crash_symbol": s9["avr_addr2line_symbolication"],
        "slt_1000tx_yield_pct": s10["yield_percent"],
    }


def check_07_source_sha256_prefixes() -> dict[str, str]:
    tracked = [
        "firmware/include/atmega328p_regs.h",
        "firmware/include/psv_proto.h",
        "firmware/linker/atmega328p_psv.ld",
        "firmware/src/startup_capture.S",
        "firmware/src/main.c",
        "firmware/src/watchdog_blackbox.c",
        "firmware/src/silicon_id_bist.c",
        "firmware/src/metrology_timing.c",
        "firmware/src/shmoo_characterization.c",
        "firmware/src/full_die_peripherals.c",
        "host_cpp_slt/uno_slt_engine.cpp",
        "linux_kernel/include/uapi/linux/uno_psv.h",
        "linux_kernel/drivers/misc/uno_psv_kmod.c",
        "debug_openocd_gdb/avr_gdb_rsp_bridge.py",
        "validation/silicon_digital_twin.py",
    ]
    hashes: dict[str, str] = {}
    for rel in tracked:
        p = ROOT / rel
        assert p.exists(), f"Missing required source file: {rel}"
        hashes[rel] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    return hashes


def main() -> int:
    report = {
        "status": "PASS",
        "mmio": check_01_mmio_registers(),
        "linker_init0": check_02_linker_and_init0(),
        "crc16": check_03_crc16_and_exhaustive_bitflip(),
        "uart_quantization": check_04_uart_baud_quantization(),
        "linux_kmod": check_05_linux_kernel_driver_safety(),
        "hardware_evidence": check_06_recorded_hardware_evidence(),
        "sha256_16": check_07_source_sha256_prefixes(),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
