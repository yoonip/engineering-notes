# Version and evidence provenance

Author: Yoon Il Pyung | dlfvud777@naver.com | https://github.com/yoonip

## Source baseline

Installed tool: Vitis 2025.2; standalone UARTPS driver uartps_v3_17; AX7015B / Zynq-7015; CPU0; PS UART0 internal loopback; GIC IRQ 59. The archived six BSP driver files matched the installed vendor copies byte-for-byte. The seven archived vendor files matched the Git blobs of public tag xilinx_v2025.2. Exact Git blobs and source URLs are in upstream_versions.json.

Official example SHA-256: c02089e3edd83e40e8699f11bdc6a3ba9546086b23f2650eea68cd9cb3aeac24

Stock ISR SHA-256: 53faf73a8e57ad865268edf7bbc00b13d9d34afe1e240a39cf15677f6af8578a

Original build records identify the stock handler and UART send/receive routines with BSP libxil.a; the candidate is separately named Once_InterruptHandler. The private build logs, link map and disassembly are omitted because they include environment paths. Their omission is not a claim that the bundled sources alone reproduce the entire original build. These source records do not establish machine-code equivalence with a newer release.

The retained 100 MHz BSP metadata differs from the approximately 13.7566 MHz configured UART source. BRGR=124 and BDIV=6 imply approximately 15.85 kbit/s. GT timing conversions use the nominal 54.1667 MHz global timer. No external UART rate measurement was made.

## Sanitized data selection

The original records are nine independent 65,536-byte captures. Offline checks verified completion markers, record bounds, sent/received arrays, trace records, the bounded-wait result and the recorded restoration fields. All nine recorded restoration checks passed. The public CSVs are selected fields of those decoded records, not fresh measurements or fabricated examples.

summary.csv retains all nine case outcomes and the SHA-256 of each original raw capture. main_callbacks.csv selects the main 100-byte request, using requested length 100 plus a callback time at or after H42, the main send timestamp. It omits absolute counter timestamps. Event IDs are 1=RECV_DATA, 2=RECV_TOUT, 3=SENT_DATA, 4=RECV_ERROR. ordinal is the original callback record number; irq is the original interrupt-dispatch number. The direct baseline has no callback logging, so it must not be assigned an assumed callback count.

selected_irq.csv includes IRQ 10 of u86s4/u86v5/u86s6/u86s7 and IRQ 4 of the RX-starvation control u86s3. Numeric masks and counts are unchanged. elapsed_before_handler_ticks is a relative interval, not a wall-clock timestamp. cb_first/cb_last refer to original callback ordinals.

The pre-main 1-byte callbacks are excluded. The official self-test precedes callback installation; the later 1-byte callbacks are consistent with pending status/request state left by self-test, not evidence of callbacks observed during the self-test itself. H30-H34 were reused by restore assembly and are not initial-mask evidence; selected IRQ fields provide the relevant masks.

## Included source roles

vendor/xuartps_intr.c, vendor/xuartps_intr_example.c and vendor/xuartps_hw.h are unchanged pinned vendor source. source/bounded_example.inc is the official example plus the one-line guard in example_wait_guard.diff. source/once.c is the vendor ISR with the candidate and four symbol aliases. source/example86.c is the local instrumentation wrapper. source/entry.S and source/local.ld show the fixed entry/restore and memory-placement assumptions; they are not hardware launchers. All original vendor notices are retained. Each bundled file's exact bytes are identified in MANIFEST.json and SHA256SUMS.txt.

The source excerpt contains deliberate board-specific physical addresses. These are functional test dependencies, not user network or account information. Board/session identifiers, host paths and full raw memory are excluded.
