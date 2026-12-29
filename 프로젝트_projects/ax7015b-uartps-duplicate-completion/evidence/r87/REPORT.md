# UARTPS: duplicate receive-completion callbacks from one interrupt snapshot

Public attachment for maintainer review, based on stored R86-R87 measurements from 29 December 2026.

Yoon Il Pyung | dlfvud777@naver.com | [github.com/yoonip](https://github.com/yoonip)

## Request

Could you clarify whether `XUARTPS_EVENT_RECV_DATA` is intended to be delivered once per completed `XUartPs_Recv` request, and whether the timeout branch should deliver it again when the receive-data branch has already completed the same request in the same interrupt invocation?

On an AX7015B with Zynq-7000 PS UART0 in internal loopback, the installed Vitis 2025.2 UARTPS driver delivered `RECV_DATA(100), SENT_DATA(100), RECV_DATA(100)` in one interrupt invocation after a controlled service delay. The application was the installed interrupt example, with a measurement wrapper and a bounded-wait guard. Its callback did not start another receive. All 100 received bytes matched, and the example returned success.

A previously studied local candidate that remembers whether the receive-data branch reported completion reduced that sequence to `RECV_DATA(100), SENT_DATA(100)`. Returning to the stock ISR restored the duplicate. Masking only the timeout interrupt for the delayed invocation also removed the second completion. These observations support a narrow driver callback-semantics report. They do not establish a data-corruption failure of the official example or the frequency of this condition in ordinary applications.

## Tested source and platform

The test used CPU0, UART0 local loopback and GIC interrupt 59 on one AX7015B. The installed driver was `uartps_v3_17` from Vitis 2025.2. This report concerns the standalone C driver; it does not concern FPGA RTL or XDMA. The [stored host comparison](PROVENANCE.md) records byte-for-byte equality of the six BSP driver files and the installed vendor copies. The example SHA-256 is `c02089e3edd83e40e8699f11bdc6a3ba9546086b23f2650eea68cd9cb3aeac24`; the stock ISR SHA-256 is `53faf73a8e57ad865268edf7bbc00b13d9d34afe1e240a39cf15677f6af8578a`.

The [included vendor files](vendor/) are the source baseline. The retained original build records, summarized in [PROVENANCE.md](PROVENANCE.md), identify that the normal `XUartPs_InterruptHandler` is linked from the BSP `libxil.a`; the local candidate is separately named `Once_InterruptHandler`. UART receive, transmit and baud-rate routines in this experiment came from the BSP library. The R85 baud-selection adaptation was not used here.

The BSP retained its vendor-supplied input-clock metadata of 100 MHz. The actual configured UART source clock was approximately 13.7566 MHz. The captured BRGR and BDIV values, 124 and 6, imply approximately 15.85 kbit/s with that physical clock. This was an internal-loopback test; it did not test an external 115200-baud connection. Delay conversions below use the nominal global-timer frequency of 54.1667 MHz and are not independent frequency measurements.

## What belongs to the example and what belongs to the harness

The [official example](vendor/xuartps_intr_example.c) posts one 100-byte receive and sends a 100-byte repeating `A`-`Z` pattern (lines 298-316). It waits for both counters to reach 100 (lines 323-328), then compares every receive-buffer position with the send buffer (lines 330-348). Its callback assigns counters and increments an error counter (lines 372-420). It does not rearm reception or immediately approve a packet inside `RECV_DATA`.

The [measurement harness](source/example86.c) is local test code. It includes the official example through [bounded_example.inc](source/bounded_example.inc). The sole textual change inside that included example is the added wait-limit check, shown in [example_wait_guard.diff](diffs/example_wait_guard.diff). The remaining adaptations are in the surrounding harness:

- `TESTAPP_GEN` and the SDT build path allow calling `UartPsIntrExample` from the measurement entry point.
- A local interrupt-setup wrapper connects the UART interrupt without reinitializing the shared interrupt controller.
- The delay wrappers use the already-running global timer for self-test waits; they avoid resetting a shared timer.
- In traced cases, a callback wrapper records the event, length, active request state, timestamp and receive count, calls the unchanged example `Handler`, then records its RX/TX/error counters.
- The send and interrupt-dispatch wrappers record state and introduce the controlled delays or masks specified for each case.
- A bounded-wait guard returns the local sentinel `0x8654` if the example has not reached its completion condition by the observation limit. This sentinel is not a vendor return code.
- Separate images and zero-initialized globals are used for each case. Stored restoration checks cover the test memory, CPU context and relevant peripheral/interrupt state.

The first four preprocessor definitions in [once.c](source/once.c) only rename symbols so that both handlers can coexist in the test image. They are not the functional correction. The [functional diff](diffs/candidate_v3_functional.diff) excludes those four aliases and compares the remaining candidate with the pinned vendor ISR.

The official example runs a self-test before it installs the application callback. Traced trials recorded `SENT_DATA(1)` and `RECV_DATA(1)` after callback installation but before the main 100-byte send, consistent with the request state and pending status left by that self-test. These are not callbacks observed during the self-test itself. These events are excluded from the main-transfer result by requiring both an active receive request of 100 bytes and a callback timestamp at or after the main send timestamp, H42.

## Stored measurement results

Each row is one stored trial. `DATA`, `TOUT`, `SENT` and `ERROR` below denote `RECV_DATA`, `RECV_TOUT`, `SENT_DATA` and `RECV_ERROR`. The event sequence covers only the main 100-byte request. The direct baseline deliberately has no callback trace.

| Record | Condition | Main callback sequence | Received / outstanding | Differing array positions | Example result |
|---|---|---|---:|---:|---|
| u86s0 | Stock ISR; direct callback baseline | Not logged | 100 / 0 | 0 | Success |
| u86s1 | Stock ISR; traced baseline | SENT(100), DATA(100) | 100 / 0 | 0 | Success |
| u86s2 | Stock ISR; all CPU IRQ service delayed by 9,000,000 GT ticks | TOUT(65), SENT(100), DATA(100) | 100 / 0 | 0 | Success |
| u86s3 | Stock ISR; RX sources masked while TX refill continued | SENT(100), ERROR(65), TOUT(65) | 65 / 35 | 36 | Wait guard: 0x8654 |
| u86s4 | Stock ISR; final-batch service delayed | DATA(100), SENT(100), DATA(100) | 100 / 0 | 0 | Success |
| u86v5 | Candidate v3; same final-batch delay | DATA(100), SENT(100) | 100 / 0 | 0 | Success |
| u86s6 | Stock ISR restored; same final-batch delay | DATA(100), SENT(100), DATA(100) | 100 / 0 | 0 | Success |
| u86s7 | Stock ISR; final-batch delay with timeout IRQ masked | DATA(100), SENT(100) | 100 / 0 | 0 | Success |
| u86v8 | Candidate v3; normal timing | SENT(100), DATA(100) | 100 / 0 | 0 | Success |

The all-IRQ delay is approximately 166 ms nominally. It also delays TX replenishment, so it is not equivalent to continuing transmission while preventing RX service. It completed with all 100 bytes matching.

In the separate RX-masked case, TX completed while RX service was withheld. The trace reported an overrun error, 65 received bytes and 35 still outstanding. There were 36 differing positions in the final 100-byte array. **The mismatch count is not a count of lost bytes.** The example did not reach its completion condition during the roughly 646 ms nominal observation window; the measurement guard stopped the wait. The result is an intentionally induced overrun/incomplete-transfer control, not evidence of spontaneous failure in the normal baseline. The official example's later 100-byte comparison was not reached in this case.

The CSVs [summary](data/summary.csv), [callbacks](data/main_callbacks.csv) and [IRQ records](data/selected_irq.csv), and the [verification summary](PROVENANCE.md), provide the exact values and raw-file hashes. All nine saved jobs report completion and restoration. Those are historical recorded results; this report did not rerun the board or build/execute a C program.

## Same-interrupt evidence

The final-batch condition delayed dispatch only after the transmit request had no bytes left to enqueue and an RX trigger was present. At delayed IRQ 10, 36 bytes remained in the receive request at entry. The configured delay was 6,200,000 GT ticks, approximately 114.46 ms nominally. The recorded intervals include a few hundred additional instrumentation ticks.

| Record | IMR before driver | ISR before driver | Enabled causes (IMR & ISR) | Delay interval, GT ticks | Callback ordinals within IRQ 10 |
|---|---:|---:|---:|---:|---|
| u86s4 | 0x1ed | 0xd1b | 0x109 | 6,200,292 | 3 DATA(100), 4 SENT(100), 5 DATA(100) |
| u86v5 | 0x1ed | 0xd1b | 0x109 | 6,200,295 | 3 DATA(100), 4 SENT(100) |
| u86s6 | 0x1ed | 0xd1b | 0x109 | 6,200,293 | 3 DATA(100), 4 SENT(100), 5 DATA(100) |
| u86s7 | 0x0ed | 0xd1b | 0x009 | 6,200,311 | 3 DATA(100), 4 SENT(100) |

In this driver, `0x001` is `XUARTPS_IXR_RXOVR`, meaning RX FIFO trigger; it is not the overrun-error bit. `0x008` is TX empty, `0x100` is timeout, and `0x020` is the separate overrun-error bit. Thus the first three rows present the receive-trigger, TX-empty and timeout causes together, without an enabled overrun-error cause. The timeout control leaves the same raw ISR value while excluding timeout from the driver's enabled-cause snapshot.

All callbacks in each row have the same recorded IRQ number. The official callback leaves the receive request unchanged. The duplicate therefore concerns the same completed 100-byte request; it is not a one-byte self-test callback, a second receive request, or a later interrupt invocation.

H30-H34 are not valid final evidence for the initial interrupt mask. Entry/exit assembly overwrites those slots with restored CPU state. The IRQ trace fields shown above retain the masks and status observed immediately before the GIC handler call, not an atomic capture of the vendor ISR's internal MMIO reads; the original and restored CPU-state slots are used only for restoration comparison.

## Driver path that explains the trace

The path is visible in the [pinned Vitis 2025.2 ISR source](vendor/xuartps_intr.c):

1. `XUartPs_InterruptHandler` reads IMR, intersects it with ISR, and retains that `IsrStatus` snapshot (lines 171-175).
2. The receive-trigger branch calls `ReceiveDataHandler` (lines 178-182). It drains the receive buffer as needed, then calls `RECV_DATA` when `RemainingBytes` is zero (lines 331-344).
3. The transmit branch runs next (lines 184-188), explaining the interposed `SENT_DATA(100)`.
4. The timeout branch independently tests the same saved snapshot (lines 197-200). `ReceiveTimeoutHandler` skips its receive operation if no bytes remain, selects `RECV_DATA` when `RemainingBytes` is already zero, and invokes the callback again (lines 286-309).
5. Interrupt status is cleared after these branches (lines 207-209).

This source path matches the observed `DATA, SENT, DATA` order. It also explains why the unchanged official example still succeeds: both data callbacks assign `TotalReceivedCount = 100`, and the subsequent comparison confirms all 100 bytes. A duplicate completion by itself is not an official-example failure or a false pass.

## Candidate change for discussion

The [candidate diff](diffs/candidate_v3_functional.diff) changes the internal receive-data helper to return whether it delivered a completion. The top-level handler records that fact for the saved interrupt snapshot and skips timeout processing if completion was already delivered by the receive-data branch. The flag records the event delivered, rather than rereading mutable receive state after an application callback.

This is the already-studied local v3 candidate, included as a controlled comparison. It is not an AMD-approved patch. In these records, it removed the duplicate under the tested combined-cause condition, and its normal-timing control still received the complete matching buffer. Reverting to the stock handler restored the duplicate. The timeout-mask control independently supports the role of the timeout branch.

The candidate is not a general solution to error handling, request identity, rearming inside callbacks, continuous traffic or all RX interrupt combinations. In particular, it leaves `ReceiveErrorHandler` and its active-buffer byte-count calculation unchanged. Suppressing a timeout branch may have other effects when callbacks rearm reception; those semantics need maintainer review and broader tests before any upstream adoption. No such broader validation is claimed here. A follow-up trial with callback rearming remains pending and is not included in this submission.

The vendor copyright and MIT SPDX notices remain in the source files. The diff applies to those files without removing their notices. The measurement harness is a local adaptation; the vendor sources retain their original authorship and notices.

## Separation from the earlier R85 application experiment

The earlier R85 application experiment investigated application choices: accepting data immediately in `RECV_DATA`, or deferring acceptance; and starting the next receive inside that callback, or after the ISR returned. That constructed application exposed how a later error callback could refer to the active receive state after rearming. Immediate acceptance and rearming were application behavior, not behavior of the official example.

R86-R87 remove those choices from the main request by retaining the official callback. They support three separate statements: normal official-example transfer passed; deliberate RX starvation produced an error and an incomplete request; and combined receive-trigger plus timeout causes produced a duplicate completion from the stock driver even without rearming. The R85 application-level false acceptance must not be described as an official example false pass or as vendor data loss caused by the duplicate-callback path.

## Public-source comparison and remaining questions

The public-source review is summarized in [PRIOR_ART.md](PRIOR_ART.md). Its reported comparison identifies the seven archived vendor files with the `xilinx_v2025.2` Git blobs. The reviewed `xilinx_v2026.2` and current master ISR/example files match the [pinned upstream commit 5aebf0defbccabe8ba3b46ed937a045a7059decb](https://github.com/Xilinx/embeddedsw/tree/5aebf0defbccabe8ba3b46ed937a045a7059decb/XilinxProcessorIPLib/drivers/uartps), with unchanged C token sequences relative to the 2025.2 ISR/example after comments and whitespace are excluded. This is a source comparison, not a hardware test of a newer release.

The bounded public issue/PR/commit and forum search did not identify an exact report of same-request, same-IRQ duplicate `RECV_DATA`. Related timeout-unit, TX notification, overrun-event, interrupt-mapping and older FIFO-read reports concern different paths. **Novelty is not confirmed.** Search coverage cannot exclude another public report, an internal issue or an unpublished fix. The search covered 23 distinct public issues, 3 pull requests and 64 distinct commit-search results, with additional AMD forum/documentation searches. The exact source references and comparison scope are included in [upstream_versions.json](upstream_versions.json) and [PRIOR_ART.md](PRIOR_ART.md). Issue [220](https://github.com/Xilinx/embeddedsw/issues/220) concerns timeout units, [243](https://github.com/Xilinx/embeddedsw/issues/243) missing TX notification, and [245](https://github.com/Xilinx/embeddedsw/issues/245) the unused overrun event. None is being treated as the same report.

The most useful maintainer clarification would be:

- Is `RECV_DATA` intended as a once-per-request completion, or may multiple pending causes report completion for the same request?
- If a single completion is intended, is suppressing the timeout branch after a completion in the same saved snapshot appropriate, or should the driver track receive-request identity differently?
- If duplicate completions are intentional, could the API and official example document the required application treatment?
- What guarantees, if any, apply to error callbacks and their byte count when an application starts another receive inside a completion callback? This remains a separate R85 documentation question.

## Evidence boundary and submission status

The result is a reproducible observation within the stored controlled experiment and a code-path explanation. It is reasonable to submit it as a callback-contract clarification with a candidate change for review. Calling it a confirmed violation of an explicit exactly-once API promise requires a promise that has not been established here.

There was one stored trial per table condition, with the stock/candidate/stock comparison providing a reversal control. No stress-run frequency, external UART signal measurement, continuous-stream result, other board/platform result, Zynq UltraScale+ result, or comprehensive regression result is claimed. The controlled 114 ms service delay demonstrates a reachable pending-cause combination under the test conditions; it does not show how often normal workloads encounter it.

This attachment was prepared for maintainer submission; it does not assert acceptance or a maintainer response. The nine R86-R87 board trials were actually executed and their raw data collected by this project on 29 December 2026. The report was then produced from the preserved sources, disassembly, logs and captures, including a separate offline review. The recorded restoration checks passed.

## Public source references

Vitis 2025.2 stock ISR:
https://github.com/Xilinx/embeddedsw/blob/xilinx_v2025.2/XilinxProcessorIPLib/drivers/uartps/src/xuartps_intr.c

Vitis 2025.2 official interrupt example:
https://github.com/Xilinx/embeddedsw/blob/xilinx_v2025.2/XilinxProcessorIPLib/drivers/uartps/examples/xuartps_intr_example.c

Reviewed later source snapshot:
https://github.com/Xilinx/embeddedsw/tree/5aebf0defbccabe8ba3b46ed937a045a7059decb/XilinxProcessorIPLib/drivers/uartps

The complete source-reference list is in upstream_versions.json. The public Markdown report preserves clickable links to the bundled CSVs, diffs and source files.


