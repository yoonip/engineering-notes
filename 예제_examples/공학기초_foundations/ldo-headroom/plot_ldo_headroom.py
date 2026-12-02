from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ldo_headroom import MODEL, continuous_load_limit, ripple_cycle


def main() -> None:
    green, rust, ink = "#096b70", "#ac4a24", "#203246"
    fig = plt.figure(figsize=(9.9, 6.0), layout="constrained")
    fig.patch.set_facecolor("#f5f7fa")
    grid = fig.add_gridspec(2, 2)
    fig.suptitle("LDO dropout, ripple and thermal headroom", x=0.02, ha="left",
                 fontsize=16, weight="bold", color=ink)
    for column, (dc_v, color) in enumerate(((3.48, rust), (3.70, green))):
        axis = fig.add_subplot(grid[0, column])
        trace = ripple_cycle(MODEL, dc_v, 0.05, 0.20, 40.0)
        time_us = [point.phase_s * 1e6 for point in trace]
        delta_mv = [(point.output_v - MODEL.target_v) * 1000 for point in trace]
        axis.plot(time_us, delta_mv, lw=2.0, color=color, label="Output")
        axis.fill_between(time_us, delta_mv, 0, where=[point.dropout for point in trace],
                          color=rust, alpha=0.17, interpolate=True, label="Pass limit active")
        axis.set(title=f"{dc_v:.2f} V input, 100 mVpp at 100 kHz",
                 ylabel="Output − 3.30 V (mV)", xlabel="Time (µs)", xlim=(0, 10))
        axis.set_ylim((-34, 4) if column == 0 else (-0.65, 0.65))
        axis.grid(alpha=0.25)
        if column == 0:
            axis.legend(loc="lower left", fontsize=8)
        axis.spines[["right", "top"]].set_visible(False)

    axis = fig.add_subplot(grid[1, :])
    inputs = [3.30 + index * 0.01 for index in range(271)]
    for ambient, linestyle, color in ((55, "-", green), (75, "--", rust)):
        load_ma = [1000 * continuous_load_limit(MODEL, voltage, ambient, 100)
                   for voltage in inputs]
        axis.plot(inputs, load_ma, lw=2.0, ls=linestyle, color=color, label=f"Ambient {ambient} °C")
        limit_ma = 1000 * continuous_load_limit(MODEL, 5.5, ambient, 100)
        axis.scatter(5.5, limit_ma, s=25, c=color, zorder=3)
        axis.annotate(f"{limit_ma:.1f} mA", (5.5, limit_ma),
                      xytext=(5.58, limit_ma + 10), fontsize=9, color=color)
    axis.set(title="Continuous load limits at a 100 °C junction-temperature budget",
             ylabel="Modeled load limit (mA)", xlabel="DC input voltage (V)",
             xlim=(3.30, 6.0), ylim=(0, 345))
    axis.grid(alpha=0.25)
    axis.spines[["right", "top"]].set_visible(False)
    axis.legend(loc="lower center", fontsize=8, ncols=2)
    fig.savefig(Path(__file__).with_name("ldo-headroom-waveforms.png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
