# UARTPS receive completion and application compatibility

Yoon Il Pyung · dlfvud777@naver.com · https://github.com/yoonip

AX7015B / Zynq-7015 · Vitis 2025.2 · uartps 3.17 · 29 December 2026

## Result

The local v4 completion guard is not a demonstrated drop-in replacement for the stock receive contract. In a controlled prefilled-buffer test, the stock driver allowed a callback-only consumer to advance, whereas v4 filled the same 4-byte buffer but delivered no completion callback and the consumer did not start its next request. A consumer that also handled the immediate return value progressed with v4. This is an application compatibility boundary, not lost UART data.

## API and example

The XUartPs_Recv API describes a non-blocking call, an immediate received-byte return value, and a completion/error callback in interrupt mode. It does not explicitly exclude calls that immediately return the entire requested length. The supplied interrupt example ignores the return value because it posts receive before transmitting the loopback data and therefore expects an initial return of zero. That example does not settle the prefilled-buffer case.

The tested release is xilinx_v2025.2, commit 145cea8fcf98268c8b163f732c181f008e887e53. Seven relevant implementation/example functions match after comment/whitespace normalization in the public master revision checked, 5aebf0defbccabe8ba3b46ed937a045a7059decb. The four retained vendor source files match the tested release byte for byte. This comparison is not a hardware test of master.

## Four new physical conditions

UART0 internal loopback was used with RX watermark 2 and timeout setting 3. CPU IRQs were masked while 2 or 4 bytes were placed in the FIFO and while the receive and initial application accounting were performed. Before receiving, RX trigger and timeout were pending. IRQs were then enabled. No external UART pins or host DMA were used.

The callback-only consumer assigns the callback's cumulative byte count, as in the official example. The return-aware consumer also records the immediate Recv return under the controlled IRQ masking. It never adds a callback count to that return. A completion latch prevents repeated application advancement; individual driver callbacks remain separately recorded. The next B4 request is posted only if the application recognizes A's completion.

| Driver and consumer | Initial return and A notification | Application outcome |
|---|---|---|
| Stock, callback-only, prefill 4 | Return 4; two RECV_DATA(4) callbacks | A accepted; next B completed |
| v4, callback-only, prefill 4 | Return 4; no A callback | A bytes correct; bounded wait expired; B not posted |
| v4, return-aware, prefill 4 | Return 4; no A callback | A accepted from return; next B completed |
| v4, return-aware, prefill 2 | Return 2; RECV_TOUT(2), then RECV_DATA(4) | A and next B completed |

In each of the three cases that posted B, B initially returned zero, reported RECV_TOUT(1) after its first byte and RECV_DATA(4) after the remaining three bytes. A contained 41 42 43 44. Each posted B contained B1 B2 B3 B4. In the stalled case, B retained its untouched A5 buffer. All guard bytes matched. The four runs recorded 15 IRQ invocations and 10 callbacks. Waiting was bounded to 3,000,000 timer ticks per observation window; the callback-only wait was not allowed to hang the board.

## Why the guard changes behavior

The earlier v3 candidate suppresses two completion paths within one saved ISR snapshot. A later timeout enters a new ISR with that local flag reset. v4 additionally returns from the receive-data and receive-timeout helpers when RemainingBytes is zero at entry.

That zero value describes both a request whose completion was already reported and a request filled synchronously by Recv but not yet reported. RemainingBytes alone cannot distinguish them. Suppressing repeated completion therefore also suppresses the later callback in the second state. Adding a callback directly inside Recv would itself change callback context and reentrancy, so it is not presented as a substitute fix.

## Earlier extension and limits

R89 added ten conditions for later timeout, consecutive requests and synchronous full reads; R90 added two conditions for cancellation followed by a new receive. The v4 candidate suppressed the measured duplicate notifications while partial timeout and subsequent data remained correct. Those twelve trials compare v4 with the prior local v3 candidate where a control was needed; v3 is not stock AMD RTL or driver code. The present R91 comparison includes the stock driver.

The four new conditions are an instrumented consumer harness, not the unmodified official example and not a field-frequency study. IRQ masking excludes initial-accounting races; general concurrent callers, ISR/cancel races, sustained RX with no active request, error paths, UltraScale+ and external signal integrity are outside this evidence. The retained clock settings imply approximately 15.85 kbaud, while BSP metadata says 100 MHz; physical baud was not independently measured. CPU, UART, GIC and test DDR state were restored after each trial; host PCIe pre/post observations were unchanged.

## Requested clarification

Is interrupt-mode RECV_DATA guaranteed when XUartPs_Recv(instance, buffer, N) immediately returns N? If the immediate return is instead terminal completion without a callback, where is that exception defined? What notification is intended after a zero-length receive cancels a pending request? The observations support reviewing request-level completion state and the API contract before adopting the local guard.

## References and evidence

- Receive API: Xilinx/embeddedsw, xilinx_v2025.2, xuartps.c lines 270-334.
- Interrupt example: xuartps_intr_example.c lines 305-329 and 381-390.
- Receive paths: xuartps_intr.c, ReceiveDataHandler and ReceiveTimeoutHandler.
- https://github.com/Xilinx/embeddedsw/tree/xilinx_v2025.2/XilinxProcessorIPLib/drivers/uartps
- https://github.com/yoonip/engineering-notes (UARTPS project index)

Selected trial, callback, IRQ and checkpoint CSVs retain the observed counts and omission of B in the stalled condition. The local archive also retains the build inputs, ARM ELF, original memory captures, independent checks and restoration receipts. No AMD approval or universal exactly-once guarantee is claimed.
