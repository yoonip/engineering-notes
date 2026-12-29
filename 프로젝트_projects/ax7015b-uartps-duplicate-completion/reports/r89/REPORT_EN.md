# UARTPS receive completion: late timeout and consecutive requests

29 December 2026 | Yoon Il Pyung | dlfvud777@naver.com | https://github.com/yoonip

## Result and scope

Ten additional internal-loopback trials evaluated a second local candidate, called v4, for the UARTPS standalone C driver. In the four new A/B request trials, each outstanding request produced one completion callback. A later timeout interrupt still occurred in the paired-tail cases, but no second completion callback was delivered. Partial timeout reception and subsequent requests continued with matching data and intact buffer guards.

The tests also exposed a compatibility boundary: when the next request was fully satisfied inside XUartPs_Recv(), v4 returned all four bytes synchronously and delivered no later completion callback. The earlier candidate, v3, subsequently delivered DATA(4) on a timeout interrupt. This difference is recorded explicitly and requires maintainer review; v4 is not an approved patch or a general exactly-once guarantee.

This work concerns the Zynq PS UART driver, not FPGA RTL or the earlier XDMA report. The original UART submission and its first follow-up remain unchanged. These ten new measurements extend that evidence rather than repeat the original example runs.

## Why the first candidate did not cover a later IRQ

The v3 ISR records whether it has delivered completion while processing one saved interrupt-status snapshot. That local flag starts at zero on every ISR invocation. ReceiveTimeoutHandler() in the original source selects DATA whenever RemainingBytes is zero, including when the request was already complete before the handler entered. ReceiveDataHandler() has a similar completed-on-entry path.

The v4 candidate retains v3's same-snapshot suppression and adds an entry check to both receive helpers. Completion is then reported only if a receive was outstanding on entry and processing reaches zero remaining bytes. The driver still clears the saved interrupt status normally. The change does not disable timeout interrupts, change register masks, add a global request object or change the instance structure.

```c
/* C: added at entry to ReceiveTimeoutHandler(). */
if (InstancePtr->ReceiveBuffer.RemainingBytes == 0U) {
    return;
}

/* C: added at entry to v3's ReceiveDataHandler(). */
if (InstancePtr->ReceiveBuffer.RemainingBytes == 0U) {
    return 0U;  /* no completion reported by this helper */
}
```

These excerpts are the new v4 changes. The accompanying functional diff also includes the earlier v3 changes relative to the vendor source. Guarded_* symbol aliases in the test build allow stock, v3 and v4 to coexist; those aliases are not part of the functional patch.

## Setup and observations

The target was AX7015B / Zynq-7015, CPU0, PS UART0 local loopback and the Vitis 2025.2 uartps_v3_17 standalone BSP. The measurement application is a dedicated request-boundary harness, not the unmodified official example. RX threshold was 2 and timeout setting was 3. Receive service was deliberately held while a specified initial byte group was queued. This is controlled condition construction, not a measurement of ordinary workload failure frequency.

Request A receives 8 bytes. B receives 4 bytes and finds its first 2 bytes already in the FIFO. Registration is either inside the preceding completion callback (Immediate), or after XScuGic_InterruptHandler returns but before CPU IRQ exception return (Deferred). Deferred does not mean registration in the main loop. Each observation interval is 3,000,000 global-timer ticks, about 55 ms at the nominal clock. The setup's clock metadata/divisor mismatch is unchanged from the earlier report; the nominal derived serial rate is about 15.85 kbaud, not an independently measured external baud rate.

## Ten recorded conditions

The table is derived from stored board captures. D(n) means RECV_DATA(n); T(n) means RECV_TOUT(n). Counts are cumulative for the active request. A/B/C are consecutive receive requests, not separate UARTs. Each row is one physical trial.

| Case | Handler | Registration | Condition | Observed result after A:D(8) |
|---|---|---|---|---|
| 1 | v4 | Immediate | B final 2 together | B:D(4); later timeout, no callback |
| 2 | v4 | Deferred | B final 2 together | B:D(4); later timeout, no callback |
| 3 | v4 | Immediate | B final 1 then 1 | B:T(3), B:D(4) |
| 4 | v4 | Deferred | B final 1 then 1 | B:T(3), B:D(4) |
| 5 | v3 | Immediate | C finds 2 of 4 bytes | B:D(4), C:T(2), C:T(3), C:D(4) |
| 6 | v4 | Immediate | C finds 2 of 4 bytes | B:D(4), C:T(2), C:T(3), C:D(4) |
| 7 | v4 | Deferred | C finds 2 of 4 bytes | B:D(4), C:T(2), C:T(3), C:D(4) |
| 8 | v3 | Immediate | C finds all 4 bytes | Recv returns 4; later C:D(4) |
| 9 | v4 | Immediate | C finds all 4 bytes | Recv returns 4; no C callback |
| 10 | v4 | Deferred | C finds all 4 bytes | Recv returns 4; no C callback |

In cases 1-2, IRQ 2 had enabled cause 0x001 (RX trigger) and consumed the two remaining B bytes. IRQ 3 had enabled cause 0x100 (timeout) and entered with zero remaining bytes. It produced no callback in v4. The interrupt itself was not prevented. In cases 3-4, timeout-driven reception still progressed from two outstanding bytes to one, and then to zero, reporting T(3) followed by D(4).

For cases 5-10, the final B byte and C's prefix were queued while CPU IRQ service was masked. Before service resumed, the harness checked the transmission condition; C registration then checked its actual synchronous return, remaining count, pointer and data. In cases 5-7, C immediately returned 2 bytes, then its final 2 bytes were sent one at a time with an observation interval between them. T(2) occurred with two bytes already received and two still outstanding. It is consistent with a partial receive timeout and is not established as a misattributed or erroneous timeout. All three cases progressed to T(3) and D(4).

## Data integrity and independent checks

All ten A/B payloads matched the intended byte sequences. All six trials that included C matched its complete four-byte payload. Leading and trailing buffer guards remained A5; final outstanding counts and pointers were consistent with the completed data. The actual application buffers and separate recorded copies agreed. DATA(4) includes bytes returned synchronously by Recv: adding a return of 2 to D(4) would double-count the first two bytes.

An offline independent check verified 10 stored captures, 36 IRQ records and 32 callbacks, the executable's ARM load image and arguments, buffer contents, guard regions, and recorded restore and post-comparison receipts. This audit is not an additional physical trial. The UART, interrupt-controller state, CPU context and reserved test memory were restored according to the saved checks. The public data set contains selected observations, not full memory images or target-control executables.

## Compatibility decision still required

The v4 gate can distinguish an outstanding receive from a completed-on-entry receive, but it does not create an explicit request-generation state machine. A request entirely consumed by XUartPs_Recv() reaches RemainingBytes=0 before any later helper runs. v4 therefore treats the synchronous return as the result and does not manufacture another completion event. Code that waits only for a callback after such a full synchronous return may behave differently. The intended vendor API contract must settle that behavior before adoption.

The present tests do not cover concurrent callers, cancellation, error callbacks re-arming a request, RX error combinations, continuous streams, all FIFO thresholds, external serial pins or other UARTPS platforms. Correct data in these ten conditions is not a general driver qualification. No maintainer acceptance or production suitability is claimed. In particular, this report does not call all later partial timeout notifications spurious.

The evidence supports the narrower result: the completed-on-entry check removes the observed later-IRQ duplicate completion in the controlled A/B cases while preserving the measured partial and next-request data paths. Its synchronous-return semantics remain a review question.

## Sources and original submission

Original UART report and first follow-up: https://adaptivesupport.amd.com/s/question/0D5Pd00002FXGElKAP/zynq7000-uartps-317-duplicate-recvdata-for-one-completed-request-with-rx-trigger-and-timeout-pending

Vendor interrupt implementation: https://github.com/Xilinx/embeddedsw/blob/xilinx_v2025.2/XilinxProcessorIPLib/drivers/uartps/src/xuartps_intr.c

Vendor receive API implementation: https://github.com/Xilinx/embeddedsw/blob/xilinx_v2025.2/XilinxProcessorIPLib/drivers/uartps/src/xuartps.c

The accompanying trial, callback and IRQ CSVs preserve the observations behind the table. The functional diff preserves the vendor copyright and license notices. This document records new local tests; it does not itself establish that this R89 addendum has been posted to AMD.
