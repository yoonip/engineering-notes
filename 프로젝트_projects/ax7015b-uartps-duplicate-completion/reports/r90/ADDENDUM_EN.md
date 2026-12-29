# UARTPS receive cancellation and the next request

R90 hardware addendum | 29 December 2026

Yoon Il Pyung | dlfvud777@naver.com | https://github.com/yoonip

## Purpose and scope

Two additional AX7015B / Zynq-7000 UART0 internal-loopback trials examined cancellation of a partially received request, a later timeout with no outstanding request, and the next receive request. These are separate from the ten R89 trials. The comparison is between two local candidates: v3, which addresses duplicate notification within one interrupt snapshot, and v4, which additionally checks for an outstanding receive request on entry to the receive-data and timeout helpers. **v3 is not the unmodified AMD driver.**

The tested v4 candidate emitted no receive-complete notification for the cancelled request and only one completion for the next request. The partial timeout and all received data were preserved in this sequence. This is a limited hardware result, not a general API-compatibility or production-readiness claim.

## Controlled sequence

Request A received eight bytes. Its callback registered request B for four bytes; B immediately consumed B1 and B2. With two bytes still outstanding, the harness called `XUartPs_Recv(..., 0)` to stop B. The call returned zero, and both RequestedBytes and RemainingBytes were zero afterwards.

The harness then sent one byte, D1, while no receive request was outstanding. One byte is below the configured RX watermark of two. After observing the timeout interrupt, the main code registered request C for four bytes. C immediately consumed D1, so its call returned one. The harness then sent D2 and waited for a partial timeout, followed by D3 and D4 to complete C. It also waited for the later timeout after completion.

UART0 internal loopback, RX watermark 2, timeout setting 3, and the R89 clock setup were retained. The programmed divisor corresponded to a nominal line rate of approximately 15.85 kbaud under the measured clock configuration; this is not an externally measured baud rate. Wait intervals were three million global-timer ticks, approximately 55 ms. No external UART peer or cable was involved.

## Observed interrupt and callback sequence

The table is derived from saved hardware trace records. DATA(n) denotes a receive-complete callback with cumulative byte count n; TOUT(n) denotes a receive-timeout callback with cumulative byte count n. Active is the recorded masked interrupt status. An absent callback does not mean that the interrupt itself was prevented.

| Point | Active | v3 callback | v4 callback |
|---|---|---|---|
| A completes; B consumes two bytes | 0x101 | A: DATA(8) | A: DATA(8) |
| B cancelled; D1 arrives with no request | 0x100 | B: DATA(0) | None |
| C has consumed D1 and D2 | 0x100 | C: TOUT(2) | C: TOUT(2) |
| D3 and D4 complete C | 0x001 | C: DATA(4) | C: DATA(4) |
| Later timeout, C already complete | 0x100 | C: DATA(4), again | None |

The synchronous return of one from C and the later DATA(4) are not five received bytes. The return describes bytes copied during the call; the callback count describes the four-byte request's cumulative completion.

## Data integrity and interpretation

Both trials retained the expected eight bytes in A. B contained its first two received bytes, while its remaining two bytes retained the 0xA5 sentinel. C contained D1, D2, D3 and D4 in order. Buffer guards, recorded pointers and request accounting passed the independent check.

The v4 helper-entry check avoids generating a receive event when RemainingBytes is already zero. Once C is registered with bytes outstanding, the same helpers continue to report partial timeout and completion. The result supports the intended distinction between a completed or cancelled request and an active request in the measured sequence.

## Limits and evidence status

Only one byte was queued while no request was outstanding, below the RX watermark. This does not test a persistent level-triggered RX condition with a larger unread FIFO, cancellation racing with an ISR, multiple callers, or error recovery. The R89 synchronous-full-read callback compatibility question remains open. The candidate is not an AMD-approved patch.

The independent audit checked the loaded ARM build, actual buffer contents, IRQ/callback records and restoration receipts: **2 physical trials, 10 IRQ records and 8 callbacks**. An earlier harness instrumentation issue was corrected before board execution; the corrected harness produced the two trials reported here. The final recorded restoration completed at 2026-12-29 10:14:50 KST. This timestamp describes the stored receipt, not a live statement about the board.

This addendum records local follow-up testing. It does not assert that these R89/R90 results have been submitted to or acknowledged by AMD. The original report and AMD driver source are linked below.

Original report: https://adaptivesupport.amd.com/s/question/0D5Pd00002FXGElKAP/zynq7000-uartps-317-duplicate-recvdata-for-one-completed-request-with-rx-trigger-and-timeout-pending

AMD driver source: https://github.com/Xilinx/embeddedsw/tree/xilinx_v2025.2/XilinxProcessorIPLib/drivers/uartps/src
