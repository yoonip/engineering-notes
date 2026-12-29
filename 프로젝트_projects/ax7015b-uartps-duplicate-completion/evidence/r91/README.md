# UARTPS: immediate receive completion and callback compatibility

Yoon Il Pyung · dlfvud777@naver.com · https://github.com/yoonip

Four additional AX7015B hardware conditions test an application compatibility boundary of the local v4 receive guard. These are UART0 internal-loopback observations with the standalone UARTPS driver from `xilinx_v2025.2`. The stock driver and the local candidate are distinguished below.

The application follows the supplied example's cumulative callback assignment, but changes the initial FIFO condition. It is a separate consumer test, not an unchanged execution of the supplied example. CPU IRQ delivery is masked while the FIFO is prefilled and the receive request/application state are initialized, then restored for the bounded observation interval.

| Trial | Driver | Consumer | Prefilled / immediate return | A DATA / TOUT callbacks | Application A accepted | Next B request |
|---|---|---|---:|---:|---:|---|
| trial1 | stock | callback-only | 4 / 4 | 2 / 0 | once | completed; data matched |
| trial2 | local v4 | callback-only | 4 / 4 | 0 / 0 | no | not posted |
| trial3 | local v4 | return-aware | 4 / 4 | 0 / 0 | once, from return | completed; data matched |
| trial4 | local v4 | return-aware | 2 / 2 | 1 / 1 | once, after remaining data | completed; data matched |

The actual A buffer was `41 42 43 44` in all four trials. In trial2 the driver had no remaining bytes, but the callback-only application count stayed zero and did not post B. This is an observed completion-notification compatibility boundary, not loss of the received bytes. The other three trials posted B and observed partial `RECV_TOUT(1)` followed by `RECV_DATA(4)` with actual bytes `B1 B2 B3 B4`. An empty B data-match field means B was not posted, not a failed comparison.

The consumer accepts completion idempotently. Consequently, trial1's two A callbacks cause only one application acceptance. Callback counts and application acceptance must not be conflated. The return-aware consumer initializes its count from the synchronous return and subsequently assigns the cumulative callback count; it never adds the two counts.

## Contract and limits

The receive API describes completion/error callbacks in interrupt mode but does not state an explicit exception for an immediate full return. The supplied interrupt example ignores the return only because it posts reception before sending loopback data and expects zero initially. Neither observation establishes AMD's intended full-return callback contract. The v4 candidate must not be represented as an AMD-approved or universally compatible fix.

The guard checks `RemainingBytes == 0`. That value does not distinguish an already-notified request from a synchronously filled request that has not delivered a callback. Both the original duplicate callback and the candidate compatibility boundary are relevant to a final driver decision.

The four conditions contain 15 IRQ records, 10 callbacks and 18 checkpoints. An independent decoder checked the raw buffers, guard regions, request/IRQ/callback relationships, CPU/UART/GIC restoration receipts, and all 47 rows of the selected tables. Three in-memory corruption controls were rejected. Original raw files were not modified. No external UART, generic concurrency, interrupt-storm, error-path or universal API-compatibility claim is made.

## Files

- `trials.csv`: four application outcomes; raw SHA-256 values identify the retained private captures.
- `callbacks.csv`: ten callbacks. `count` is cumulative within the request; request 1 is A and request 2 is B.
- `irqs.csv`: fifteen IRQ observations, including entries that produced no callback. `active` is hexadecimal `IMR & ISR`.
- `snapshots.csv`: eighteen observed checkpoints. Checkpoint 2 exists only for partial prefill; checkpoints 3–5 exist only if B was posted.
- `provenance.json`: tested version, candidate/harness hashes and audit scope.
- `FOLLOWUP_EN.md`: the API-contract clarification and measured compatibility observations prepared for the existing report. Presence of this file does not prove AMD submission; use the separate publication receipt.

The selected tables omit machine names, host paths, raw memory pointers and absolute timer values. They preserve all selected rows and use one-to-one trial identifiers.

References: [receive API and implementation](https://github.com/Xilinx/embeddedsw/blob/145cea8fcf98268c8b163f732c181f008e887e53/XilinxProcessorIPLib/drivers/uartps/src/xuartps.c#L267), [supplied example](https://github.com/Xilinx/embeddedsw/blob/145cea8fcf98268c8b163f732c181f008e887e53/XilinxProcessorIPLib/drivers/uartps/examples/xuartps_intr_example.c#L305), [receive helpers](https://github.com/Xilinx/embeddedsw/blob/145cea8fcf98268c8b163f732c181f008e887e53/XilinxProcessorIPLib/drivers/uartps/src/xuartps_intr.c#L262).
