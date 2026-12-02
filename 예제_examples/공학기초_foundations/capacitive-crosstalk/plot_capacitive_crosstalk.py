"""Render the local model comparison. Regeneration requires Matplotlib."""

from pathlib import Path

import matplotlib

from capacitive_crosstalk import CoupledInput

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    base = CoupledInput(0.5e-12, 4.5e-12, 2000)
    lower_r = CoupledInput(0.5e-12, 4.5e-12, 500)
    higher_c = CoupledInput(0.5e-12, 9.5e-12, 2000)
    times = [point / 20 for point in range(-100, 1401)]
    lines = ((1, "#0072B2"), (10, "#D55E00"), (40, "#009E73"))

    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(9.3, 8.2), layout="constrained")
    fig.suptitle("Capacitive crosstalk in a lumped input model", fontsize=17, fontweight="bold")
    axes[0].set_title("Aggressor: same 3.3 V swing, three edge durations", loc="left")
    axes[1].set_title("Victim: effect of edge duration", loc="left")
    axes[2].set_title("Victim: effect of bias resistance and input capacitance", loc="left")

    for rise_ns, color in lines:
        axes[0].plot(times, [3.3 * min(max(t / rise_ns, 0), 1) for t in times],
                     color=color, lw=2, label=f"{rise_ns} ns")
        response = [1e3 * base.voltage(t * 1e-9, 3.3, rise_ns * 1e-9) for t in times]
        axes[1].plot(times, response, color=color, lw=2,
                     label=f"{rise_ns} ns: {max(response):.1f} mV")
        axes[1].plot(rise_ns, max(response), "o", color=color, ms=5)

    cases = (
        (base, 10, "#D55E00", "-", "10 ns, 2 kΩ"),
        (lower_r, 10, "#882255", "--", "10 ns, 500 Ω"),
        (base, 1, "#0072B2", "-", "1 ns, 4.5 pF"),
        (higher_c, 1, "#004488", "--", "1 ns, 9.5 pF"),
    )
    for model, rise_ns, color, style, label in cases:
        response = [1e3 * model.voltage(t * 1e-9, 3.3, rise_ns * 1e-9) for t in times]
        axes[2].plot(times, response, color=color, ls=style, lw=2, label=label)

    axes[0].set_ylabel("Aggressor (V)")
    axes[1].set_ylabel("Victim (mV)")
    axes[2].set_ylabel("Victim (mV)")
    axes[2].set_xlabel("Time from edge start (ns)")
    axes[2].set_xlim(-3, 64)
    for axis in axes:
        axis.grid(alpha=0.25)
        axis.legend(loc="upper right", ncols=2, framealpha=0.95)
        axis.spines[["right", "top"]].set_visible(False)
    axes[0].legend(loc="lower right", ncols=2, framealpha=0.95)

    output = Path(__file__).with_name("capacitive-crosstalk-waveforms.png")
    fig.savefig(output, dpi=150, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
