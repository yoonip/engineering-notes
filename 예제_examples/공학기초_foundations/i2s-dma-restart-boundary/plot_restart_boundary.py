"""Render the same restart trace with each stop and token policy."""

from pathlib import Path

import matplotlib.pyplot as plt

from restart_boundary import POLICIES, run


TITLES = ("Slot only", "Original token only", "DMA stop only", "DMA stop and original token")


def main() -> None:
    fig, axs = plt.subplots(2, 2, figsize=(11.8, 7.2), sharex=True, sharey=True,
                            layout="constrained")
    fig.suptitle("I²S RX restart: delayed worker and delayed DMA write",
                 fontsize=16, fontweight="semibold")

    for ax, title, (_, policy) in zip(axs.flat, TITLES, POLICIES.items()):
        trace = run(policy)
        old, new = trace[4], trace[7]
        ax.set_title(title, loc="left", fontsize=12, fontweight="semibold")
        ax.axvspan(1, 3, color="#e7eef8", zorder=0)
        for tick in (4, 6, 7):
            ax.axvline(tick, color="#94a3b8", linestyle=":", linewidth=0.9)
        ax.grid(axis="y", color="#dce3eb", linewidth=0.7)
        ax.spines[["top", "right"]].set_visible(False)
        buffer_ticks = [e.tick for e in trace if e.dma_buffer_first_frame is not None]
        buffer_ids = [e.dma_buffer_first_frame for e in trace if e.dma_buffer_first_frame is not None]
        ax.step([*buffer_ticks, 7.6], [*buffer_ids, buffer_ids[-1]], where="post",
                linewidth=2.3, color="#057b71")
        for event, color in ((old, "#b33550"), (new, "#2c4d9b")):
            if event.returned_frame is not None:
                ax.scatter(event.tick, event.returned_frame, s=48, color=color, zorder=4)
                right_edge = event.tick == 7
                ax.annotate(f"Accepted {event.returned_frame}",
                            (event.tick, event.returned_frame), xytext=(-8 if right_edge else 8, 12),
                            textcoords="offset points", ha="right" if right_edge else "left",
                            fontsize=9, color=color)
            else:
                label = "Old token rejected" if event.tick == 4 else "No pending request"
                ax.text(event.tick - 0.06, 8310, label, ha="right" if event.tick == 7 else "center",
                        fontsize=9, color="#414b57")
        ax.set_yticks([7000, 7128, 8000])
        ax.set_xlim(1.65, 7.58)
        ax.set_ylim(6750, 8480)

    for ax in axs[:, 0]:
        ax.set_ylabel("First frame ID")
    for ax in axs[-1]:
        ax.set_xticks([2, 3, 4, 5, 6, 7],
                      ["2\nStop check", "3\nReuse", "4\nOld work", "5\nNew DMA",
                       "6\nOld write", "7\nNew work"], fontsize=8.8)
    fig.supxlabel("Event order     |     Green line: first frame in the reused DMA buffer",
                  fontsize=10)
    fig.savefig(Path(__file__).with_name("i2s-dma-restart-boundary.png"), dpi=180,
                facecolor="white")


if __name__ == "__main__":
    main()
