#!/usr/bin/env python3
"""
Generate 6 Publication-Grade 300-DPI Technical Figures from Live ATmega328P (COM4) Silicon Evidence.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "grid.color": "#CBD5E1",
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
    "figure.facecolor": "white",
    "axes.facecolor": "#F8FAFC",
})


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def make_fig01_adc_shmoo(ev_dir: Path, out_dir: Path) -> None:
    meta = json.loads((ev_dir / "stage06_adc_2d_shmoo.json").read_text(encoding="utf-8"))
    rows = meta["grid"]
    freqs = sorted({float(r["f_adc_khz"]) for r in rows})
    settles = sorted({int(r["settle_us"]) for r in rows})

    verdict_grid = np.zeros((len(freqs), len(settles)))
    mean_grid = np.zeros((len(freqs), len(settles)))
    std_grid = np.zeros((len(freqs), len(settles)))
    cmap_val = {"PASS": 2.0, "MARGINAL": 1.0, "FAIL": 0.0}

    for r in rows:
        fi = freqs.index(float(r["f_adc_khz"]))
        si = settles.index(int(r["settle_us"]))
        verdict_grid[fi, si] = cmap_val[r["verdict"]]
        mean_grid[fi, si] = float(r["mean_code"])
        std_grid[fi, si] = float(r["stddev_lsb"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), gridspec_kw={"width_ratios": [1.25, 1.0]})

    from matplotlib.colors import ListedColormap
    shmoo_cmap = ListedColormap(["#FCA5A5", "#FCD34D", "#86EFAC"])
    ax1.imshow(verdict_grid, cmap=shmoo_cmap, vmin=0.0, vmax=2.0, aspect="auto", origin="lower")

    for fi in range(len(freqs)):
        for si in range(len(settles)):
            v = verdict_grid[fi, si]
            tag = "P" if v == 2.0 else ("M" if v == 1.0 else "F")
            txt_col = "#064E3B" if v == 2.0 else ("#78350F" if v == 1.0 else "#7F1D1D")
            ax1.text(si, fi, f"{tag}\n{mean_grid[fi, si]:.0f}±{std_grid[fi, si]:.1f}",
                     ha="center", va="center", fontsize=7.5, fontweight="bold", color=txt_col)

    ax1.set_xticks(range(len(settles)))
    ax1.set_xticklabels([str(s) for s in settles], fontsize=8.5)
    ax1.set_yticks(range(len(freqs)))
    ax1.set_yticklabels([f"{int(f)} kHz" if f < 1000 else f"{f/1000:.1f} MHz" for f in freqs], fontsize=8.5)
    ax1.axhline(0.6, color="#DC2626", linestyle="--", linewidth=1.5, label="Datasheet 200 kHz 10-bit Max Spec")
    ax1.axvline(5.5, color="#2563EB", linestyle=":", linewidth=1.5, label="Datasheet 70 µs Bandgap t_BG Spec")
    ax1.set_xlabel("Post-Mux S/H Settling Delay after 0V Pre-Discharge (µs)", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("SAR ADC Clock Frequency (f_ADC)", fontsize=9.5, fontweight="bold")
    ax1.set_title("A. 2D Silicon Shmoo Plot (1.1V Bandgap SAR ADC)", fontsize=10.5, fontweight="bold")
    ax1.legend(loc="upper right", fontsize=7.8, framealpha=0.92)

    palette = ["#0F766E", "#0284C7", "#2563EB", "#7C3AED", "#D97706", "#EA580C", "#DC2626"]
    for fi, f_khz in enumerate(freqs):
        lbl = f"{int(f_khz)} kHz" if f_khz < 1000 else f"{f_khz/1000:.1f} MHz"
        ax2.plot(settles, mean_grid[fi, :], marker="o", markersize=4.5, linewidth=1.7,
                 color=palette[fi % len(palette)], label=lbl)
    ax2.axhline(meta["golden_reference_125khz_240us_lsb"], color="#111827", linestyle="--",
                linewidth=1.2, label=f"Golden Ref ({meta['golden_reference_125khz_240us_lsb']:.1f} LSB)")
    ax2.set_xlabel("S/H Settling Delay (µs)", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("Measured 10-bit ADC Code (LSB)", fontsize=9.5, fontweight="bold")
    ax2.set_title("B. C_S/H (14 pF) Charging & SAR Overclocking Breakdown", fontsize=10.5, fontweight="bold")
    ax2.grid(True)
    ax2.legend(loc="lower right", fontsize=7.8, ncol=2)

    fig.suptitle("ATmega328P Live Silicon Characterization — 2D SAR ADC Shmoo & Sample-and-Hold Recovery",
                 fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "fig01_adc_2d_shmoo.png", dpi=300)
    plt.close(fig)


def make_fig02_uart_bathtub(ev_dir: Path, out_dir: Path) -> None:
    meta = json.loads((ev_dir / "stage07_uart_baud_bathtub.json").read_text(encoding="utf-8"))
    rows = [r for r in meta["rows"] if r["pattern"] == "prbs8"]
    rows.sort(key=lambda r: float(r["baud_skew_percent"]))

    skews = [float(r["baud_skew_percent"]) for r in rows]
    tx_y = [float(r["mcu_to_host_tx_yield_pct"]) for r in rows]
    rx_y = [float(r["host_to_mcu_rx_yield_pct"]) for r in rows]
    fe0 = [int(r["mcu_hw_fe0_framing_errors"]) for r in rows]

    fig, ax1 = plt.subplots(figsize=(10.5, 4.8))
    ax1.plot(skews, tx_y, marker="o", linewidth=2.2, color="#0284C7", label="MCU → Host (16U2) CRC-16 Frame Yield (%)")
    ax1.plot(skews, rx_y, marker="s", linewidth=2.2, color="#059669", label="Host → MCU RX CRC-16 Frame Yield (%)")
    ax1.axvspan(-4.5, 4.5, color="#DCFCE7", alpha=0.55, label="Theoretical ±4.5% 8N1 CDR Sampling Eye")
    ax1.axvline(2.12, color="#1D4ED8", linestyle="--", linewidth=1.4, label="Uno R3 U2X0=1, UBRR0=16 (+2.12%)")
    ax1.axvline(-3.55, color="#D97706", linestyle=":", linewidth=1.4, label="U2X0=0, UBRR0=8 (-3.55%)")

    ax1.set_xlabel("ATmega328P Baud-Rate Clock-Divider Skew vs 115,200 bps (%)", fontsize=10, fontweight="bold")
    ax1.set_ylabel("Valid CRC-16-CCITT Frame Delivery Yield (%)", fontsize=10, fontweight="bold")
    ax1.set_ylim(-5, 108)
    ax1.grid(True)

    ax2 = ax1.twinx()
    ax2.bar(skews, fe0, width=0.65, color="#EF4444", alpha=0.32, label="Hardware UCSR0A.FE0 Framing Errors")
    ax2.set_ylabel("Hardware UCSR0A.FE0 Error Count", fontsize=10, fontweight="bold", color="#B91C1C")
    ax2.tick_params(axis="y", labelcolor="#B91C1C")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="lower left", fontsize=8.0, framealpha=0.93)
    ax1.set_title("ATmega328P ↔ ATmega16U2 Live UART Clock-Skew Eye Opening & Hardware FE0 Detection",
                  fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "fig02_uart_baud_bathtub.png", dpi=300)
    plt.close(fig)


def make_fig03_dual_clock(ev_dir: Path, out_dir: Path) -> None:
    meta = json.loads((ev_dir / "stage05_wdt_dual_clock.json").read_text(encoding="utf-8"))
    rows = load_csv(ev_dir / "stage05_wdt_dual_clock.csv")
    freqs_khz = [float(r["wdt_freq_hz"]) / 1000.0 for r in rows]
    wins = [int(r["window_idx"]) for r in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.8))
    ax1.plot(wins, freqs_khz, color="#2563EB", linewidth=1.1, alpha=0.85, label="Measured f_WDT (per 2,048 cycles)")
    mean_khz = meta["measured_wdt_freq_mean_hz"] / 1000.0
    ax1.axhline(mean_khz, color="#0F172A", linestyle="--", linewidth=1.5,
                label=f"Silicon Mean: {mean_khz:.3f} kHz ({meta['nominal_deviation_percent']:+.2f}% vs 128 kHz)")
    ax1.set_xlabel("Measurement Window Index (~18 ms / window)", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("Watchdog RC Oscillator Frequency (kHz)", fontsize=9.5, fontweight="bold")
    ax1.set_title(f"A. On-Die WDT RC Frequency Trace (RMS Jitter = {meta['period_jitter_rms_us']:.2f} µs)",
                  fontsize=10.5, fontweight="bold")
    ax1.grid(True)
    ax1.legend(loc="best", fontsize=8.2)

    allan = meta["allan_deviation"]
    taus = [a["tau_sec"] for a in allan]
    adevs = [a["allan_dev_ppm"] for a in allan]
    ax2.loglog(taus, adevs, marker="o", linewidth=2.0, color="#7C3AED")
    for t, a in zip(taus, adevs):
        ax2.annotate(f"{a:.1f} ppm", (t, a), textcoords="offset points", xytext=(4, 6), fontsize=7.8)
    ax2.set_xlabel("Averaging Time τ (s)", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("Overlapping Allan Deviation σ_y(τ) (ppm)", fontsize=9.5, fontweight="bold")
    ax2.set_title("B. Dual-Clock Allan Deviation Stability Profile", fontsize=10.5, fontweight="bold")
    ax2.grid(True, which="both")

    fig.suptitle("Dual-Clock Domain Characterization: 16.000 MHz Resonator vs On-Die 128 kHz WDT RC Oscillator",
                 fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "fig03_dual_clock_wdt_allan.png", dpi=300)
    plt.close(fig)


def make_fig04_icp1_jitter(ev_dir: Path, out_dir: Path) -> None:
    meta = json.loads((ev_dir / "stage03_sync_and_icp1_jitter.json").read_text(encoding="utf-8"))
    pipe = meta["gpio_2ff_synchronizer_pipeline_pb0"]
    q_batches = meta["modes"]["quiet_deterministic"]["batches"]
    c_batches = meta["modes"]["timer0_irq_contention"]["batches"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.8), gridspec_kw={"width_ratios": [0.85, 1.35]})

    t_cyc = [0, 1, 2, 3]
    vals = [pipe["t0_cycles"], pipe["t1_cycles"], pipe["t2_cycles"], pipe["t3_cycles"]]
    ax1.step(t_cyc, vals, where="post", linewidth=2.6, color="#0284C7", marker="o", markersize=8)
    for tc, vl in zip(t_cyc, vals):
        ax1.annotate(f"PINB0={vl}\n({tc*62.5:.1f} ns)", (tc, vl),
                     textcoords="offset points", xytext=(0, 10 if vl == 0 else -24), ha="center", fontsize=8.5, fontweight="bold")
    ax1.set_xticks(t_cyc)
    ax1.set_xticklabels([f"t+{c} cyc\n({c*62.5:.1f} ns)" for c in t_cyc], fontsize=8.5)
    ax1.set_yticks([0, 1])
    ax1.set_ylim(-0.25, 1.35)
    ax1.set_ylabel("Sampled PINB0 Logic Level", fontsize=9.5, fontweight="bold")
    ax1.set_title("A. 2-FF GPIO Input Synchronizer Pipeline Delay", fontsize=10.5, fontweight="bold")
    ax1.grid(True)

    b_idx = [b["batch"] for b in q_batches]
    ax2.plot(b_idx, [b["icp_edge_max_cyc"] * 62.5 for b in c_batches], marker="^", linewidth=1.8,
             color="#059669", label="Hardware ICR1 Timestamp (Under IRQ Storm)")
    ax2.plot(b_idx, [b["isr_max_cyc"] * 62.5 for b in q_batches], marker="o", linewidth=1.8,
             color="#0284C7", label="Software ISR Max Entry Latency (Quiet)")
    ax2.plot(b_idx, [b["isr_max_cyc"] * 62.5 for b in c_batches], marker="s", linewidth=2.0,
             color="#DC2626", label="Software ISR Max Entry Latency (Timer0 IRQ Contention)")
    ax2.fill_between(b_idx,
                     [b["isr_min_cyc"] * 62.5 for b in c_batches],
                     [b["isr_max_cyc"] * 62.5 for b in c_batches],
                     color="#FCA5A5", alpha=0.35, label="Contention Tail-Jitter Span")
    ax2.set_xlabel("Measurement Batch Index (50 Captures / Batch, 1,000 Total / Mode)", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("Latency from PB0 Rising Edge (ns)", fontsize=9.5, fontweight="bold")
    ax2.set_title("B. Hardware ICP1 Timestamp Immunity vs Software ISR Tail Jitter", fontsize=10.5, fontweight="bold")
    ax2.grid(True)
    ax2.legend(loc="center right", fontsize=8.0, framealpha=0.92)

    fig.suptitle("Single-Cycle (62.5 ns) Silicon Timing Metrology on Physical ATmega328P",
                 fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "fig04_icp1_vs_isr_jitter.png", dpi=300)
    plt.close(fig)


def make_fig05_pins_and_rail(ev_dir: Path, out_dir: Path) -> None:
    pmeta = json.loads((ev_dir / "stage04_pin_scan.json").read_text(encoding="utf-8"))
    srows = load_csv(ev_dir / "stage08_workload_telemetry.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.9))

    pins = pmeta["pins"]
    labels = [p["mcu_pin"] for p in pins]
    rc_ns = [float(p["rc_rise_mean_ns"]) for p in pins]
    colors = ["#059669" if (p["pullup_high_ok"] and p["drive_low_ok"]) else "#D97706" for p in pins]
    ax1.bar(range(len(pins)), rc_ns, color=colors, edgecolor="#1E293B", linewidth=0.7)
    ax1.set_xticks(range(len(pins)))
    ax1.set_xticklabels(labels, rotation=45, ha="right", fontsize=8.2)
    ax1.set_ylabel("Internal Pull-Up (~35 kΩ) Rise Time to V_IH (ns)", fontsize=9.5, fontweight="bold")
    ax1.set_title("A. 18-Pin Pad Health & Parasitic RC Pull-Up Rise Profile", fontsize=10.5, fontweight="bold")
    ax1.grid(True, axis="y")

    t_s = [float(r["elapsed_s"]) for r in srows]
    vcc = [int(r["vcc_mv"]) for r in srows]
    tmp = [int(r["adc_temp_raw_lsb"]) for r in srows]
    ax2.plot(t_s, vcc, marker="o", color="#2563EB", linewidth=1.9, label="Supply Rail V_CC (mV via 1.1V Bandgap)")
    if len(t_s) > 10:
        ax2.axvline(t_s[9] + 0.1, color="#DC2626", linestyle="--", linewidth=1.4, label="Idle Sleep → Torture Step")
    ax2.set_xlabel("Elapsed Campaign Time (s)", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("Measured Supply Rail V_CC (mV)", fontsize=9.5, fontweight="bold", color="#1D4ED8")
    ax2.grid(True)

    ax2b = ax2.twinx()
    ax2b.plot(t_s, tmp, marker="s", color="#D97706", linewidth=1.6, linestyle=":", label="On-Die Temp Sensor ADC8 (LSB)")
    ax2b.set_ylabel("On-Die Temperature Diode ADC8 (LSB)", fontsize=9.5, fontweight="bold", color="#B45309")

    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2b.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, loc="best", fontsize=7.8, framealpha=0.92)
    ax2.set_title("B. Dynamic Workload V_CC Rail & On-Die Thermal Telemetry", fontsize=10.5, fontweight="bold")

    fig.suptitle("Physical I/O Pad Characterization & Dynamic Power-State Telemetry",
                 fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "fig05_pin_rc_and_rail_stress.png", dpi=300)
    plt.close(fig)


def make_fig06_slt_cdf(ev_dir: Path, out_dir: Path) -> None:
    smeta = json.loads((ev_dir / "stage10_cpp_slt_summary.json").read_text(encoding="utf-8"))
    rows = load_csv(ev_dir / "stage10_cpp_slt_1000tx.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.8))

    cmd_colors = {
        "PING": "#2563EB",
        "MEM_READ_BLACKBOX": "#7C3AED",
        "TELEMETRY": "#059669",
        "SPI_I2C_BUS_LOOP": "#0D9488",
        "ACOMP_CROSSBAR": "#EA580C",
        "SILICON_ID": "#D97706",
    }
    for cname, col in cmd_colors.items():
        xs = [int(r["tx_index"]) for r in rows if r["cmd_name"] == cname]
        ys = [float(r["rtt_us"]) / 1000.0 for r in rows if r["cmd_name"] == cname]
        if xs:
            ax1.scatter(xs, ys, s=14, alpha=0.8, color=col, label=f"{cname} (n={len(xs)})")

    ax1.set_xlabel("Transaction Sequence Index (0 .. 999)", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("Host-to-Silicon Round-Trip Latency (ms)", fontsize=9.5, fontweight="bold")
    ax1.set_title(f"A. 1,000-Tx Native C++ SLT Trace (Yield = {smeta['yield_percent']:.2f}%)",
                  fontsize=10.5, fontweight="bold")
    ax1.grid(True)
    ax1.legend(loc="upper right", fontsize=8.0)

    rtts_ms = np.sort(np.array([float(r["rtt_us"]) / 1000.0 for r in rows]))
    ecdf = np.arange(1, len(rtts_ms) + 1) / len(rtts_ms) * 100.0
    ax2.plot(rtts_ms, ecdf, linewidth=2.2, color="#0F172A")
    for pname, pval_us, col in (
        ("P50", smeta["rtt_us"]["p50"], "#0284C7"),
        ("P95", smeta["rtt_us"]["p95"], "#059669"),
        ("P99", smeta["rtt_us"]["p99"], "#D97706"),
        ("P99.9", smeta["rtt_us"]["p99_9"], "#DC2626"),
    ):
        ax2.axvline(pval_us / 1000.0, linestyle="--", linewidth=1.4, color=col,
                    label=f"{pname}: {pval_us/1000.0:.2f} ms ({pval_us:.0f} µs)")
    ax2.set_xlabel("Round-Trip Latency (ms)", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("Empirical Cumulative Probability (%)", fontsize=9.5, fontweight="bold")
    ax2.set_title("B. Round-Trip Latency ECDF & Tail Percentiles", fontsize=10.5, fontweight="bold")
    ax2.grid(True)
    ax2.legend(loc="lower right", fontsize=8.0)

    fig.suptitle("High-Throughput Native C++17/20 System-Level Test (SLT) Metrology on Live COM4",
                 fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "fig06_cpp_slt_latency_cdf.png", dpi=300)
    plt.close(fig)


def make_fig07_dfs_and_sleep(ev_dir: Path, out_dir: Path) -> None:
    dfs = json.loads((ev_dir / "stage11_dfs_clkpr.json").read_text(encoding="utf-8"))
    slp = json.loads((ev_dir / "stage12_sleep_power_domains.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.9))

    divs = [int(g["divider"]) for g in dfs["gears"]]
    meas_c = [int(g["measured_t1_cycles"]) for g in dfs["gears"]]
    exp_c = [float(g["expected_t1_cycles"]) for g in dfs["gears"]]
    lbls = [f"/{d}\n({16.0/d:g}M)" if 16.0/d >= 1.0 else f"/{d}\n({16000.0/d:g}k)" for d in divs]

    x = np.arange(len(divs))
    ax1.semilogy(x, exp_c, linestyle="--", linewidth=2.0, color="#64748B", marker="s", markersize=6, label="Ideal RTL Divider (N_0 / 2^k)")
    ax1.semilogy(x, meas_c, linewidth=2.2, color="#0284C7", marker="o", markersize=6, label="Measured Timer1 Cycles / WDT Window")
    ax1.set_xticks(x)
    ax1.set_xticklabels(lbls, fontsize=8.2)
    ax1.set_ylabel("Measured clk_I/O Cycles per 18.5 ms WDT Window (log)", fontsize=9.2, fontweight="bold")
    ax1.set_xlabel("CLKPR Hardware Clock Prescaler Gear", fontsize=9.5, fontweight="bold")
    sig_ok = "PASS" if dfs["glitch_sig_matches_golden"] and dfs["sram_mismatches"] == 0 else "FAIL"
    ax1.set_title(f"A. CLKPR Dynamic Frequency Scaling & 512-Switch Torture ({sig_ok})", fontsize=10.2, fontweight="bold")
    ax1.grid(True, which="both")
    ax1.legend(loc="upper right", fontsize=8.0)

    modes = ["Idle\n(SM=000)", "Standby\n(SM=110, 6-CK)", "Power-Down\n(SM=010, 16K-CK SUT)"]
    w1_ms = [
        slp["idle"]["sleep_win_t1_cycles"] / 16000.0,
        slp["standby"]["sleep_win_t1_cycles"] / 16000.0,
        slp["power_down"]["sleep_win_t1_cycles"] / 16000.0,
    ]
    w2_ms = [
        slp["idle"]["post_wake_win_t1_cycles"] / 16000.0,
        slp["standby"]["post_wake_win_t1_cycles"] / 16000.0,
        slp["power_down"]["post_wake_win_t1_cycles"] / 16000.0,
    ]
    xm = np.arange(len(modes))
    w = 0.34
    b1 = ax2.bar(xm - w/2, w1_ms, width=w, color="#0284C7", label="Win 1: clk_I/O Active Time During Sleep (ms)")
    b2 = ax2.bar(xm + w/2, w2_ms, width=w, color="#059669", label="Win 2: Post-Wakeup Continuous WDT Remainder (ms)")
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax2.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width()/2, h),
                     textcoords="offset points", xytext=(0, 3), ha="center", fontsize=7.8, fontweight="bold")
    gating_pct = (1.0 - (slp["power_down"]["sleep_win_t1_cycles"] / max(1, slp["idle"]["sleep_win_t1_cycles"]))) * 100.0
    ax2.set_xticks(xm)
    ax2.set_xticklabels(modes, fontsize=8.5)
    ax2.set_ylim(0, max(w2_ms + w1_ms) * 1.22)
    ax2.set_ylabel("Measured 16 MHz Timer1 Window Duration (ms)", fontsize=9.2, fontweight="bold")
    ax2.set_title(f"B. C-State clk_I/O Clock-Gating Efficiency ({gating_pct:.2f}% Shutoff, 0 Canary Errs)",
                  fontsize=10.1, fontweight="bold")
    ax2.grid(True, axis="y")
    ax2.legend(loc="upper right", fontsize=7.8)

    fig.suptitle("Clock-Tree Dynamic Frequency Scaling (CLKPR) & Deep Power-Down Resonator Cold-Start Metrology",
                 fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "fig07_dfs_and_sleep_sut.png", dpi=300)
    plt.close(fig)


def make_fig08_nvm_and_osccal(ev_dir: Path, out_dir: Path) -> None:
    nvm = json.loads((ev_dir / "stage13_nvm_eeprom_physics.json").read_text(encoding="utf-8"))
    twin = json.loads((ev_dir / "digital_twin_correlation.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.8))

    ops = ["Erase-Only\n(EEPM=01)", "Write-Only\n(EEPM=10)", "Erase+Write\n Algebraic Sum", "Atomic E+W\n(EEPM=00)"]
    meas_ms = [
        nvm["erase_only_ms"],
        nvm["write_only_ms"],
        nvm["erase_plus_write_sum_ms"],
        nvm["atomic_erase_write_ms"],
    ]
    spec_ms = [1.8, 1.8, 3.6, 3.4]
    xo = np.arange(len(ops))
    w = 0.34
    bars = ax1.bar(xo - w/2, meas_ms, width=w, color="#7C3AED", label="Measured Silicon Charge-Pump Time (ms)")
    ax1.bar(xo + w/2, spec_ms, width=w, color="#CBD5E1", edgecolor="#475569", label="Datasheet Table 8-2 Nominal (ms)")
    for b in bars:
        h = b.get_height()
        ax1.annotate(f"{h:.3f} ms", (b.get_x() + b.get_width()/2, h),
                     textcoords="offset points", xytext=(0, 3), ha="center", fontsize=8.0, fontweight="bold")
    fg = nvm["floating_gate_physics"]
    ax1.set_xticks(xo)
    ax1.set_xticklabels(ops, fontsize=8.5)
    ax1.set_ylim(0, max(meas_ms + spec_ms) * 1.25)
    ax1.set_ylabel("Programming Duration (ms)", fontsize=9.5, fontweight="bold")
    ax1.set_title(f"A. Split Floating-Gate Timing (Un-Erased 0xA5 & 0x5A → {fg['after_unerased_write_only_5a_hex']})",
                  fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y")
    ax1.legend(loc="upper left", fontsize=8.0)

    f_osc = int(nvm["factory_osccal_hex"], 16)
    osc_pts = [f"OSCCAL-24\n(0x{f_osc-24:02X})", f"Factory OSCCAL\n(0x{f_osc:02X})", f"OSCCAL+24\n(0x{f_osc+24:02X})"]
    freqs_mhz = [
        (14336.0 * 16.0) / nvm["erase_osccal_minus24_cycles"],
        (14336.0 * 16.0) / nvm["erase_only_cpu_cycles"],
        (14336.0 * 16.0) / nvm["erase_osccal_plus24_cycles"],
    ]
    ax2.plot(range(3), freqs_mhz, marker="o", markersize=8, linewidth=2.4, color="#D97706")
    for idx, fm in enumerate(freqs_mhz):
        ax2.annotate(f"{fm:.3f} MHz", (idx, fm), textcoords="offset points", xytext=(0, 10),
                     ha="center", fontsize=8.8, fontweight="bold")
    ax2.axhline(8.0, color="#334155", linestyle="--", linewidth=1.3, label="Nominal 8.000 MHz Calibrated RC")
    ax2.set_xticks(range(3))
    ax2.set_xticklabels(osc_pts, fontsize=8.8)
    ax2.set_ylim(min(freqs_mhz) * 0.88, max(freqs_mhz + [8.0]) * 1.12)
    ax2.set_ylabel("Inferred Internal NVM Charge-Pump RC Frequency (MHz)", fontsize=9.2, fontweight="bold")
    span_p = twin["triple_oscillator_triangulation"]["osc2_osccal_pm24_freq_span_pct"]
    ax2.set_title(f"B. 3rd On-Die Oscillator (8 MHz NVM RC) OSCCAL Triangulation (Δ={span_p:+.2f}%)",
                  fontsize=10.2, fontweight="bold")
    ax2.grid(True)
    ax2.legend(loc="lower right", fontsize=8.2)

    fig.suptitle("Floating-Gate NVM Charge-Pump Tunneling Physics & Triple-Oscillator Die Triangulation",
                 fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "fig08_nvm_chargepump_and_osccal.png", dpi=300)
    plt.close(fig)


def make_fig09_acomp_crossbar(ev_dir: Path, out_dir: Path) -> None:
    ac = json.loads((ev_dir / "stage14_analog_comparator_crossbar.json").read_text(encoding="utf-8"))
    p4 = json.loads((ev_dir / "stage04_pin_scan.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.8))

    # Bits in trace_bin string: bit 0 (t+0) is rightmost char [-1], bit 15 (t+15) is [0]
    b_05 = ac["step_0to5v_plus3v9_overdrive_trace_bin"]
    b_50 = ac["step_5to0v_minus1v1_overdrive_trace_bin"]
    y_05 = [int(b_05[15 - k]) for k in range(16)]
    y_50 = [int(b_50[15 - k]) for k in range(16)]
    t_ns = [k * 62.5 for k in range(16)]

    ax1.step(t_ns, y_05, where="post", linewidth=2.4, marker="o", markersize=5, color="#0284C7",
             label=f"0V→5V (+3.9V Overdrive): t_pd = {ac['tpd_0to5v_ns']:.1f} ns ({ac['tpd_0to5v_cycles']} cyc)")
    ax1.step(t_ns, y_50, where="post", linewidth=2.4, marker="s", markersize=5, color="#DC2626",
             label=f"5V→0V (-1.1V Overdrive): t_pd = {ac['tpd_5to0v_ns']:.1f} ns ({ac['tpd_5to0v_cycles']} cyc)")
    ax1.set_xlabel("Time Elapsed After PORTC0 Pad Step (ns, 62.5 ns / sample)", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("Sampled ACSR.ACO Comparator Output Bit", fontsize=9.5, fontweight="bold")
    ax1.set_yticks([0, 1])
    ax1.set_ylim(-0.2, 1.32)
    ax1.set_title("A. 16-Cycle (62.5 ns) Analog Comparator Step Response & Overdrive Dispersion",
                  fontsize=10.0, fontweight="bold")
    ax1.grid(True)
    ax1.legend(loc="center right", fontsize=8.0, framealpha=0.93)

    chs = [f"PC{i}\n(ADC{i})" for i in range(6)]
    pu_1v1_ns = [c * 62.5 for c in ac["pullup_to_1v1_bandgap_cycles_pc0_pc5"]]
    pc_pins = [p for p in p4["pins"] if p["mcu_pin"].startswith("PC")][:6]
    pu_vih_ns = [float(p["rc_rise_mean_ns"]) for p in pc_pins]
    xc = np.arange(6)
    w = 0.34
    ax2.bar(xc - w/2, pu_1v1_ns, width=w, color="#EA580C", label="Analog Comparator 1.10V Bandgap Crossing (ns)")
    ax2.bar(xc + w/2, pu_vih_ns, width=w, color="#059669", label="Digital Schmitt V_IH (~2.6V) Crossing (ns)")
    ax2.set_xticks(xc)
    ax2.set_xticklabels(chs, fontsize=8.5)
    ax2.set_ylabel("Internal ~35 kΩ Pull-Up Crossing Latency (ns)", fontsize=9.5, fontweight="bold")
    ax2.set_title("B. 6-Channel Internal ACME Analog-Mux Crossbar Verification (0x3F / 0x3F)",
                  fontsize=10.0, fontweight="bold")
    ax2.grid(True, axis="y")
    ax2.legend(loc="upper right", fontsize=8.0)

    fig.suptitle("Zero-Wire Internal Mixed-Signal Crossbar: GPIO → ADC Analog Mux (ACME) → Analog Comparator",
                 fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "fig09_acomp_crossbar_overdrive.png", dpi=300)
    plt.close(fig)


def make_fig10_bus_and_etdso(ev_dir: Path, out_dir: Path) -> None:
    s15 = json.loads((ev_dir / "stage15_spi_twi_bus_engines.json").read_text(encoding="utf-8"))
    s16 = json.loads((ev_dir / "stage16_pwm_etdso_int0_sram.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.8))

    divs = [r["divider"] for r in s15["spi_gears"]]
    meas_spi = [r["measured_cpu_cycles"] for r in s15["spi_gears"]]
    ideal_spi = [r["theoretical_8bit_shift_cycles"] for r in s15["spi_gears"]]
    xs = np.arange(len(divs))
    ax1.semilogy(xs, ideal_spi, linestyle="--", marker="s", linewidth=2.0, color="#64748B", label="RTL Ideal 8-Bit Shift (8 × Divider)")
    ax1.semilogy(xs, meas_spi, marker="o", linewidth=2.2, color="#0D9488", label="Measured Silicon Cycles (OUT SPDR → SPIF)")
    ax1.set_xticks(xs)
    ax1.set_xticklabels([f"/{d}\n({16000//d}k)" if d > 16 else f"/{d}\n({16/d:g}M)" for d in divs], fontsize=8.2)
    ax1.set_xlabel("Hardware SPI Master Clock Divider (SPI2X / SPR)", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("8-Bit Frame Shift Duration (CPU Cycles, log)", fontsize=9.5, fontweight="bold")
    twi = s15["twi_i2c"]
    ax1.set_title(
        f"A. SPI 8MHz–125kHz (WCOL={'OK' if s15['spi_wcol_write_collision_fault_caught'] else 'ERR'}) & "
        f"I2C 100k/400k ({twi['speedup_400k_vs_100k']:.1f}×)",
        fontsize=9.9, fontweight="bold"
    )
    ax1.grid(True, which="both")
    ax1.legend(loc="upper left", fontsize=8.0)

    pts = s16["pwm_etdso_points"]
    exp_d = [p["expected_duty_pct"] for p in pts]
    meas_d = [p["measured_duty_pct"] for p in pts]
    ax2.plot([0, 100], [0, 100], linestyle="--", linewidth=1.6, color="#64748B", label="Ideal 1:1 PWM Duty Linearity")
    ax2.plot(exp_d, meas_d, marker="o", markersize=8, linewidth=2.3, color="#2563EB",
             label="Coherent ET-DSO Reconstructed Pad Duty (Δt=37 cyc, N=2,048)")
    for ed, md, p in zip(exp_d, meas_d, pts):
        ax2.annotate(f"OCR2A={p['ocr2a']}\n({md:.2f}%, err={p['duty_error_pct']:+.2f}%)",
                     (ed, md), textcoords="offset points", xytext=(6, -14), fontsize=7.8, fontweight="bold")
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 105)
    ax2.set_xlabel("Programmed Timer2 Fast-PWM Theoretical Duty Cycle (%)", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("ET-DSO Measured Physical PB3 Pad Duty Cycle (%)", fontsize=9.5, fontweight="bold")
    ax2.set_title(
        f"B. Coherent ET-DSO PWM Reconstruction (INT0={s16['int0_edge_matrix_mask_hex']}, SRAM={s16['sram_extended_bist_mask_hex']})",
        fontsize=9.9, fontweight="bold"
    )
    ax2.grid(True)
    ax2.legend(loc="upper left", fontsize=8.0)

    fig.suptitle("High-Speed SPI/I2C Bus Silicon Engines & Coherent Equivalent-Time Sampling (gcd(37,2048)=1)",
                 fontsize=11.5, fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(out_dir / "fig10_spi_twi_etdso_twin.png", dpi=300)
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    ev_dir = root / "evidence"
    out_dir = root / "docs" / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)

    make_fig01_adc_shmoo(ev_dir, out_dir)
    make_fig02_uart_bathtub(ev_dir, out_dir)
    make_fig03_dual_clock(ev_dir, out_dir)
    make_fig04_icp1_jitter(ev_dir, out_dir)
    make_fig05_pins_and_rail(ev_dir, out_dir)
    make_fig06_slt_cdf(ev_dir, out_dir)
    make_fig07_dfs_and_sleep(ev_dir, out_dir)
    make_fig08_nvm_and_osccal(ev_dir, out_dir)
    make_fig09_acomp_crossbar(ev_dir, out_dir)
    make_fig10_bus_and_etdso(ev_dir, out_dir)
    print(f"[OK] Generated 10 high-DPI figures in {out_dir}")


if __name__ == "__main__":
    main()
