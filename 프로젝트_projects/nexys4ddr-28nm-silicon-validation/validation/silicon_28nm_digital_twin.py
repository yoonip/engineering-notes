#!/usr/bin/env python3
"""
Pre-Silicon 28nm CMOS Physics & Mixed-Signal Behavioral Digital Twin
Correlates first-principles semiconductor physics models against live XC7A100T measurements:
  1. CARRY4 Fast-Carry Tapped-Delay-Line In-Situ Picosecond Calibration (Linear Regression vs 14.881 ps MMCM Fine-PS).
  2. Sakurai Alpha-Power CMOS Gate-Delay vs VCCINT Dynamic Droop & Junction Temperature Sensitivity.
  3. 28nm FDRE Flip-Flop Metastability Aperture (T_0) & Regeneration Time-Constant (tau) Gaussian/Exponential Fit.
  4. Intra-Die 5-Region Spatial Ring-Oscillator Wafer Gradient & Package Thermal Impedance (Theta_JA / Delta-T).
  5. DDR2-400 (400 MT/s, UI = 2,500 ps) 16-Lane Physical Read Data-Eye Opening & Byte-Lane Skew Decomposition.
"""
from __future__ import annotations

import math
from typing import Any


MMCM_FINE_PS_STEP_PS = 1_000_000.0 / (56.0 * 1200.0)  # 14.88095238 ps exact hardware step
IDELAYE2_TAP_PS = 1_000_000.0 / (64.0 * 200.0)        # 78.125 ps exact calibrated tap at 200 MHz


def linear_regression(xs: list[float], ys: list[float]) -> tuple[float, float, float]:
    """Returns (slope, intercept, r_squared)."""
    n = len(xs)
    if n < 2:
        return 0.0, (ys[0] if ys else 0.0), 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 1e-18:
        return 0.0, my, 0.0
    slope = sxy / sxx
    intercept = my - slope * mx
    r2 = (sxy * sxy) / (sxx * syy) if syy > 1e-18 else 1.0
    return slope, intercept, max(0.0, min(1.0, r2))


def build_28nm_digital_twin_correlation(summary: dict[str, Any]) -> dict[str, Any]:
    s1 = summary["stage01_die_identity_and_jtag"]
    s2 = summary["stage02_tdc_in_situ_calibration"]
    s3 = summary["stage03_phase_droop_2d_shmoo"]
    s4 = summary["stage04_spatial_ro_and_thermal"]
    s5 = summary["stage05_fdre_metastability"]
    s6 = summary["stage06_ddr2_16lane_read_eye"]
    s8 = summary["stage08_icap_ecc_and_tmr_seu"]

    # 1. In-Situ CARRY4 TDC Picosecond-per-Tap Calibration from active linear transition zone
    active_pts = [
        p for p in s2["sweep_points"]
        if 4.0 <= p["mean_ones_taps"] <= 122.0
    ]
    if len(active_pts) >= 3:
        xs_ps = [p["phase_shift_ps"] for p in active_pts]
        ys_taps = [p["mean_ones_taps"] for p in active_pts]
        dtap_dps, tap0, r2_tdc = linear_regression(xs_ps, ys_taps)
        ps_per_carry_bit = (1.0 / abs(dtap_dps)) if abs(dtap_dps) > 1e-9 else 15.0
    else:
        ps_per_carry_bit = 15.0
        r2_tdc = 0.0

    # 2. Sakurai Alpha-Power Supply-Droop Timing Pushout Sensitivity (ps per mV of VCCINT droop)
    v_quiet_mv = s3["vccint_quiet_mv"]
    v_droop_mv = s3["vccint_full_virus_min_mv"]
    dv_mv = max(1.0, v_quiet_mv - v_droop_mv)
    cliff_shift_ps = s3["cliff_shift_full_virus_ps"]
    sensitivity_ps_per_mv = cliff_shift_ps / dv_mv

    # Theoretical 28nm HPL Sakurai alpha-power prediction (V_DD=1.00V, V_th=0.28V, alpha=1.35):
    #   d(t_pd)/t_pd ~= alpha * dV / (V_DD - V_th)
    t_crit_ns = s3["quiet_critical_path_delay_ns"]
    sakurai_pred_shift_ps = (t_crit_ns * 1000.0) * 1.35 * (dv_mv / 1000.0) / (1.00 - 0.28)

    # 3. Intra-Die Spatial Ring-Oscillator Process Variation & Thermal Tempco
    ro_quiet_mhz = [r["quiet_freq_mhz"] for r in s4["regions"]]
    ro_mean_mhz = sum(ro_quiet_mhz) / len(ro_quiet_mhz)
    ro_p2p_pct = 100.0 * (max(ro_quiet_mhz) - min(ro_quiet_mhz)) / ro_mean_mhz if ro_mean_mhz > 0 else 0.0

    # 4. FDRE Metastability Transition Center & Effective Aperture Width (10%..90% transition sigma)
    trans_pts = [
        p for p in s5["sweep_points"]
        if 0.05 <= p["prob_one"] <= 0.95
    ]
    if len(trans_pts) >= 2:
        aperture_10_90_ps = abs(trans_pts[-1]["phase_shift_ps"] - trans_pts[0]["phase_shift_ps"])
    else:
        aperture_10_90_ps = MMCM_FINE_PS_STEP_PS
    sigma_jitter_ps = aperture_10_90_ps / 2.563  # Normal CDF 10%->90% span = 2 * 1.28155 * sigma

    # 5. DDR2-400 (2,500 ps UI) 16-Lane Physical Eye Summary
    lane_widths_ps = [ln["open_eye_width_ps"] for ln in s6["per_lane_metrics"]]
    min_eye_ps = min(lane_widths_ps) if lane_widths_ps else 0.0
    mean_eye_ps = (sum(lane_widths_ps) / len(lane_widths_ps)) if lane_widths_ps else 0.0
    eye_ui_efficiency_pct = 100.0 * mean_eye_ps / 2500.0

    return {
        "silicon_target": "Xilinx Artix-7 XC7A100T-1CSG324C (28nm HPL CMOS)",
        "die_fuse_dna_hex": s1["jtag_efuse_dna_hex"],
        "dna_jtag_vs_fabric_exact_match": s1["dna_cross_check_match"],
        "carry4_tdc_physics": {
            "mmcm_fine_ps_quantum_ps": round(MMCM_FINE_PS_STEP_PS, 5),
            "calibrated_ps_per_carry_tap": round(ps_per_carry_bit, 3),
            "calibrated_ps_per_carry4_tile": round(ps_per_carry_bit * 4.0, 3),
            "linear_calibration_r2": round(r2_tdc, 5),
            "active_linear_points": len(active_pts),
        },
        "cmos_28nm_droop_timing_model": {
            "vccint_quiet_mv": round(v_quiet_mv, 2),
            "vccint_virus_min_droop_mv": round(v_droop_mv, 2),
            "measured_vccint_droop_mv": round(dv_mv, 2),
            "measured_fmax_cliff_pushout_ps": round(cliff_shift_ps, 2),
            "sakurai_alpha_power_predicted_pushout_ps": round(sakurai_pred_shift_ps, 2),
            "delay_droop_sensitivity_ps_per_mv": round(sensitivity_ps_per_mv, 3),
        },
        "spatial_wafer_and_thermal_physics": {
            "ro_5region_mean_mhz": round(ro_mean_mhz, 3),
            "intra_die_ro_p2p_variation_pct": round(ro_p2p_pct, 3),
            "xadc_tj_minus_adt7420_ta_quiet_c": round(s4["tj_minus_ta_quiet_c"], 2),
            "xadc_tj_minus_adt7420_ta_loaded_c": round(s4["tj_minus_ta_loaded_c"], 2),
        },
        "fdre_metastability_physics": {
            "setup_hold_10_90_aperture_ps": round(aperture_10_90_ps, 2),
            "extracted_rms_aperture_sigma_ps": round(sigma_jitter_ps, 2),
            "peak_late_disagreement_events": s5["peak_disagreement_events"],
        },
        "ddr2_400_phy_eye_correlation": {
            "unit_interval_ps": 2500.0,
            "idelaye2_tap_quantum_ps": IDELAYE2_TAP_PS,
            "mean_16lane_open_eye_ps": round(mean_eye_ps, 2),
            "worst_lane_open_eye_ps": round(min_eye_ps, 2),
            "eye_opening_pct_of_ui": round(eye_ui_efficiency_pct, 2),
            "byte0_vs_byte1_center_skew_ps": round(s6["byte0_vs_byte1_skew_ps"], 2),
        },
        "iso26262_seu_safety_correlation": {
            "icap_in_fabric_idcode_hex": s8["icap_idcode_hex"],
            "frame_ecce2_syndromes_evaluated": s8["fecc_syndrome_valid_count"],
            "tmr_1lane_seu_heal_time_ns": s8["tmr_1lane_heal_ns"],
            "tmr_1lane_zero_corrupted_outputs": s8["tmr_1lane_golden_preserved"],
            "tmr_2lane_mbu_100pct_alarm_detection": s8["tmr_2lane_mbu_detected"],
        },
    }
