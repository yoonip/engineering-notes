"""Render the model's source, routed input, and receiver register words."""

from pathlib import Path

import matplotlib.pyplot as plt

from gray_pointer_skew import CASES, SOURCE_PERIOD, example, gray, route_changes


def main() -> None:
    fig, axes = plt.subplots(2, 1, figsize=(11.5, 6.7), sharex=True,
                            layout="constrained")
    fig.suptitle("Gray pointer at the source and after routing", fontsize=17, weight="semibold")
    rows = (("Source Gray", "#555e73"), ("At first FF input", "#08726a"),
            ("First FF output", "#2c61a7"), ("Second FF output", "#703376"))
    for ax, name, title in (
        (axes[0], "reordered", "Reordered arrivals: bit 1 overtakes bit 0"),
        (axes[1], "bounded", "Bounded spread: arrivals stay in launch order"),
    ):
        samples = example(CASES[name], 11)
        changes = route_changes((1, 2), SOURCE_PERIOD, CASES[name])
        source = [(0, gray(1)), (SOURCE_PERIOD / 2, gray(2))]
        word = 0
        routed = [(-2, 0)]
        for change in changes:
            mask = 1 << change.bit
            word = (word & ~mask) | (change.level << change.bit)
            routed.append((change.tick / 2, word))
        values = ([(0, 0), *source], routed,
                  [(s.tick / 2, s.first) for s in samples],
                  [(s.tick / 2, s.second) for s in samples])
        ax.set_title(title, loc="left", fontsize=12)
        ax.set_yticks(range(3, -1, -1), [label for label, _ in rows])
        ax.set_ylim(-0.57, 3.58)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        if name == "reordered":
            ax.axvspan(5, 7, color="#ffe3be", zorder=0)
        for sample in samples[:3]:
            ax.axvline(sample.tick / 2, color="#adb5c0", linestyle=":", linewidth=1)
        for row_index, ((_, color), transitions) in enumerate(zip(rows, values)):
            y = 3 - row_index
            ax.axhline(y, color="#e0e5ec", linewidth=0.7)
            starts = [(-1.5, 0)]
            for tick, code in transitions:
                if tick >= 19:
                    break
                if code != starts[-1][1]:
                    starts.append((tick, code))
            for boundary, _ in starts[1:]:
                ax.vlines(boundary, y - 0.08, y + 0.08, color=color, linewidth=1.2)
            starts.append((19, -1))
            for (left, code), (right, _) in zip(starts, starts[1:]):
                fill = "#b7501e" if code == 0b010 else color
                ax.plot((left, right), (y, y), color=fill, linewidth=2.6,
                        solid_capstyle="butt")
                if right - left >= 1:
                    ax.text((left + right) / 2, y + 0.13, f"{code:03b}",
                            ha="center", color=fill, fontsize=9)
        if name == "reordered":
            ax.text(13.75, -0.35, "010 decodes to 3", color="#b7501e", fontsize=9)
    axes[-1].set_xlim(-1.5, 19)
    axes[-1].set_xticks([0, 3, 4, 5.5, 7, 11.5, 17.5],
                        ["0", "3", "4", "5.5", "7", "11.5", "17.5"])
    axes[-1].set_xlabel("Model time (ns)  ·  dotted lines mark receive-clock edges")
    fig.savefig(Path(__file__).with_name("gray-pointer-skew.png"), dpi=170, facecolor="white")


if __name__ == "__main__":
    main()
