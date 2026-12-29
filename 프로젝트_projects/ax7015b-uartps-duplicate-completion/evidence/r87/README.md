# UARTPS same-request duplicate-completion report

Yoon Il Pyung | dlfvud777@naver.com | https://github.com/yoonip

This public review package concerns two RECV_DATA(100) callbacks for one completed receive request in one UARTPS ISR invocation. The received data was correct, and the official example returned success. The question is whether this notification sequence is intended.

Start with REPORT.pdf or REPORT.md. The event and interrupt extracts are in data/. The candidate and example wait-guard changes are in diffs/. PROVENANCE.md explains versions, evidence selection and trace fields. PRIOR_ART.md describes the bounded public search and its limits. SHA256SUMS.txt lists every public file except itself. MANIFEST.json records file sizes and hashes; its own hash appears in SHA256SUMS.txt.

## What can be reviewed or reproduced from this package

The source and CSVs permit review of the exact branch sequence and the recorded stock/candidate/stock comparison without board access. The packaged C, assembly and linker files are source-only context from a fixed AX7015B measurement harness. They are not a portable, ready-to-run board reproducer. The source uses specific DDR, UART and GIC addresses, existing controller state, a custom entry/restore path and a particular SDT BSP. No launcher, executable, BSP archive, raw memory image or automatic hardware command is provided.

For an independent target-specific reproduction, use the pinned Vitis 2025.2 UARTPS sources with that target's reviewed BSP and interrupt integration. Retain the official 100-byte single-request local-loopback pattern and unchanged callback. Record callback order and request state; arrange a controlled final-batch receive-service delay after TX data has been queued. Compare the stock handler, the candidate and stock restored; then exclude only timeout from the enabled interrupt sources for a control. Check every byte, RX/TX counts, errors, request remaining count, ISR causes and per-invocation callback identity. The recorded conditions and limits are in the report. This description does not authorize running the supplied fixed-address harness unchanged on another system.

The local helper names in once.c are aliases to coexist with the stock library handler. The functional diff intentionally excludes those first four macro definitions. The candidate is for maintainer review and does not claim to solve all error/rearm cases.

## Scope and omissions

The nine historical trials were collected on 29 December 2026. This package was generated offline from stored sources and records; packaging performed no new board run or C build/run. One trial per condition is available. Ordinary-workload frequency, external serial operation, continuous streaming and broad platform regression remain unmeasured.

Only the authorized author name, email and public GitHub URL are included as personal contact information. Full memory captures, binaries, host/board session logs, serial identifiers, account names, LAN/SSH details and private workspace paths are omitted. Main-callback CSV rows omit absolute timer timestamps. Summary raw_sha256 values identify the privately retained original captures but do not expose their bytes. Source hardware addresses are retained because they explain the test's fixed-platform dependencies.

AMD/Xilinx vendor notices remain in the corresponding files; LICENSE_MIT_VENDOR.txt includes the MIT permission text. This package does not imply AMD approval of the candidate or confirmed novelty.

