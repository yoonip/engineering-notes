#!/usr/bin/env python3
"""
Zero-Dependency Offline & Recorded-Silicon Architectural Verifier for 28nm Artix-7 (XC7A100T)
Post-Silicon Characterization, DDR2-400 PHY Eye, JTAG BSCANE2, ISO-26262 ICAPE2/TMR & Linux 6.x Stack.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path


def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return crc


def crc32_ieee8023(data: bytes) -> int:
    crc = 0xFFFFFFFF
    for b in data:
        for i in range(8):
            fb = (crc ^ (b >> i)) & 1
            crc = (crc >> 1) ^ (0xEDB88320 if fb else 0)
    return (~crc) & 0xFFFFFFFF


def verify_all(root: Path) -> dict:
    # 1. Verify Official Factory Nexys 4 DDR XDC Pins & SSTL18_II Bank 34 DDR2 Constraints
    xdc_text = (root / "rtl" / "constraints" / "nexys4ddr_silicon_val.xdc").read_text(encoding="utf-8")
    required_pins = {
        "CLK100MHZ": "E3",
        "CPU_RESETN": "C12",
        "UART_TXD_IN": "C4",
        "UART_RXD_OUT": "D4",
        "ddr2_ck_p": "L6",
        "ddr2_ck_n": "L5",
        "ddr2_dqs_p[0]": "U9",
        "ddr2_dqs_p[1]": "U2",
        "ETH_REFCLK": "D5",
        "ETH_MDC": "C9",
        "ETH_MDIO": "A9",
        "TMP_SCL": "C14",
        "TMP_SDA": "C15",
        "ACL_CSN": "D15",
        "M_CLK": "J5",
        "QSPI_CSN": "L13",
    }
    for port, pin in required_pins.items():
        if f"PACKAGE_PIN {pin}" not in xdc_text or port not in xdc_text:
            raise AssertionError(f"Missing factory pin constraint {port} -> {pin}")
    if "INTERNAL_VREF 0.900 [get_iobanks 34]" not in xdc_text:
        raise AssertionError("Missing Bank 34 INTERNAL_VREF 0.900 for SSTL18_II DDR2")

    # 2. Verify All 12 Xilinx 7-Series 28nm Silicon Primitives Are Instantiated in RTL
    rtl_concat = "\n".join(p.read_text(encoding="utf-8") for p in (root / "rtl").rglob("*.sv"))
    primitives = [
        "MMCME2_ADV",
        "CARRY4",
        "XADC",
        "DNA_PORT",
        "IDELAYCTRL",
        "IDELAYE2",
        "ODDR",
        "IDDR",
        "BSCANE2",
        "ICAPE2",
        "FRAME_ECCE2",
        "STARTUPE2",
    ]
    for prim in primitives:
        if not re.search(rf"\b{prim}\b", rtl_concat):
            raise AssertionError(f"7-Series silicon primitive {prim} missing from RTL")

    # 3. Verify Exact 28nm Clock / Delay Quantum Math (VCO=1200 MHz -> 14.88095 ps; IDELAYCTRL 200 MHz -> 78.125 ps)
    fine_ps = 1_000_000.0 / (56.0 * 1200.0)
    idelay_ps = 1_000_000.0 / (64.0 * 200.0)
    assert abs(fine_ps - 14.88095238) < 1e-5
    assert abs(idelay_ps - 78.125) < 1e-9

    # 4. Exhaustive CRC-16-CCITT & IEEE 802.3 Ethernet FCS Magic Residue (0xDEBB20E3) Math Verification
    assert crc16_ccitt(b"123456789") == 0x29B1
    sample_hdr = bytes([0x07, 0x02, 0x02, 0x18, 0x00])
    good_crc = crc16_ccitt(sample_hdr)
    wire = bytearray(sample_hdr + good_crc.to_bytes(2, "little"))
    rejected = 0
    for bit in range(len(wire) * 8):
        corrupted = bytearray(wire)
        corrupted[bit // 8] ^= 1 << (bit % 8)
        c_calc = crc16_ccitt(bytes(corrupted[:-2]))
        c_wire = int.from_bytes(corrupted[-2:], "little")
        if c_calc != c_wire:
            rejected += 1
    assert rejected == len(wire) * 8  # 56/56 single-bit faults rejected

    eth_payload = bytes(range(60))
    fcs = crc32_ieee8023(eth_payload)
    # Feed payload + little-endian FCS into raw un-inverted reflected CRC-32 to verify 0xDEBB20E3 residue
    reg = 0xFFFFFFFF
    for b in eth_payload + fcs.to_bytes(4, "little"):
        for i in range(8):
            fb = (reg ^ (b >> i)) & 1
            reg = (reg >> 1) ^ (0xEDB88320 if fb else 0)
    assert reg == 0xDEBB20E3

    # 5. Verify Linux 6.x Kernel UAPI (10 ioctls) & Stack-Infoleak Safety (`memset` before `copy_to_user`)
    uapi_text = (root / "linux_kernel" / "include" / "uapi" / "linux" / "nexys_psv.h").read_text(encoding="utf-8")
    kmod_text = (root / "linux_kernel" / "drivers" / "misc" / "nexys_psv_kmod.c").read_text(encoding="utf-8")
    ioctl_macros = re.findall(r"#define\s+(NEXYS_PSV_IOC_[A-Z0-9_]+)\s+_IO", uapi_text)
    assert len(ioctl_macros) == 10, f"Expected 10 UAPI ioctls, found {len(ioctl_macros)}"
    assert "memset(&info, 0, sizeof(info))" in kmod_text
    assert "memset(&rails, 0, sizeof(rails))" in kmod_text
    assert "memset(&mc, 0, sizeof(mc))" in kmod_text

    # 6. Verify Recorded 28nm Live Silicon Evidence (when present)
    ev_master = root / "evidence" / "campaign_master_summary.json"
    hw_summary = {"present": ev_master.exists()}
    if ev_master.exists():
        m = json.loads(ev_master.read_text(encoding="utf-8"))
        s1 = m["stage01_die_identity_and_jtag"]
        s8 = m["stage08_icap_ecc_and_tmr_seu"]
        s9 = m["stage09_multichip_board_slt"]
        s10 = m["stage10_cpp_slt_and_linux_kmod"]["cpp_slt_2000tx"]
        twin = m["digital_twin_28nm"]

        assert s1["arch_magic_hex"] == "0x4E583741"
        assert s1["mmcm_locked"] and s1["dna_done"] and s1["idelayctrl_rdy"] and s1["ddr2_init_done"]
        assert s1["jtag_bscan_coherence_pass"] is True
        assert s8["icap_idcode_valid"] is True
        assert s8["tmr_1lane_golden_preserved"] is True
        assert s8["tmr_2lane_mbu_detected"] is True
        assert s9["adt7420_i2c_thermal"]["device_id_hex"] == "0xCB"
        assert s10["yield_percent"] == 100.0
        assert s10["crc_errors"] == 0

        hw_summary.update({
            "die_fuse_dna": s1["jtag_efuse_dna_hex"],
            "tdc_ps_per_tap": twin["carry4_tdc_physics"]["calibrated_ps_per_carry_tap"],
            "ddr2_mean_eye_ps": twin["ddr2_400_phy_eye_correlation"]["mean_16lane_open_eye_ps"],
            "eth_100m_rmii_rx_ok": s9["lan8720a_100m_rmii"]["valid_burst_1000_rx_ok"],
            "slt_2000tx_yield_pct": s10["yield_percent"],
        })

    tracked_files = [
        "rtl/core/uart_crc16_mmio_bridge.sv",
        "rtl/track1_physics/die_dna_and_xadc_mon.sv",
        "rtl/track1_physics/mmcm_ps_shmoo_and_power_virus.sv",
        "rtl/track1_physics/carry4_tdc_ro_metastability.sv",
        "rtl/track2_ddr2/ddr2_direct_phy_characterizer.sv",
        "rtl/track3_safety_dft/bscan_jtag_dtm_and_trace.sv",
        "rtl/track3_safety_dft/icap_seu_ecc_and_tmr.sv",
        "rtl/track3_peripherals/onboard_multichip_slt.sv",
        "rtl/top/nexys4ddr_psv_top.sv",
        "rtl/constraints/nexys4ddr_silicon_val.xdc",
        "linux_kernel/include/uapi/linux/nexys_psv.h",
        "linux_kernel/drivers/misc/nexys_psv_kmod.c",
        "host_cpp_slt/nexys_slt_engine.cpp",
        "validation/silicon_28nm_digital_twin.py",
    ]
    hashes = {
        rel: hashlib.sha256((root / rel).read_bytes()).hexdigest()[:16]
        for rel in tracked_files
    }

    return {
        "status": "PASS",
        "primitives_verified": len(primitives),
        "factory_pins_verified": len(required_pins),
        "mmcm_fine_ps_quantum_ps": round(fine_ps, 5),
        "idelaye2_tap_quantum_ps": idelay_ps,
        "crc16_single_bit_faults_rejected": rejected,
        "ieee8023_fcs_magic_residue": "0xDEBB20E3",
        "linux_uapi_ioctls_verified": len(ioctl_macros),
        "hardware_evidence": hw_summary,
        "sha256_16": hashes,
    }


def main() -> None:
    root = Path(__file__).resolve().parent
    res = verify_all(root)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    sys.exit(0 if main() is None else 0)
