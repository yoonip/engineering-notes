"""Plot the host's event trace across the first ring wrap."""

from pathlib import Path

import matplotlib.pyplot as plt

from ring_generation import Mode, RX_DEPTH, run_case


def main() -> None:
    tagged = run_case(Mode.GENERATION)
    old = run_case(Mode.DONE_ONLY)
    window = tagged[7:]
    ticks = [event.tick for event in window] + [12.5]

    def signal(ax, values, label, color, **style):
        ax.step(ticks, [*values, values[-1]], where="post", label=label,
                color=color, linewidth=2.3, **style)

    fig, (flags, head, pcm) = plt.subplots(3, sharex=True, figsize=(11, 7),
                                          constrained_layout=True)
    fig.suptitle("I²S RX DMA ring wrap: stale and current completion",
                 fontsize=16, fontweight="semibold")
    for ax in (flags, head, pcm):
        ax.grid(axis="y", color="#e2e8f0", linewidth=0.7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.axvspan(9, 11, color="#fff2d6", zorder=0)
        ax.axvline(11, color="#64748b", linestyle=":", linewidth=1.1)

    signal(flags, [int(e.slot0_done) + 2 for e in window], "Slot 0 DONE", "#7c3f00")
    signal(flags, [e.head_after // RX_DEPTH for e in window], "Expected generation", "#274b94")
    signal(flags, [e.slot0_generation for e in window], "Slot 0 generation", "#04756d",
           linestyle="--")
    flags.set_yticks([0, 1, 3], ["Gen 0", "Gen 1", "DONE = 1"])
    flags.set_ylim(-0.4, 3.55)
    flags.legend(loc="upper left", ncol=3, fontsize=8.5)
    flags.text(10, 1.85, "Slot 0 has been submitted again\nDMA still working",
               ha="center", va="center", fontsize=9, color="#6b4625")

    signal(head, [e.head_after for e in old[7:]], "DONE-only reader", "#a5274a")
    signal(head, [e.head_after for e in window], "Generation-checked reader", "#274b94",
           linestyle="--")
    head.set_yticks([2, 3, 4], ["2", "3  (slot 0)", "4"])
    head.set_ylabel("Next sequence")
    head.set_ylim(1.7, 4.65)
    head.legend(loc="lower right", fontsize=8.5)
    head.annotate("Wrong advance", (10, 4), (9.7, 4.33),
                  fontsize=9, ha="right", color="#a5274a")

    signal(pcm, [e.slot0_first_frame_id for e in window], "Slot 0 frame marker", "#04756d")
    pcm.scatter(10, old[10].returned_first_frame_id, color="#a5274a", s=55, zorder=4)
    pcm.scatter(12, tagged[12].returned_first_frame_id, color="#274b94", s=55, zorder=4)
    pcm.annotate("Duplicate 1000", (10, 1000), (10, 1110),
                 ha="center", fontsize=9, color="#a5274a")
    pcm.annotate("Current 1384", (12, 1384), (12, 1270),
                 ha="center", fontsize=9, color="#274b94")
    pcm.set_yticks([1000, 1384])
    pcm.set_ylim(925, 1465)
    pcm.set_ylabel("First frame ID")
    pcm.set_xlim(7.65, 12.43)
    pcm.set_xticks([8, 9, 10, 11, 12],
                   ["8\nConsume slot 2", "9\nRearm slot 0", "10\nPoll", "11\nDMA completes",
                    "12\nPoll"])
    pcm.set_xlabel("Host-model events (no physical time scale)")
    fig.savefig(Path(__file__).with_name("i2s-dma-ring-generation.png"), dpi=180,
                facecolor="white")


if __name__ == "__main__":
    main()
