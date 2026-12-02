"""Render the two notification handoff gaps from the model traces."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from notification_rearm import POLICIES, run


CASES = (
    ("Arm only", "arm-only", "check empty"),
    ("Recheck, but clear a pending IRQ", "recheck-drop-pending", "recheck"),
    ("Arm and recheck", "arm-recheck", "check empty"),
    ("Recheck and retain a pending IRQ", "arm-recheck", "recheck"),
)
LABELS = {
    "check empty": "Empty\ncheck",
    "arm notifications": "Arm",
    "DMA publishes": "Publish",
    "recheck": "Recheck",
    "prepare wait": "Wait\nsetup",
    "dispatch": "Dispatch",
}
COLORS = ("#07776c", "#667489", "#ad3552", "#2e4c9b")


def main() -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 7.8), sharey=True, layout="constrained")
    fig.suptitle("I²S RX DMA: two gaps when returning from polling to interrupts",
                 fontsize=16, fontweight="semibold")

    for ax, (title, mode, location) in zip(axes.flat, CASES):
        events = run(POLICIES[mode], publish_after=location)[1:]
        ticks = [e.tick for e in events]
        published = next(e.tick for e in events if e.action == "DMA publishes")
        ax.set_title(title, loc="left", fontsize=12, fontweight="semibold")
        ax.axvspan(published, published + 1, color="#fcf2d8", zorder=0)
        ax.grid(axis="y", color="#e3e8ef", linewidth=0.7)
        ax.spines[["top", "right"]].set_visible(False)

        for signal, color in zip((
            [e.waiting for e in events],
            [3 + 0.65 * e.irq_enabled for e in events],
            [4.2 + 0.65 * e.pending_irq for e in events],
            [5.4 + 0.65 * e.poll_requested for e in events],
        ), COLORS):
            ax.step([*ticks, 6.5], [*signal, signal[-1]], where="post",
                    color=color, linewidth=2.1)

        ax.set_yticks((0, 2, 3.3, 4.5, 5.7), ("0", "2", "IRQ enabled", "IRQ pending", "Poll queued"))
        ax.set_ylim(-0.3, 6.35)
        ax.set_xlim(0.9, 6.5)
        ax.set_xticks(ticks, [LABELS[e.action] for e in events], fontsize=8.5)
        ax.annotate("2 blocks left" if events[-1].waiting else "Both blocks delivered",
                    (6, events[-1].waiting), xytext=(-8, 8), textcoords="offset points",
                    ha="right", fontsize=9, color=COLORS[0])

    fig.legend(handles=[Line2D([0], [0], color=COLORS[0], lw=2, label="Undelivered blocks")],
               loc="outside lower center", frameon=False)
    fig.savefig(Path(__file__).with_name("i2s-dma-notification-rearm.png"), dpi=170,
                facecolor="white")


if __name__ == "__main__":
    main()
