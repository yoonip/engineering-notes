# UARTPS: duplicate RECV_DATA for one completed request when RX trigger and timeout are pending together



Yoon Il Pyung · dlfvud777@naver.com · https://github.com/yoonip

I would like to clarify the intended semantics of XUARTPS_EVENT_RECV_DATA in the Zynq-7000 UARTPS standalone driver.

On AX7015B / Zynq-7015, using Vitis 2025.2 uartps_v3_17 and the installed interrupt example's 100-byte internal-loopback transaction, I observed this sequence within one ISR invocation:

    RECV_DATA(100) -> SENT_DATA(100) -> RECV_DATA(100)

The example callback does not start another receive. All 100 received bytes matched the send buffer, and the example returned success. The report concerns duplicate completion notification, not duplicated data on the UART.

For a controlled boundary condition, I delayed the last receive service after all TX data had been queued. Immediately before dispatch, IMR & ISR was 0x109: RX trigger, TX empty and RX timeout. There was no enabled overrun error in these duplicate-completion trials.

The comparisons were:
- stock handler: two RECV_DATA(100) callbacks;
- local candidate: one;
- stock handler restored: two;
- stock handler with only the timeout source masked: one.
All four received the complete matching 100-byte buffer. Normal-timing stock and candidate controls also passed.

In the stock handler, ReceiveDataHandler completes the request, then the independent timeout branch uses the same saved IsrStatus. ReceiveTimeoutHandler sees RemainingBytes == 0 and selects RECV_DATA again. The official example assigns the same receive count twice, so it does not detect the duplicate.

The attached candidate returns whether the receive-data branch already reported completion and skips the timeout callback for that snapshot when it did. It is a proposed change for review, not a general fix for all RX/error/rearming cases.

The test adaptations are disclosed in the report: GIC connection and wait helpers, trace/delay wrappers, and a bounded-wait guard. The original example's pattern, single receive, callback and whole-buffer comparison were retained. The configured clock and captured divisors imply about 15.85 kbaud; the physical rate was not independently measured. The configured clock differed from the retained 100 MHz BSP metadata, and this was not an external 115200-baud test. The service delay was intentionally controlled, so ordinary-workload frequency is not claimed.

Public source comparisons through the reviewed 2026.2/master references retained the relevant logic. I did not find an exact public issue/fix in the bounded search, but cannot exclude an existing internal ticket.

Is completion intended once per XUartPs_Recv request, or can separate pending causes intentionally notify the same completion more than once? If a single completion is intended, is this candidate approach appropriate?

The technical report, normalized functional diff, example guard diff and sanitized data extracts provide the versions, actual event sequence, controls, and limitations.

