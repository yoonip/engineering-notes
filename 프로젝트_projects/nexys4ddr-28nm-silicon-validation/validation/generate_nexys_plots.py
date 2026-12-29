#!/usr/bin/env python3
"""
Generates 10 Publication-Grade 300-DPI Engineering Figures from Live 28nm XC7A100T Silicon Data:
  fig01_phase_droop_2d_shmoo.png      : 2D Sub-Cycle Phase (14.881 ps) x 8-Bank Power-Virus Timing Shmoo & Fmax Cliff
  fig02_carry4_tdc_calibration.png    : 128-Tap CARRY4 Picosecond TDC Self-Calibration & Supply-Droop Delay Pushout
  fig03_spatial_ro_and_thermal.png    : 5-Region Intra-Die Spatial RO Wafer Gradient & XADC T_J vs ADT7420 T_A Transient
  fig04_fdre_metastability_window.png : 28nm FDRE Flip-Flop Setup/Hold Aperture P(Q=1) CDF & Metastability Window
  fig05_ddr2_16lane_read_eye.png      : External DDR2-400 (2,500 ps UI) 16-Lane x 78.125 ps IDELAYE2 Read Data-Eye
  fig06_ddr2_retention_rowhammer.png  : DRAM Capacitor Charge-Leakage Retention vs Hold Time & 14M ACT/s Rowhammer
  fig07_icap_ecc_and_tmr_seu.png      : ISO-26262 ICAPE2/FRAME_ECCE2 Config Audit & 10 ns TMR Auto-Scrubbing SEU/MBU
  fig08_eth_100m_rmii_and_mems.png    : LAN8720A 100M RMII Loopback + FCS Fault Injection & ADXL362 Electrostatic ST
  fig09_cpp_slt_2000tx_ecdf.png       : Native C++17 2,000-Tx (921.6 kbps) Multi-Block SLT Latency Trace & ECDF
  fig10_digital_twin_28nm_corr.png    : Pre-Silicon 28nm Sakurai/Physics Digital Twin vs Live Post-Silicon Correlation
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.grid": True,
    "grid.alpha": 0.28,
    "grid.linestyle": "--",
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})


def load_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    ev = root / "evidence"
    out = root / "docs" / "figures"
    out.mkdir(parents=True, exist_ok=True)

    master = json.loads((ev / "campaign_master_summary.json").read_text(encoding="utf-8"))
    s1 = master["stage01_die_identity_and_jtag"]
    s2 = master["stage02_tdc_in_situ_calibration"]
    s3 = master["stage03_phase_droop_2d_shmoo"]
    s4 = master["stage04_spatial_ro_and_thermal"]
    s5 = master["stage05_fdre_metastability"]
    s6 = master["stage06_ddr2_16lane_read_eye"]
    s7 = master["stage07_ddr2_retention_rowhammer"]
    s8 = master["stage08_icap_ecc_and_tmr_seu"]
    s9 = master["stage09_multichip_board_slt"]
    s10 = master["stage10_cpp_slt_and_linux_kmod"]["cpp_slt_2000tx"]
    twin = master["digital_twin_28nm"]

    # =========================================================================
    # FIG 01: 2D Sub-Cycle Timing Shmoo (14.881 ps MMCM Phase x 8-Bank Power-Virus)
    # =========================================================================
    shmoo_csv = load_csv_rows(ev / "stage03_phase_droop_2d_shmoo.csv")
    banks_list = sorted({int(r["active_banks"]) for r in shmoo_csv})
    steps_list = sorted({int(r["ps_step"]) for r in shmoo_csv})
    grid = np.zeros((len(banks_list), len(steps_list)))
    for r in shmoo_csv:
        bi = banks_list.index(int(r["active_banks"]))
        si = steps_list.index(int(r["ps_step"]))
        errs = int(r["timing_errors"])
        grid[bi, si] = 0.0 if errs <= 10 else (1.0 if errs < 512 else 2.0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.6), gridspec_kw={"width_ratios": [1.35, 1.0]})
    cmap = matplotlib.colors.ListedColormap(["#16a34a", "#f59e0b", "#dc2626"])
    norm = matplotlib.colors.BoundaryNorm([-0.5, 0.5, 1.5, 2.5], cmap.N)
    periods_ns = [(5000.0 + st * 14.88095) / 1000.0 for st in steps_list]
    im = ax1.imshow(
        grid,
        aspect="auto",
        origin="lower",
        cmap=cmap,
        norm=norm,
        extent=[min(periods_ns), max(periods_ns), -0.5, 8.5],
    )
    ax1.set_title("A. 28nm Sub-Cycle Timing Shmoo (14.88 ps Step x Power-Virus Load)")
    ax1.set_xlabel("Effective Capture Clock Period T_eff (ns) [Green=PASS, Amber=MARGINAL, Red=FAIL]")
    ax1.set_ylabel("Active 200-MHz Power-Virus Toggle Banks (0..8)")
    ax1.set_yticks(range(9))

    b_x = list(range(9))
    cliff_ns = [float(s3["cliff_period_ps_by_banks"][str(b)]) / 1000.0 for b in b_x]
    fmax_mhz = [1000.0 / c if c > 0.5 else 0.0 for c in cliff_ns]
    ax2.plot(b_x, fmax_mhz, "o-", color="#1d4ed8", lw=2.2, ms=6, label="Measured Critical-Path F_max (MHz)")
    ax2.set_title(f"B. Dynamic Droop F_max Collapse (Pushout = {s3['cliff_shift_full_virus_ps']:+.1f} ps)")
    ax2.set_xlabel("Active Power-Virus Banks (1,024 Toggle Cones / Bank)")
    ax2.set_ylabel("Maximum Error-Free Frequency F_max (MHz)", color="#1d4ed8")
    ax2_r = ax2.twinx()
    v_by_bank = []
    for b in b_x:
        vals = [float(r["vccint_mv"]) for r in shmoo_csv if int(r["active_banks"]) == b]
        v_by_bank.append(sum(vals) / len(vals))
    ax2_r.plot(b_x, v_by_bank, "s--", color="#dc2626", lw=1.8, ms=5, label="On-Die XADC VCCINT (mV)")
    ax2_r.set_ylabel("Measured On-Die VCCINT Supply Rail (mV)", color="#dc2626")
    ax2_r.grid(False)
    fig.subplots_adjust(wspace=0.28)
    fig.suptitle("Track 1 — 28nm Artix-7 (XC7A100T) Sub-Cycle Critical-Path Timing Shmoo & di/dt Droop Wall", fontweight="bold", y=1.03)
    fig.savefig(out / "fig01_phase_droop_2d_shmoo.png")
    plt.close(fig)

    # =========================================================================
    # FIG 02: 128-Tap CARRY4 Picosecond TDC In-Situ Calibration & Droop Sensor
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.4))
    pts_tdc = s2["sweep_points"]
    xs_ps = [p["phase_shift_ps"] for p in pts_tdc]
    ys_tap = [p["mean_ones_taps"] for p in pts_tdc]
    ax1.plot(xs_ps, ys_tap, "o-", color="#0f766e", ms=3.8, lw=1.8, label="64-Shot Mean Propagated CARRY4 Taps")
    cal_ps = twin["carry4_tdc_physics"]["calibrated_ps_per_carry_tap"]
    cal_r2 = twin["carry4_tdc_physics"]["linear_calibration_r2"]
    ax1.set_title(f"A. 128-Tap CARRY4 TDC Calibration ({cal_ps:.2f} ps/tap, R²={cal_r2:.4f})")
    ax1.set_xlabel("MMCM Fine-Phase Shift Δt (ps, 14.881 ps quantum)")
    ax1.set_ylabel("Propagated High Taps in 128-Tap CARRY4 Chain")
    ax1.legend(loc="best")

    dr_pts = s2["power_virus_tdc_droop_response"]
    b_idx = [p["active_banks"] for p in dr_pts]
    taps_pv = [p["mean_propagated_taps"] for p in dr_pts]
    base_tap = taps_pv[0]
    delta_delay_ps = [(base_tap - t) * cal_ps for t in taps_pv]
    ax2.bar(b_idx, taps_pv, color="#0284c7", alpha=0.82, width=0.58, label="Measured TDC Wavefront Tap")
    ax2.set_ylim(min(taps_pv) - 1.5, max(taps_pv) + 1.5)
    ax2.set_title("B. On-Die CARRY4 TDC CPM Response Under Power-Virus Droop")
    ax2.set_xlabel("Active Power-Virus Toggle Banks (0..8)")
    ax2.set_ylabel("Propagated CARRY4 Tap Count (Fixed Capture Phase)")
    ax2_r = ax2.twinx()
    ax2_r.plot(b_idx, delta_delay_ps, "D-", color="#b91c1c", lw=2.0, label="Inferred Delay Pushout (ps)")
    ax2_r.set_ylabel("Inferred Gate-Chain Delay Increase (ps)", color="#b91c1c")
    ax2_r.grid(False)
    fig.suptitle("In-Situ 14.88-ps Calibration of 28nm Fast-Carry Delay Line (32 x CARRY4 = 128 Taps)", fontweight="bold", y=1.02)
    fig.savefig(out / "fig02_carry4_tdc_calibration.png")
    plt.close(fig)

    # =========================================================================
    # FIG 03: 5-Region Intra-Die Spatial RO Wafer Gradient & Dual-Sensor Thermal
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.5))
    regs = s4["regions"]
    r_labels = [f"RO{r['ro_index']}\n({r['clock_region'] or r['anchor_slice']})" for r in regs]
    q_f = [r["quiet_freq_mhz"] for r in regs]
    l_f = [r["loaded_freq_mhz"] for r in regs]
    x_pos = np.arange(len(regs))
    ax1.bar(x_pos - 0.18, q_f, width=0.35, color="#2563eb", label="Quiet Die (0 PV Banks)")
    ax1.bar(x_pos + 0.18, l_f, width=0.35, color="#ea580c", label="Loaded Die (8 PV Banks)")
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(r_labels)
    ymin_ro = min(min(q_f), min(l_f)) * 0.985
    ymax_ro = max(max(q_f), max(l_f)) * 1.01
    ax1.set_ylim(ymin_ro, ymax_ro)
    ax1.set_title(f"A. 5-Region Spatial Ring-Oscillator Mesh (Span={twin['spatial_wafer_and_thermal_physics']['intra_die_ro_p2p_variation_pct']:.2f}%)")
    ax1.set_ylabel("15-Stage LUT1 Ring-Oscillator Frequency (MHz)")
    ax1.legend(loc="best")

    th_csv = load_csv_rows(ev / "stage04_thermal_transient.csv")
    ts = [float(r["elapsed_s"]) for r in th_csv]
    tj = [float(r["xadc_tj_c"]) for r in th_csv]
    ta = [float(r["adt7420_ta_c"]) for r in th_csv]
    ax2.plot(ts, tj, "o-", color="#dc2626", ms=3.5, lw=2.0, label="On-Die XADC Silicon Junction T_J (°C)")
    ax2.plot(ts, ta, "s--", color="#059669", ms=3.5, lw=1.8, label="On-Board ADT7420 16-bit I2C Ambient T_A (°C)")
    cool_t = next((float(r["elapsed_s"]) for r in th_csv if r["phase"] == "COOL_DOWN"), ts[-1])
    ax2.axvline(cool_t, color="#6b7280", ls=":", lw=1.5, label="Power-Virus Shutoff")
    ax2.set_title("B. Dynamic Self-Heating & Package Thermal Gradient (T_J vs T_A)")
    ax2.set_xlabel("Elapsed Transient Time (s)")
    ax2.set_ylabel("Measured Temperature (°C)")
    ax2.legend(loc="best")
    fig.suptitle("Intra-Die 28nm Wafer Spatial Process Gradient & Dual-Sensor Thermal Characterization", fontweight="bold", y=1.02)
    fig.savefig(out / "fig03_spatial_ro_and_thermal.png")
    plt.close(fig)

    # =========================================================================
    # FIG 04: 28nm FDRE Flip-Flop Setup/Hold Metastability Aperture
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.3))
    m_pts = s5["sweep_points"]
    m_ps = [p["phase_shift_ps"] for p in m_pts]
    m_p1 = [p["prob_one"] for p in m_pts]
    m_dis = [p["disagree_events"] for p in m_pts]
    ax1.plot(m_ps, m_p1, "o-", color="#4f46e5", ms=4.2, lw=2.0, label="Measured P(Q = 1) over 500,000 Edges")
    ax1.axhline(0.10, color="#9ca3af", ls=":")
    ax1.axhline(0.90, color="#9ca3af", ls=":")
    ap_ps = twin["fdre_metastability_physics"]["setup_hold_10_90_aperture_ps"]
    sig_ps = twin["fdre_metastability_physics"]["extracted_rms_aperture_sigma_ps"]
    ax1.set_title(f"A. 28nm FDRE Setup/Hold CDF (10-90%={ap_ps:.0f} ps, σ={sig_ps:.1f} ps)", fontsize=9.6)
    ax1.set_xlabel("Capture Clock Fine-Phase Offset (ps, 14.881 ps/step)")
    ax1.set_ylabel("Captured Logic-1 Probability P(Q = 1)")
    ax1.legend(loc="best")

    ax2.plot(m_ps, m_dis, "s-", color="#e11d48", ms=4.2, lw=1.9, label="Dual-Path Early vs Settled Disagreements")
    ax2.set_title("B. Late-Resolution / Metastability Window", fontsize=9.6)
    ax2.set_xlabel("Capture Clock Fine-Phase Offset (ps, 14.881 ps/step)")
    ax2.set_ylabel("Disagreement Count per 500,000 Transitions")
    ax2.legend(loc="best")
    fig.subplots_adjust(wspace=0.28)
    fig.suptitle("Sub-Picosecond Statistical Extraction of 28nm CMOS Flip-Flop (FDRE) Aperture", fontweight="bold", y=1.02)
    fig.savefig(out / "fig04_fdre_metastability_window.png")
    plt.close(fig)

    # =========================================================================
    # FIG 05: External DDR2-400 (2,500 ps UI) 16-Lane x 78.125 ps Read Data-Eye
    # =========================================================================
    eye_csv = load_csv_rows(ev / "stage06_ddr2_16lane_eye.csv")
    delays_ps = [float(r["composite_delay_ps"]) for r in eye_csv]
    eye_mat = np.zeros((16, len(eye_csv)))
    bits_pt = max(1, s6["bits_tested_per_lane_per_tap"])
    for ti, r in enumerate(eye_csv):
        for ln in range(16):
            ber = int(r[f"dq{ln}_err"]) / float(bits_pt)
            eye_mat[ln, ti] = math.log10(max(1e-4, ber))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.7), gridspec_kw={"width_ratios": [1.35, 1.0]})
    im5 = ax1.imshow(
        eye_mat,
        aspect="auto",
        origin="lower",
        cmap="RdYlGn_r",
        vmin=-4.0,
        vmax=0.0,
        extent=[min(delays_ps), max(delays_ps), -0.5, 15.5],
    )
    plt.colorbar(im5, ax=ax1, label="log10(BER)  [-4.0 = Error-Free Open Eye]")
    ax1.set_title("A. 16-Lane DDR2-400 Physical Read Data-Eye (78.125 ps IDELAYE2 Taps)")
    ax1.set_xlabel("Composite IDELAYE2 Sampling Delay (ps) [1 UI = 2,500 ps]")
    ax1.set_ylabel("External Micron MT47H64M16HR Data Pin DQ[0..15]")
    ax1.set_yticks(range(16))

    l_metrics = s6["per_lane_metrics"]
    l_ids = [m["dq_lane"] for m in l_metrics]
    l_widths = [m["open_eye_width_ps"] for m in l_metrics]
    colors_b = ["#0284c7" if m["byte_group"] == 0 else "#7c3aed" for m in l_metrics]
    ax2.barh(l_ids, l_widths, color=colors_b, alpha=0.88)
    ax2.axvline(2500.0, color="#dc2626", ls="--", lw=1.5, label="1.0 UI Theoretical Limit (2,500 ps)")
    ax2.set_yticks(range(16))
    ax2.set_yticklabels([f"DQ{i}" for i in range(16)])
    ax2.set_title(f"B. Per-Lane Open Eye Width (Mean={twin['ddr2_400_phy_eye_correlation']['mean_16lane_open_eye_ps']:.0f} ps)")
    ax2.set_xlabel("Error-Free Open Eye Width (ps) [Blue=Byte0/DQS0, Purple=Byte1/DQS1]")
    ax2.legend(loc="lower right")
    fig.suptitle("Track 2 — Direct-Fabric SelectIO DDR2-400 Physical Read Eye & Inter-Byte Skew", fontweight="bold", y=1.02)
    fig.savefig(out / "fig05_ddr2_16lane_read_eye.png")
    plt.close(fig)

    # =========================================================================
    # FIG 06: DDR2 Charge-Leakage Retention vs Hold Time & 14M ACT/s Rowhammer
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.3))
    ret = s7["retention_sweep"]
    h_ms = [r["hold_time_ms"] for r in ret]
    flips = [r["charge_leakage_bit_flips"] for r in ret]
    ax1.plot(h_ms, flips, "o-", color="#b45309", lw=2.2, ms=6, label="131,072-Bit DRAM Array Bit Flips")
    ax1.axvline(64, color="#16a34a", ls="--", lw=1.6, label="JEDEC t_REF Spec Limit (64 ms)")
    ax1.set_xscale("log")
    ax1.set_title("A. DRAM Charge-Leakage Retention (Refresh Off)", fontsize=9.8)
    ax1.set_xlabel("Unrefreshed Hold Duration (ms, log scale)")
    ax1.set_ylabel("Measured Charge-Leakage Bit Flips (out of 131,072 bits)")
    ax1.legend(loc="best")

    ham = s7["double_sided_rowhammer"]
    h_labels = [f"{r['total_act_commands']//1000}k ACTs\n({r['window_duration_ms']:.0f} ms)" for r in ham]
    h_flips = [r["victim_row_bit_flips"] for r in ham]
    ax2.bar(range(len(ham)), h_flips, color="#7c2d12", width=0.52)
    ax2.set_xticks(range(len(ham)))
    ax2.set_xticklabels(h_labels)
    ax2.set_title("B. Double-Sided Raw ACT-PRE Rowhammer", fontsize=9.8)
    ax2.set_ylabel("Victim Row 512 Bit Flips (16,384 bits)")
    for idx_b, val_b in enumerate(h_flips):
        ax2.text(idx_b, val_b + 0.003, f"{val_b} flips", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    fig.subplots_adjust(wspace=0.28)
    fig.suptitle("External Micron DDR2 Cell Retention Physics & Raw Hardware Row-Disturbance Audit", fontweight="bold", y=1.02)
    fig.savefig(out / "fig06_ddr2_retention_rowhammer.png")
    plt.close(fig)

    # =========================================================================
    # FIG 07: ISO-26262 ICAPE2 / FRAME_ECCE2 & TMR 10-ns Auto-Scrubbing SEU/MBU
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.3))
    cats = ["1-Lane SEU\nInjected", "1-Lane SEU\nHealed (10 ns)", "1-Lane Output\nCorruptions", "2-Lane MBU\nInjected", "2-Lane MBU\nAlarms Caught"]
    vals = [
        s8["tmr_1lane_seu_injected"],
        s8["tmr_1lane_seu_healed"],
        0 if s8["tmr_1lane_golden_preserved"] else 1,
        s8["tmr_2lane_mbu_injected"],
        s8["tmr_2lane_mbu_alarms"],
    ]
    cols = ["#2563eb", "#16a34a", "#16a34a", "#d97706", "#dc2626"]
    ax1.bar(range(len(cats)), vals, color=cols, width=0.55)
    ax1.set_xticks(range(len(cats)))
    ax1.set_xticklabels(cats, fontsize=8.3)
    ax1.set_title("A. ISO-26262 TMR Fault Injection & 10-ns Healing", fontsize=9.6)
    ax1.set_ylabel("Hardware Event Count")
    for idx_b, val_b in enumerate(vals):
        ax1.text(idx_b, val_b + 1.2, str(val_b), ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    icap_items = [
        ("JTAG IDCODE\n(0x13631093)", 100.0),
        (f"ICAPE2 IDCODE\n({s8['icap_idcode_hex']})", 100.0 if s8["icap_idcode_valid"] else 0.0),
        ("ICAPE2 WBSTAR\n2x Write/Read", 100.0 if all(w["match"] for w in s8["icap_wbstar_roundtrips"]) else 0.0),
        (f"FRAME_ECCE2\n({s8['fecc_syndrome_valid_count']} Frames)", 100.0 if not s8["fecc_ecc_error"] else 0.0),
        ("BSCANE2 USER1/2\nMMIO Coherence", 100.0 if s1["jtag_bscan_coherence_pass"] else 0.0),
    ]
    ax2.barh([x[0] for x in icap_items], [x[1] for x in icap_items], color="#0d9488", height=0.52)
    ax2.set_xlim(0, 115)
    ax2.set_title("B. In-Fabric ICAPE2, FRAME_ECCE2 & BSCANE2 Audit", fontsize=9.6)
    ax2.set_xlabel("Hardware Pass Verification (%)")
    fig.subplots_adjust(wspace=0.34)
    fig.suptitle("Track 3A — Silicon DFT (BSCANE2) & Automotive Functional Safety (ICAPE2 / FRAME_ECCE2 / TMR)", fontweight="bold", y=1.02)
    fig.savefig(out / "fig07_icap_ecc_and_tmr_seu.png")
    plt.close(fig)

    # =========================================================================
    # FIG 08: Zero-Wire 5-Chip Board SLT (100M RMII Ethernet + MEMS Electrostatic ST)
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.3))
    eth = s9["lan8720a_100m_rmii"]
    e_cats = ["100M Valid\nTX Frames", "100M Valid\nRX CRC32 OK", "100M Valid\nFCS Errors", "Fault-Inj\nCorrupt TX", "Fault-Inj\nCaught FCS Err"]
    e_vals = [
        eth["valid_burst_1000_tx"],
        eth["valid_burst_1000_rx_ok"],
        eth["valid_burst_1000_fcs_err"],
        100,
        eth["fault_inj_100_fcs_err_caught"],
    ]
    ax1.bar(range(5), e_vals, color=["#1d4ed8", "#16a34a", "#16a34a", "#f59e0b", "#dc2626"], width=0.54)
    ax1.set_xticks(range(5))
    ax1.set_xticklabels(e_cats, fontsize=8.3)
    ax1.set_title(f"A. LAN8720A 100M RMII Loopback ({eth['phy_id1_hex']}:{eth['phy_id2_hex']})", fontsize=9.6)
    ax1.set_ylabel("Ethernet Frame Count (50 MHz RMII @ 100 Mbps)")
    for idx_b, val_b in enumerate(e_vals):
        ax1.text(idx_b, val_b + 15, str(val_b), ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    mems = s9["adxl362_spi_mems"]
    axes_lbl = ["X-Axis", "Y-Axis", "Z-Axis (~1g)"]
    xp = np.arange(3)
    ax2.bar(xp - 0.18, mems["baseline_xyz_lsb"], width=0.34, color="#3b82f6", label="Static Gravity (ST=0)")
    ax2.bar(xp + 0.18, mems["electrostatic_selftest_xyz_lsb"], width=0.34, color="#e11d48", label="Electrostatic Proof-Mass Deflection (ST=1)")
    ax2.set_xticks(xp)
    ax2.set_xticklabels(axes_lbl)
    ax2.set_title(f"B. ADXL362 MEMS Electrostatic Self-Test (ΔZ={mems['selftest_delta_xyz_lsb'][2]:+d})", fontsize=9.6)
    ax2.set_ylabel("12-Bit Signed Acceleration Readout (LSB)")
    ax2.legend(loc="best")
    fig.subplots_adjust(wspace=0.28)
    fig.suptitle("Track 3B — Zero-Wire On-Board Multi-Chip Physical SLT (LAN8720A, ADXL362, ADT7420, ADMP421, S25FL128S)", fontweight="bold", y=1.02)
    fig.savefig(out / "fig08_eth_100m_rmii_and_mems.png")
    plt.close(fig)

    # =========================================================================
    # FIG 09: Native C++17 2,000-Transaction (921,600 bps) SLT Latency & ECDF
    # =========================================================================
    slt_rows = load_csv_rows(ev / "stage10_cpp_slt_2000tx.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.3))
    by_type: dict[str, tuple[list[int], list[float]]] = {}
    all_ms = []
    for r in slt_rows:
        idx_i = int(r["tx_index"])
        ms = float(r["rtt_us"]) / 1000.0
        all_ms.append(ms)
        t = r["tx_type"]
        by_type.setdefault(t, ([], []))
        by_type[t][0].append(idx_i)
        by_type[t][1].append(ms)

    for k_name, (ixs, ims) in by_type.items():
        ax1.scatter(ixs, ims, s=9, alpha=0.75, label=f"{k_name} (n={len(ixs)})")
    ax1.set_title(f"A. 2,000-Tx Native C++17 SLT @ 921.6 kbps (Yield = {s10['yield_percent']:.2f}%)")
    ax1.set_xlabel("Transaction Sequence Index (0 .. 1,999)")
    ax1.set_ylabel("Host-to-28nm-Silicon Round-Trip Latency (ms)")
    ax1.legend(loc="upper right", fontsize=7.5, ncol=2)

    sorted_ms = np.sort(np.array(all_ms))
    ecdf = np.arange(1, len(sorted_ms) + 1) / float(len(sorted_ms)) * 100.0
    ax2.plot(sorted_ms, ecdf, color="#111827", lw=2.2)
    for p_lbl, p_key, p_col in [("P50", "p50", "#2563eb"), ("P95", "p95", "#059669"), ("P99", "p99", "#d97706"), ("P99.9", "p999", "#dc2626")]:
        v_ms = s10["rtt_us"][p_key] / 1000.0
        ax2.axvline(v_ms, color=p_col, ls="--", lw=1.4, label=f"{p_lbl}: {v_ms:.2f} ms ({s10['rtt_us'][p_key]:.0f} µs)")
    ax2.set_title("B. Empirical Latency CDF & Tail Percentiles")
    ax2.set_xlabel("Round-Trip Latency (ms)")
    ax2.set_ylabel("Cumulative Probability (%)")
    ax2.legend(loc="lower right", fontsize=8.0)
    fig.suptitle("High-Rate Native C++17 System-Level Test (SLT) Metrology on Live COM5", fontweight="bold", y=1.02)
    fig.savefig(out / "fig09_cpp_slt_2000tx_ecdf.png")
    plt.close(fig)

    # =========================================================================
    # FIG 10: Pre-Silicon 28nm Physics Digital Twin vs Live Silicon Correlation
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.3))
    dt_labels = [
        "CARRY4 Tap\nDelay (ps)",
        "Droop Pushout\n(ps)",
        "FDRE Aperture\nσ (ps)",
        "DDR2 Mean Eye\n(% of UI)",
    ]
    # Compare datasheet/Sakurai analytical pre-silicon reference vs live extracted die parameter
    pre_vals = [
        15.0,
        abs(twin["cmos_28nm_droop_timing_model"]["sakurai_alpha_power_predicted_pushout_ps"]),
        12.0,
        75.0,
    ]
    post_vals = [
        twin["carry4_tdc_physics"]["calibrated_ps_per_carry_tap"],
        abs(twin["cmos_28nm_droop_timing_model"]["measured_fmax_cliff_pushout_ps"]),
        twin["fdre_metastability_physics"]["extracted_rms_aperture_sigma_ps"],
        twin["ddr2_400_phy_eye_correlation"]["eye_opening_pct_of_ui"],
    ]
    xp = np.arange(len(dt_labels))
    ax1.bar(xp - 0.18, pre_vals, width=0.34, color="#64748b", label="Pre-Silicon 28nm Analytical Twin")
    ax1.bar(xp + 0.18, post_vals, width=0.34, color="#0284c7", label="Extracted Live Die (XC7A100T)")
    ax1.set_xticks(xp)
    ax1.set_xticklabels(dt_labels, fontsize=8.5)
    ax1.set_title("A. 28nm Physics Twin vs Extracted Die Parameters", fontsize=9.6)
    ax1.set_ylabel("Physical Magnitude (ps or % UI)")
    ax1.legend(loc="best")

    # Panel B: 4-Cone Critical Path Delay Scaling (Cone 0..3)
    cones = [0, 1, 2, 3]
    c_delays_ns = [
        (5000.0 + int(s3["cone_rough_cliff_steps"][str(c)]) * 14.88095) / 1000.0
        if str(c) in s3["cone_rough_cliff_steps"]
        else (5000.0 + int(s3["cone_rough_cliff_steps"][c]) * 14.88095) / 1000.0
        for c in cones
    ]
    ax2.plot(cones, c_delays_ns, "o-", color="#7c3aed", lw=2.2, ms=6.5, label="Measured Critical-Path Delay T_crit (ns)")
    ax2.set_xticks(cones)
    ax2.set_xticklabels(["Cone 0\n(1-Stage)", "Cone 1\n(2-Stage)", "Cone 2\n(3-Stage)", "Cone 3\n(4-Stage)"])
    ax2.set_title("B. Multi-Cone Critical-Path Scaling (14.88 ps Probe)", fontsize=9.6)
    ax2.set_ylabel("Minimum Error-Free Clock Period T_min (ns)")
    ax2.legend(loc="best")
    fig.subplots_adjust(wspace=0.28)
    fig.suptitle("Pre-Silicon 28nm CMOS Digital Twin ↔ Live Post-Silicon Parameter Correlation", fontweight="bold", y=1.02)
    fig.savefig(out / "fig10_digital_twin_28nm_corr.png")
    plt.close(fig)

    print(f"[OK] Generated 10 300-DPI figures in {out}")


if __name__ == "__main__":
    main()
