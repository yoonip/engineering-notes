"""Pytest regression suite for ATmega328P Post-Silicon Validation Stack."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import verify

ROOT = Path(__file__).resolve().parent.parent


def test_mmio_datasheet_addresses() -> None:
    res = verify.check_01_mmio_registers()
    assert res["mmio_registers_verified"] == 91


def test_linker_non_overlapping_blackbox_and_init0_wdt() -> None:
    res = verify.check_02_linker_and_init0()
    assert res["blackbox_vma"] == "0x800100"
    assert res["data_vma"] == "0x800120"


def test_crc16_and_exhaustive_72_single_bit_faults() -> None:
    res = verify.check_03_crc16_and_exhaustive_bitflip()
    assert res["single_bit_faults_rejected"] == 72


def test_uart_16mhz_baud_error_math() -> None:
    res = verify.check_04_uart_baud_quantization()
    assert abs(res["u2x1_ubrr16_err_pct"]) < 2.2
    assert abs(res["u2x0_ubrr8_err_pct"]) > 3.5


def test_linux_kernel_driver_safety_and_kshim_binary() -> None:
    res = verify.check_05_linux_kernel_driver_safety()
    assert res["uapi_ioctls_verified"] == 9
    kshim_exe = ROOT / "build" / "test_kmod_live_and_fuzz.exe"
    if kshim_exe.exists():
        proc = subprocess.run([str(kshim_exe)], capture_output=True, text=True, check=True)
        assert '"kmod_offline_unit_and_fuzz":"PASS"' in proc.stdout


def test_cpp_slt_offline_selftest() -> None:
    slt_exe = ROOT / "build" / "uno_slt_engine.exe"
    if slt_exe.exists():
        proc = subprocess.run([str(slt_exe), "--selftest"], capture_output=True, text=True, check=True)
        assert '"selftest":"PASS"' in proc.stdout


def test_recorded_hardware_evidence_integrity() -> None:
    res = verify.check_06_recorded_hardware_evidence()
    if res["hardware_evidence_present"]:
        assert res["silicon_sig"] == "0x1E950F"
        assert res["slt_1000tx_yield_pct"] == 100.0


def test_verify_cli_zero_exit() -> None:
    proc = subprocess.run([sys.executable, "-B", str(ROOT / "verify.py")], capture_output=True, text=True, check=True)
    assert '"status": "PASS"' in proc.stdout


def test_full_die_16_blocks_and_digital_twin() -> None:
    import json
    ev = ROOT / "evidence" / "campaign_master_summary.json"
    if ev.exists():
        m = json.loads(ev.read_text(encoding="utf-8"))
        assert m["stage11_dfs_clkpr"]["glitch_sig_matches_golden"] is True
        assert m["stage13_nvm_eeprom_physics"]["floating_gate_physics"]["unidirectional_bit_and_proven"] is True
        assert m["stage14_analog_comparator_crossbar"]["all_6_mux_channels_valid"] is True
        assert m["stage15_spi_twi_bus_engines"]["twi_i2c"]["fsm_all_states_valid"] is True
        assert m["stage16_pwm_etdso_int0_sram"]["int0_all_5_edge_checks_pass"] is True
        assert m["digital_twin_correlation"]["die_coverage"] == "16/16 physical silicon blocks (100.0%)"
