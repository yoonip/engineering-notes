# UARTPS receive-boundary observations

Yoon Il Pyung · dlfvud777@naver.com · https://github.com/yoonip

These are extracts from six additional physical internal-loopback trials on
AX7015B / Zynq-7015 with Vitis 2025.2 UARTPS 3.17. They accompany the follow-up
to the UART completion-notification question, not the earlier XDMA RTL report.

This is a custom instrumented standalone harness, not an unchanged execution
of the official 100-byte interrupt example. Request A is 8 bytes; B is 4 bytes.
A8+B2 was queued before the first dispatch. B was posted either inside A's
completion callback or after the GIC handler returned but before IRQ exception
return. B immediately returned 2 bytes and retained 2 outstanding bytes. After
a finite no-input window, those 2 bytes were sent together or separately.

trials.csv defines cases 1-6 and contains the full event sequence. R1/R2 denote
requests A/B. callbacks.csv uses official event names: RECV_DATA=1,
RECV_TOUT=2. Counts are cumulative for the current request, not newly received
bytes. irq_observations.csv records MMIO observations before the GIC handler;
these reads are not an atomic trace of the driver's later register reads.
The two files use separate relative-time origins. Timer ticks are raw counts;
no calibrated physical time or external UART baud measurement is implied.

All six final A/B buffers and their sentinels matched. In cases 1-4, B completed on
a receive-trigger IRQ and was notified again on a later timeout-only IRQ with
RemainingBytes already zero. Cases 5-6 instead produced TOUT(3), then DATA(4).
The candidate only suppresses a timeout callback after an already reported
completion within the same interrupt snapshot. It does not guarantee one
completion notification across separate IRQ invocations.

Clock configuration retains the earlier report's BSP metadata mismatch:
100 MHz metadata and captured divisors, with about 13.756614 MHz nominal
actual UART input clock (about 15.85 kbaud). No external pin or workload-rate
claim is made. No data loss or buffer corruption was observed in these trials.
Callback re-arming guarantees and intended completion semantics need vendor
clarification. This is not a vendor-approved fix or a general regression claim.

Files omit hostnames, login credentials, board serials, raw memory pointers,
and whole-memory dumps. SHA-256 values identify retained local evidence.
Earlier R87 attachments remain unchanged. No code or executable is included.
