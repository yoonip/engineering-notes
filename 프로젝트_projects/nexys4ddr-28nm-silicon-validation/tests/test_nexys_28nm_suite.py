from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import verify as vmod


def test_factory_xdc_and_12_silicon_primitives() -> None:
    res = vmod.verify_all(ROOT)
    assert res["status"] == "PASS"
    assert res["primitives_verified"] == 12
    assert res["factory_pins_verified"] == 16


def test_picosecond_clock_and_idelaye2_quanta() -> None:
    res = vmod.verify_all(ROOT)
    assert abs(res["mmcm_fine_ps_quantum_ps"] - 14.88095) < 1e-4
    assert res["idelaye2_tap_quantum_ps"] == 78.125


def test_crc16_and_ethernet_fcs_residue() -> None:
    res = vmod.verify_all(ROOT)
    assert res["crc16_single_bit_faults_rejected"] == 56
    assert res["ieee8023_fcs_magic_residue"] == "0xDEBB20E3"


def test_linux_kernel_uapi_and_kshim_fuzz() -> None:
    res = vmod.verify_all(ROOT)
    assert res["linux_uapi_ioctls_verified"] == 10
    kshim_exe = ROOT / "build" / "test_nexys_kmod.exe"
    if kshim_exe.exists():
        proc = subprocess.run([str(kshim_exe)], check=True, capture_output=True, text=True)
        payload = json.loads(proc.stdout.strip().splitlines()[0])
        assert payload["kmod_offline_fuzz_tests"] == "PASS"
        assert payload["tests_passed"] == 8


def test_cpp_slt_offline_selftest() -> None:
    slt_exe = ROOT / "build" / "nexys_slt_engine.exe"
    if slt_exe.exists():
        proc = subprocess.run([str(slt_exe), "--selftest"], check=True, capture_output=True, text=True)
        payload = json.loads(proc.stdout.strip())
        assert payload["cpp_slt_selftest"] == "PASS"
        assert payload["crc16_std"] == "0x29B1"


def test_recorded_28nm_silicon_campaign_evidence() -> None:
    master_path = ROOT / "evidence" / "campaign_master_summary.json"
    assert master_path.exists(), "Live 28nm hardware campaign evidence must exist"
    m = json.loads(master_path.read_text(encoding="utf-8"))
    assert m["stage01_die_identity_and_jtag"]["jtag_bscan_coherence_pass"] is True
    assert m["stage02_tdc_in_situ_calibration"]["sweep_points"]
    assert m["stage03_phase_droop_2d_shmoo"]["grid_points_tested"] >= 100
    assert len(m["stage04_spatial_ro_and_thermal"]["regions"]) == 5
    assert len(m["stage06_ddr2_16lane_read_eye"]["per_lane_metrics"]) == 16
    assert m["stage08_icap_ecc_and_tmr_seu"]["icap_idcode_valid"] is True
    assert m["stage08_icap_ecc_and_tmr_seu"]["tmr_1lane_golden_preserved"] is True
    assert m["stage09_multichip_board_slt"]["s25fl128s_qspi_startupe2"]["sfdp_ascii_valid"] is True
    assert m["stage10_cpp_slt_and_linux_kmod"]["cpp_slt_2000tx"]["yield_percent"] == 100.0


def test_verify_cli_entrypoint() -> None:
    proc = subprocess.run([sys.executable, "-B", str(ROOT / "verify.py")], check=True, capture_output=True, text=True)
    out = json.loads(proc.stdout)
    assert out["status"] == "PASS"
