"""Plot a fixed 100 °C measurement junction while the reference terminal warms."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from thermocouple_cjc import compensate_c, reference_c, reference_mv


def main() -> None:
    terminals = list(range(61))
    measured = [reference_mv(100) - reference_mv(t) for t in terminals]
    correct = [compensate_c(voltage, t) for voltage, t in zip(measured, terminals)]
    no_cjc = [reference_c(voltage) for voltage in measured]
    fixed = [compensate_c(voltage, 25) for voltage in measured]
    fig, (upper, lower) = plt.subplots(2, 1, sharex=True, figsize=(8.6, 5.8),
                                       layout="constrained")
    fig.patch.set_facecolor("#f8fafc")
    fig.suptitle("Type K thermocouple with a fixed 100 °C tip", x=0.08,
                 ha="left", fontsize=15, fontweight="bold")
    upper.plot(terminals, measured, color="#155074", linewidth=2, label="Raw difference")
    upper.set(ylabel="Input (mV)", ylim=(1.45, 4.3))
    upper.legend(loc="upper right")
    lower.plot(terminals, correct, color="#106c62", linewidth=2.3,
               label="Terminal-compensated (100 °C)")
    lower.plot(terminals, fixed, color="#a34518", linestyle="--", linewidth=1.8,
               label="Assume a fixed 25 °C terminal")
    lower.plot(terminals, no_cjc, color="#697583", linestyle=":", linewidth=2,
               label="No compensation")
    lower.set(xlabel="Reference terminal temperature (°C)", ylabel="Estimated tip (°C)",
              ylim=(33, 134), xlim=(0, 60))
    lower.legend(loc="lower left")
    for axes in (upper, lower):
        axes.spines[["top", "right"]].set_visible(False)
        axes.grid(color="#dee8ec", linewidth=0.7)
        axes.set_axisbelow(True)
    fig.savefig(Path(__file__).with_name("thermocouple-cjc-drift.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
