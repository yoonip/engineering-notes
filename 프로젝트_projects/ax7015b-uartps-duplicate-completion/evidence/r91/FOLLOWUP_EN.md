I completed a further application-level check before treating the proposed receive guard as a compatible fix.

The guard suppresses completion callbacks when `RemainingBytes` is already zero on entry to a receive helper. This prevents the later duplicate callback observed in the previous tests. However, it also affects a request that was filled synchronously by `XUartPs_Recv()` and has not yet delivered a completion callback.

I compared a callback-only consumer with a return-aware consumer on the AX7015B. These tests use a prefilled FIFO and bounded waits; they are not unchanged runs of the supplied interrupt example.

| Driver / consumer | Prefill and immediate return | A completion callbacks | Application progression |
|---|---|---:|---|
| Stock / callback-only | 4 bytes / 4 | 2 | A accepted; next B receive completed |
| Local v4 / callback-only | 4 bytes / 4 | 0 | A buffer correct, but application remained waiting; B not posted |
| Local v4 / return-aware | 4 bytes / 4 | 0 | A accepted from return; next B receive completed |
| Local v4 / return-aware | 2 bytes / 2 | 1 after the remaining bytes | Partial timeout and final completion observed; next B receive completed |

The A buffer matched in every condition. For all three conditions that posted B, B produced a partial timeout followed by completion and matched the expected four bytes. The return-aware consumer assigns the cumulative callback count rather than adding it to the initial return value. CPU IRQ delivery was masked while posting the request and initializing application state, so this does not claim general concurrent-application safety.

The `XUartPs_Recv()` API describes completion/error callbacks in interrupt mode, but I could not find an explicit exception for a call that immediately returns the requested length. The supplied example ignores the return value specifically because reception is posted before loopback transmission and the initial return is expected to be zero.

Could you clarify whether an interrupt-mode `XUartPs_Recv(instance, buffer, N)` that immediately returns `N` is still guaranteed a `XUARTPS_EVENT_RECV_DATA` callback? If the caller is expected to treat that return as terminal completion instead, please point me to the intended contract. Clarification of cancellation and completion-notified state would also help avoid replacing a duplicate-notification issue with a callback-only application regression.

I therefore retain v4 as a candidate with a demonstrated compatibility boundary, not an approved drop-in fix. The relevant receive and example functions are unchanged after comment/whitespace normalization between the tested `xilinx_v2025.2` release and public master `5aebf0defbccabe8ba3b46ed937a045a7059decb` checked on 2026-12-29. This is a source comparison, not a hardware test of the newer revision.

References:

- https://github.com/Xilinx/embeddedsw/blob/145cea8fcf98268c8b163f732c181f008e887e53/XilinxProcessorIPLib/drivers/uartps/src/xuartps.c#L267
- https://github.com/Xilinx/embeddedsw/blob/145cea8fcf98268c8b163f732c181f008e887e53/XilinxProcessorIPLib/drivers/uartps/examples/xuartps_intr_example.c#L305

Yoon Il Pyung

dlfvud777@naver.com · https://github.com/yoonip
