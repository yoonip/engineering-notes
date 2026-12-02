"""Render the probe locations and termination comparison."""

from pathlib import Path

import matplotlib.pyplot as plt

from source_termination import CASES, HIGH_MIN_V, PROBES, SCOPE_NS, probe_steps


def trace(ax, line, position, horizon, *, label, color, style="-"):
    steps = probe_steps(line, position, horizon)
    times = [-0.15, *(s.time_ns for s in steps), horizon]
    volts = [0, *(s.voltage for s in steps), steps[-1].voltage]
    ax.step(times, volts, where="post", color=color, linestyle=style,
            linewidth=2.0, label=label)


def main() -> None:
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 6.1), layout="constrained")
    fig.suptitle("Series termination on a 50 Ω transmission line", fontsize=16,
                 fontweight="semibold")

    for ax in (top, bottom):
        ax.grid(color="#e2e8f0")
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlabel("Time from launch (ns)")
        ax.set_ylabel("Voltage (V)")

    for name, label, color, style in (
        ("near", "Near end (line side)", "#1d4d93", "-"),
        ("middle", "Midpoint", "#a96017", "--"),
        ("far", "Far end", "#078373", "-."),
    ):
        trace(top, CASES["matched source"], PROBES[name], 4.0, label=label,
              color=color, style=style)
    top.set_title("Matched driver, high-impedance receiver", loc="left")
    top.set_xlim(-0.15, 4.0)
    top.set_ylim(-0.12, 4.10)
    top.set_yticks([0, 1.65, 3.3])
    top.set_xticks([0, 0.5, 1, 1.5, 2, 3, 4])
    top.legend(loc="lower right", ncol=1, fontsize=9)

    for name, label, color, style in (
        ("no series resistor", "20 Ω source, open load", "#a73350", "-"),
        ("matched source", "50 Ω source, open load", "#078373", "-."),
        ("extra source resistance", "120 Ω source, open load", "#1d4d93", "-"),
        ("50-ohm load to ground", "20 Ω source, 50 Ω shunt", "#925516", "--"),
    ):
        trace(bottom, CASES[name], PROBES["far"], SCOPE_NS, label=label,
              color=color, style=style)
    bottom.set_title("Far-end waveform for four resistor choices", loc="left")
    bottom.axhline(HIGH_MIN_V, color="#475569", linewidth=0.85, linestyle=":")
    bottom.text(7.85, HIGH_MIN_V - 0.10, "Example high threshold: 2.31 V",
                ha="right", va="top", fontsize=8.5, color="#475569")
    bottom.set_xlim(-0.15, SCOPE_NS)
    bottom.set_ylim(-0.12, 5.05)
    bottom.legend(loc="lower right", ncol=2, fontsize=8.3)
    fig.savefig(Path(__file__).with_name("source-series-termination.png"), dpi=175,
                facecolor="white")


if __name__ == "__main__":
    main()
