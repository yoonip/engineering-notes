# Later timeout IRQ and the next receive request

Yoon Il Pyung · [GitHub](https://github.com/yoonip) · [dlfvud777@naver.com](mailto:dlfvud777@naver.com)

Ten additional physical internal-loopback trials were completed on 29 December 2026. These use a custom standalone harness on AX7015B / Zynq-7015 with UARTPS 3.17. They are not more executions of the unchanged official 100-byte example.

## Candidate v4

V3's local flag covers one IRQ snapshot. A later timeout invokes the helper again with zero remaining bytes. V4 retains v3 and returns early from both receive-data and receive-timeout helpers when RemainingBytes is zero on helper entry. A request that enters with bytes outstanding and becomes complete while reading still receives its normal completion. The [functional diff](candidate_v4_functional.diff) is against the unchanged [vendor ISR](../r87/vendor/xuartps_intr.c). Symbol aliases used for side-by-side linking are excluded. Vendor notices and the [vendor license](../r87/LICENSE_MIT_VENDOR.txt) are retained.

## Observed groups

| Trials | Purpose | Observation |
| --- | --- | --- |
| 1–4 | V4 A8 → B4; callback-time/deferred re-arm; together/split B ending | A and B each completed once. Together cases still received the later timeout IRQ, but it produced no callback. Split delivery retained TOUT(3) → DATA(4). |
| 5–7 | C4 with two bytes returned immediately; v3 control plus v4 at both re-arm points | C progressed through TOUT(2) → TOUT(3) → DATA(4). All C bytes and guards matched. |
| 8–10 | All four C bytes already in FIFO when C was posted | Recv returned 4 synchronously. V3 later reported DATA(4); v4 did not. Both had correct C bytes. This is an API-semantic boundary, not an unconditional compatibility pass. |

All ten A/B buffers and guards matched; C was correct in all six trials that posted C. All stored restoration checks matched. There were 36 IRQ invocations and 32 callbacks. One trial per condition is not a reliability or workload-frequency measurement.

## Data dictionary

- trials.csv maps public trials 1–10 to conditions and retained raw-capture SHA-256. Blank C fields mean C was not posted, not a failed comparison.
- Request IDs 1/2/3 mean A/B/C. A is eight bytes; B and C are four each. Callback counts are cumulative for the current request.
- Inside-callback re-arming applies to A→B and, where present, B→C. Deferred is after XScuGic_InterruptHandler returns, before CPU IRQ exception return, not main-loop posting.
- irq_observations.csv contains pre-handler MMIO observations, not an atomic trace of internal reads. Hex fields have a 0x prefix.
- remaining_after and callbacks_after are after the GIC handler return. A deferred request may then be posted; request_after_arm and remaining_after_arm capture that later point before exception return.
- callbacks.csv captures state before and after the application callback. phase/checkpoint are harness markers, not elapsed-time values; their numeric order is not a timing trace.
- Absolute timer ticks, pointer addresses and the snapshot B_payload column are omitted. The prior clock-metadata mismatch and internal-loopback limits still apply.

## Limits

V4 does not track request generation or define an API contract. A late timeout after C re-arm may report the current partial C count; the observed TOUT(2) was not suppressed. Full synchronous completion changes the later callback behavior, so applications ignoring Recv's immediate return require contract clarification. Cancellation, no-active FIFO behavior, errors, multi-context access, continuous streaming and other platforms were not validated by these ten trials. This is not a general exactly-once guarantee or an AMD-approved fix.

Only selected data and a source diff are included. Earlier AMD attachments retain their contents. R89 is later project evidence; this directory does not mean these observations have already been posted to AMD.
