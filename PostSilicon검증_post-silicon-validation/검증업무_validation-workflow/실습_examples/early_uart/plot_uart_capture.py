"""Draw the synthetic 8N1 scope captures from uart_boot_trace.py."""

from pathlib import Path

import matplotlib.pyplot as plt

from uart_boot_trace import (
    CASES,
    CONNECTOR_HIGH_V,
    SOC_HIGH_V,
    generate_capture,
)


ROW_LABELS = {
    "normal": "1   Normal",
    "path_open": "2   Transitions at TP-A only",
    "other_baud": "3   Both at half the planned rate",
    "no_tx": "4   No TX during capture",
    "truncated": "5   Short acquisition",
}


def main() -> None:
    fig, axes = plt.subplots(
        len(CASES), 2, figsize=(10.2, 7.2), sharex=True, layout="constrained"
    )
    fig.suptitle("Early UART: synthetic scope captures", fontsize=18)
    axes[0][0].set_title("TP-A · SoC TX · 1.8 V domain", fontsize=12, color="#1658a0")
    axes[0][1].set_title(
        "TP-B · Debug connector · 3.3 V domain", fontsize=12, color="#986109"
    )
    for index, (name, case) in enumerate(CASES.items()):
        samples = generate_capture(case)
        times = [sample.time_us for sample in samples]
        traces = (
            ([sample.soc_v for sample in samples], SOC_HIGH_V, "#1658a0"),
            ([sample.connector_v for sample in samples], CONNECTOR_HIGH_V, "#986109"),
        )
        for axis, (voltages, high, color) in zip(axes[index], traces):
            axis.set_xlim(0, 200)
            axis.set_ylim(-0.2 * high, 1.50 * high)
            axis.set_yticks([0, high], labels=["0", f"{high:.1f}"])
            axis.set_xticks([0, 50, 100, 150, 200])
            axis.grid(color="#d9e0e5", linewidth=0.75)
            axis.step(times, voltages, where="post", color=color, linewidth=1.65)
            for edge in ("top", "right"):
                axis.spines[edge].set_visible(False)
            if case.capture_us < 200:
                axis.axvspan(case.capture_us, 200, color="#f1f3f5", zorder=-1)
                axis.text(0.58, 0.48, "No samples", transform=axis.transAxes, color="#5b6470")
        axes[index][0].text(
            0.02, 0.88, ROW_LABELS[name], transform=axes[index][0].transAxes
        )
    fig.supxlabel("Time (µs) · Samples every 0.125 µs", fontsize=11)
    fig.supylabel("Ideal voltage (V) · Ground referenced", fontsize=10)
    fig.savefig(Path(__file__).with_name("synthetic-uart-captures.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
