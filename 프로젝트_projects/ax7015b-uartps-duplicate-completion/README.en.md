# UARTPS duplicate receive-completion notifications

[V4 ten-trial report PDF](reports/r89/REPORT_EN.pdf) · [Markdown](reports/r89/REPORT_EN.md) · [Two-trial cancellation addendum](reports/r90/ADDENDUM_EN.md)

Yoon Il Pyung · [GitHub](https://github.com/yoonip) · [dlfvud777@naver.com](mailto:dlfvud777@naver.com)

[한국어](README.md) · [AMD discussion](https://adaptivesupport.amd.com/s/question/0D5Pd00002FXGElKAP/zynq7000-uartps-317-duplicate-recvdata-for-one-completed-request-with-rx-trigger-and-timeout-pending) · [Original report](submission/01_uartps_report.pdf) · [Follow-up report](submission/04_uartps_followup_report.pdf)

On AX7015B / Zynq-7015, an instrumented run of the Vitis 2025.2 UARTPS 3.17 interrupt example received all 100 matching bytes, yet reported `RECV_DATA(100)` twice in one ISR invocation. This is a completion-notification observation, not evidence that the serial data itself was duplicated or corrupted.

The final-batch service-delay comparison used stock, a local candidate, and stock restored. Completion notifications changed 2 → 1 → 2. A control that masked only timeout also removed the duplicate. The example callback did not re-arm reception. Its source and the exact adaptations are preserved in the [public source package](evidence/r87/README.md).

The stock ISR saves the enabled cause snapshot. Its receive-trigger branch can complete the request and invoke the callback. Its later timeout branch independently uses that snapshot; with `RemainingBytes == 0`, it invokes completion again. The local candidate records completion within one invocation and suppresses that later branch. It is a candidate for maintainer review, not an approved patch.

## Follow-up hardware observations

Six additional internal-loopback trials used a custom harness: an eight-byte request A followed by a four-byte request B. B was posted inside A's completion callback or after the GIC handler returned, before IRQ exception return. Two bytes were returned immediately by `XUartPs_Recv`; the remaining two arrived together or separately. Final buffers and sentinels matched in all six trials.

- In the four together-delivery cases, stock and candidate both completed B on a receive-trigger IRQ, then reported the same completion on a later timeout-only IRQ. B already had zero remaining bytes at entry to the later IRQ.
- In the two split-delivery controls, both handlers progressed through `RECV_TOUT(3)` and `RECV_DATA(4)`.
- Counts are cumulative for the active request, not additional received bytes. The candidate's local flag is reset on every ISR invocation; it does not enforce one notification across the complete lifetime of a request.

[Trial table](evidence/r88/trials.csv) · [Callbacks](evidence/r88/callbacks.csv) · [IRQ observations](evidence/r88/irq_observations.csv)

## Submission status and scope

The original question and follow-up were posted to AMD on 29 December 2026, and their body, author and attachments were verified after reload. [Original screenshot](images/amd-question.png), [follow-up screenshot](images/amd-followup.png), [attachment screenshot](images/amd-followup-attachment.png). No AMD response to this UART case was observed during that verification. The earlier XDMA RTL report and its AMD response are a separate case.

The request asks AMD to clarify intended callback semantics and an appropriate request-level or interrupt-policy fix. It does not assert a documented exactly-once promise, vendor-confirmed novelty, patch approval or a fixed release. Historical submissions remain unchanged even where the follow-up narrows the original candidate's scope.

These are controlled internal-loopback observations, not an external-UART or ordinary-workload occurrence-rate study. The clock metadata discrepancy and non-atomic pre-handler MMIO observations are documented. No broad regression or portability guarantee is implied. The review package includes source context and selected data, not a turnkey launcher or executable.

<!-- R89 START -->
## Later-IRQ candidate and ten additional hardware trials

V4 retains v3's same-IRQ suppression and adds RemainingBytes==0 entry returns to the receive-data and timeout helpers. Outstanding partial receives still report timeout and completion.

Four A8→B4 trials covered callback-time/deferred re-arming and together/split delivery. V4 reported one completion per A and B; later timeout IRQs in the together cases produced no repeated callback. Three C4 partial trials (one v3 control, two v4) retained TOUT(2)→TOUT(3)→DATA(4). Three full synchronous C4 trials returned 4 from Recv; v3 later reported DATA(4), whereas v4 did not. All bytes, guards and stored restoration checks matched.

The ten trials recorded 36 IRQs and 32 callbacks. Full synchronous completion is a contract boundary: callback-only applications may depend on behavior v4 removes. This is not a vendor-approved universal exactly-once fix. [Trials](evidence/r89/trials.csv), [source diff](evidence/r89/candidate_v4_functional.diff), [scope](evidence/r89/README.md).

This evidence was collected after the archived AMD question and R88 follow-up. Historical attachments are unchanged; this page does not imply R89 was already submitted to AMD.
<!-- R89 END -->

<!-- R90 START -->
## Two cancellation-boundary trials

Two later trials canceled B after its first two bytes, received one byte below the FIFO threshold while no receive was outstanding, and posted C4. The control was v3, not stock. V3 reported DATA(0) after cancellation and repeated C DATA(4). V4 observed the IRQ without DATA(0), and preserved the C return of 1 followed by TOUT(2)→DATA(4). All buffers, guards and stored restoration checks matched. [Data and scope](evidence/r90/README.md).

R89 plus R90 comprise twelve new physical conditions, 46 IRQs and 40 callbacks. Arbitrary FIFO accumulation without an active receive, all cancellation timing and general application compatibility remain outside this experiment.
<!-- R90 END -->

## Files

- `submission/`: exact posted text, PDFs and public ZIP attachments.
- `evidence/r87/`: the exact extracted public review package, with vendor notices retained.
- `evidence/r88/`: selected trial, callback and IRQ data.
- `images/`: actual published-page captures.
- `analysis.ko.md`: code-path and evidence explanation in Korean.
- `SHA256SUMS.txt`: SHA-256 of all project files other than itself.
