"""Plot allowed and requested voltage intervals from the illustrative model."""

from pathlib import Path

import matplotlib.pyplot as plt

from op_amp_headroom import INPUT_CM, LOADS, VoltageRange, check


def show_interval(axis, y: float, required: VoltageRange, allowed: VoltageRange) -> None:
    axis.hlines(y, allowed.low_v, allowed.high_v, color="#d8e5f0", linewidth=23)
    if required.low_v == required.high_v:
        axis.scatter(required.low_v, y, marker="D", s=43, color="#244868", zorder=3)
        return
    axis.hlines(y, required.low_v, required.high_v, color="#244868", linewidth=4)
    if required.low_v < allowed.low_v:
        axis.hlines(y, required.low_v, allowed.low_v, color="#b44837", linewidth=5)
    if required.high_v > allowed.high_v:
        axis.hlines(y, allowed.high_v, required.high_v, color="#b44837", linewidth=5)
    axis.scatter([required.low_v, required.high_v], [y, y], color="#244868", s=17, zorder=3)


def main() -> None:
    figure, (inputs, outputs) = plt.subplots(2, 1, figsize=(8.8, 4.5), layout="constrained")
    figure.suptitle("Op-amp voltage headroom · Illustrative DC limits", fontsize=15)
    for axis in (inputs, outputs):
        axis.set_xlim(-0.05, 5.05)
        axis.set_ylim(-0.6, 1.6)
        axis.set_xticks(range(6))
        axis.set_xlabel("Voltage relative to ground (V)")
        axis.grid(axis="x", linewidth=0.75, color="#e0e5eb")
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.tick_params(axis="y", length=0)

    inputs.set_title("Input common mode", loc="left")
    for y, inverting in ((1, False), (0, True)):
        endpoints = check(inverting, LOADS["light"]).endpoints
        demanded = VoltageRange(*sorted(point.common_mode_v for point in endpoints))
        show_interval(inputs, y, demanded, INPUT_CM)
    inputs.set_yticks((1, 0), ("Buffer", "Inverting"))

    outputs.set_title("Output voltage at two load conditions", loc="left")
    for y, name in ((1, "light"), (0, "heavy")):
        load = LOADS[name]
        endpoints = check(True, load).endpoints
        demanded = VoltageRange(*sorted(point.output_v for point in endpoints))
        show_interval(outputs, y, demanded, load.output_limits)
    outputs.set_yticks((1, 0), ("10 kΩ to 2.5 V", "1 kΩ to 2.5 V"))
    figure.supxlabel("Light blue: allowed     Dark blue: requested     Red: outside the limit")
    figure.savefig(Path(__file__).with_name("op-amp-dc-headroom.png"), dpi=160)
    plt.close(figure)


if __name__ == "__main__":
    main()
