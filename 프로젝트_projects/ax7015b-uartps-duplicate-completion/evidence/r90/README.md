# Cancellation, one pending byte, and the next receive

Yoon Il Pyung · [GitHub](https://github.com/yoonip) · [dlfvud777@naver.com](mailto:dlfvud777@naver.com)

These two physical internal-loopback trials follow the ten R89 trials. The control is local candidate v3, not the stock AMD ISR. V4 is the implementation documented in [R89](../r89/README.md).

After A8 completed and B4 had received two bytes, the harness called XUartPs_Recv with length zero to cancel B. Return, requested length and remaining count were zero. One byte of the next pattern then entered the FIFO, below the RX trigger threshold of two. After the timeout observation, C4 was posted and immediately returned that pending byte. The rest of C arrived in stages.

| Observation | v3 | v4 |
| --- | --- | --- |
| Timeout after cancellation | RECV_DATA(0) | IRQ observed, no callback |
| C registration | Recv returned 1 | Recv returned 1 |
| C progress | TOUT(2) → DATA(4) → DATA(4) | TOUT(2) → DATA(4) |
| Data and recorded restoration | A8, B two-byte prefix, C4 and guards matched | Same checks matched |

Ten IRQ invocations and eight callbacks were recorded. Public trial numbers 1–2 follow trials.csv; SHA-256 identifies each retained raw capture. Request IDs 1/2/3 are A/B/C. Request 2 in DATA(0) denotes the canceled B context, not a new transfer. Counts are cumulative. Hex MMIO fields use 0x. Absolute timer values and pointer addresses are omitted. Pre-handler MMIO reads are not atomic traces of the driver's internal reads.

The experiment covers one pending byte below the RX threshold. It does not establish correct FIFO draining or interrupt quiescence for arbitrary input without an active receive, all cancellation timing, error/re-arm races, multiple callers or continuous streams. V4 is a local candidate requiring API-contract and upstream review, especially for synchronous completion.

This is project evidence, not an AMD response or an already-posted AMD follow-up. The R87/R88 submissions remain unchanged.
