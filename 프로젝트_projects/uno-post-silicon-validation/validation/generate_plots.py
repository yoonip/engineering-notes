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
    print(f"[OK] Generated 6 high-DPI figures in {out_dir}")


if __name__ == "__main__":
    main()
