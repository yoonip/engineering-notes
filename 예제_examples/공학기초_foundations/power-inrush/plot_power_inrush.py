"""Plot the nominal inrush model from power_inrush.py."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from power_inrush import Startup


def main() -> None:
    setup = Startup()
    time_ms = [index / 100 for index in range(1301)]
    rc = tuple(zip(*(setup.resistive(t / 1000) for t in time_ms)))
    ramp = tuple(zip(*(setup.linear_ramp(t / 1000) for t in time_ms)))
    fig, axes = plt.subplots(3, 1, figsize=(8.4, 6.2), sharex=True, layout="constrained")
    fig.patch.set_facecolor("#fafbfc")
    labels = ("Output voltage (V)", "Charging current (A)", "Series-path loss (W)")
    for index, (axis, label) in enumerate(zip(axes, labels)):
        axis.plot(time_ms, rc[index], color="#99451a", lw=2.0, label="RC step, 2 Ω path")
        axis.plot(time_ms, ramp[index], color="#155f74", lw=2.0,
                  label="Controlled 10 ms ramp")
        axis.axvline(10, color="#9aa7ad", ls=":", lw=1)
        axis.grid(color="#e1e7eb", linewidth=0.7)
        axis.set_ylabel(label)
        axis.spines[["top", "right"]].set_visible(False)
    axes[0].set_title("Charging 470 μF from 0 V to 5 V", loc="left", weight="bold")
    axes[0].legend(loc="lower right", framealpha=1)
    axes[1].axhline(0.25, color="#333942", ls="--", lw=1)
    axes[1].annotate("0.25 A charging budget", (11.8, 0.25), xytext=(0, 10),
                     textcoords="offset points", ha="right", fontsize=9)
    axes[2].set(xlabel="Time after enable (ms)", xlim=(0, 13))
    fig.savefig(Path(__file__).with_name("inrush-startup-waveforms.png"), dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    main()
